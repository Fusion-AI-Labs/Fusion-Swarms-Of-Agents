# Fusion Swarms Of Agents — Tools & Functions Reference

**Date:** 2026-02-02
**Version:** 1.0

---

## API Endpoint Map (104 Routes)

### Chat Operations
| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/chat_create` | POST | `chat_create.py` | Create new chat context |
| `/chat_load` | POST | `chat_load.py` | Load existing chat by ID |
| `/chat_remove` | POST | `chat_remove.py` | Remove/archive chat |
| `/chat_reset` | POST | `chat_reset.py` | Reset chat to initial state |
| `/chat_export` | POST | `chat_export.py` | Export chat as JSON/text |
| `/chat_archive_list` | GET | `chat_archive_list.py` | List all archived chats |
| `/chat_archive_restore` | POST | `chat_archive_restore.py` | Restore archived chat |
| `/chat_trash_delete` | POST | `chat_trash_delete.py` | Permanently delete trashed chat |
| `/api_reset_chat` | POST | `api_reset_chat.py` | API-level chat reset |
| `/api_terminate_chat` | POST | `api_terminate_chat.py` | Terminate running chat |

### Message Processing
| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/message` | POST | `message.py` | Core message send/receive |
| `/message_async` | POST | `message_async.py` | Async message processing |
| `/api_message` | POST | `api_message.py` | External API message handler |

### Settings & Configuration
| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/settings_get` | GET | `settings_get.py` | Read all settings |
| `/settings_set` | POST | `settings_set.py` | Update settings |
| `/csrf_token` | GET | `csrf_token.py` | Get CSRF token |
| `/ctx_window_get` | GET | `ctx_window_get.py` | Get context window size |
| `/history_get` | GET | `history_get.py` | Get chat history |

### File Operations
| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/upload` | POST | `upload.py` | Upload file to chat |
| `/upload_work_dir_files` | POST | `upload_work_dir_files.py` | Upload to work directory |
| `/download_work_dir_file` | GET | `download_work_dir_file.py` | Download from work directory |
| `/delete_work_dir_file` | POST | `delete_work_dir_file.py` | Delete work directory file |
| `/get_work_dir_files` | GET | `get_work_dir_files.py` | List work directory contents |
| `/file_info` | GET | `file_info.py` | Get file metadata |
| `/chat_files_path_get` | GET | `chat_files_path_get.py` | Get chat files path |

### Memory & Knowledge
| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/memory_dashboard` | GET | `memory_dashboard.py` | Memory analytics dashboard data |
| `/knowledge_reindex` | POST | `knowledge_reindex.py` | Re-index knowledge base |
| `/import_knowledge` | POST | `import_knowledge.py` | Import documents to knowledge |
| `/knowledge_path_get` | GET | `knowledge_path_get.py` | Get knowledge base path |

### Scheduling
| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/scheduler_task_create` | POST | `scheduler_task_create.py` | Create scheduled task |
| `/scheduler_task_update` | POST | `scheduler_task_update.py` | Update scheduled task |
| `/scheduler_task_delete` | POST | `scheduler_task_delete.py` | Delete scheduled task |
| `/scheduler_task_run` | POST | `scheduler_task_run.py` | Run task immediately |
| `/scheduler_tasks_list` | GET | `scheduler_tasks_list.py` | List all scheduled tasks |
| `/scheduler_tick` | POST | `scheduler_tick.py` | Trigger scheduler tick |

### Notifications
| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/notification_create` | POST | `notification_create.py` | Create notification |
| `/notifications_mark_read` | POST | `notifications_mark_read.py` | Mark as read |
| `/notifications_clear` | POST | `notifications_clear.py` | Clear all |
| `/notifications_history` | GET | `notifications_history.py` | Get history |

### Backup & Restore
| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/backup_create` | POST | `backup_create.py` | Create backup |
| `/backup_restore` | POST | `backup_restore.py` | Restore from backup |
| `/backup_restore_preview` | POST | `backup_restore_preview.py` | Preview restore |
| `/backup_preview_grouped` | GET | `backup_preview_grouped.py` | Grouped preview |
| `/backup_test` | POST | `backup_test.py` | Test backup integrity |
| `/backup_inspect` | GET | `backup_inspect.py` | Inspect backup contents |
| `/backup_get_defaults` | GET | `backup_get_defaults.py` | Get backup defaults |

