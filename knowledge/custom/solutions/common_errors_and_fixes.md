# Common Errors and Fixes — Solutions Knowledge Base

## Python Import & Environment Errors

### Error: `bad interpreter: No such file or directory` when running pip
**Cause**: The `.venv/` was created on a different mount path (`/run/media/...`), so the pip shebang points to a non-existent path.
**Fix**: Always use `.venv/bin/python -m pip` instead of `.venv/bin/pip` or just `pip`.
```bash
.venv/bin/python -m pip install <package>
```

### Error: `numpy>=2.0 required` or `numpy version conflict`
**Cause**: A package wants numpy>=2 but `unstructured 0.16.23` and `numba 0.63.1` both require numpy<2.
**Fix**: Do NOT upgrade numpy. Pin it: `numpy<2`. If a package absolutely needs numpy>=2, it's incompatible with this project. Find an alternative.

### Error: `faiss-gpu installation fails` or `faiss-gpu requires numpy>=2`
**Cause**: `faiss-gpu` and `faiss-gpu-cu12` require numpy>=2, which conflicts with unstructured/numba.
**Fix**: Keep `faiss-cpu`. FAISS CPU is sufficient for the knowledge base size. Do NOT attempt to install faiss-gpu.

### Error: `ModuleNotFoundError: No module named 'X'`
**Fix**: Install in the project venv: `.venv/bin/python -m pip install X`. Make sure you're using the project venv, not system Python.

### Error: `CUDA not available` or `torch.cuda.is_available() returns False`
**Fix**: PyTorch 2.10.0+cu128 should be installed. Verify: `.venv/bin/python -c "import torch; print(torch.cuda.is_available())"`. If False, reinstall PyTorch with CUDA: `.venv/bin/python -m pip install torch --index-url https://download.pytorch.org/whl/cu128`

## Docker / GOD Agents Network Errors

### Error: `connection refused` on port 8080
**Cause**: The agents_network app container isn't running, or the DB isn't ready.
**Fix**: Start in order:
```bash
cd agents_network && docker compose up -d db
sleep 5
docker compose restart app
```
Verify: `curl -s http://localhost:8080/api/agents`

### Error: `duplicate key value violates unique constraint`
**Cause**: Trying to register an agent or create a task that already exists.
**Fix**: Query first to check if it exists: `GET /api/agents` or `GET /api/tasks`. Don't re-create — use the existing record.

### Error: `relation "agents" does not exist`
**Cause**: Database migrations haven't run, or DB was recreated without migrations.
**Fix**: Restart the app container — it runs migrations on startup: `docker compose restart app`

### Error: Docker container keeps restarting
**Cause**: Usually the DB isn't accepting connections when the app starts.
**Fix**: Always start DB first, wait 5 seconds, then start/restart app. Check logs: `docker compose logs app`

## Streaming & HTTP Errors

### Error: `aiohttp not found` or `aiohttp connection error`
**Cause**: This project does not use aiohttp for HTTP requests.
**Fix**: Use the built-in agent tools for API calls, or use `httpx` if you need a Python HTTP client. Do NOT install or import aiohttp.

### Error: `SSE stream connection lost` or streaming timeout
**Fix**: Check if the LLM provider is responsive. Use `curl` to test the provider endpoint directly. If using local Ollama, verify `ollama serve` is running.

## CSRF & Web UI Errors

### Error: `403 Forbidden` or `CSRF token missing` on POST requests
**Cause**: The web UI requires CSRF tokens for state-changing requests.
**Fix**: Get a CSRF token first: `GET /csrf_token`, then include it in your POST headers as `X-CSRF-Token`.

### Error: Web UI shows blank page or connection error
**Fix**: Check that `run_ui.py` is running. Check the port (default 3000). Look at browser console for errors. The Express server is in `webui/index.js`.

## Memory System Errors

### Error: `No memories found` or empty recall results
**Cause**: Either the knowledge base hasn't been imported yet, or the query doesn't match any stored embeddings.
**Fix**:
1. Check if knowledge files exist: `ls knowledge/custom/main/`
2. Check import status: read `memory/default/knowledge_import.json`
3. If files exist but aren't imported: restart the agent (auto-imports on startup)
4. Try different query terms — FAISS similarity search is sensitive to phrasing

### Error: Memory recall delayed on first message
**Cause**: FAISS search is async and takes 2-3 seconds. On the first iteration it may not be ready.
**Fix**: This is handled by `_91_recall_wait.py` which waits up to 5 seconds on iteration 0. If still happening, the search may be timing out — check for embedding model errors.

### Error: `knowledge_import.json` shows empty `ids` for a file
**Cause**: The file was detected but embedding failed (possibly model download issue).
**Fix**: Delete the entry from `knowledge_import.json` and restart the agent to re-import. Check that sentence-transformers model is downloaded.

## Extension Development Errors

### Error: Extension not running / not found
**Cause**: Extension file isn't in the right directory or has wrong naming.
**Fix**: Extensions must be in `python/extensions/<hook_directory>/` and named `_XX_name.py` where XX is the execution order number. The class inside must inherit from `Extension` and implement `async def execute(self, loop_data, **kwargs)`.

### Error: Extension runs but data isn't in prompt
**Cause**: Using wrong extras dict. `extras_temporary` is cleared each iteration; `extras_persistent` survives.
**Fix**: Use `loop_data.extras_persistent["key"] = value` for data that should persist, `loop_data.extras_temporary["key"] = value` for single-iteration data.

### Error: Extension conflicts with another extension
**Cause**: Two extensions writing to the same key, or execution order causing overwrite.
**Fix**: Check numbering — lower numbers run first. Each extension should use a unique key in extras. Review `_50` through `_91` files for the prompt pipeline order.
