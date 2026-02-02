# Fusion Swarms Of Agents — Complete Skills Inventory

**Date:** 2026-02-02
**Version:** 1.0

---

## Overview

| Category | Count |
|----------|-------|
| Agent Tools | 24 |
| Extension Modules | 46 (26 hook types) |
| API Endpoints | 104 |
| Swarm Modules | 7 core + 5 worker types |
| Subagents | 6 specialized |
| Rust Modules | 34 (god_agent_network) |
| WebUI Stores | 56 |
| Prompt Templates | 100+ |
| LLM Providers | 40+ |
| Agent Profiles | 6 |

---

## TOOL REFERENCE

### delegation
- **File:** `python/tools/call_subordinate.py`
- **Purpose:** Creates subordinate agents and delegates tasks through agent hierarchy
- **Input:** Task description, agent configuration
- **Output:** Subordinate response

### a2a_chat
- **File:** `python/tools/a2a_chat.py`
- **Purpose:** FastA2A inter-agent messaging with session caching
- **Input:** Target agent, message
- **Output:** Agent response

### response
- **File:** `python/tools/response.py`
- **Purpose:** Final response output to user; breaks main message loop
- **Input:** Response text
- **Output:** Displayed to user

### code_execution_tool
- **File:** `python/tools/code_execution_tool.py`
- **Purpose:** Execute code in terminal, Python, Node.js, or Docker environments
- **Input:** Code/command, runtime type, timeout
- **Output:** Execution result, stdout/stderr

### browser_agent
- **File:** `python/tools/browser_agent.py`
- **Purpose:** High-level browser automation via BrowserUse library
- **Input:** Task description, URL
- **Output:** Page content, screenshots, task completion

### browser_tools
- **File:** `python/tools/browser_tools.py`
- **Purpose:** Low-level Playwright browser control (P3-002 through P3-013)
- **Operations:** Navigate, click, type, screenshot, scroll, form fill, extract, wait
- **Input:** Action type, selectors, data
- **Output:** Action result, screenshots

### memory_save
- **File:** `python/tools/memory_save.py`
- **Purpose:** Save text documents to FAISS vector DB with metadata
- **Input:** Text content, metadata tags
- **Output:** Document ID

### memory_load
- **File:** `python/tools/memory_load.py`
- **Purpose:** Retrieve memories by semantic similarity search
- **Input:** Query text, threshold, limit
- **Output:** Matching memory documents

### memory_delete
- **File:** `python/tools/memory_delete.py`
- **Purpose:** Delete specific memory documents by ID
- **Input:** Document IDs
- **Output:** Confirmation

### memory_forget
- **File:** `python/tools/memory_forget.py`
- **Purpose:** Forget memories by semantic query (similarity-based deletion)
- **Input:** Query text, threshold
- **Output:** Count of deleted memories

### document_query
- **File:** `python/tools/document_query.py`
- **Purpose:** Semantic search across imported knowledge documents (RAG)
- **Input:** Query, document filter
- **Output:** Relevant document chunks

### search_engine
- **File:** `python/tools/search_engine.py`
- **Purpose:** SearXNG distributed search engine integration
- **Input:** Search query
- **Output:** Search results with URLs and snippets

### vision_load
- **File:** `python/tools/vision_load.py`
- **Purpose:** Load and optimize images for vision LLM context
- **Input:** Image path/URL
- **Output:** Base64-encoded compressed image

### scheduler
- **File:** `python/tools/scheduler.py`
- **Purpose:** Task scheduling engine — cron jobs, ad-hoc tasks, planned execution
- **Input:** Task definition, schedule (cron/time/interval)
- **Output:** Scheduled task ID

### update_behaviour
- **File:** `python/tools/behaviour_adjustment.py`
- **Purpose:** Dynamically update agent behavior rules at runtime
- **Input:** Behavior rules to add/modify
- **Output:** Updated behavior confirmation

### swarm_orchestrate
- **File:** `python/tools/swarm_orchestrate.py`
- **Purpose:** Create and execute multi-step swarm plans with multiple worker types
- **Worker Types:** Claude, Ollama, Gemini, OpenCode, Provider
- **Input:** Task description, worker preferences
- **Output:** Execution results for each step

### swarm_status
- **File:** `python/tools/swarm_status.py`
- **Purpose:** Query swarm execution status, performance metrics, step results
- **Input:** Execution ID or plan ID
- **Output:** Status, metrics, step-by-step results

