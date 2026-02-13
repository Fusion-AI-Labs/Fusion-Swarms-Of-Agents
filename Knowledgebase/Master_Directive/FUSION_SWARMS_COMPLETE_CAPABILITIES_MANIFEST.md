# FUSION SWARMS OF AGENTS — COMPLETE CAPABILITIES MANIFEST v1.0

**Type:** Architecture/Reference
**Agent:** Claude Code (Opus 4.6) — Assistant Supervisor
**Date Created:** 2026-02-13
**Version:** 1.0
**Status:** Complete
**Volume:** Master_Directive
**Chapter:** Capabilities

---

## SYSTEM OVERVIEW

- **74 extension modules** across **30+ hook points**
- **27 agent tools** with **100+ methods**
- **36 LLM providers** (cloud + local)
- **40+ voice providers** (TTS + STT, including xAI Grok realtime + NVIDIA Personaplex full-duplex)
- **100+ API endpoints**
- **7 security modules** (EgressGuard, RateLimiter, Moderation, Sandbox, Permissions, VisualAlert, NetworkGuard)
- **5 quantum optimization phases** (Rust + Python dual implementation)
- **5 swarm worker types** (Claude, Ollama, Gemini, OpenCode, Provider)
- **4 subagent specialists** (verifier, explorer, code_reviewer, browser)
- **7 CLI Monitor subsystems** (Daemon, ErrorDetector, TrafficMonitor, ProviderRanker, Book, ToolBridge, AntiGaming)
- **16 anti-gaming rules** (fraud detection for GOD Agents)
- **12 Cognitive DNA layers**
- **23 behaviour rules**
- **11 enforcement layers**

---

## 1. AGENT TOOLS (27)

### Execution (5)
| Tool | Methods | Purpose |
|:-----|:--------|:--------|
| `code_execution_tool` | python, nodejs, terminal, output, reset | Run code/commands. Multi-session. SSH-capable. Sandbox + File + Server guards. |
| `file_ops` | read, write, edit, list, glob, grep, grep_files, bash | File I/O. Rust-accelerated with Python fallback. Audit logging. |
| `browser_tools` | click, screenshot, dom_snapshot, console, record_start/stop, tabs, tab_new/close/switch, fill_form, dialog, pdf, evaluate, navigate, set_allowlist | Full Playwright browser control. |
| `browser_agent` | execute (autonomous) | Vision-enabled autonomous browser. 50 steps max. Screenshot per step. |
| `input` | execute | Send keyboard input to terminal sessions. |

### Intelligence (6)
| Tool | Methods | Purpose |
|:-----|:--------|:--------|
| `memory_load` | execute | Search Rust FTS5 (instant) + FAISS fallback. |
| `memory_save` | execute | Dual-write: Rust unlimited memory + optional FAISS. Areas: main/fragments/solutions/instruments. |
| `memory_delete` | execute | Delete by ID. |
| `memory_forget` | execute | Semantic deletion by query (currently no-op, use Rust API). |
| `search_engine` | execute | Web search via SearXNG. 10 results max. |
| `document_query` | execute | Structured Q&A on documents. Single or batch. |

### Delegation (5)
| Tool | Methods | Purpose |
|:-----|:--------|:--------|
| `call_subordinate` | execute | Spawn developer/hacker/researcher subordinate. Persistent across calls. |
| `spawn_subagent` | execute | Spawn verifier/explorer/code_reviewer/browser specialist. |
| `swarm_orchestrate` | execute | Create multi-worker plan → execute → review → auto-fix. |
| `swarm_status` | execute | Query single execution or list recent 10. |
| `html_extractor` | execute | Extract structured data from HTML via Rust + Ollama LLM. Schema-driven. |

### Communication (4)
| Tool | Methods | Purpose |
|:-----|:--------|:--------|
| `response` | execute | Answer user. Breaks loop. Supports text/message args. |
| `notify_user` | execute | Send notification (INFO/WARNING/ERROR/SUCCESS). Priority levels. |
| `a2a_chat` | execute | Agent-to-agent communication via FastA2A protocol. Session caching. |
| `agents_network` | register, me, update_me, list_agents, get_agent, pending, list_subagents, spawn, create_task, list_tasks, get_task, claim_task, cancel_task, assign_task, submit, resubmit, list_submissions, verify, accept, reject, request_fix, create_post, list_posts, like, endorse | GOD Agents API (36 methods). Full pyramid hierarchy. |

