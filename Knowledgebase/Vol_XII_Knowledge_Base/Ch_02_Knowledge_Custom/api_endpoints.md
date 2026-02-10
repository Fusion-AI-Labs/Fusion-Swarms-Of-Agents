# Fusion Swarms Of Agents — API Endpoint Knowledge

This document lists all 121+ API endpoints available in the system. Updated 2026-02-07.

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

## Message Processing (5 endpoints)
- `POST /message` — Core message send/receive (class-based handler)
- `POST /message_async` — Async message processing
- `POST /api_message` — External API message handler
- `/api/message/*` — v1 message routes (message_v1.py)
- `/api/continue/*` — Continue/resume routes (continue_v1.py)

## Settings & Config (5 endpoints)
- `GET /settings_get` — Read all settings
- `POST /settings_set` — Update settings
- `GET /csrf_token` — Get CSRF token
- `/api/settings/*` — v1 settings routes (settings_v1.py)
- `/api/cli/*` — CLI settings routes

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

## Voice & Speech (10+ endpoints)
- `/api/voice/status` — Voice subsystem status (wake word, STT, TTS)
- `/api/voice/wake-word/start` — Start wake word detection
- `/api/voice/wake-word/stop` — Stop wake word detection
- `/api/voice/transcribe` — Transcribe audio (STT)
- `/api/voice/synthesize` — Synthesize speech (TTS)
- `/api/speech/providers` — List all TTS/STT providers
- `/api/speech/providers/tts` — List TTS providers
- `/api/speech/providers/stt` — List STT providers
- `/api/speech/providers/<id>/health` — Provider health check
- `/api/speech/providers/<id>/synthesize` — Synthesize via specific provider
- `/api/speech/providers/<id>/transcribe` — Transcribe via specific provider

## v1 REST Route Modules (20+ route groups)
- `/api/providers/*` — Provider status, health, config, failover (providers_v1.py)
- `/api/provider-usage/*` — Provider usage tracking and analytics (provider_usage_v1.py)
- `/providers/mcp/v1/*` — MCP provider bridge endpoints (provider_mcp_v1.py)
- `/api/tools/*` — Tool invocation and listing (tools_v1.py)
- `/api/workflows/*` — Workflow CRUD, execute, templates (workflows_v1.py)
- `/api/batch/*` — Batch job management (batch_v1.py)
- `/api/image-gen/*` — Image generation (image_gen_v1.py)
- `/api/eval/*` — Evaluation and benchmarks (eval_v1.py)
- `/api/deploy/*` — Deployment management (deploy_v1.py)
- `/api/security/*` — Security policies (security_v1.py)
- `/api/secrets/*` — Secret management (secrets_v1.py)
- `/api/tiers/*` — Tier/quota management (tiers_v1.py)
- `/api/kali/*` — Kali Linux tools integration
- `/api/blackarch/*` — BlackArch tools (2,850+) (blackarch_v1.py)
- `/api/n8n/*` — N8N workflow integration (n8n_v1.py)
- `/api/stitch/*` — Stitch UI generation (stitch_v1.py)
- `/api/browser/*` — Browser automation (browser_v1.py, browser_automation_v1.py)
- `/api/audit/*` — Audit trail (audit_v1.py)
- `/api/gateway/*` — Gateway routing (gateway_v1.py)
- `/api/codex/*` — Code generation (codex_v1.py)
- `/api/models/power/*` — Model power metrics (models_power_v1.py)
- `/api/swarms/*` — Swarm orchestration (swarms_v1.py)
- `/api/prompts/*` — Prompt templates (prompts_v1.py)
- `/api/genui/*` — GenUI dynamic UI generation (genui_v1.py)
- `/api/hot-patch/*` — Hot patching routes (hot_patch_v1.py)
- `/api/meter/*` — Usage metering and cost tracking (meter_v1.py)
- `/api/api-monitor/*` — API monitoring and health (api_monitor_v1.py)
- `/api/health/*` — Comprehensive health checks (health_comprehensive_v1.py)
- `/api/gpu/*` — GPU status monitoring (gpu_status_v1.py)
- `/api/cli-monitor/*` — CLI monitor status (cli_monitor_v1.py)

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
