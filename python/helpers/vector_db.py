from typing import Any, List, Sequence
import os

from langchain_core.documents import Document
from simpleeval import simple_eval

from agent import Agent
from python.helpers import guids

# ── FAISS kill switch — matches memory.py ──────────────────────────
_FAISS_DISABLED = os.environ.get("FAISS_DISABLED", "0") == "1"

def _lazy_faiss_imports():
    """Import FAISS libs only when actually needed and not disabled."""
    if _FAISS_DISABLED:
        raise RuntimeError("FAISS is disabled (FAISS_DISABLED=1)")
    from python.helpers import faiss_monkey_patch  # noqa: F401
    import faiss
    from langchain_community.vectorstores import FAISS as _FAISS
    from langchain.storage import InMemoryByteStore
    from langchain_community.docstore.in_memory import InMemoryDocstore
    from langchain_community.vectorstores.utils import DistanceStrategy
    from langchain.embeddings import CacheBackedEmbeddings
    return faiss, _FAISS, InMemoryByteStore, InMemoryDocstore, DistanceStrategy, CacheBackedEmbeddings


# MyFaiss is created dynamically to avoid importing FAISS at module level
_MyFaiss = None

def _get_my_faiss_class():
    global _MyFaiss
    if _MyFaiss is not None:
        return _MyFaiss
    faiss_mod, _FAISS, *_ = _lazy_faiss_imports()

    class _MyFaissImpl(_FAISS):
        def get_by_ids(self, ids: Sequence[str], /) -> List[Document]:
            return [self.docstore._dict[id] for id in (ids if isinstance(ids, list) else [ids]) if id in self.docstore._dict]  # type: ignore

        async def aget_by_ids(self, ids: Sequence[str], /) -> List[Document]:
            return self.get_by_ids(ids)

        def get_all_docs(self) -> dict[str, Document]:
            return self.docstore._dict  # type: ignore

    _MyFaiss = _MyFaissImpl
    return _MyFaiss


class VectorDB:

    _cached_embeddings: dict = {}

    @staticmethod
    def _get_embeddings(agent: Agent, cache: bool = True):
        model = agent.get_embedding_model()
        if not cache:
            return model
        _, _, InMemoryByteStore, _, _, CacheBackedEmbeddings = _lazy_faiss_imports()
        namespace = getattr(model, "model_name", "default")
        if namespace not in VectorDB._cached_embeddings:
            store = InMemoryByteStore()
            VectorDB._cached_embeddings[namespace] = (
                CacheBackedEmbeddings.from_bytes_store(model, store, namespace=namespace)
            )
        return VectorDB._cached_embeddings[namespace]

    def __init__(self, agent: Agent, cache: bool = True):
        if _FAISS_DISABLED:
            raise RuntimeError("VectorDB unavailable — FAISS is disabled (FAISS_DISABLED=1)")
        faiss_mod, _, _, InMemoryDocstore, DistanceStrategy, _ = _lazy_faiss_imports()
        MyFaiss = _get_my_faiss_class()

        self.agent = agent
        self.cache = cache
        self.embeddings = self._get_embeddings(agent, cache=cache)
        self.index = faiss_mod.IndexFlatIP(len(self.embeddings.embed_query("example")))

        self.db = MyFaiss(
            embedding_function=self.embeddings,
            index=self.index,
            docstore=InMemoryDocstore(),
            index_to_docstore_id={},
            distance_strategy=DistanceStrategy.COSINE,
            relevance_score_fn=cosine_normalizer,
        )

    async def search_by_similarity_threshold(
        self, query: str, limit: int, threshold: float, filter: str = ""
    ):
        comparator = get_comparator(filter) if filter else None

        return await self.db.asearch(
            query,
            search_type="similarity_score_threshold",
            k=limit,
            score_threshold=threshold,
            filter=comparator,
        )

    async def search_by_metadata(self, filter: str, limit: int = 0) -> list[Document]:
        comparator = get_comparator(filter)
        all_docs = self.db.get_all_docs()
        result = []
        for doc in all_docs.values():
            if comparator(doc.metadata):
                result.append(doc)
                # stop if limit reached and limit > 0
                if limit > 0 and len(result) >= limit:
                    break
        return result

    async def insert_documents(self, docs: list[Document]):
        ids = [guids.generate_id() for _ in range(len(docs))]

        if ids:
            for doc, id in zip(docs, ids):
                doc.metadata["id"] = id  # add ids to documents metadata

            self.db.add_documents(documents=docs, ids=ids)
        return ids

    async def delete_documents_by_ids(self, ids: list[str]):
        # aget_by_ids is not yet implemented in faiss, need to do a workaround
        rem_docs = await self.db.aget_by_ids(
            ids
        )  # existing docs to remove (prevents error)
        if rem_docs:
            rem_ids = [doc.metadata["id"] for doc in rem_docs]  # ids to remove
            await self.db.adelete(ids=rem_ids)
        return rem_docs


def format_docs_plain(docs: list[Document]) -> list[str]:
    result = []
    for doc in docs:
        text = ""
        for k, v in doc.metadata.items():
            text += f"{k}: {v}\n"
        text += f"Content: {doc.page_content}"
        result.append(text)
    return result


def cosine_normalizer(val: float) -> float:
    res = (1 + val) / 2
    res = max(
        0, min(1, res)
    )  # float precision can cause values like 1.0000000596046448
    return res


def get_comparator(condition: str):
    def comparator(data: dict[str, Any]):
        try:
            result = simple_eval(condition, names=data)
            return result
        except Exception as e:
            # PrintStyle.error(f"Error evaluating condition: {e}")
            return False

    return comparator
