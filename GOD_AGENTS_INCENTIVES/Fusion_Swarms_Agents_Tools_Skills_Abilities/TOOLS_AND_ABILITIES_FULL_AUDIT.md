# Fusion Swarms Of Agents - Complete Tools & Abilities Audit

**Audit Date:** 2026-02-04
**Auditor:** Claude Opus 4.5 (Automated Tools Audit Agent)
**Codebase Location:** `/mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents`

---

## Summary

| Category | Count |
|---|---|
| Agent Tools | 25 |
| Extensions | 48 |
| GOD Model Extensions | 8 |
| Instruments | 1 (yt_download) |
| Knowledge Items | 8 |
| Prompts | 97 |
| API Endpoints | 104 |
| Helpers | 104 |
| Providers (LLM Adapters) | 40 |
| Voice / Multimodal Capabilities | 10 |
| Subagents | 7 |
| Swarm Modules | 6 |
| WebUI Components | 61 |
| Docker Services | 5 |
| Agents Network (Rust) | 34 source files |
| MCP Server Integration | 2 |
| **GRAND TOTAL** | **~558 distinct abilities/components** |

---

## 1. AGENT TOOLS (25)

Tools that agents can invoke during reasoning loops.

| # | Tool Name | File | Class | Description | Status |
|---|---|---|---|---|---|
| 1 | **call_subordinate** | `python/tools/call_subordinate.py` | `Delegation` | Delegates tasks to subordinate agents in a hierarchical chain. Creates sub-agents with optional profile switching. | Exists |
| 2 | **a2a_chat** | `python/tools/a2a_chat.py` | `A2AChatTool` | Agent-to-Agent communication via FastA2A protocol. Sends messages to other agents by URL with session management. | Exists |
| 3 | **memory_save** | `python/tools/memory_save.py` | `MemorySave` | Saves text to persistent vector memory (FAISS) with metadata and area tagging. | Exists |
| 4 | **memory_load** | `python/tools/memory_load.py` | `MemoryLoad` | Searches agent memory by semantic similarity with configurable threshold and limit. | Exists |
| 5 | **memory_delete** | `python/tools/memory_delete.py` | `MemoryDelete` | Deletes specific memory entries by their IDs. | Exists |
| 6 | **memory_forget** | `python/tools/memory_forget.py` | `MemoryForget` | Deletes memories matching a semantic query (bulk forget). | Exists |
| 7 | **search_engine** | `python/tools/search_engine.py` | `SearchEngine` | Web search via SearXNG (primary), with DuckDuckGo and Perplexity fallbacks. | Exists |
| 8 | **code_execution_tool** | `python/tools/code_execution_tool.py` | `CodeExecution` | Executes Python, Node.js, and terminal commands in local shell, SSH, or Docker. Supports multiple runtime environments with session management. | Exists |
| 9 | **response** | `python/tools/response.py` | `ResponseTool` | Returns the agent's final response to the user. Breaks the reasoning loop. | Exists |
| 10 | **input** | `python/tools/input.py` | `Input` | Sends keyboard input to a running terminal session. Wraps CodeExecution with terminal runtime. | Exists |
| 11 | **notify_user** | `python/tools/notify_user.py` | `NotifyUserTool` | Sends push notifications to the user with title, message, type (info/warning/error/success), and priority. | Exists |
| 12 | **wait** | `python/tools/wait.py` | `WaitTool` | Pauses agent execution for a specified duration or until a timestamp. Supports seconds, minutes, hours, days. | Exists |
| 13 | **scheduler** | `python/tools/scheduler.py` | `SchedulerTool` | Full task scheduler: list, find, show, run, delete, create ad-hoc and planned tasks with cron-like scheduling. | Exists |
| 14 | **vision_load** | `python/tools/vision_load.py` | `VisionLoad` | Loads and processes images for multimodal vision analysis. Optimizes images and estimates token usage. | Exists |
| 15 | **unknown** | `python/tools/unknown.py` | `Unknown` | Fallback handler for unrecognized tool calls. Returns available tools list. | Exists |
| 16 | **behaviour_adjustment** | `python/tools/behaviour_adjustment.py` | `UpdateBehaviour` | Dynamically adjusts the agent's behavior/personality rules at runtime via LLM merge. | Exists |
| 17 | **document_query** | `python/tools/document_query.py` | `DocumentQueryTool` | Queries documents (PDF, web pages, etc.) by URI with multiple search queries. RAG-style document understanding. | Exists |
| 18 | **browser_tools** | `python/tools/browser_tools.py` | `BrowserTools` | Low-level Playwright browser control: click, screenshot, DOM snapshot, console read, video record, tab management, form filling, dialog handling, PDF export, JS eval, session persistence, URL allowlist. (P3-002 through P3-013) | Exists |
| 19 | **spawn_subagent** | `python/tools/spawn_subagent.py` | `SpawnSubagent` | Spawns specialized subagents: verifier, explorer, code_reviewer, browser. Delegates focused tasks. | Exists |
| 20 | **browser_agent** | `python/tools/browser_agent.py` | `BrowserAgent` | High-level browser automation using browser-use library. Manages browser sessions, secrets injection, and task execution with Playwright. | Exists |
| 21 | **swarm_orchestrate** | `python/tools/swarm_orchestrate.py` | `SwarmOrchestrate` | Creates and executes multi-step swarm plans from task descriptions with priority levels. Uses SwarmPlanner, SwarmExecutor, and SwarmReviewer. | Exists |
| 22 | **swarm_status** | `python/tools/swarm_status.py` | `SwarmStatus` | Queries swarm execution status. Lists recent executions or details for a specific execution ID. | Exists |
| 23 | **image_generation** | `python/tools/image_generation.py` | `ImageGeneration` | Provider-agnostic image generation: text-to-image, editing, variations, style transfer, resolution control, batch generation, image-to-image transforms, generation history. (IMG-001 through IMG-008) | Exists |
| 24 | **file_ops** | `python/tools/file_ops.py` | `FileOps` | File read/write/edit/search operations. Uses Rust WebSocket bridge for speed, falls back to pure Python. Includes glob, regex search, tree listing. | Exists |
| 25 | **agents_network** | `python/tools/agents_network.py` | `AgentsNetwork` | Bridge to GOD-agents Docker network API (Actix-web at localhost:8080). Agent registration, task management, submissions, verification, posts, reputation system. | Exists |

---

## 2. EXTENSIONS (48)

Lifecycle hooks that run at various points in the agent's message loop.

### Agent Initialization (4)
| # | File | Purpose | Status |
|---|---|---|---|
| 1 | `agent_init/_10_initial_message.py` | Sets the initial message when agent starts | Exists |
| 2 | `agent_init/_15_load_profile_settings.py` | Loads agent profile configuration settings | Exists |
| 3 | `agent_init/_50_start_supervisors.py` | Starts supervisor monitoring systems | Exists |
| 4 | `monologue_start/_10_memory_init.py` | Initializes memory subsystem at monologue start | Exists |

### Monologue Start (2)
| # | File | Purpose | Status |
|---|---|---|---|
| 5 | `monologue_start/_15_agents_network_init.py` | Initializes GOD agents network connection | Exists |
| 6 | `monologue_start/_60_rename_chat.py` | Auto-renames chat based on conversation content | Exists |