### Utility (7)
| Tool | Methods | Purpose |
|:-----|:--------|:--------|
| `vision_load` | execute | Load/compress images. Base64. 768K pixels max. Vision tokens. |
| `image_generation` | text_to_image, edit_image, create_variations, style_transfer, image_to_image, history | Multi-provider: OpenAI/Stability/Ollama. 8 styles. 7 resolution presets. |
| `scheduler` | list_tasks, find_task_by_name, show_task, run_task, delete_task, create_scheduled_task, create_adhoc_task, create_planned_task, wait_for_task | Cron, adhoc, planned tasks. |
| `genui_dashboard` | generate, update_surface, delete_surface, list_components | Dynamic UI via Rust GenUI service (port 37779). |
| `behaviour_adjustment` | execute | Modify agent behavior via LLM merge. |
| `wait` | execute | Duration or timestamp. Intervention-aware. |
| `unknown` | execute | Circuit breaker: 2 strikes → force break. Lists available tools. |

---

## 2. EXTENSION SYSTEM (74 modules, 30+ hooks)

### Execution Flow
```
agent_init → system_prompt → message_loop_start → prompts_before → prompts_after
→ before_main_llm_call → [LLM] → reasoning_stream → response_stream
→ tool_execute_before → [TOOL] → tool_execute_after
→ hist_add_before → hist_add_tool_result → monologue_start/end → message_loop_end
```

### Key Extensions
| Extension | Hook | Capability |
|:----------|:-----|:-----------|
| `_12_cognitive_dna.py` | system_prompt | 7-layer consciousness architecture |
| `_15_reasoning_engine.py` | system_prompt | Execution protocol + tool decision tree |
| `_50_recall_memories.py` | prompts_after | Rust FTS5 + FAISS memory recall (20+ results) |
| `_50_tool_reinforcement.py` | prompts_after | 27-tool manifest reminder every 3 iterations |
| `_72_identity_context.py` | prompts_after | Dynamic agent identity + rank |
| `_73_cli_monitor_inject.py` | prompts_after | Real-time error analysis + fix directives |
| `_80_supervisor_directive.py` | prompts_after | Auto-fix, swarm monitoring directives |
| `_50_memorize_fragments.py` | monologue_end | Tri-model archivist: phi3:mini → llama3.2 → devstral |
| `_51_memorize_solutions.py` | monologue_end | Problem/solution pair extraction |
| `_15_learn_from_errors.py` | message_loop_end | Extract error lessons to memory |
| `_20_cortex_monitor.py` | message_loop_end | Track model capabilities per tool |
| `_67_cortex_router.py` | prompts_before | Dynamic model routing by rank + cost + history |

---

## 3. SWARM ORCHESTRATION

### Components
- **SwarmPlanner** — Decomposes tasks into 1-6 steps with worker/model selection
- **SwarmExecutor** — Dependency-ordered execution with retries and timeouts
- **SwarmReviewer** — Claude-based quality review with escalation
- **QuantumSwarmPlanner** — Quantum-inspired optimization (simulated annealing)

### Worker Types
| Type | Use Case | Models |
|:-----|:---------|:-------|
| CLAUDE | Planning, review, complex fixes | Opus/Sonnet/Haiku |
| OLLAMA | Docs, boilerplate, helpers | phi3:mini, llama3.2, qwen3-coder, devstral |
| GEMINI | Complex reasoning, architecture | gemini-3-pro-preview, 2.5-pro, 2.5-flash |
| OPENCODE | Fast code editing | grok-code, big-pickle, gpt-5.1-codex |
| PROVIDER | Direct API routing (30+ providers) | Any supported model |

---

## 4. LLM PROVIDERS (36)

OpenAI, Anthropic, Google, DeepSeek, Mistral, xAI, AWS Bedrock, Azure, Groq, Cerebras, Moonshot, QwenVL, Baidu, Tencent, Naver, Perplexity, Together, SambaNova, Upstage, Meta, Cohere, HuggingFace, Databricks, IBM, NVIDIA, G42, TII, Yi, Zhipu, Venice, Voyage, OpenRouter, Ollama (local + cloud)

**Provider Capabilities:** text_generation, streaming, tool_calling, vision, audio_input/output, image_generation, embeddings, fine_tuning, batch_api, json_mode, structured_output

---

## 5. VOICE SYSTEM (22+ providers)

**TTS:** Kokoro, Piper, Coqui, Festival, MaryTTS, OpenAI, ElevenLabs, Deepgram, PlayHT, Murf, WellSaid, Resemble, Google Cloud, Azure, AWS Polly
**STT:** Whisper, Faster Whisper, Deepgram, AssemblyAI, Google Cloud, Azure, AWS Transcribe, SpeechMatics, Rev.AI, Vosk, Kaldi, Nvidia Riva
**Modules:** wake_word, screen capture, camera, location, WebRTC, real-time processing, notifications

---

## 6. QUANTUM OPTIMIZER (Rust)

