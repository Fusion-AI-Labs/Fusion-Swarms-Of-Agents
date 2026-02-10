# Fusion Swarms Of Agents — API Endpoint Knowledge

This document lists all 104 API endpoints available in the system. The agent should know about these to understand what can be done programmatically.

## Chat Operations (10 endpoints)
- `POST /chat_create` — Create new chat context
- `POST /chat_load` — Load existing chat by ID
- `POST /chat_remove` — Remove/archive chat
- `POST /chat_reset` — Reset chat to initial state
- `POST /chat_export` — Export chat as JSON/text
- `GET /chat_archive_list` — List all archived chats
- `POST /chat_archive_restore` — Restore archived chat
- `POST /chat_trash_delete` — Permanently delete trashed chat
- `POST /api_reset_chat` — API-level chat reset
- `POST /api_terminate_chat` — Terminate running chat

## Message Processing (3 endpoints)
- `POST /message` — Core message send/receive
- `POST /message_async` — Async message processing
- `POST /api_message` — External API message handler

## Settings & Config (3 endpoints)
- `GET /settings_get` — Read all settings
- `POST /settings_set` — Update settings
- `GET /csrf_token` — Get CSRF token

## File Operations (7 endpoints)
- `POST /upload` — Upload file to chat
- `POST /upload_work_dir_files` — Upload to work directory
- `GET /download_work_dir_file` — Download from work directory
- `POST /delete_work_dir_file` — Delete work directory file
- `GET /get_work_dir_files` — List work directory contents
- `GET /file_info` — Get file metadata
- `GET /chat_files_path_get` — Get chat files path

## Memory & Knowledge (4 endpoints)
- `GET /memory_dashboard` — Memory analytics dashboard data
- `POST /knowledge_reindex` — Re-index knowledge base
- `POST /import_knowledge` — Import documents to knowledge
- `GET /knowledge_path_get` — Get knowledge base path

## Scheduling (6 endpoints)
- `POST /scheduler_task_create` — Create scheduled task
- `POST /scheduler_task_update` — Update scheduled task
- `POST /scheduler_task_delete` — Delete scheduled task
- `POST /scheduler_task_run` — Run task immediately
- `GET /scheduler_tasks_list` — List all scheduled tasks
- `POST /scheduler_tick` — Trigger scheduler tick

## Notifications (4 endpoints)
- `POST /notification_create` — Create notification
- `POST /notifications_mark_read` — Mark as read
- `POST /notifications_clear` — Clear all
- `GET /notifications_history` — Get notification history

## Backup & Restore (7 endpoints)
- `POST /backup_create` — Create backup
- `POST /backup_restore` — Restore from backup
- `POST /backup_restore_preview` — Preview restore
- `GET /backup_preview_grouped` — Grouped preview
- `POST /backup_test` — Test backup integrity
- `GET /backup_inspect` — Inspect backup contents
- `GET /backup_get_defaults` — Get backup defaults

## v1 REST Routes (20+ route groups)
- `/api/providers/*` — Provider status, health, config, failover (40+ providers)
- `/providers/mcp/v1/*` — MCP provider bridge endpoints
- `/api/tools/*` — Tool invocation and listing
- `/api/workflows/*` — Workflow CRUD, execute, templates
- `/api/batch/*` — Batch job management
- `/api/voice/*` — Voice interface (STT/TTS)
- `/api/image-gen/*` — Image generation
- `/api/eval/*` — Evaluation and benchmarks
- `/api/deploy/*` — Deployment management
- `/api/security/*` — Security policies
- `/api/secrets/*` — Secret management
- `/api/tiers/*` — Tier/quota management
- `/api/kali/*` — Kali Linux tools (600+)
- `/api/blackarch/*` — BlackArch tools (2,850+)
- `/api/n8n/*` — N8N workflow integration
- `/api/stitch/*` — Stitch UI generation
- `/api/browser/*` — Browser automation
- `/api/audit/*` — Audit trail
- `/api/gateway/*` — Gateway routing
- `/api/codex/*` — Code generation
- `/api/models/power/*` — Model power metrics

## System Control (8 endpoints)
- `GET /health` — System health check
- `POST /restart` — Restart agent
- `POST /pause` — Pause agent
- `POST /nudge` — Nudge agent
- `GET /poll` — Poll for updates
- `POST /rfc` — RFC communication
- `POST /tunnel` — Tunnel management
- `GET/POST /projects` — Project CRUD

## MCP Server Management (4 endpoints)
- `GET /mcp_servers_status` — MCP server status
- `POST /mcp_servers_apply` — Apply MCP config
- `GET /mcp_server_get_log` — MCP server logs
- `GET /mcp_server_get_detail` — MCP server details
