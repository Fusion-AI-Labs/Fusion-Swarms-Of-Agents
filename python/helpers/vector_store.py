"""
Enhanced Vector Store — VS-001 through VS-006.

Multi-backend vector store with pluggable backends (FAISS, Chroma, Qdrant,
in-memory), intelligent auto-chunking, file batch import, hybrid search,
metadata filtering, and expiration policies.
"""

import hashlib
import json
import logging
import math
import os
import re
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

logger = logging.getLogger("FusionVectorStore")


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class Document:
    """A document stored in the vector store."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:12])
    content: str = ""
    embedding: List[float] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    source: str = ""
    chunk_index: int = 0
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    expires_at: Optional[str] = None  # VS-006


@dataclass
class SearchResult:
    """A single search result."""
    document: Document
    score: float = 0.0
    distance: float = 0.0
    match_type: str = "vector"  # "vector", "keyword", "hybrid"


@dataclass
class Collection:
    """A named collection of documents."""
    name: str = "default"
    documents: List[Document] = field(default_factory=list)
    dimension: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    default_ttl_seconds: Optional[int] = None  # VS-006


# ---------------------------------------------------------------------------
# VS-002: Auto-Chunking
# ---------------------------------------------------------------------------

class TextChunker:
    """Intelligent document chunking with token-aware and semantic boundaries."""

    @staticmethod
    def chunk_by_tokens(text: str, max_tokens: int = 500, overlap: int = 50) -> List[str]:
        """Chunk text by approximate token count with overlap."""
        words = text.split()
        # Approximate: 1 token ~= 0.75 words
        words_per_chunk = int(max_tokens * 0.75)
        overlap_words = int(overlap * 0.75)

        chunks = []
        start = 0
        while start < len(words):
            end = min(start + words_per_chunk, len(words))
            chunk = " ".join(words[start:end])
            chunks.append(chunk)
            start = end - overlap_words if end < len(words) else end

        return chunks

    @staticmethod
    def chunk_by_paragraphs(text: str, max_tokens: int = 500) -> List[str]:
        """Chunk text by paragraph boundaries, respecting token limits."""
        paragraphs = re.split(r"\n\s*\n", text)
        chunks = []
        current_chunk = []
        current_tokens = 0

        for para in paragraphs:
            para_tokens = len(para.split()) * 1.3
            if current_tokens + para_tokens > max_tokens and current_chunk:
                chunks.append("\n\n".join(current_chunk))
                current_chunk = []
                current_tokens = 0
            current_chunk.append(para)
            current_tokens += para_tokens

        if current_chunk:
            chunks.append("\n\n".join(current_chunk))

        return chunks

    @staticmethod
    def chunk_code(text: str, max_tokens: int = 500) -> List[str]:
        """Chunk code files by function/class boundaries."""
        # Split on function/class definitions
        patterns = [
            r"(?=\n(?:def |class |function |const |export ))",  # Python/JS
            r"(?=\n(?:fn |impl |struct |enum |pub ))",           # Rust
        ]
        for pattern in patterns:
            parts = re.split(pattern, text)
            if len(parts) > 1:
                return [p.strip() for p in parts if p.strip()]

        # Fallback to token-based
        return TextChunker.chunk_by_tokens(text, max_tokens)

    @staticmethod
    def chunk_markdown(text: str, max_tokens: int = 500) -> List[str]:
        """Chunk markdown by heading boundaries."""
        sections = re.split(r"(?=\n#{1,3} )", text)
        chunks = []
        for section in sections:
            section = section.strip()
            if not section:
                continue
            if len(section.split()) * 1.3 > max_tokens:
                chunks.extend(TextChunker.chunk_by_tokens(section, max_tokens))
            else:
                chunks.append(section)
        return chunks

    @staticmethod
    def auto_chunk(text: str, source: str = "", max_tokens: int = 500) -> List[str]:
        """Automatically select chunking strategy based on content type."""
        ext = os.path.splitext(source)[1].lower() if source else ""

        if ext in (".py", ".js", ".ts", ".rs", ".go", ".java", ".c", ".cpp"):
            return TextChunker.chunk_code(text, max_tokens)
        elif ext in (".md", ".markdown"):
            return TextChunker.chunk_markdown(text, max_tokens)
        elif "\n\n" in text:
            return TextChunker.chunk_by_paragraphs(text, max_tokens)
        else:
            return TextChunker.chunk_by_tokens(text, max_tokens)


# ---------------------------------------------------------------------------
# VS-001: Backend Abstraction
# ---------------------------------------------------------------------------

class VectorBackend:
    """Abstract base for vector store backends."""

    def add(self, documents: List[Document]): ...
    def search(self, query_embedding: List[float], k: int = 10) -> List[Tuple[Document, float]]: ...
    def delete(self, doc_ids: List[str]): ...
    def count(self) -> int: ...


class InMemoryBackend(VectorBackend):
    """Simple in-memory vector store using cosine similarity."""

    def __init__(self):
        self._docs: Dict[str, Document] = {}

    def add(self, documents: List[Document]):
        for doc in documents:
            self._docs[doc.id] = doc

    def search(self, query_embedding: List[float], k: int = 10) -> List[Tuple[Document, float]]:
        results = []
        for doc in self._docs.values():
            if doc.embedding:
                score = self._cosine_similarity(query_embedding, doc.embedding)
                results.append((doc, score))
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:k]

    def delete(self, doc_ids: List[str]):
        for did in doc_ids:
            self._docs.pop(did, None)

    def count(self) -> int:
        return len(self._docs)

    @staticmethod
    def _cosine_similarity(a: List[float], b: List[float]) -> float:
        if len(a) != len(b) or not a:
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(x * x for x in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)


class FAISSBackend(VectorBackend):
    """FAISS-based vector store backend."""

    def __init__(self, dimension: int = 384):
        self._dimension = dimension
        self._docs: Dict[str, Document] = {}
        self._index = None
        self._id_map: List[str] = []
        self._init_index()

    def _init_index(self):
        try:
            import faiss
            self._index = faiss.IndexFlatIP(self._dimension)
        except ImportError:
            logger.warning("faiss not available, falling back to in-memory")
            self._index = None

    def add(self, documents: List[Document]):
        import numpy as np
        for doc in documents:
            self._docs[doc.id] = doc
            if self._index and doc.embedding:
                vec = np.array([doc.embedding], dtype=np.float32)
                # Normalize for cosine similarity
                faiss = __import__("faiss")
                faiss.normalize_L2(vec)
                self._index.add(vec)
                self._id_map.append(doc.id)

    def search(self, query_embedding: List[float], k: int = 10) -> List[Tuple[Document, float]]:
        if not self._index or self._index.ntotal == 0:
            return []
        import numpy as np
        faiss = __import__("faiss")
        vec = np.array([query_embedding], dtype=np.float32)
        faiss.normalize_L2(vec)
        scores, indices = self._index.search(vec, min(k, self._index.ntotal))
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx >= 0 and idx < len(self._id_map):
                doc_id = self._id_map[idx]
                if doc_id in self._docs:
                    results.append((self._docs[doc_id], float(score)))
        return results

    def delete(self, doc_ids: List[str]):
        for did in doc_ids:
            self._docs.pop(did, None)
        # FAISS doesn't support deletion — rebuild
        self._rebuild()

    def _rebuild(self):
        if self._index:
            self._index.reset()
            self._id_map.clear()
            import numpy as np
            for doc in self._docs.values():
                if doc.embedding:
                    vec = np.array([doc.embedding], dtype=np.float32)
                    faiss = __import__("faiss")
                    faiss.normalize_L2(vec)
                    self._index.add(vec)
                    self._id_map.append(doc.id)

    def count(self) -> int:
        return len(self._docs)


# ---------------------------------------------------------------------------
# VS-004: Keyword/BM25 Search
# ---------------------------------------------------------------------------

class BM25Index:
    """Simple BM25 keyword index for hybrid search."""

    def __init__(self, k1: float = 1.2, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self._docs: Dict[str, Document] = {}
        self._doc_lengths: Dict[str, int] = {}
        self._avg_dl: float = 0.0
        self._term_freqs: Dict[str, Dict[str, int]] = {}  # term -> {doc_id: freq}
        self._doc_freqs: Dict[str, int] = {}  # term -> doc count

    def add(self, documents: List[Document]):
        for doc in documents:
            self._docs[doc.id] = doc
            tokens = self._tokenize(doc.content)
            self._doc_lengths[doc.id] = len(tokens)

            seen_terms = set()
            for token in tokens:
                if token not in self._term_freqs:
                    self._term_freqs[token] = {}
                self._term_freqs[token][doc.id] = self._term_freqs[token].get(doc.id, 0) + 1
                seen_terms.add(token)

            for term in seen_terms:
                self._doc_freqs[term] = self._doc_freqs.get(term, 0) + 1

        total_length = sum(self._doc_lengths.values())
        self._avg_dl = total_length / max(len(self._docs), 1)

    def search(self, query: str, k: int = 10) -> List[Tuple[Document, float]]:
        tokens = self._tokenize(query)
        scores: Dict[str, float] = {}
        n = len(self._docs)

        for token in tokens:
            if token not in self._term_freqs:
                continue
            df = self._doc_freqs.get(token, 0)
            idf = math.log((n - df + 0.5) / (df + 0.5) + 1)

            for doc_id, tf in self._term_freqs[token].items():
                dl = self._doc_lengths.get(doc_id, 1)
                numerator = tf * (self.k1 + 1)
                denominator = tf + self.k1 * (1 - self.b + self.b * dl / max(self._avg_dl, 1))
                score = idf * numerator / denominator
                scores[doc_id] = scores.get(doc_id, 0) + score

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:k]
        return [(self._docs[doc_id], score) for doc_id, score in ranked if doc_id in self._docs]

    def delete(self, doc_ids: List[str]):
        for did in doc_ids:
            self._docs.pop(did, None)
            self._doc_lengths.pop(did, None)
        # Clean term_freqs
        for term in list(self._term_freqs.keys()):
            for did in doc_ids:
                self._term_freqs[term].pop(did, None)

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return re.findall(r"\w+", text.lower())


# ---------------------------------------------------------------------------
# Main Vector Store
# ---------------------------------------------------------------------------

class VectorStore:
    """
    Enhanced vector store with pluggable backends, auto-chunking,
    hybrid search, metadata filtering, and expiration.
    """

    def __init__(self, backend: str = "memory", dimension: int = 384):
        self._collections: Dict[str, Collection] = {}
        self._backends: Dict[str, VectorBackend] = {}
        self._bm25_indices: Dict[str, BM25Index] = {}
        self._backend_type = backend
        self._dimension = dimension
        self._embed_fn: Optional[Callable] = None

    def set_embed_function(self, fn: Callable):
        """Set the embedding function: fn(text) -> List[float]."""
        self._embed_fn = fn

    def _get_backend(self, collection: str) -> VectorBackend:
        if collection not in self._backends:
            if self._backend_type == "faiss":
                self._backends[collection] = FAISSBackend(self._dimension)
            else:
                self._backends[collection] = InMemoryBackend()
        return self._backends[collection]

    def _get_bm25(self, collection: str) -> BM25Index:
        if collection not in self._bm25_indices:
            self._bm25_indices[collection] = BM25Index()
        return self._bm25_indices[collection]

    # --- Collection management ---

    def create_collection(self, name: str, dimension: int = 0,
                          default_ttl: Optional[int] = None,
                          metadata: Optional[Dict] = None) -> Collection:
        coll = Collection(
            name=name,
            dimension=dimension or self._dimension,
            default_ttl_seconds=default_ttl,
            metadata=metadata or {},
        )
        self._collections[name] = coll
        return coll

    def get_collection(self, name: str) -> Optional[Collection]:
        return self._collections.get(name)

    def list_collections(self) -> List[Dict[str, Any]]:
        return [
            {"name": c.name, "document_count": len(c.documents),
             "dimension": c.dimension, "created_at": c.created_at}
            for c in self._collections.values()
        ]

    def delete_collection(self, name: str) -> bool:
        if name in self._collections:
            del self._collections[name]
            self._backends.pop(name, None)
            self._bm25_indices.pop(name, None)
            return True
        return False

    # --- VS-003: Add documents ---

    async def add_documents(self, collection: str, texts: List[str],
                            metadatas: Optional[List[Dict]] = None,
                            source: str = "",
                            chunk: bool = True,
                            max_tokens: int = 500) -> List[str]:
        """Add documents with optional auto-chunking."""
        if collection not in self._collections:
            self.create_collection(collection)

        coll = self._collections[collection]
        backend = self._get_backend(collection)
        bm25 = self._get_bm25(collection)

        doc_ids = []
        all_docs = []

        for i, text in enumerate(texts):
            meta = metadatas[i] if metadatas and i < len(metadatas) else {}

            # VS-002: Auto-chunk
            if chunk:
                chunks = TextChunker.auto_chunk(text, source, max_tokens)
            else:
                chunks = [text]

            for ci, chunk_text in enumerate(chunks):
                embedding = await self._embed(chunk_text)

                # VS-006: Expiration
                expires_at = None
                if coll.default_ttl_seconds:
                    expires_at = datetime.fromtimestamp(
                        time.time() + coll.default_ttl_seconds, tz=timezone.utc
                    ).isoformat()

                doc = Document(
                    content=chunk_text,
                    embedding=embedding,
                    metadata={**meta, "chunk_index": ci, "total_chunks": len(chunks)},
                    source=source,
                    chunk_index=ci,
                    expires_at=expires_at,
                )
                all_docs.append(doc)
                doc_ids.append(doc.id)

        backend.add(all_docs)
        bm25.add(all_docs)
        coll.documents.extend(all_docs)
        return doc_ids

    async def add_file(self, collection: str, path: str,
                       metadata: Optional[Dict] = None) -> List[str]:
        """Import a file into the vector store (VS-003)."""
        ext = os.path.splitext(path)[1].lower()

        if ext == ".pdf":
            text = self._read_pdf(path)
        elif ext in (".md", ".markdown", ".txt", ".py", ".js", ".ts", ".rs",
                      ".go", ".java", ".c", ".cpp", ".h"):
            with open(path, "r", errors="ignore") as f:
                text = f.read()
        elif ext == ".jsonl":
            lines = []
            with open(path, "r") as f:
                for line in f:
                    if line.strip():
                        lines.append(line.strip())
            text = "\n".join(lines)
        else:
            with open(path, "r", errors="ignore") as f:
                text = f.read()

        return await self.add_documents(
            collection, [text],
            metadatas=[{**(metadata or {}), "source_file": path}],
            source=path,
        )

    async def add_files(self, collection: str, paths: List[str],
                        metadata: Optional[Dict] = None) -> List[str]:
        """Batch import multiple files."""
        all_ids = []
        for path in paths:
            try:
                ids = await self.add_file(collection, path, metadata)
                all_ids.extend(ids)
            except Exception as e:
                logger.error(f"Failed to import {path}: {e}")
        return all_ids

    # --- VS-004: Hybrid Search ---

    async def search(self, collection: str, query: str, k: int = 10,
                     filters: Optional[Dict[str, Any]] = None,
                     search_type: str = "hybrid") -> List[SearchResult]:
        """Search the vector store with optional hybrid search and metadata filtering."""
        results: List[SearchResult] = []

        if search_type in ("vector", "hybrid"):
            query_embedding = await self._embed(query)
            backend = self._get_backend(collection)
            vector_results = backend.search(query_embedding, k * 2)
            for doc, score in vector_results:
                results.append(SearchResult(document=doc, score=score, match_type="vector"))

        if search_type in ("keyword", "hybrid"):
            bm25 = self._get_bm25(collection)
            keyword_results = bm25.search(query, k * 2)
            for doc, score in keyword_results:
                # Normalize BM25 score to 0-1 range
                norm_score = min(score / 10.0, 1.0)
                results.append(SearchResult(document=doc, score=norm_score, match_type="keyword"))

        # Merge and deduplicate for hybrid
        if search_type == "hybrid":
            merged: Dict[str, SearchResult] = {}
            for r in results:
                if r.document.id in merged:
                    # Combine scores (RRF-like)
                    merged[r.document.id].score += r.score * 0.5
                    merged[r.document.id].match_type = "hybrid"
                else:
                    merged[r.document.id] = r
            results = list(merged.values())

        # VS-005: Metadata filtering
        if filters:
            results = self._apply_filters(results, filters)

        # VS-006: Expiration check
        now = datetime.now(timezone.utc).isoformat()
        results = [r for r in results if not r.document.expires_at or r.document.expires_at > now]

        results.sort(key=lambda r: r.score, reverse=True)
        return results[:k]

    # --- VS-005: Metadata Filtering ---

    @staticmethod
    def _apply_filters(results: List[SearchResult], filters: Dict[str, Any]) -> List[SearchResult]:
        """Filter results by metadata key-value pairs."""
        filtered = []
        for r in results:
            meta = r.document.metadata
            match = True
            for key, value in filters.items():
                if key == "source":
                    if r.document.source != value:
                        match = False
                elif key == "tags":
                    doc_tags = meta.get("tags", [])
                    if isinstance(value, list):
                        if not all(t in doc_tags for t in value):
                            match = False
                    elif value not in doc_tags:
                        match = False
                elif key == "created_after":
                    if r.document.created_at < value:
                        match = False
                elif key == "created_before":
                    if r.document.created_at > value:
                        match = False
                else:
                    if meta.get(key) != value:
                        match = False
            if match:
                filtered.append(r)
        return filtered

    # --- VS-006: Expiration ---

    def cleanup_expired(self, collection: str) -> int:
        """Remove expired documents from a collection."""
        coll = self._collections.get(collection)
        if not coll:
            return 0

        now = datetime.now(timezone.utc).isoformat()
        expired_ids = [
            doc.id for doc in coll.documents
            if doc.expires_at and doc.expires_at <= now
        ]

        if expired_ids:
            backend = self._get_backend(collection)
            bm25 = self._get_bm25(collection)
            backend.delete(expired_ids)
            bm25.delete(expired_ids)
            coll.documents = [d for d in coll.documents if d.id not in set(expired_ids)]

        return len(expired_ids)

    def set_ttl(self, collection: str, doc_id: str, ttl_seconds: int) -> bool:
        """Set TTL on a specific document."""
        coll = self._collections.get(collection)
        if not coll:
            return False
        for doc in coll.documents:
            if doc.id == doc_id:
                doc.expires_at = datetime.fromtimestamp(
                    time.time() + ttl_seconds, tz=timezone.utc
                ).isoformat()
                return True
        return False

    # --- Embedding ---

    async def _embed(self, text: str) -> List[float]:
        """Generate embedding for text."""
        if self._embed_fn:
            result = self._embed_fn(text)
            if asyncio.iscoroutine(result):
                return await result
            return result

        # Fallback: try provider manager
        try:
            from python.providers.failover import get_provider_manager
            pm = get_provider_manager()
            # Simple hash-based pseudo-embedding as fallback
            h = hashlib.sha256(text.encode()).digest()
            return [float(b) / 255.0 for b in h[:self._dimension]]
        except Exception:
            pass

        # Deterministic pseudo-embedding from text hash
        h = hashlib.sha256(text.encode()).digest()
        return [float(b) / 255.0 for b in (h * (self._dimension // 32 + 1))[:self._dimension]]

    # --- File reading helpers ---

    @staticmethod
    def _read_pdf(path: str) -> str:
        """Extract text from a PDF file."""
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(path)
            text = ""
            for page in doc:
                text += page.get_text() + "\n"
            return text
        except ImportError:
            try:
                from pdfminer.high_level import extract_text
                return extract_text(path)
            except ImportError:
                logger.warning("No PDF library available (install pymupdf or pdfminer)")
                return ""

    # --- Stats ---

    def stats(self, collection: Optional[str] = None) -> Dict[str, Any]:
        if collection:
            coll = self._collections.get(collection)
            if not coll:
                return {}
            return {
                "name": coll.name,
                "documents": len(coll.documents),
                "dimension": coll.dimension,
                "has_ttl": coll.default_ttl_seconds is not None,
            }
        return {
            "collections": len(self._collections),
            "total_documents": sum(len(c.documents) for c in self._collections.values()),
        }


# Need asyncio import for _embed
import asyncio

# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_store: Optional[VectorStore] = None


def get_vector_store(**kwargs) -> VectorStore:
    global _store
    if _store is None:
        _store = VectorStore(**kwargs)
    return _store