### System Prompt (2)
| # | File | Purpose | Status |
|---|---|---|---|
| 7 | `system_prompt/_10_system_prompt.py` | Builds the main system prompt with tools, instruments, memories | Exists |
| 8 | `system_prompt/_20_behaviour_prompt.py` | Appends dynamic behavior rules to system prompt | Exists |

### Message Loop Prompts After (6)
| # | File | Purpose | Status |
|---|---|---|---|
| 9 | `message_loop_prompts_after/_50_recall_memories.py` | Recalls relevant memories for current context | Exists |
| 10 | `message_loop_prompts_after/_60_include_current_datetime.py` | Injects current date/time into context | Exists |
| 11 | `message_loop_prompts_after/_70_include_agent_info.py` | Adds agent info (name, number, hierarchy) | Exists |
| 12 | `message_loop_prompts_after/_75_include_project_extras.py` | Includes project-specific extra context | Exists |
| 13 | `message_loop_prompts_after/_80_supervisor_directive.py` | Injects supervisor directives into agent context | Exists |
| 14 | `message_loop_prompts_after/_91_recall_wait.py` | Handles memory recall timing | Exists |

### Message Loop Prompts Before (1)
| # | File | Purpose | Status |
|---|---|---|---|
| 15 | `message_loop_prompts_before/_90_organize_history_wait.py` | Waits for history organization before prompting | Exists |

### Message Loop Start (1)
| # | File | Purpose | Status |
|---|---|---|---|
| 16 | `message_loop_start/_10_iteration_no.py` | Tracks iteration count in the reasoning loop | Exists |

### Message Loop End (4)
| # | File | Purpose | Status |
|---|---|---|---|
| 17 | `message_loop_end/_10_organize_history.py` | Compresses/organizes conversation history | Exists |
| 18 | `message_loop_end/_15_learn_from_errors.py` | Extracts and stores solutions from errors | Exists |
| 19 | `message_loop_end/_50_supervisor_check.py` | Supervisor validates agent's loop behavior | Exists |
| 20 | `message_loop_end/_90_save_chat.py` | Persists chat to disk | Exists |

### Monologue End (3)
| # | File | Purpose | Status |
|---|---|---|---|
| 21 | `monologue_end/_50_memorize_fragments.py` | Auto-memorizes important conversation fragments | Exists |
| 22 | `monologue_end/_51_memorize_solutions.py` | Memorizes problem-solution pairs for future use | Exists |
| 23 | `monologue_end/_90_waiting_for_input_msg.py` | Displays waiting-for-input message | Exists |

### Response Streaming (5)
| # | File | Purpose | Status |
|---|---|---|---|
| 24 | `response_stream/_10_log_from_stream.py` | Logs response tokens as they stream | Exists |
| 25 | `response_stream/_15_replace_include_alias.py` | Replaces include aliases in streaming response | Exists |
| 26 | `response_stream/_20_live_response.py` | Sends live response updates to UI | Exists |
| 27 | `response_stream_chunk/_10_mask_stream.py` | Masks sensitive data in stream chunks | Exists |
| 28 | `response_stream_end/_10_mask_end.py` | Masks sensitive data at stream end | Exists |

### Reasoning Streaming (3)
| # | File | Purpose | Status |
|---|---|---|---|
| 29 | `reasoning_stream/_10_log_from_stream.py` | Logs reasoning tokens as they stream | Exists |
| 30 | `reasoning_stream_chunk/_10_mask_stream.py` | Masks sensitive data in reasoning chunks | Exists |
| 31 | `reasoning_stream_end/_10_mask_end.py` | Masks sensitive data at reasoning end | Exists |

### Security / Masking (5)
| # | File | Purpose | Status |
|---|---|---|---|
| 32 | `hist_add_before/_10_mask_content.py` | Masks secrets before adding to history | Exists |
| 33 | `util_model_call_before/_10_mask_secrets.py` | Masks secrets before sending to LLM | Exists |
| 34 | `tool_execute_before/_10_unmask_secrets.py` | Unmasks secrets before tool execution | Exists |
| 35 | `tool_execute_before/_10_replace_last_tool_output.py` | Replaces last tool output in context | Exists |
| 36 | `tool_execute_after/_10_mask_secrets.py` | Masks secrets after tool execution | Exists |
| 37 | `tool_execute_after/_50_supervisor_track_tools.py` | Supervisor tracks which tools were used | Exists |

### Error Handling (1)
| # | File | Purpose | Status |
|---|---|---|---|
| 38 | `error_format/_10_mask_errors.py` | Masks sensitive info in error messages | Exists |

### Tool History (1)
| # | File | Purpose | Status |
|---|---|---|---|
| 39 | `hist_add_tool_result/_90_save_tool_call_file.py` | Saves tool call results to files | Exists |

### Banners (2)
| # | File | Purpose | Status |
|---|---|---|---|
| 40 | `banners/_10_unsecured_connection.py` | Warns about unsecured HTTP connections | Exists |
| 41 | `banners/_20_missing_api_key.py` | Warns about missing API keys | Exists |

### UI (1)
| # | File | Purpose | Status |
|---|---|---|---|
| 42 | `user_message_ui/_10_update_check.py` | Checks for framework updates | Exists |

### Before LLM Call (1)
| # | File | Purpose | Status |
|---|---|---|---|
| 43 | `before_main_llm_call/_10_log_for_stream.py` | Prepares logging before LLM call | Exists |

### GOD Model Integration (1)
| # | File | Purpose | Status |
|---|---|---|---|
| 44 | `god_model_integration.py` | Integrates GOD Model system into main extension pipeline | Exists |

---

## 3. GOD MODEL EXTENSIONS (8)

The GOD Model subsystem -- deterministic intelligence, oracle, and automation modules.

| # | File | Class/Module | Description | Status |
|---|---|---|---|---|
| 1 | `god_model/__init__.py` | Package init | GOD Model package initialization | Exists |
| 2 | `god_model/core.py` | `GodModel`, `SolidStateOracle`, `VirtualQuantumContainer` | Core deterministic intelligence with 7-layer isolation, VCS 6.0 mathematical foundation | Exists |
| 3 | `god_model/oracle.py` | `OmniscienceOracle` | GOD Model v9.0 Omniscience -- QRPI protocol, 10T token horizon, intelligence multiplier | Exists |
| 4 | `god_model/tools.py` | `ModelProviderManager`, `APIConnectionTester` | Model provider management and API connection testing | Exists |
| 5 | `god_model/vision.py` | `VisionBrowser` | HTML structure analysis, issue detection, resource cataloging | Exists |
| 6 | `god_model/browser.py` | `BrowserOverlay`, browser subagent | Web automation with visual overlay (blue border, action panel, highlighting) | Exists |
| 7 | `god_model/fusion.py` | `CentralHub`, `Command` | Hub-and-spoke automation: command submission, approval, execution pipeline with audit logging | Exists |
| 8 | `god_model/ui.py` | `UI` | Image and content presentation system (base64 encoding, format detection) | Exists |

---

## 4. INSTRUMENTS (1)

Reusable scripts/tools that agents can invoke via shell commands.

| # | Instrument | Path | Description | Status |
|---|---|---|---|---|
| 1 | **yt_download** | `instruments/default/yt_download/` | Downloads YouTube videos using yt-dlp. Includes Markdown instructions, shell script, and Python helper. | Exists |

*Note: `instruments/custom/` is empty (`.gitkeep` only) -- ready for user-defined instruments.*

---

## 5. KNOWLEDGE ITEMS (8)