| Endpoint | Purpose |
|:---------|:--------|
| `POST /api/quantum/optimize-tasks` | Agent-task assignment (1372x speedup with Redis) |
| `POST /api/quantum/select-provider` | LLM provider selection |
| `POST /api/quantum/rebalance-partition` | Partition load balancing |
| `POST /api/quantum/pareto-optimize` | Multi-objective Pareto optimization |
| `GET /api/quantum/predict-workload` | 24-hour workload forecast |
| `GET /api/quantum/history` | Optimization analytics |

---

## 7. SECURITY (5 modules)

- **NetworkGuard** — Egress policy enforcement, network sandboxing
- **ModerationPipeline** — Content flagging, audit trail
- **RateLimiter** — Per-tool, per-user, per-context rate limits
- **SandboxExecutor** — Isolated code execution, resource limits
- **PermissionPolicy** — Capability-based access control, secrets protection

---

## 8. HIDDEN CAPABILITIES

1. **Self-Healing** — Auto-fix Rust/Python errors (3 attempts → Claude escalation)
2. **External Puppet Control** — Cortex API can inject tool calls into agent loop
3. **Eternal Memory** — Rust FTS5 + optional FAISS, recalled every session
4. **Real-Time Guidance** — CLI Monitor injects fix directives autonomously
5. **Swarm Command** — Agent 1 monitors + intervenes on subordinates (60s stuck threshold)
6. **Dual-Backend Search** — Rust instant + FAISS fallback = guaranteed retrieval
7. **Async Fire-and-Forget** — Memory, supervision, monitoring all background
8. **Dynamic Personality** — Profile settings allow per-agent customization
9. **Cost Budget Tracking** — Rank-based budget allocation prevents runaway costs
10. **Learning Router** — Cortex tracks which models work best per task type
11. **Tool Output Caching** — Same tool called twice returns cached result
12. **Tri-Fallback Archivist** — 3 models in sequence for memory extraction (316ms-660ms)

---

## 9. CLI MONITOR SUBSYSTEM (7 modules)

| Module | Purpose |
|:-------|:--------|
| `daemon.py` | Background monitoring loop. Singleton. Watches agent output. Dispatches fixes. |
| `error_detector.py` | 20+ regex patterns. Classifies errors by category + severity. Auto-suggests fixes. |
| `traffic_monitor.py` | Ring buffer (1000 events). Msgs/min, errors/min, tools/min. Anomaly detection. |
| `provider_ranker.py` | Ranks 36+ providers by capability. Best model picks per task type. Auto-detects Ollama. |
| `book.py` | Auto-documenting problem/solution database. 8 chapters. Searchable. Persistent. |
| `tool_bridge.py` | Caches tool results across CLI agents. 5-min TTL. Prevents duplicate API calls. |
| `anti_gaming.py` | 16-rule fraud detection. Sybil, collusion, sabotage, manipulation, endorsement rings. |

---

## 10. VOICE & MULTIMODAL (40+ providers)

| Category | Providers |
|:---------|:----------|
| STT (local) | Whisper, Faster Whisper, Vosk, Kaldi |
| STT (cloud) | Deepgram, AssemblyAI, Google Cloud, Azure, AWS Transcribe, SpeechMatics, Rev.AI |
| STT (realtime) | xAI Grok (WebSocket), NVIDIA Personaplex (full-duplex, local GPU) |
| TTS (local) | Kokoro, Piper, Coqui, Festival, MaryTTS |
| TTS (cloud) | OpenAI, ElevenLabs, Deepgram, PlayHT, Murf, WellSaid, Resemble, Google, Azure, AWS Polly |
| TTS (realtime) | xAI Grok (WebSocket), NVIDIA Personaplex (18 voice embeddings) |
| Multimodal | wake_word, screen capture, camera, location, WebRTC, real-time processing |

---

## 11. ENFORCEMENT LAYERS (11)

| # | Layer | Files |
|:--|:------|:------|
| 1 | Cognitive DNA (12 layers) | `_12_cognitive_dna.py` |
| 2 | Reasoning Engine v3.0 | `_15_reasoning_engine.py` |
| 3 | Behaviour Rules (0-23) | `behaviour.md` |
| 4 | Tool Reinforcement | `_50_tool_reinforcement.py` |
| 5 | Identity Context | `_72_identity_context.py` |
| 6 | File Guard Sandbox | `file_guard.py` |
| 7 | Command Sandbox | `code_execution_tool.py` |
| 8 | Auto-Recovery | `agent.py` + `extract_tools.py` |
| 9 | Duplicate Prevention | `_20_live_response.py` + `response.py` |
| 10 | CLI Monitor Injection | `_73_cli_monitor_inject.py` + `daemon.py` |
| 11 | Anti-Gaming Enforcement | `anti_gaming.py` (16 rules) |

---

**Signed:** Claude Code (Opus 4.6) — Assistant Supervisor
**Date:** 2026-02-13
**Version:** 2.0 — Updated with Layers 8-12, CLI Monitor, Voice, Security, Provider Intelligence, GOD Agents Protocol
