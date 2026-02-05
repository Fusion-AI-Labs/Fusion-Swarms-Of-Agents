# Fusion Swarms CLI Monitor — Operations Book

*Auto-generated at 2026-02-05 01:49:08 UTC*

## Table of Contents

- [Python Environment Errors](#ch1) (7 entries)
- [Docker & Infrastructure](#ch2) (4 entries)
- [Agent Behavior & Performance](#ch3) (1 entries)
- [API & Network Issues](#ch4) (0 entries)
- [Memory & Knowledge System](#ch5) (1 entries)
- [UI & Frontend Issues](#ch6) (0 entries)
- [Provider & Model Issues](#ch7) (5 entries)
- [Miscellaneous](#ch8) (6 entries)
- [Pending TODOs](#todos) (6 items)

## Python Environment Errors {#ch1}

*Import errors, module issues, venv problems, numpy/CUDA conflicts.*

### [X] bad interpreter: No such file or directory when running pip
- **Status**: fixed | **Severity**: high | **Time**: 2025-02-05 00:00
- **Fix**: Use .venv/bin/python -m pip instead of .venv/bin/pip
- **Agent**: manual

### [X] numpy>=2.0 required or numpy version conflict
- **Status**: fixed | **Severity**: high | **Time**: 2025-02-05 00:00
- **Fix**: Pin numpy<2. Do NOT upgrade.
- **Agent**: manual

### [X] faiss-gpu installation fails or faiss-gpu requires numpy>=2
- **Status**: fixed | **Severity**: medium | **Time**: 2025-02-05 00:00
- **Fix**: Keep faiss-cpu. Do NOT attempt to install faiss-gpu.
- **Agent**: manual

### [X] NameError: name 'Response' is not defined in agent.py
- **Status**: fixed | **Severity**: critical | **Time**: 2025-02-05 00:00
- **Fix**: Add Response to the import: from python.helpers.types import ..., Response
- **Agent**: claude-code

## Docker & Infrastructure {#ch2}

*Container issues, port conflicts, database migrations, compose problems.*

### [X] connection refused on port 8080 (agents_network)
- **Status**: fixed | **Severity**: high | **Time**: 2025-02-05 00:00
- **Fix**: Start DB first (docker compose up -d db), wait 5s, then restart app
- **Agent**: manual

### [X] Ollama models pointing to wrong path after disk remount
- **Status**: fixed | **Severity**: high | **Time**: 2025-02-06 00:00
- **Fix**: Updated all 3 systemd drop-in configs + /etc/environment + ~/.bashrc + ~/.zshrc to use /mnt/ai_models/0_1_LLM_Models_Database/OLLAMA_PROVIDER/models. Created ollama_safe_update.sh.
- **Agent**: claude-code

## Agent Behavior & Performance {#ch3}

*Loop errors, misformat retries, stuck detection, model failures.*

### [X] Model repeatedly failed to provide tool_name after 3+ attempts
- **Status**: fixed | **Severity**: critical | **Time**: 2025-02-05 00:00
- **Fix**: Fixed Response import; model may need switching if persistent
- **Agent**: claude-code

## API & Network Issues {#ch4}

*Connection errors, rate limits, auth failures, timeouts.*

*No entries yet.*

## Memory & Knowledge System {#ch5}

*FAISS search issues, embedding errors, knowledge import problems.*

### [X] Memory recall delayed on first message
- **Status**: fixed | **Severity**: low | **Time**: 2025-02-05 00:00
- **Fix**: _91_recall_wait.py waits up to 5s on iteration 0
- **Agent**: manual

## UI & Frontend Issues {#ch6}

*CSRF errors, rendering problems, WebSocket disconnections.*

*No entries yet.*

## Provider & Model Issues {#ch7}

*Model unavailability, context limits, provider API changes.*

## Miscellaneous {#ch8}

*Uncategorized issues and general notes.*

## Pending TODOs {#todos}

- [ ] **[HIGH]** Implement real provider API calls for auto-fix dispatch (currently uses built-in suggestions only) *(ch: ch7, 2025-02-06 00:00)*
- [ ] **[MEDIUM]** Add actual provider API dispatch for CLI agent fixes (beyond suggestion-based) *(ch: ch7, 2025-02-05 00:00)*
- [ ] **[MEDIUM]** Implement provider connectivity testing (ping each API endpoint) *(ch: ch7, 2025-02-05 00:00)*
- [ ] **[MEDIUM]** Add GOD Agents health dashboard panel to CLI tab showing swarm metrics, agent list, and health score *(ch: ch8, 2025-02-06 00:00)*
- [ ] **[LOW]** Add persistent error pattern learning from Book solutions *(ch: ch3, 2025-02-05 00:00)*
- [ ] **[LOW]** Add model performance benchmarking — track response times and success rates per model per provider *(ch: ch7, 2025-02-06 00:00)*

---
*Book stats: 24 entries, 8 problems, 16 solutions, 0 open, 6 TODOs pending.*