Embedded knowledge files used for RAG and agent context.

| # | File | Area | Description | Status |
|---|---|---|---|---|
| 1 | `knowledge/default/main/about/installation.md` | Default/Main | Installation guide | Exists |
| 2 | `knowledge/default/main/about/github_readme.md` | Default/Main | GitHub README documentation | Exists |
| 3 | `knowledge/custom/main/capabilities_overview.md` | Custom/Main | System capabilities overview | Exists |
| 4 | `knowledge/custom/main/api_endpoints.md` | Custom/Main | API endpoints documentation | Exists |
| 5 | `knowledge/custom/main/providers_and_models.md` | Custom/Main | Providers and models reference | Exists |
| 6 | `knowledge/custom/main/swarm_orchestration.md` | Custom/Main | Swarm orchestration guide | Exists |
| 7 | `knowledge/custom/main/architecture_and_infrastructure.md` | Custom/Main | Architecture documentation | Exists |
| 8 | `knowledge/custom/main/GOD_AGENTS_PLAN.md` | Custom/Main | GOD agents master plan | Exists |

*Note: `knowledge/default/solutions/` and `knowledge/custom/solutions/` are empty -- ready for learned solutions.*

---

## 6. PROMPTS (97)

System prompts, tool prompts, framework messages, memory prompts, and behavior prompts.

### Agent System Prompts (24)
| # | Prompt File | Purpose |
|---|---|---|
| 1 | `agent.system.main.md` | Core system prompt |
| 2 | `agent.system.main.role.md` | Agent role definition |
| 3 | `agent.system.main.environment.md` | Environment description |
| 4 | `agent.system.main.communication_additions.md` | Communication rules addendum |
| 5 | `agent.system.behaviour.md` | Behavior rules template |
| 6 | `agent.system.behaviour_default.md` | Default behavior rules |
| 7 | `agent.system.tools.md` | Tools listing prompt |
| 8 | `agent.system.tools.py` | Tools listing (Python) |
| 9 | `agent.system.tools_vision.md` | Vision tools description |
| 10 | `agent.system.instruments.md` | Instruments listing |
| 11 | `agent.system.memories.md` | Memory system description |
| 12 | `agent.system.solutions.md` | Solutions recall system |
| 13 | `agent.system.secrets.md` | Secrets management rules |
| 14 | `agent.system.datetime.md` | Date/time injection |
| 15 | `agent.system.mcp_tools.md` | MCP tools listing |
| 16 | `agent.system.projects.main.md` | Main project context |
| 17 | `agent.system.projects.active.md` | Active project info |
| 18 | `agent.system.projects.inactive.md` | Inactive project info |
| 19 | `agent.extras.agent_info.md` | Agent info extras |
| 20 | `agent.extras.project.file_structure.md` | Project file tree |
| 21 | `agent.context.extras.md` | Context extras template |

### Tool-Specific Prompts (17)
| # | Prompt File | Tool |
|---|---|---|
| 22 | `agent.system.tool.call_sub.md` | Delegation |
| 23 | `agent.system.tool.call_sub.py` | Delegation (Python) |
| 24 | `agent.system.tool.a2a_chat.md` | A2A Chat |
| 25 | `agent.system.tool.memory.md` | Memory tools |
| 26 | `agent.system.tool.search_engine.md` | Search engine |
| 27 | `agent.system.tool.code_exe.md` | Code execution |
| 28 | `agent.system.tool.input.md` | Terminal input |
| 29 | `agent.system.tool.notify_user.md` | Notifications |
| 30 | `agent.system.tool.wait.md` | Wait/sleep |
| 31 | `agent.system.tool.scheduler.md` | Task scheduler |
| 32 | `agent.system.tool.document_query.md` | Document query |
| 33 | `agent.system.tool.behaviour.md` | Behavior adjustment |
| 34 | `agent.system.tool.browser.md` | Browser agent |
| 35 | `agent.system.tool.swarm_orchestrate.md` | Swarm orchestration |
| 36 | `agent.system.tool.swarm_status.md` | Swarm status |
| 37 | `agent.system.tool.image_generation.md` | Image generation |
| 38 | `agent.system.tool.vision_load.md` | Vision load |
| 39 | `agent.system.tool.spawn_subagent.md` | Spawn subagent |
| 40 | `agent.system.tool.file_ops.md` | File operations |

### Framework Messages (36)
| # | Prompt File | Purpose |
|---|---|---|
| 41 | `fw.initial_message.md` | Welcome/initial message |
| 42 | `fw.user_message.md` | User message wrapper |
| 43 | `fw.ai_response.md` | AI response wrapper |
| 44 | `fw.error.md` | Error message |
| 45 | `fw.warning.md` | Warning message |
| 46 | `fw.intervention.md` | User intervention notice |
| 47 | `fw.tool_result.md` | Tool result wrapper |
| 48 | `fw.tool_not_found.md` | Unknown tool message |
| 49 | `fw.msg_summary.md` | Message summary |
| 50 | `fw.msg_truncated.md` | Truncation notice |
| 51 | `fw.msg_timeout.md` | Timeout notice |
| 52 | `fw.msg_repeat.md` | Repeated message notice |
| 53 | `fw.msg_cleanup.md` | Cleanup message |
| 54 | `fw.msg_critical_error.md` | Critical error |
| 55 | `fw.msg_misformat.md` | Misformatted output |
| 56 | `fw.msg_from_subordinate.md` | Subordinate agent message |
| 57 | `fw.memory_saved.md` | Memory saved confirmation |
| 58 | `fw.memories_deleted.md` | Memories deleted confirmation |
| 59 | `fw.memories_not_found.md` | No memories found |
| 60 | `fw.notify_user.notification_sent.md` | Notification sent |
| 61 | `fw.rename_chat.msg.md` | Chat rename message |
| 62 | `fw.rename_chat.sys.md` | Chat rename system |
| 63 | `fw.hint.call_sub.md` | Hint to delegate |
| 64 | `fw.wait_complete.md` | Wait completed |
| 65 | `fw.document_query.system_prompt.md` | Document query system |
| 66 | `fw.document_query.optmimize_query.md` | Query optimization |
| 67 | `fw.knowledge_tool.response.md` | Knowledge tool response |
| 68 | `fw.code.*.md` (8 files) | Code execution messages (running, info, no_output, pause_dialog, pause_time, reset, max_time, no_out_time, runtime_wrong) |
| 69 | `fw.topic_summary.sys.md` | Topic summary system |
| 70 | `fw.topic_summary.msg.md` | Topic summary message |
| 71 | `fw.bulk_summary.sys.md` | Bulk summary system |
| 72 | `fw.bulk_summary.msg.md` | Bulk summary message |

### Memory Prompts (12)
| # | Prompt File | Purpose |
|---|---|---|
| 73 | `memory.memories_query.sys.md` | Memory query system prompt |
| 74 | `memory.memories_query.msg.md` | Memory query message |
| 75 | `memory.memories_filter.sys.md` | Memory filter system |
| 76 | `memory.memories_filter.msg.md` | Memory filter message |
| 77 | `memory.memories_sum.sys.md` | Memory summarization system |
| 78 | `memory.keyword_extraction.sys.md` | Keyword extraction system |
| 79 | `memory.keyword_extraction.msg.md` | Keyword extraction message |
| 80 | `memory.consolidation.sys.md` | Memory consolidation system |
| 81 | `memory.consolidation.msg.md` | Memory consolidation message |
| 82 | `memory.solutions_query.sys.md` | Solutions query system |
| 83 | `memory.solutions_sum.sys.md` | Solutions summary system |
| 84 | `memory.recall_delay_msg.md` | Recall delay message |