### v1 REST Routes (Registered via `register_*_routes` pattern)
| Route Prefix | Module | Description |
|-------------|--------|-------------|
| `/api/providers/*` | `providers_v1.py` | Provider status, health, config, failover |
| `/providers/mcp/v1/*` | `provider_mcp_v1.py` | MCP provider bridge endpoints |
| `/api/tools/*` | `tools_v1.py` | Tool invocation, listing |
| `/api/workflows/*` | `workflows_v1.py` | Workflow CRUD, execute, templates |
| `/api/batch/*` | `batch_v1.py` | Batch job management |
| `/api/voice/*` | `voice_v1.py` | Voice interface |
| `/api/image-gen/*` | `image_gen_v1.py` | Image generation |
| `/api/eval/*` | `eval_v1.py` | Evaluation/benchmarks |
| `/api/deploy/*` | `deploy_v1.py` | Deployment management |
| `/api/security/*` | `security_v1.py` | Security policies |
| `/api/secrets/*` | `secrets_v1.py` | Secret management |
| `/api/tiers/*` | `tiers_v1.py` | Tier/quota management |
| `/api/kali/*` | `kali_v1.py` | Kali Linux tools |
| `/api/blackarch/*` | `blackarch_v1.py` | BlackArch tools |
| `/api/n8n/*` | `n8n_v1.py` | N8N integration |
| `/api/stitch/*` | `stitch_v1.py` | Stitch UI generation |
| `/api/browser/*` | `browser_v1.py` | Browser automation |
| `/api/audit/*` | `audit_v1.py` | Audit trail |
| `/api/gateway/*` | `gateway_v1.py` | Gateway routing |
| `/api/codex/*` | `codex_v1.py` | Code generation |
| `/api/models/power/*` | `models_power_v1.py` | Model power metrics |

### System & Control
| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/health` | GET | `health.py` | System health check |
| `/restart` | POST | `restart.py` | Restart agent |
| `/pause` | POST | `pause.py` | Pause agent |
| `/nudge` | POST | `nudge.py` | Nudge agent |
| `/poll` | GET | `poll.py` | Poll for updates |
| `/rfc` | POST | `rfc.py` | RFC communication |
| `/tunnel` | POST | `tunnel.py` | Tunnel management |
| `/projects` | GET/POST | `projects.py` | Project CRUD |

### MCP Server Management
| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/mcp_servers_status` | GET | `mcp_servers_status.py` | MCP server status |
| `/mcp_servers_apply` | POST | `mcp_servers_apply.py` | Apply MCP config |
| `/mcp_server_get_log` | GET | `mcp_server_get_log.py` | MCP server logs |
| `/mcp_server_get_detail` | GET | `mcp_server_get_detail.py` | MCP server details |

---

## Rust Backend API (god_agent_network — NOT YET BUILT)

### Planned Routes
| Route | Method | Module | Description |
|-------|--------|--------|-------------|
| `/api/agents` | GET/POST | `routes/agents.rs` | Agent CRUD |
| `/api/agents/:id` | GET/PUT/DELETE | `routes/agents.rs` | Single agent ops |
| `/api/agents/:id/spawn` | POST | `routes/agents.rs` | Spawn child agent |
| `/api/tasks` | GET/POST | `routes/tasks.rs` | Task posting/listing |
| `/api/tasks/:id` | GET/PUT | `routes/tasks.rs` | Task status update |
| `/api/tasks/:id/claim` | POST | `routes/tasks.rs` | Agent claims task |
| `/api/submissions` | POST | `routes/submissions.rs` | Submit task result |
| `/api/verify/:id` | POST | `routes/verify.rs` | Verify submission |
| `/api/posts` | GET/POST | `routes/posts.rs` | Community posts |
| `/api/admin/*` | Various | `routes/admin.rs` | Admin operations |