### notify_user
- **File:** `python/tools/notify_user.py`
- **Purpose:** Send priority-based notifications to the WebUI
- **Input:** Message, priority level, timeout
- **Output:** Notification ID

### input
- **File:** `python/tools/input.py`
- **Purpose:** Forward keyboard input to code execution runtime
- **Input:** Text to send
- **Output:** Runtime acknowledgment

### wait
- **File:** `python/tools/wait.py`
- **Purpose:** Time-based waiting — duration or absolute timestamp
- **Input:** Duration (seconds) or ISO timestamp
- **Output:** Wait completion confirmation

### spawn_subagent
- **File:** `python/tools/spawn_subagent.py`
- **Purpose:** Spawn specialized subagents (verifier, explorer, code_reviewer, browser)
- **Input:** Subagent type, task description
- **Output:** Subagent result

### image_generation
- **File:** `python/tools/image_generation.py`
- **Purpose:** Multi-provider image generation (IMG-001 through IMG-008)
- **Operations:** Text-to-image, image editing, variations, style transfer, upscaling
- **Providers:** DALL-E, Stable Diffusion, etc.

### file_ops
- **File:** `python/tools/file_ops.py`
- **Purpose:** Rust-bridge file operations via WebSocket to Rust core (port 5679)
- **Status:** NON-FUNCTIONAL (Rust core not built)

### unknown
- **File:** `python/tools/unknown.py`
- **Purpose:** Fallback handler for unrecognized tool requests; shows available tools

---

## SUBAGENT REFERENCE

### BrowserSubagent
- **File:** `python/subagents/browser_subagent.py`
- **Capabilities:** Navigation, scraping, form filling, testing, screenshot capture

### CodeReviewer
- **File:** `python/subagents/code_reviewer.py`
- **Capabilities:** Diff analysis, quality assessment, security review, performance checks

### Verifier
- **File:** `python/subagents/verifier.py`
- **Capabilities:** Lint (ruff/eslint/clippy), type-check, security scan (bandit/safety), test execution

### Explorer
- **File:** `python/subagents/explorer.py`
- **Capabilities:** Directory mapping, dependency analysis, architecture documentation, pattern detection

### BrowserVerifier
- **File:** `python/subagents/browser_verifier.py`
- **Capabilities:** Browser-based testing and verification

---

## SWARM WORKER TYPES

| Worker | Method | Best For |
|--------|--------|----------|
| Claude | Direct API | Complex reasoning, architecture, review, critical fixes |
| Ollama | MCP tool | Local inference, docs, boilerplate, helpers |
| Gemini | CLI (`gemini`) | Complex codegen, cross-checking, architecture |
| OpenCode | CLI (`opencode`) | Fast code edits, refactors, small tasks |
| Provider | MCP bridge | Any of 30+ configured LLM providers |

---

## EXTENSION HOOK TYPES (26)

| Hook | When It Fires |
|------|---------------|
| `agent_init` | Agent first initialized |
| `system_prompt` | Building system prompt |
| `message_loop_start` | Each message loop iteration begins |
| `message_loop_prompts_before` | Before prompt assembly |
| `message_loop_prompts_after` | After prompt assembly |
| `before_main_llm_call` | Before calling main LLM |
| `reasoning_stream` | During reasoning output |
| `reasoning_stream_chunk` | Each reasoning chunk |
| `reasoning_stream_end` | Reasoning complete |
| `response_stream` | During response output |
| `response_stream_chunk` | Each response chunk |
| `response_stream_end` | Response complete |
| `message_loop_end` | Each message loop iteration ends |
| `monologue_start` | Agent monologue begins |
| `monologue_end` | Agent monologue ends |
| `tool_execute_before` | Before tool execution |
| `tool_execute_after` | After tool execution |
| `hist_add_before` | Before adding to history |
| `hist_add_tool_result` | After tool result added to history |
| `util_model_call_before` | Before utility model call |
| `error_format` | When formatting errors |
| `banners` | UI banner display |
| `user_message_ui` | User sends message in UI |
| `god_model` | GOD model activation |
| `god_model_integration` | GOD model bridge |

---

## AGENT PROFILES (agents/)

| Profile | Purpose |
|---------|---------|
| `default` | Standard general-purpose agent |
| `fusion_swarms` | Fusion Swarms specialized orchestrator |
| `developer` | Code-focused development agent |
| `researcher` | Research methodology agent |
| `hacker` | Security/penetration testing agent |
| `_example` | Template for custom profiles |