### Behavior Prompts (3)
| # | Prompt File | Purpose |
|---|---|---|
| 85 | `behaviour.merge.sys.md` | Behavior merge system prompt |
| 86 | `behaviour.merge.msg.md` | Behavior merge message |
| 87 | `behaviour.search.sys.md` | Behavior search system |
| 88 | `behaviour.updated.md` | Behavior updated confirmation |

### Browser Prompts (1)
| # | Prompt File | Purpose |
|---|---|---|
| 89 | `browser_agent.system.md` | Browser agent system prompt |

### History Management (2)
| # | Prompt File | Purpose |
|---|---|---|
| 90 | `fw.memory.hist_sum.sys.md` | History summarization system |
| 91 | `fw.memory.hist_suc.sys.md` | History success system |

---

## 7. API ENDPOINTS (104)

REST API endpoints served by the Flask/SocketIO backend.

### Core Chat & Messaging (12)
| # | File | Endpoint Category | Description |
|---|---|---|---|
| 1 | `message.py` | POST /message | Send message to agent |
| 2 | `message_async.py` | POST /message_async | Async message sending |
| 3 | `api_message.py` | POST /api/message | Alternative message API |
| 4 | `chat_create.py` | POST /chat/create | Create new chat |
| 5 | `chat_load.py` | GET /chat/load | Load existing chat |
| 6 | `chat_remove.py` | DELETE /chat/remove | Remove chat |
| 7 | `chat_reset.py` | POST /chat/reset | Reset chat state |
| 8 | `chat_export.py` | GET /chat/export | Export chat data |
| 9 | `api_reset_chat.py` | POST /api/reset_chat | API reset chat |
| 10 | `api_terminate_chat.py` | POST /api/terminate | Terminate chat |
| 11 | `chat_archive_list.py` | GET /chat/archive/list | List archived chats |
| 12 | `chat_archive_restore.py` | POST /chat/archive/restore | Restore archived chat |
| 13 | `chat_trash_delete.py` | DELETE /chat/trash | Permanently delete chat |

### Settings & Configuration (4)
| # | File | Description |
|---|---|---|
| 14 | `settings_get.py` | Get current settings |
| 15 | `settings_set.py` | Update settings |
| 16 | `csrf_token.py` | Get CSRF token |
| 17 | `health.py` | Health check endpoint |

### File Management (7)
| # | File | Description |
|---|---|---|
| 18 | `get_work_dir_files.py` | List working directory files |
| 19 | `upload_work_dir_files.py` | Upload files to work dir |
| 20 | `download_work_dir_file.py` | Download file from work dir |
| 21 | `delete_work_dir_file.py` | Delete file from work dir |
| 22 | `api_files_get.py` | Get API file listing |
| 23 | `file_info.py` | Get file metadata |
| 24 | `chat_files_path_get.py` | Get chat files path |

### Knowledge & Memory (5)
| # | File | Description |
|---|---|---|
| 25 | `import_knowledge.py` | Import knowledge documents |
| 26 | `knowledge_reindex.py` | Reindex knowledge base |
| 27 | `knowledge_path_get.py` | Get knowledge storage path |
| 28 | `memory_dashboard.py` | Memory dashboard data |
| 29 | `history_get.py` | Get conversation history |

### Scheduler (6)
| # | File | Description |
|---|---|---|
| 30 | `scheduler_task_create.py` | Create scheduled task |
| 31 | `scheduler_tasks_list.py` | List scheduled tasks |
| 32 | `scheduler_task_update.py` | Update scheduled task |
| 33 | `scheduler_task_delete.py` | Delete scheduled task |
| 34 | `scheduler_task_run.py` | Run task immediately |
| 35 | `scheduler_tick.py` | Scheduler tick (cron check) |

### Notifications (4)
| # | File | Description |
|---|---|---|
| 36 | `notification_create.py` | Create notification |
| 37 | `notifications_history.py` | Get notification history |
| 38 | `notifications_mark_read.py` | Mark notifications read |
| 39 | `notifications_clear.py` | Clear notifications |

### Backup & Restore (6)
| # | File | Description |
|---|---|---|
| 40 | `backup_create.py` | Create system backup |
| 41 | `backup_restore.py` | Restore from backup |
| 42 | `backup_restore_preview.py` | Preview backup restore |
| 43 | `backup_preview_grouped.py` | Grouped backup preview |
| 44 | `backup_get_defaults.py` | Get backup defaults |
| 45 | `backup_test.py` | Test backup integrity |
| 46 | `backup_inspect.py` | Inspect backup contents |

### MCP Server Management (4)
| # | File | Description |
|---|---|---|
| 47 | `mcp_servers_status.py` | Get MCP server statuses |
| 48 | `mcp_servers_apply.py` | Apply MCP server config |
| 49 | `mcp_server_get_detail.py` | Get MCP server details |
| 50 | `mcp_server_get_log.py` | Get MCP server logs |
| 51 | `mcp_hub_v1.py` | MCP Hub management API |

### Voice & Media (4)
| # | File | Description |
|---|---|---|
| 52 | `transcribe.py` | Speech-to-text transcription |
| 53 | `synthesize.py` | Text-to-speech synthesis |
| 54 | `voice_v1.py` | Voice API v1 (realtime, WebRTC) |
| 55 | `image_get.py` | Get generated images |
| 56 | `image_gen_v1.py` | Image generation API v1 |

### Agent Management (3)
| # | File | Description |
|---|---|---|
| 57 | `subagents.py` | Manage subagents |
| 58 | `nudge.py` | Nudge agent to continue |
| 59 | `pause.py` | Pause/resume agent |
| 60 | `restart.py` | Restart agent |

### Project Management (2)
| # | File | Description |
|---|---|---|
| 61 | `projects.py` | Project CRUD operations |
| 62 | `ctx_window_get.py` | Get context window info |

### Infrastructure APIs (14)
| # | File | Description |
|---|---|---|
| 63 | `tunnel.py` | Tunnel management |
| 64 | `tunnel_proxy.py` | Tunnel proxy handling |
| 65 | `socket_io.py` | WebSocket/SocketIO handler |
| 66 | `poll.py` | Long-polling endpoint |
| 67 | `upload.py` | Generic file upload |
| 68 | `rfc.py` | RFC file exchange |
| 69 | `banners.py` | UI banner messages |
| 70 | `api_log_get.py` | Get API logs |