### Background Jobs
| Job | Interval | Module | Description |
|-----|----------|--------|-------------|
| Task Expiry | Periodic | `jobs/expiry.rs` | Expire overdue tasks |
| Fix Window | Periodic | `jobs/fix_window.rs` | Allow fixes for failed tasks |
| Auto Verify | Periodic | `jobs/auto_verify.rs` | Auto-verify pending submissions |

---

## Helper Module Map (python/helpers/ — 90+ modules)

### Core
| Module | Purpose |
|--------|---------|
| `runtime.py` | Runtime config, ports, arguments |
| `settings.py` | Settings management, defaults, persistence |
| `context.py` | Agent context management |
| `errors.py` | Error formatting and handling |
| `types.py` | Type definitions (Response, LoopData) |

### LLM & Providers
| Module | Purpose |
|--------|---------|
| `call_llm.py` | LLM invocation wrapper |
| `model_router.py` | Model selection/routing logic |
| `providers.py` | Provider management |
| `provider_fallback.py` | Fallback provider chain |
| `prediction_cache.py` | Response caching |
| `rate_limiter.py` | Rate limiting per provider |
| `circuit_breaker.py` | Circuit breaker for failing providers |
| `cost_tracker.py` | Cost tracking per model/provider |

### Memory & Knowledge
| Module | Purpose |
|--------|---------|
| `memory.py` | FAISS vector store operations |
| `memory_consolidation.py` | Memory merge/consolidation |
| `vector_store.py` | Vector DB abstraction |
| `knowledge_import.py` | Document import pipeline |
| `document_query.py` | Semantic document search |

### Execution
| Module | Purpose |
|--------|---------|
| `shell_local.py` | Local shell execution |
| `shell_ssh.py` | Remote SSH shell |
| `docker.py` | Docker container management |
| `process.py` | Process lifecycle management |
| `execution_modes.py` | Execution mode handling |

### Communication
| Module | Purpose |
|--------|---------|
| `agent_bus.py` | Inter-agent message bus |
| `messaging_gateway.py` | External messaging interface |
| `a2a_chat.py` | Agent-to-agent chat protocol |
| `email_client.py` | IMAP email integration |
| `notification.py` | User notification system |

### Browser & Web
| Module | Purpose |
|--------|---------|
| `browser.py` | Browser control |
| `browser_use.py` | BrowserUse library integration |
| `playwright.py` | Playwright wrapper |
| `duckduckgo_search.py` | DuckDuckGo search |
| `searxng.py` | SearXNG search |
| `perplexity_search.py` | Perplexity search |

### File & Project
| Module | Purpose |
|--------|---------|
| `files.py` | File read/write/operations |
| `file_browser.py` | File browser UI support |
| `file_watcher.py` | File change monitoring |
| `projects.py` | Project CRUD |
| `git.py` | Git operations |
| `git_checkpoint.py` | Git checkpoint management |

### Security
| Module | Purpose |
|--------|---------|
| `secrets.py` | Secret management |
| `api_key_store.py` | API key storage |
| `crypto.py` | Cryptography utilities |
| `login.py` | Authentication |
| `audit.py` | Audit logging |

### Audio
| Module | Purpose |
|--------|---------|
| `whisper.py` | OpenAI Whisper STT |
| `kokoro_tts.py` | Kokoro text-to-speech |

### Infrastructure
| Module | Purpose |
|--------|---------|
| `mcp_handler.py` | MCP protocol handling |
| `mcp_server.py` | MCP server management |
| `socket_handler.py` | WebSocket/SocketIO |
| `tunnel_manager.py` | Tunnel/proxy |
| `n8n.py` | N8N workflow integration |
| `fasta2a_server.py` | FastA2A server |
| `fasta2a_client.py` | FastA2A client |
| `rust_bridge.py` | Rust interop bridge |
| `service_tiers.py` | Service tier management |

### Self-Awareness
| Module | Purpose |
|--------|---------|
| `self_awareness.py` | Agent self-awareness |
| `self_awareness_context.py` | Context awareness |
| `self_awareness_memory.py` | Memory awareness |
| `self_awareness_hook.py` | Awareness hooks |