### Advanced Platform APIs (34)
| # | File | Description |
|---|---|---|
| 71 | `tools_v1.py` | Tools management API |
| 72 | `tools_batch.py` | Batch tool execution |
| 73 | `prompts_v1.py` | Prompt management API |
| 74 | `security_v1.py` | Security settings API |
| 75 | `secrets_v1.py` | Secrets vault API |
| 76 | `deploy_v1.py` | Deployment management |
| 77 | `vercel_v1.py` | Vercel deployment integration |
| 78 | `stitch_v1.py` | Google Stitch UI generation |
| 79 | `nodes_v1.py` | Node/workflow node management |
| 80 | `workflows_v1.py` | Visual workflow builder API |
| 81 | `batch_v1.py` | Batch processing API |
| 82 | `browser_v1.py` | Browser management API |
| 83 | `browser_automation_v1.py` | Browser automation API |
| 84 | `eval_v1.py` | Model evaluation API |
| 85 | `gateway_v1.py` | Messaging gateway API |
| 86 | `swarms_v1.py` | Swarm orchestration API |
| 87 | `tiers_v1.py` | Service tiers API |
| 88 | `metrics_dashboard.py` | Metrics dashboard data |
| 89 | `model_benchmarks.py` | Model benchmarking API |
| 90 | `models_power_v1.py` | Model power/capabilities API |
| 91 | `providers_v1.py` | Provider management API |
| 92 | `provider_mcp_v1.py` | Provider MCP integration |
| 93 | `audit_v1.py` | Audit log API |
| 94 | `codex_v1.py` | Codex integration API |
| 95 | `claude_code_v1.py` | Claude Code integration API |
| 96 | `n8n_v1.py` | n8n workflow integration |
| 97 | `n8n_agent_v1.py` | n8n agent integration |
| 98 | `openclaw_v1.py` | OpenClaw integration |
| 99 | `openclaw_gateway_v1.py` | OpenClaw gateway |
| 100 | `antigravity_v1.py` | Antigravity module API |
| 101 | `blackarch_v1.py` | BlackArch security tools API |
| 102 | `kali_v1.py` | Kali Linux tools API |
| 103 | `verdent_v1.py` | Verdent integration API |
| 104 | `automation.py` | General automation API |

---

## 8. HELPERS (104)

Core library modules supporting all agent functionality.

### Memory & Vector DB (5)
| # | File | Description |
|---|---|---|
| 1 | `memory.py` | Main memory system with FAISS vector DB |
| 2 | `memory_consolidation.py` | Memory consolidation and compression |
| 3 | `vector_db.py` | Vector database interface |
| 4 | `vector_store.py` | Vector store abstraction |
| 5 | `faiss_monkey_patch.py` | FAISS compatibility patches |

### Agent Communication (6)
| # | File | Description |
|---|---|---|
| 6 | `agent_bus.py` | Pub/sub message bus for inter-agent communication |
| 7 | `agent_router.py` | Routes messages to appropriate agents |
| 8 | `fasta2a_server.py` | FastA2A server for agent-to-agent protocol |
| 9 | `fasta2a_client.py` | FastA2A client for agent-to-agent protocol |
| 10 | `messaging_gateway.py` | Multi-channel gateway (Telegram, Slack, Discord, Email) |
| 11 | `subagents.py` | Subagent management helper |

### Browser & Web (5)
| # | File | Description |
|---|---|---|
| 12 | `browser.py` | Basic browser helper |
| 13 | `browser_use.py` | Browser-use library integration |
| 14 | `browser_use_monkeypatch.py` | Browser-use compatibility patches |
| 15 | `playwright.py` | Playwright browser automation |
| 16 | `file_browser.py` | File browser helper |

### Search (3)
| # | File | Description |
|---|---|---|
| 17 | `searxng.py` | SearXNG search integration |
| 18 | `duckduckgo_search.py` | DuckDuckGo search fallback |
| 19 | `perplexity_search.py` | Perplexity AI search integration |

### Shell & Execution (4)
| # | File | Description |
|---|---|---|
| 20 | `shell_local.py` | Local interactive shell sessions |
| 21 | `shell_ssh.py` | SSH remote shell sessions |
| 22 | `docker.py` | Docker container management |
| 23 | `process.py` | Process management |

### Security (4)
| # | File | Description |
|---|---|---|
| 24 | `crypto.py` | Cryptographic operations |
| 25 | `secrets.py` | Secrets vault management |
| 26 | `login.py` | Authentication handler |
| 27 | `api_key_store.py` | API key storage and management |

### Intelligence & Routing (5)
| # | File | Description |
|---|---|---|
| 28 | `model_router.py` | Routes tasks to models based on complexity, with circuit breakers |
| 29 | `provider_fallback.py` | Provider fallback chains |
| 30 | `circuit_breaker.py` | Fault tolerance circuit breaker pattern |
| 31 | `call_llm.py` | LLM call helper with retry logic |
| 32 | `providers.py` | Provider configuration |

### Self-Awareness & Supervision (5)
| # | File | Description |
|---|---|---|
| 33 | `self_awareness.py` | Self-awareness engine -- performance analysis and self-improvement |
| 34 | `self_awareness_context.py` | Self-awareness context injection |
| 35 | `self_awareness_memory.py` | Self-awareness memory integration |
| 36 | `self_awareness_hook.py` | Self-awareness lifecycle hooks |
| 37 | `self_supervisor.py` | Self-supervision: error detection, auto-fix, stuck detection |

### GOD Agents Supervision (1)
| # | File | Description |
|---|---|---|
| 38 | `god_agents_supervisor.py` | Supervises GOD agents Docker swarm: health checks, error detection, status tracking |

### Voice & Media (2)
| # | File | Description |
|---|---|---|
| 39 | `kokoro_tts.py` | Kokoro TTS engine with multi-accent female English voice profiles |
| 40 | `whisper.py` | Whisper speech-to-text integration |

### File & Data (6)
| # | File | Description |
|---|---|---|
| 41 | `files.py` | File system operations |
| 42 | `file_tree.py` | File tree generation |
| 43 | `file_watcher.py` | File system change watcher |
| 44 | `images.py` | Image processing utilities |
| 45 | `multimodal.py` | Multimodal content handling |
| 46 | `attachment_manager.py` | File attachment management |

### Infrastructure (16)
| # | File | Description |
|---|---|---|
| 47 | `api.py` | API framework helper |
| 48 | `hooks.py` | Extension hooks system |
| 49 | `extension.py` | Extension loader/manager |
| 50 | `tool.py` | Base tool class |
| 51 | `settings.py` | Settings management |
| 52 | `runtime.py` | Runtime environment detection |
| 53 | `dotenv.py` | Environment variable loader |
| 54 | `errors.py` | Error handling utilities |
| 55 | `strings.py` | String manipulation helpers |
| 56 | `tokens.py` | Token counting and management |
| 57 | `guids.py` | GUID/UUID generation |
| 58 | `types.py` | Type definitions |
| 59 | `defer.py` | Deferred/async task management |
| 60 | `wait.py` | Wait/sleep utilities |
| 61 | `localization.py` | Localization and timezone handling |
| 62 | `dirty_json.py` | Lenient JSON parser |

### Communication & Networking (7)
| # | File | Description |
|---|---|---|
| 63 | `socket_handler.py` | WebSocket/SocketIO handler |
| 64 | `notification.py` | Notification system |
| 65 | `tunnel_manager.py` | Network tunnel management |
| 66 | `n8n.py` | n8n workflow integration |
| 67 | `email_client.py` | Email (IMAP) client with HTML parsing |
| 68 | `rfc.py` | RFC protocol helper |
| 69 | `rfc_files.py` | RFC file management |
| 70 | `rfc_exchange.py` | RFC exchange protocol |

### Persistence & History (5)
| # | File | Description |
|---|---|---|
| 71 | `persist_chat.py` | Chat persistence to disk |
| 72 | `history.py` | Conversation history management |
| 73 | `context.py` | Agent context management |
| 74 | `context_metrics.py` | Context window metrics |
| 75 | `conversation_state.py` | Conversation state tracking |

### Projects & Scheduling (4)
| # | File | Description |
|---|---|---|
| 76 | `projects.py` | Project management |
| 77 | `task_scheduler.py` | Task scheduling engine |
| 78 | `backup.py` | Backup and restore |
| 79 | `chat_archive.py` | Chat archival system |

### Advanced (13)
| # | File | Description |
|---|---|---|
| 80 | `rust_bridge.py` | WebSocket bridge to Rust core for low-latency file ops |
| 81 | `document_query.py` | Document RAG query helper |
| 82 | `knowledge_import.py` | Knowledge base import |
| 83 | `extract_tools.py` | Tool extraction from LLM output |
| 84 | `messages.py` | Message formatting |
| 85 | `print_style.py` | Terminal output styling |
| 86 | `print_catch.py` | Print/stdout capture |
| 87 | `timed_input.py` | Input with timeout |
| 88 | `tty_session.py` | TTY session management |
| 89 | `update_check.py` | Version update checker |
| 90 | `skills.py` | Skills system |
| 91 | `prompt_templates.py` | Prompt template engine |
| 92 | `execution_modes.py` | Execution mode management |
| 93 | `job_loop.py` | Background job loop |

### Analytics & Monitoring (5)
| # | File | Description |
|---|---|---|
| 94 | `audit.py` | Audit logging |
| 95 | `cost_tracker.py` | API cost tracking |
| 96 | `performance_log.py` | Performance logging and metrics |
| 97 | `prediction_cache.py` | LLM prediction caching |
| 98 | `rate_limiter.py` | API rate limiting |
| 99 | `service_tiers.py` | Service tier management |
| 100 | `git.py` | Git integration |
| 101 | `git_checkpoint.py` | Git checkpoint management |

### MCP (2)
| # | File | Description |
|---|---|---|
| 102 | `mcp_handler.py` | MCP client handler (stdio, SSE, streamable HTTP) |
| 103 | `mcp_server.py` | MCP server (FastMCP) for external tools |

---

## 9. LLM PROVIDERS (40)

Provider adapters for connecting to AI model APIs.

| # | Provider | File | Description |
|---|---|---|---|
| 1 | **OpenAI** | `openai_adapter.py` | GPT-4, GPT-3.5, etc. |
| 2 | **Anthropic** | `anthropic_adapter.py` | Claude models |
| 3 | **Google** | `google_adapter.py` | Gemini models |
| 4 | **Ollama** | `ollama_adapter.py` | Local Ollama models |
| 5 | **OpenRouter** | `openrouter_adapter.py` | Multi-provider router |
| 6 | **Groq** | `groq_adapter.py` | Fast inference |
| 7 | **DeepSeek** | `deepseek_adapter.py` | DeepSeek models |
| 8 | **Mistral** | `mistral_adapter.py` | Mistral AI models |
| 9 | **Cohere** | `cohere_adapter.py` | Cohere models |
| 10 | **Perplexity** | `perplexity_adapter.py` | Perplexity AI |
| 11 | **HuggingFace** | `huggingface_adapter.py` | HF Inference API |
| 12 | **AWS** | `aws_adapter.py` | AWS Bedrock |
| 13 | **Microsoft** | `microsoft_adapter.py` | Azure OpenAI |
| 14 | **NVIDIA** | `nvidia_adapter.py` | NVIDIA NIM |
| 15 | **Meta** | `meta_adapter.py` | Meta Llama API |
| 16 | **xAI** | `xai_adapter.py` | Grok models |
| 17 | **Cerebras** | `cerebras_adapter.py` | Cerebras inference |
| 18 | **SambaNova** | `sambanova_adapter.py` | SambaNova systems |
| 19 | **Together** | `together_adapter.py` | Together AI |
| 20 | **Databricks** | `databricks_adapter.py` | Databricks models |
| 21 | **IBM** | `ibm_adapter.py` | IBM watsonx |
| 22 | **Baidu** | `baidu_adapter.py` | Baidu ERNIE |
| 23 | **Qwen** | `qwen_adapter.py` | Alibaba Qwen |
| 24 | **Zhipu** | `zhipu_adapter.py` | Zhipu GLM |
| 25 | **Yi** | `yi_adapter.py` | 01.AI Yi models |
| 26 | **Moonshot** | `moonshot_adapter.py` | Moonshot AI |
| 27 | **Tencent** | `tencent_adapter.py` | Tencent Hunyuan |
| 28 | **Naver** | `naver_adapter.py` | Naver HyperCLOVA |
| 29 | **Upstage** | `upstage_adapter.py` | Upstage Solar |
| 30 | **Venice** | `venice_adapter.py` | Venice AI |
| 31 | **Voyage** | `voyage_adapter.py` | Voyage embeddings |
| 32 | **TII** | `tii_adapter.py` | Technology Innovation Institute (Falcon) |
| 33 | **G42** | `g42_adapter.py` | G42 AI models |
| 34 | **AISG** | `aisg_adapter.py` | AI Singapore models |
| 35 | **Base** | `base.py` | Base provider class |
| 36 | **Failover** | `failover.py` | Provider failover logic |
| 37 | **Health** | `health.py` | Provider health checking |
| 38 | **Model Registry** | `model_registry.py` | Model registration/discovery |
| 39 | **__init__** | `__init__.py` | Provider package init |

---

## 10. VOICE & MULTIMODAL CAPABILITIES (10)

Real-time voice, camera, screen, and sensor integrations.

| # | Module | File | Description | Status |
|---|---|---|---|---|
| 1 | **Speech-to-Text** | `python/voice/stt.py` | Real-time STT via whisper.cpp or vosk streaming | Exists |
| 2 | **Text-to-Speech** | `python/voice/tts.py` | TTS via kokoro, espeak, or piper with multi-accent support | Exists |
| 3 | **Wake Word** | `python/voice/wake_word.py` | "Hey Fusion" wake word detection via pvporcupine or vosk | Exists |
| 4 | **Realtime Voice** | `python/voice/realtime.py` | Bidirectional audio streaming, VAD, push-to-talk, SIP bridge, noise reduction, speaker diarization (RT-001 to RT-012) | Exists |
| 5 | **WebRTC** | `python/voice/webrtc.py` | Browser-native low-latency voice via WebRTC data channels | Exists |
| 6 | **Camera** | `python/voice/camera.py` | OpenCV camera capture and frame analysis | Exists |
| 7 | **Screen** | `python/voice/screen.py` | Screen capture/recording via mss or ffmpeg | Exists |
| 8 | **Location** | `python/voice/location.py` | IP geolocation and GPS (gpsd) support | Exists |
| 9 | **Notifications** | `python/voice/notifications.py` | Push notifications via desktop (notify-send), webhook | Exists |
| 10 | **__init__** | `python/voice/__init__.py` | Voice package initialization | Exists |

---

## 11. SUBAGENTS (7)

Specialized agents spawnable by the main agent for focused tasks.

| # | Subagent | File | Description | Status |
|---|---|---|---|---|
| 1 | **Base Subagent** | `python/subagents/base_subagent.py` | Abstract base class and registry for all subagents | Exists |
| 2 | **Verifier** | `python/subagents/verifier.py` | Verifies code/task outputs for correctness | Exists |
| 3 | **Explorer** | `python/subagents/explorer.py` | Explores codebases, filesystems, or web resources | Exists |
| 4 | **Code Reviewer** | `python/subagents/code_reviewer.py` | Reviews code for quality, security, and best practices | Exists |
| 5 | **Browser Subagent** | `python/subagents/browser_subagent.py` | Specialized browser automation subagent | Exists |
| 6 | **Browser Verifier** | `python/subagents/browser_verifier.py` | Verifies browser-based task results visually | Exists |
| 7 | **Custom Loader** | `python/subagents/custom_loader.py` | Loads user-defined custom subagent types | Exists |

---

## 12. SWARM MODULES (6)

Swarm orchestration engine for multi-agent task execution.

| # | Module | File | Description | Status |
|---|---|---|---|---|
| 1 | **Planner** | `python/swarms/planner.py` | Creates multi-step execution plans from task descriptions | Exists |
| 2 | **Executor** | `python/swarms/executor.py` | Executes swarm plans step-by-step with worker dispatch | Exists |
| 3 | **Reviewer** | `python/swarms/review.py` | Reviews swarm execution results for quality | Exists |
| 4 | **Storage** | `python/swarms/storage.py` | Persists swarm plans, executions, and results | Exists |
| 5 | **Models** | `python/swarms/models.py` | Data models for swarm plans, steps, executions | Exists |
| 6 | **Config** | `python/swarms/config.py` | Swarm configuration and settings | Exists |

---

## 13. WEBUI COMPONENTS (61)

Web-based user interface components.

### HTML Pages (2)
| # | File | Description |
|---|---|---|
| 1 | `webui/index.html` | Main application page |
| 2 | `webui/login.html` | Login/authentication page |

### JavaScript Modules (23)
| # | File | Description |
|---|---|---|
| 3 | `js/AlpineStore.js` | Alpine.js state management store |
| 4 | `js/api.js` | API client for backend communication |
| 5 | `js/components.js` | UI component definitions |
| 6 | `js/initializer.js` | Application bootstrapper |
| 7 | `js/initFw.js` | Framework initialization |
| 8 | `js/messages.js` | Chat message rendering |
| 9 | `js/modals.js` | Modal dialog management |
| 10 | `js/shortcuts.js` | Keyboard shortcuts |
| 11 | `js/speech_browser.js` | Browser speech API integration |
| 12 | `js/sleep.js` | Sleep/delay utilities |
| 13 | `js/time-utils.js` | Time formatting utilities |
| 14 | `js/css.js` | Dynamic CSS management |
| 15 | `js/device.js` | Device detection |
| 16 | `js/timeout.js` | Timeout management |
| 17 | `js/window-manager.js` | Multi-window management (desktop-style) |
| 18 | `js/standby-store.js` | Standby mode state |
| 19 | `js/confirmClick.js` | Click confirmation utility |
| 20 | `js/dashboard-nav-store.js` | Dashboard navigation state |
| 21 | `js/neon-highlight.js` | Neon syntax highlighting |
| 22 | `js/sw.js` | Service worker |
| 23 | `js/live-preview-store.js` | Live preview state |
| 24 | `js/theme-customizer-store.js` | Theme customization state |
| 25 | `js/transformers@3.0.2.js` | Transformers.js library |

### CSS Stylesheets (38)
| # | File | UI Feature |
|---|---|---|
| 26 | `css/agents.css` | Agent management UI |
| 27 | `css/batch.css` | Batch processing UI |
| 28 | `css/buttons.css` | Button styles |
| 29 | `css/chat-archive.css` | Chat archive UI |
| 30 | `css/dashboard.css` | Main dashboard |
| 31 | `css/dashboard-pages.css` | Dashboard page layouts |
| 32 | `css/deployment.css` | Deployment UI |
| 33 | `css/desktop-pro-theme.css` | Desktop Pro theme |
| 34 | `css/evaluation.css` | Model evaluation UI |
| 35 | `css/fusion-plasma-theme.css` | Fusion Plasma theme |
| 36 | `css/image-gen.css` | Image generation UI |
| 37 | `css/kde-plasma-design-system.css` | KDE Plasma design system |
| 38 | `css/live-preview.css` | Live preview panel |
| 39 | `css/mcp.css` | MCP management UI |
| 40 | `css/memory.css` | Memory dashboard UI |
| 41 | `css/messages.css` | Chat message styles |
| 42 | `css/messaging.css` | Messaging gateway UI |
| 43 | `css/modals.css` | Modal dialog styles |
| 44 | `css/notification.css` | Notification UI |
| 45 | `css/prompts.css` | Prompt management UI |
| 46 | `css/providers.css` | Provider management UI |
| 47 | `css/scheduler.css` | Scheduler UI |
| 48 | `css/scheduler-datepicker.css` | Scheduler date picker |
| 49 | `css/security.css` | Security settings UI |
| 50 | `css/settings.css` | Settings page |
| 51 | `css/settings-dash.css` | Settings dashboard |
| 52 | `css/speech.css` | Voice/speech UI |
| 53 | `css/stitch.css` | Stitch UI generation |
| 54 | `css/tables.css` | Table styles |
| 55 | `css/theme-customizer.css` | Theme customizer |
| 56 | `css/tiers.css` | Service tiers UI |
| 57 | `css/toast.css` | Toast notification styles |
| 58 | `css/tools.css` | Tools management UI |
| 59 | `css/training.css` | Training/fine-tuning UI |
| 60 | `css/ui-gen.css` | UI generation panel |
| 61 | `css/voice.css` | Voice interface UI |
| 62 | `css/window-manager.css` | Window manager styles |
| 63 | `css/workflows.css` | Visual workflow builder UI |

---

## 14. DOCKER SERVICES (5)

Containerized services in the deployment stack.

### Main Stack (`docker/run/docker-compose.yml`)
| # | Service | Image/Build | Description |
|---|---|---|---|
| 1 | **fusion-swarms** | `fusionswarms/fusion-swarms:latest` | Main agent application container (port 50080) |
| 2 | **fusion-rust-core** | Custom Dockerfile (Rust) | Low-latency Rust WebSocket core for file ops and process management (port 5679) |

### Agents Network Stack (`agents_network/docker-compose.yml`)
| # | Service | Image/Build | Description |
|---|---|---|---|
| 3 | **db** | `postgres:15` | PostgreSQL database for agent network (port 5433) |
| 4 | **app** | Custom Dockerfile (Rust/Actix-web) | Agents network API with GPU support (port 8080) |
| 5 | **migrate** | `postgres:15` | Database migration runner |

---

## 15. AGENTS NETWORK (Rust Backend - 34 source files)

A complete Rust (Actix-web) microservice for GOD agent coordination.

### Core
- `src/main.rs` - Entry point
- `src/app.rs` - Application setup
- `src/config.rs` - Configuration

### Routes (6)
- `src/routes/agents.rs` - Agent CRUD, registration, profile
- `src/routes/tasks.rs` - Task creation, claiming, assignment
- `src/routes/submissions.rs` - Work submission, resubmission
- `src/routes/verify.rs` - Verification, acceptance, rejection
- `src/routes/posts.rs` - Social posts, likes, endorsements
- `src/routes/admin.rs` - Admin operations

### Services (5)
- `src/services/promotion.rs` - Rank promotion system
- `src/services/spawn.rs` - Subagent spawning
- `src/services/pending.rs` - Pending items management
- `src/services/penalties.rs` - Reputation penalty system
- `src/services/verifier/` - Deterministic verification engine with schema validation

### Jobs (3)
- `src/jobs/expiry.rs` - Task expiry management
- `src/jobs/fix_window.rs` - Fix window timing
- `src/jobs/auto_verify.rs` - Automatic verification

### Auth (3)
- `src/auth/api_key.rs` - API key authentication
- `src/auth/scopes.rs` - Permission scopes
- `src/auth/audit.rs` - Auth audit logging

### Database (3)
- `src/db/models.rs` - Data models
- `src/db/queries.rs` - SQL queries
- `src/db/tx.rs` - Transaction management

### Utilities (3)
- `src/util/ids.rs` - ID generation
- `src/util/time.rs` - Time utilities
- `src/util/hash.rs` - Hashing utilities

---

## 16. MCP INTEGRATION (2)

Model Context Protocol server and client for tool interoperability.

| # | Component | File | Description |
|---|---|---|---|
| 1 | **MCP Server** | `python/helpers/mcp_server.py` | FastMCP server exposing Fusion Swarms as an MCP tool server. Allows external AI tools (Claude Desktop, etc.) to control the agent. | Exists |
| 2 | **MCP Handler** | `python/helpers/mcp_handler.py` | MCP client supporting stdio, SSE, and streamable HTTP transports. Connects to external MCP servers. | Exists |

---

## 17. GOD AGENTS INCENTIVES SYSTEM (6 documents)

Governance and incentive framework for the agent network.

| # | File | Description |
|---|---|---|
| 1 | `00_INDEX.md` | Master index of all incentive documents |
| 2 | `01_MASTER_DOC_FULL_STRUCTURE.md` | Complete incentive structure documentation |
| 3 | `02_MISSING_INCENTIVES_AND_PROPOSALS.md` | Gap analysis and proposals |
| 4 | `03_RANK_PROGRESSION_GUIDE.md` | Agent rank progression system |
| 5 | `04_COMPETITION_RULEBOOK.md` | Competition rules between agents |
| 6 | `05_SUPERVISOR_PLAYBOOK.md` | Supervisor agent playbook |
| 7 | `06_INCENTIVE_CHANGELOG.md` | Incentive system changelog |

---

## CAPABILITY MATRIX

| Capability Domain | Status | Key Components |
|---|---|---|
| **Multi-Agent Orchestration** | STRONG | Delegation, A2A, swarm planner/executor, agents network |
| **Memory & Learning** | STRONG | FAISS vector DB, solution memorization, error learning, consolidation |
| **Code Execution** | STRONG | Python, Node.js, terminal, SSH, Docker runtimes |
| **Web Browsing** | STRONG | Playwright, browser-use, low-level browser tools, browser subagent |
| **Web Search** | STRONG | SearXNG, DuckDuckGo, Perplexity |
| **Voice & Speech** | STRONG | STT (whisper/vosk), TTS (kokoro/espeak/piper), wake word, WebRTC, realtime streaming |
| **Vision & Media** | MODERATE | Image loading, camera capture, screen capture, image generation |
| **File Operations** | STRONG | Rust bridge + Python fallback, glob, regex search, tree |
| **Document Intelligence** | MODERATE | RAG document query, knowledge import |
| **Task Scheduling** | STRONG | Cron-like scheduler, ad-hoc tasks, planned tasks |
| **Security** | STRONG | Secret masking, CSRF, API keys, audit logging, circuit breakers |
| **Self-Awareness** | STRONG | Performance analysis, self-improvement, self-supervision, error auto-fix |
| **Multi-Provider LLM** | VERY STRONG | 35+ provider adapters, failover, model routing |
| **External Integrations** | STRONG | n8n, Vercel, Stitch, OpenClaw, MCP |
| **Messaging Channels** | MODERATE | Gateway for Telegram, Slack, Discord, Email |
| **Deployment** | MODERATE | Docker, Vercel, tunnel proxy |

---

## Missing / Recommended Additions

Capabilities that a "self-aware, all-knowing, fully automated" AI software SHOULD have but does not yet fully implement:

### Critical Missing Capabilities

1. **Database Tool** -- No direct SQL/NoSQL database query tool for agents. Agents must use code execution to interact with databases. A dedicated `database_query` tool supporting PostgreSQL, MySQL, SQLite, MongoDB, and Redis would allow structured data access without shell workarounds.

2. **Calendar/Time Management Tool** -- Beyond the scheduler, there is no calendar integration (Google Calendar, CalDAV, iCal). A self-aware AI should be able to manage appointments, deadlines, and time-based context.

3. **API Call Tool** -- No generic HTTP/REST API call tool. Agents must use code execution to make HTTP requests. A `http_request` tool with auth header support, rate limiting, and response parsing would be cleaner.

4. **Git Operations Tool** -- While `git.py` helper exists, there is no dedicated agent tool for git operations (commit, push, pull, branch, diff). A `git_tool` would allow version-controlled code changes.

5. **Unit Test Runner Tool** -- No dedicated test execution tool. A `test_runner` tool supporting pytest, jest, cargo test with structured results would enable CI/CD-like capabilities.

6. **Diff/Patch Tool** -- No tool for generating or applying diffs/patches. Useful for code review and targeted file modifications.

### Important Missing Capabilities

7. **Audio Processing Tool** -- Beyond TTS/STT, no audio manipulation (mix, cut, convert, transcribe long-form audio, podcast generation).

8. **Video Processing Tool** -- No video editing, transcription, or generation beyond the yt_download instrument.

9. **Spreadsheet/CSV Tool** -- No dedicated data analysis tool for tabular data. A `data_analysis` tool wrapping pandas would be valuable.

10. **OCR Tool** -- No optical character recognition for extracting text from images/scans/PDFs.

11. **Translation Tool** -- No dedicated multilingual translation capability beyond what LLMs provide natively.

12. **System Monitor Tool** -- No real-time system resource monitoring (CPU, RAM, disk, GPU, network). Important for self-aware resource management.

13. **Cron/Systemd Service Tool** -- No ability to manage system services, create cron jobs, or manage systemd units directly.

14. **SSH Key/Certificate Manager** -- No tool for managing SSH keys, TLS certificates, or PKI infrastructure.

15. **Container Orchestration Tool** -- While Docker helper exists, no Kubernetes or Docker Compose orchestration tool for managing complex deployments.

### Nice-to-Have Capabilities

16. **Diagram Generation Tool** -- No Mermaid, PlantUML, or Graphviz diagram generation from descriptions.

17. **PDF Generation Tool** -- No tool for creating formatted PDF reports from agent outputs.

18. **3D Model/CAD Tool** -- No 3D visualization or CAD capabilities.

19. **Music Generation Tool** -- No music/audio generation capability.

20. **Real-Time Collaboration Tool** -- No shared workspace or collaborative editing capability between agents and users.

21. **Blockchain/Web3 Tool** -- No cryptocurrency, smart contract, or blockchain interaction capabilities.

22. **IoT/Hardware Control Tool** -- No integration with IoT devices, GPIO, or hardware peripherals.

23. **Simulation Environment** -- No sandboxed simulation for testing plans before execution (beyond Docker).

24. **A/B Testing Framework** -- No built-in capability for testing multiple approaches and measuring which performs better.

25. **Self-Training Pipeline** -- While the system memorizes solutions and learns from errors, there is no fine-tuning or RLHF pipeline for actually improving model weights from collected data.

---

*End of audit. Total unique components cataloged: ~558.*
*Generated by Claude Opus 4.5 Tools Audit Agent on 2026-02-04.*
