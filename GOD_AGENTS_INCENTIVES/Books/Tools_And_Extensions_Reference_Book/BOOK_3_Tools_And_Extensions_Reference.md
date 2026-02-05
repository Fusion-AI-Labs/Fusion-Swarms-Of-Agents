# BOOK 3: Tools & Extensions Reference
## Complete Inventory of All Capabilities

**Fusion Swarms Of Agents**
**Compiled:** 2026-02-04
**Source Version:** 1.0

---

### Table of Contents

- [Chapter 1: Tools Overview](#chapter-1-tools-overview)
  - [1.1 What Are Agent Tools](#11-what-are-agent-tools)
  - [1.2 Tool System Architecture](#12-tool-system-architecture)
  - [1.3 System Architecture Diagram](#13-system-architecture-diagram)
  - [1.4 Data Flow Patterns](#14-data-flow-patterns)
  - [1.5 Technology Stack](#15-technology-stack)
  - [1.6 Port Map](#16-port-map)
- [Chapter 2: Agent Tools (25 Tools)](#chapter-2-agent-tools-25-tools)
  - [2.1 Delegation & Agent Communication](#21-delegation--agent-communication)
  - [2.2 Response & User Interaction](#22-response--user-interaction)
  - [2.3 Code Execution](#23-code-execution)
  - [2.4 Browser Automation](#24-browser-automation)
  - [2.5 Memory Management](#25-memory-management)
  - [2.6 Knowledge & Document Search](#26-knowledge--document-search)
  - [2.7 Web Search](#27-web-search)
  - [2.8 Vision & Image](#28-vision--image)
  - [2.9 Scheduling & Automation](#29-scheduling--automation)
  - [2.10 Swarm Orchestration](#210-swarm-orchestration)
  - [2.11 Notifications](#211-notifications)
  - [2.12 File Operations](#212-file-operations)
  - [2.13 Agents Network](#213-agents-network)
  - [2.14 Subagent Spawning](#214-subagent-spawning)
  - [2.15 Utility Tools](#215-utility-tools)
- [Chapter 3: Extension Modules (46+ Extensions)](#chapter-3-extension-modules-46-extensions)
  - [3.1 Extension Hook Types (26)](#31-extension-hook-types-26)
  - [3.2 agent_init Extensions](#32-agent_init-extensions)
  - [3.3 system_prompt Extensions](#33-system_prompt-extensions)
  - [3.4 monologue_start Extensions](#34-monologue_start-extensions)
  - [3.5 monologue_end Extensions](#35-monologue_end-extensions)
  - [3.6 message_loop_start Extensions](#36-message_loop_start-extensions)
  - [3.7 message_loop_prompts_before Extensions](#37-message_loop_prompts_before-extensions)
  - [3.8 message_loop_prompts_after Extensions](#38-message_loop_prompts_after-extensions)
  - [3.9 message_loop_end Extensions](#39-message_loop_end-extensions)
  - [3.10 before_main_llm_call Extensions](#310-before_main_llm_call-extensions)
  - [3.11 Stream Extensions](#311-stream-extensions)
  - [3.12 Tool Execute Extensions](#312-tool-execute-extensions)
  - [3.13 History Extensions](#313-history-extensions)
  - [3.14 Banner & UI Extensions](#314-banner--ui-extensions)
  - [3.15 Error Handling Extensions](#315-error-handling-extensions)
  - [3.16 GOD Model Extensions](#316-god-model-extensions)
- [Chapter 4: Tool Prompt Templates (20 Files)](#chapter-4-tool-prompt-templates-20-files)
  - [4.1 response](#41-response)
  - [4.2 code_execution_tool (code_exe)](#42-code_execution_tool-code_exe)
  - [4.3 call_subordinate (call_sub)](#43-call_subordinate-call_sub)
  - [4.4 a2a_chat](#44-a2a_chat)
  - [4.5 memory (memory_load, memory_save, memory_delete, memory_forget)](#45-memory)
  - [4.6 search_engine](#46-search_engine)
  - [4.7 document_query](#47-document_query)
  - [4.8 browser_agent (browser)](#48-browser_agent-browser)
  - [4.9 scheduler](#49-scheduler)
  - [4.10 behaviour_adjustment (behaviour)](#410-behaviour_adjustment-behaviour)
  - [4.11 input](#411-input)
  - [4.12 wait](#412-wait)
  - [4.13 notify_user](#413-notify_user)
  - [4.14 swarm_orchestrate](#414-swarm_orchestrate)
  - [4.15 swarm_status](#415-swarm_status)
  - [4.16 image_generation](#416-image_generation)
  - [4.17 vision_load](#417-vision_load)
  - [4.18 spawn_subagent](#418-spawn_subagent)
  - [4.19 file_ops](#419-file_ops)
  - [4.20 agents_network](#420-agents_network)
- [Chapter 5: Instruments](#chapter-5-instruments)
  - [5.1 What Are Instruments](#51-what-are-instruments)
  - [5.2 Available Instruments](#52-available-instruments)
- [Chapter 6: Voice & Speech Capabilities](#chapter-6-voice--speech-capabilities)
  - [6.1 Speech-to-Text (STT)](#61-speech-to-text-stt)
  - [6.2 Text-to-Speech (TTS)](#62-text-to-speech-tts)
  - [6.3 Wake Word Detection](#63-wake-word-detection)
  - [6.4 Companion Device Features](#64-companion-device-features)
- [Chapter 7: API Endpoints (104 Routes)](#chapter-7-api-endpoints-104-routes)
  - [7.1 Chat Operations (10)](#71-chat-operations-10)
  - [7.2 Message Processing (3)](#72-message-processing-3)
  - [7.3 Settings & Configuration (5)](#73-settings--configuration-5)
  - [7.4 File Operations (7)](#74-file-operations-7)
  - [7.5 Memory & Knowledge (4)](#75-memory--knowledge-4)
  - [7.6 Scheduling (6)](#76-scheduling-6)
  - [7.7 Notifications (4)](#77-notifications-4)
  - [7.8 Backup & Restore (7)](#78-backup--restore-7)
  - [7.9 v1 REST Routes (20+ Route Groups)](#79-v1-rest-routes-20-route-groups)
  - [7.10 System & Control (8)](#710-system--control-8)
  - [7.11 MCP Server Management (4)](#711-mcp-server-management-4)
  - [7.12 Rust Backend API (Planned)](#712-rust-backend-api-planned)
- [Chapter 8: Skills Inventory Summary](#chapter-8-skills-inventory-summary)
  - [8.1 Grand Total](#81-grand-total)
  - [8.2 Swarm Worker Types](#82-swarm-worker-types)
  - [8.3 Subagent Types](#83-subagent-types)
  - [8.4 Agent Profiles](#84-agent-profiles)
  - [8.5 Helper Modules (90+)](#85-helper-modules-90)
  - [8.6 LLM Providers (40+)](#86-llm-providers-40)
  - [8.7 BlackArch Security Arsenal (2,850+ Tools)](#87-blackarch-security-arsenal-2850-tools)
- [Appendix: Source Documents](#appendix-source-documents)

---

## Chapter 1: Tools Overview

### 1.1 What Are Agent Tools

Agent tools are the operational primitives that Fusion Swarms agents use to interact with the world. Each tool is a Python class that inherits from the `Tool` base class defined in `python/helpers/tool.py`. Tools are auto-discovered by filename: when an agent invokes a tool name, the framework locates the corresponding Python file in `python/tools/` and executes it.

Tools are made available to agents through the prompt system. Each tool has a corresponding prompt template file (`prompts/agent.system.tool.*.md`) that describes what the tool does, its arguments, and usage examples in JSON format. The system prompt builder reads these templates and injects them into the agent's context, making the agent aware of available capabilities.

### 1.2 Tool System Architecture

The tool discovery and invocation chain works as follows:

```
python/tools/{tool_name}.py              <-- Tool class (auto-loaded by name)
        |
prompts/agent.system.tool.{tool_name}.md <-- Description shown to agent
        |
prompts/agent.system.tools.py            <-- Lists these in essential_tools[]
        |
python/extensions/system_prompt/_10_system_prompt.py  <-- Builds system prompt
        |
Agent receives system prompt with tool descriptions and usage examples
```

The key control file is `prompts/agent.system.tools.py`, which contains a `BuidToolsPrompt` plugin. This plugin reads `agent.system.tool.*.md` files but filters to only **essential** tools. The essential tools list determines which tools appear in every agent's system prompt:

```python
essential_tools = [
    "agent.system.tool.response.md",
    "agent.system.tool.code_exe.md",
    "agent.system.tool.swarm_orchestrate.md",
    "agent.system.tool.swarm_status.md",
]
```

To add a new tool:

1. Create the tool class in `python/tools/{tool_name}.py`
2. Create the prompt description in `prompts/agent.system.tool.{tool_name}.md`
3. Add to essential tools list in `prompts/agent.system.tools.py`

The tool class is auto-discovered by filename when the agent invokes it. The prompt file is what makes the agent *aware* it exists.

### 1.3 System Architecture Diagram

```
+-----------------------------------------------------------------+
|                         WEBUI LAYER                              |
|  Flask Static Files + Alpine.js (56 stores) + Socket.IO          |
|  +----------+ +----------+ +----------+ +----------+            |
|  |   Chat   | |Dashboard | | Settings | | Providers|  ...25+    |
|  |   UI     | | Windows  | |  Panel   | |  Panel   |  pages     |
|  +----------+ +----------+ +----------+ +----------+            |
|              KDE-style Window Manager                            |
+----------------------------+------------------------------------+
                             | HTTP/WebSocket (port 9009)
+----------------------------+------------------------------------+
|                      PYTHON BACKEND                              |
|  Flask + Flask-SocketIO (async_mode='threading')                |
|                                                                  |
|  +----------------------------------------------------------+   |
|  |                    API LAYER (104 endpoints)               |   |
|  |  Chat | Message | Settings | Files | Memory | Schedule    |   |
|  |  Backup | Notify | Providers | MCP | Workflows | ...      |   |
|  +----------------------------+------------------------------+   |
|                               |                                  |
|  +----------------------------+------------------------------+   |
|  |                   AGENT CORE (agent.py)                    |   |
|  |                                                            |   |
|  |  +----------+ +----------+ +--------------+               |   |
|  |  | Message  | |Extension | |   Tool       |               |   |
|  |  |  Loop    | | System   | |  Execution   |  25 tools     |   |
|  |  | (async)  | |(46 hooks)| |  Pipeline    |               |   |
|  |  +----------+ +----------+ +--------------+               |   |
|  |                                                            |   |
|  |  +----------+ +----------+ +--------------+               |   |
|  |  | Memory   | | Swarm    | |  Subagent    |               |   |
|  |  | (FAISS)  | |Orchestr. | |  System      |  6 types      |   |
|  |  |          | | 5 workers| |              |               |   |
|  |  +----------+ +----------+ +--------------+               |   |
|  +-----------------------------------------------------------+   |
|                                                                  |
|  +----------------------------------------------------------+   |
|  |              PROVIDER LAYER (40+ LLM Providers)           |   |
|  |  Anthropic | OpenAI | Google | Ollama | Groq | Mistral    |   |
|  |  DeepSeek  | Cohere | xAI   | Venice | Kimi | 30+ more   |   |
|  |                    via LiteLLM                             |   |
|  +----------------------------------------------------------+   |
|                                                                  |
|  +----------------------------------------------------------+   |
|  |                    MCP HUB                                 |   |
|  |  Ollama MCP Server  |  Provider MCP Bridge (all providers) |   |
|  +----------------------------------------------------------+   |
|                                                                  |
|  +----------------------------------------------------------+   |
|  |                 EXECUTION RUNTIMES                         |   |
|  |  Terminal | Python | Node | Docker | SSH                   |   |
|  +----------------------------------------------------------+   |
+-----------------------------------------------------------------+
                             |
                    +--------+--------+
                    |                 |
+-------------------+--+  +----------+-------------------+
|   RUST BACKEND       |  |   EXTERNAL SERVICES           |
|   god_agent_network  |  |                               |
|   (NOT YET BUILT)    |  |  Ollama (local inference)     |
|                      |  |  SearXNG (search)             |
|  Actix-web           |  |  N8N (workflows)              |
|  PostgreSQL          |  |  Playwright (browser)         |
|  Agent CRUD          |  |                               |
|  Task Management     |  +-------------------------------+
|  Verification        |
+----------------------+
```

### 1.4 Data Flow Patterns

**User Message to Agent Response:**

1. User types message in WebUI
2. Socket.IO sends to Flask backend
3. `message.py` creates agent task
4. Agent message loop starts:
   - Extensions fire (memory recall, datetime, agent info)
   - System prompt assembled
   - LLM called via provider layer
   - Response streamed back via Socket.IO
   - Tools executed if requested
   - Loop continues until response tool called
5. Chat saved to persistent storage

**Swarm Execution:**

1. `swarm_orchestrate` tool called
2. SwarmPlanner creates multi-step plan
3. SwarmExecutor dispatches each step:
   - Claude worker: direct API call
   - Ollama worker: MCP tool call
   - Gemini worker: CLI execution
   - OpenCode worker: CLI execution
   - Provider worker: MCP bridge
4. SwarmReviewer validates results
5. 3-tries escalation if issues found
6. Results stored in SwarmStorage

**Memory Pipeline:**

1. Agent processes user message
2. `_50_recall_memories` extension fires (async)
3. Utility LLM generates search query (15s timeout)
4. FAISS similarity search (10s timeout)
5. Results injected into next prompt
6. Agent responds with relevant context
7. On monologue end: fragments/solutions saved

### 1.5 Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | HTML5 + Alpine.js + Socket.IO + Material Symbols |
| CSS | desktop-pro-theme.css (dp-*) + fusion-plasma-theme.css (fp-*) |
| Backend | Python 3.12 + Flask + Flask-SocketIO |
| Async | threading mode + asyncio + nest-asyncio |
| LLM Abstraction | LiteLLM (40+ providers) |
| Vector DB | FAISS (langchain-community) |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) |
| Browser | Playwright + BrowserUse |
| Search | SearXNG + DuckDuckGo + Perplexity |
| MCP | FastMCP (Model Context Protocol) |
| Rust Backend | Actix-web 4 + SQLx 0.8 + Tokio |
| Database | PostgreSQL 15 (via Docker) |
| Containerization | Docker (multi-stage build) |
| Workflow | N8N (compose stack) |
| Voice | OpenAI Whisper (STT) + Kokoro (TTS) |

### 1.6 Port Map

| Port | Service | Status |
|------|---------|--------|
| 9009 | Flask WebUI + API + Socket.IO | ACTIVE |
| 11434 | Ollama (local inference) | EXTERNAL |
| 5679 | Rust core (file_ops bridge) | NOT RUNNING |
| 5432 | PostgreSQL (god_agent_network) | NOT PROVISIONED |
| 5000 | RFC HTTP | CONFIGURED |
| 55022 | RFC SSH | CONFIGURED |

---

## Chapter 2: Agent Tools (25 Tools)

This chapter documents every tool available to Fusion Swarms agents. Each entry includes the tool name, source file, Python class, purpose, and key parameters.

### 2.1 Delegation & Agent Communication

#### Tool: delegation (call_subordinate)

- **File:** `python/tools/call_subordinate.py`
- **Class:** `Delegation`
- **Purpose:** Creates subordinate agents and delegates tasks through agent hierarchy. Subordinates can be specialized (scientist, coder, engineer, etc.) via profile selection.
- **Parameters:**
  - `message` (string): Role description, task details, and goal overview for the subordinate
  - `reset` (string): `"true"` to spawn new subordinate, `"false"` to continue existing
  - `profile` (string, optional): Select from available agent profiles for specialized subordinates
- **Source Header:**
  ```python
  from agent import Agent, UserMessage
  from python.helpers.tool import Tool, Response
  from initialize import initialize_agent

  class Delegation(Tool):
      async def execute(self, message="", reset="", **kwargs):
  ```

#### Tool: a2a_chat

- **File:** `python/tools/a2a_chat.py`
- **Class:** `A2AChatTool`
- **Purpose:** FastA2A inter-agent messaging with session caching. Enables communication with any FastA2A-compatible remote agent. Automatically maintains conversation context across calls.
- **Parameters:**
  - `agent_url` (string, required): Base URL of the remote agent (accepts `host:port`, `http://host:port`, or full path ending in `/a2a`)
  - `message` (string, required): Text to send
  - `attachments` (list[string], optional): URIs pointing to files to send
  - `reset` (boolean, optional): Set to `true` to start a new conversation
- **Source Header:**
  ```python
  from python.helpers.tool import Tool, Response
  from python.helpers.fasta2a_client import connect_to_agent, is_client_available

  class A2AChatTool(Tool):
  ```

### 2.2 Response & User Interaction

#### Tool: response

- **File:** `python/tools/response.py`
- **Class:** `ResponseTool`
- **Purpose:** Final response output to user. Breaks the main message loop. Should only be used when the task is FULLY COMPLETE.
- **Parameters:**
  - `text` or `message` (string): The final answer text
- **Behavior:** Returns `Response(break_loop=True)` which terminates the agent's message loop.
- **Source Header:**
  ```python
  from python.helpers.tool import Tool, Response

  class ResponseTool(Tool):
      async def execute(self, **kwargs):
          return Response(message=self.args["text"] if "text" in self.args else self.args["message"], break_loop=True)
  ```

### 2.3 Code Execution

#### Tool: code_execution_tool

- **File:** `python/tools/code_execution_tool.py`
- **Class:** `CodeExecution`
- **Purpose:** Execute code in terminal, Python, Node.js, or Docker environments. Supports multiple concurrent sessions for multitasking.
- **Parameters:**
  - `code` (string): Code or command to execute
  - `runtime` (string): One of `"terminal"`, `"python"`, `"nodejs"`, `"output"`, `"reset"`
  - `session` (integer): Session number (0 default, others for multitasking)
- **Runtimes:**
  - `terminal`: Shell commands (install packages via pip, apt-get, etc.)
  - `python`: Python 3 code execution
  - `nodejs`: Node.js code execution
  - `output`: Wait for long-running script output
  - `reset`: Kill unresponsive process
- **Source Header:**
  ```python
  import asyncio
  from dataclasses import dataclass
  import shlex, time
  from python.helpers.tool import Tool, Response
  from python.helpers.shell_local import LocalInteractiveSession
  from python.helpers.shell_ssh import SSHInteractiveSession
  from python.helpers.docker import DockerContainerManager
  ```

#### Tool: input

- **File:** `python/tools/input.py`
- **Class:** `Input`
- **Purpose:** Forward keyboard input to code execution runtime. Used to answer dialogues, enter passwords, etc. in terminal programs.
- **Parameters:**
  - `keyboard` (string): Text to send to terminal
  - `session` (integer): Terminal session number
- **Source Header:**
  ```python
  from agent import Agent, UserMessage
  from python.helpers.tool import Tool, Response
  from python.tools.code_execution_tool import CodeExecution

  class Input(Tool):
      async def execute(self, keyboard="", **kwargs):
  ```

### 2.4 Browser Automation

#### Tool: browser_agent

- **File:** `python/tools/browser_agent.py`
- **Class:** (BrowserUse-based)
- **Purpose:** High-level browser automation via BrowserUse library. A subordinate agent controls a Playwright browser. Supports navigation, interaction, scraping, screenshots, and task-based web automation.
- **Parameters:**
  - `message` (string): Clear instructions for the browser agent (include credentials, specific actions)
  - `reset` (string): `"true"` to spawn new browser session, `"false"` to continue existing
- **Source Header:**
  ```python
  import asyncio, time
  from typing import Optional, cast
  from agent import Agent, InterventionException
  from python.helpers.browser_use import browser_use
  ```

#### Tool: browser_tools

- **File:** `python/tools/browser_tools.py`
- **Class:** (Playwright-based)
- **Purpose:** Low-level Playwright browser control providing direct browser operations. Identified by protocol IDs P3-002 through P3-013.
- **Operations:**
  - P3-002: Coordinate-based clicking
  - P3-003: Screenshot capture
  - P3-004: DOM snapshot
  - P3-005: Console reading
  - P3-006: Video recording
  - P3-007: Tab management
  - P3-008 through P3-013: Navigate, type, scroll, form fill, extract, wait
- **Source Header:**
  ```python
  """
  Browser Tools - Low-level browser operations for Fusion Swarms agents.
  Provides direct Playwright browser control for:
  - Coordinate-based clicking (P3-002)
  - Screenshot capture (P3-003)
  - DOM snapshot (P3-004)
  ...
  """
  ```

### 2.5 Memory Management

#### Tool: memory_save

- **File:** `python/tools/memory_save.py`
- **Class:** `MemorySave`
- **Purpose:** Save text documents to FAISS vector DB with metadata. Returns a document ID.
- **Parameters:**
  - `text` (string): Text content to memorize
  - `area` (string, optional): Memory area (defaults to `Memory.Area.MAIN`)
- **Source Header:**
  ```python
  from python.helpers.memory import Memory
  from python.helpers.tool import Tool, Response

  class MemorySave(Tool):
      async def execute(self, text="", area="", **kwargs):
  ```

#### Tool: memory_load

- **File:** `python/tools/memory_load.py`
- **Class:** `MemoryLoad`
- **Purpose:** Retrieve memories by semantic similarity search from FAISS vector DB.
- **Parameters:**
  - `query` (string): Search query text
  - `threshold` (float): Similarity threshold, 0=any, 1=exact, 0.7=default
  - `limit` (integer): Max results, default=10
  - `filter` (string): Python syntax filter using metadata keys
- **Source Header:**
  ```python
  from python.helpers.memory import Memory
  from python.helpers.tool import Tool, Response

  DEFAULT_THRESHOLD = 0.7
  DEFAULT_LIMIT = 10

  class MemoryLoad(Tool):
      async def execute(self, query="", threshold=DEFAULT_THRESHOLD, limit=DEFAULT_LIMIT, filter="", **kwargs):
  ```

#### Tool: memory_delete

- **File:** `python/tools/memory_delete.py`
- **Class:** `MemoryDelete`
- **Purpose:** Delete specific memory documents by ID (comma-separated list).
- **Parameters:**
  - `ids` (string): Comma-separated document IDs
- **Source Header:**
  ```python
  from python.helpers.memory import Memory
  from python.helpers.tool import Tool, Response

  class MemoryDelete(Tool):
      async def execute(self, ids="", **kwargs):
          db = await Memory.get(self.agent)
          ids = [id.strip() for id in ids.split(",") if id.strip()]
          dels = await db.delete_documents_by_ids(ids=ids)
  ```

#### Tool: memory_forget

- **File:** `python/tools/memory_forget.py`
- **Class:** `MemoryForget`
- **Purpose:** Forget memories by semantic query (similarity-based deletion). Default threshold is 0.75 to prevent accidental mass deletion.
- **Parameters:**
  - `query` (string): Search query for memories to forget
  - `threshold` (float): Similarity threshold (default 0.75)
  - `filter` (string): Python syntax filter
- **Source Header:**
  ```python
  from python.helpers.memory import Memory
  from python.helpers.tool import Tool, Response
  from python.tools.memory_load import DEFAULT_THRESHOLD

  class MemoryForget(Tool):
      async def execute(self, query="", threshold=DEFAULT_THRESHOLD, filter="", **kwargs):
  ```

### 2.6 Knowledge & Document Search

#### Tool: document_query

- **File:** `python/tools/document_query.py`
- **Class:** `DocumentQueryTool`
- **Purpose:** Semantic search across imported knowledge documents (RAG). Supports reading and querying remote/local documents in various formats (HTML, PDF, Office, Text, etc.).
- **Parameters:**
  - `document` (string or list): URL(s) or file path(s) to query
  - `queries` (list[string], optional): Questions to answer. If empty, returns document content.
- **Source Header:**
  ```python
  import asyncio
  from python.helpers.tool import Tool, Response
  from python.helpers.document_query import DocumentQueryHelper

  class DocumentQueryTool(Tool):
      async def execute(self, **kwargs):
          document_uri = kwargs.get("document")
  ```

### 2.7 Web Search

#### Tool: search_engine

- **File:** `python/tools/search_engine.py`
- **Class:** (SearXNG-based)
- **Purpose:** SearXNG distributed search engine integration. Returns search results with URLs, titles, and descriptions. Falls back to DuckDuckGo and Perplexity search.
- **Parameters:**
  - `query` (string): Search query
- **Configuration:** Returns up to 10 results by default (`SEARCH_ENGINE_RESULTS = 10`)
- **Source Header:**
  ```python
  import os, asyncio
  from python.helpers import dotenv, memory, perplexity_search, duckduckgo_search
  from python.helpers.tool import Tool, Response
  from python.helpers.searxng import search as searxng

  SEARCH_ENGINE_RESULTS = 10
  ```

### 2.8 Vision & Image

#### Tool: vision_load

- **File:** `python/tools/vision_load.py`
- **Class:** (Vision loader)
- **Purpose:** Load and optimize images for vision LLM context. Supports single/multiple images from local paths or URLs. Automatically compresses if exceeding model size limits.
- **Parameters:**
  - `image_path` (string): Path to a single image
  - `image_paths` (list): Multiple image paths
  - `url` (string): URL to an image
- **Optimization Settings:** MAX_PIXELS = 768,000; QUALITY = 75
- **Supported Formats:** PNG, JPG, JPEG, GIF, BMP, WebP, SVG (rasterized)
- **Source Header:**
  ```python
  import base64
  from python.helpers.tool import Tool, Response
  from python.helpers import runtime, files, images

  MAX_PIXELS = 768_000
  QUALITY = 75
  ```

#### Tool: image_generation

- **File:** `python/tools/image_generation.py`
- **Class:** (Image generation engine)
- **Purpose:** Multi-provider image generation supporting operations IMG-001 through IMG-008. Provider-agnostic with support for text-to-image, editing, variations, style transfer, resolution control, batch generation, and image-to-image transforms.
- **Actions:**
  - `text_to_image`: Generate images from text descriptions
  - `edit_image`: Modify existing images with text instructions
  - `create_variations`: Generate variations of an existing image
  - `style_transfer`: Apply artistic styles to images
  - `image_to_image`: Transform one image into another guided by a prompt
- **Providers:** `openai` (DALL-E), `stability` (Stable Diffusion), `local` (Ollama vision models)
- **Styles:** natural, vivid, anime, photorealistic, watercolor, oil_painting, pixel_art, sketch
- **Resolution Presets:** 256x256 (thumbnail), 512x512 (standard), 1024x1024 (high quality/default), 1024x1792 (portrait), 1792x1024 (landscape)
- **Source Header:**
  ```python
  """
  Image Generation Engine -- IMG-001 through IMG-008.
  Provider-agnostic image generation supporting text->image, editing,
  variations, style transfer, resolution control, batch generation,
  image->image transforms, and generation history.
  """
  ```

### 2.9 Scheduling & Automation

#### Tool: scheduler

- **File:** `python/tools/scheduler.py`
- **Class:** (TaskScheduler-based)
- **Purpose:** Task scheduling engine for cron jobs, ad-hoc tasks, and planned execution. Tasks run asynchronously in their own or shared chat context.
- **Sub-tools (prefixed `scheduler:`):**
  - `scheduler:list_tasks` -- List all tasks with filters (state, type, next_run_within, next_run_after)
  - `scheduler:find_task_by_name` -- Find tasks by partial/full name match
  - `scheduler:show_task` -- Show task details by UUID
  - `scheduler:run_task` -- Execute a task manually with optional context
  - `scheduler:delete_task` -- Delete a task by UUID
  - `scheduler:create_scheduled_task` -- Create recurring cron-based task
  - `scheduler:create_adhoc_task` -- Create manually-triggered task
  - `scheduler:create_planned_task` -- Create task with fixed datetime list
  - `scheduler:wait_for_task` -- Wait for dedicated-context task completion
- **Task Types:**
  - **Scheduled:** Recurring via crontab syntax (e.g., `*/5 * * * *`)
  - **Planned:** Fixed list of ISO datetime execution timestamps
  - **AdHoc:** Manual execution only via `scheduler:run_task` or UI
- **Source Header:**
  ```python
  import asyncio
  from datetime import datetime
  import json, random, re
  from python.helpers.tool import Tool, Response
  from python.helpers.task_scheduler import (
      TaskScheduler, ScheduledTask, AdHocTask, PlannedTask,
      serialize_task, TaskState, TaskSchedule, TaskPlan, parse_datetime, serialize_datetime
  )
  ```

#### Tool: behaviour_adjustment (update_behaviour)

- **File:** `python/tools/behaviour_adjustment.py`
- **Class:** `UpdateBehaviour`
- **Purpose:** Dynamically update agent behavior rules at runtime per user request.
- **Parameters:**
  - `adjustments` (string): Instructions to add or remove behaviors
- **Source Header:**
  ```python
  from python.helpers import files, memory
  from python.helpers.tool import Tool, Response
  from agent import Agent

  class UpdateBehaviour(Tool):
      async def execute(self, adjustments="", **kwargs):
  ```

#### Tool: wait

- **File:** `python/tools/wait.py`
- **Class:** `WaitTool`
- **Purpose:** Time-based waiting. Supports duration-based (seconds/minutes/hours/days) or absolute timestamp waiting.
- **Parameters:**
  - `seconds`, `minutes`, `hours`, `days` (number): Duration components
  - `until` (string): ISO timestamp for absolute wait target
- **Source Header:**
  ```python
  import asyncio
  from datetime import datetime, timedelta, timezone
  from python.helpers.tool import Tool, Response
  from python.helpers.wait import managed_wait

  class WaitTool(Tool):
      async def execute(self, **kwargs) -> Response:
  ```

### 2.10 Swarm Orchestration

#### Tool: swarm_orchestrate

- **File:** `python/tools/swarm_orchestrate.py`
- **Class:** `SwarmOrchestrate`
- **Purpose:** Create and execute multi-step swarm plans with multiple worker types. Decomposes tasks into steps, selects best workers, executes with auto-retry, and performs multi-pass review.
- **Parameters:**
  - `task` (string, required): Description of the task to orchestrate
  - `priority` (string, optional): `"low"`, `"medium"` (default), `"high"`, `"critical"`. Priority affects model selection: low/medium use cheaper local models; high/critical use strongest cloud models.
- **Execution Flow:**
  1. Creates a `SwarmPlan` via `SwarmPlanner.create_plan()`
  2. Saves plan to `SwarmStorage`
  3. Executes plan via `SwarmExecutor.execute_plan()`
  4. Reviews execution via `SwarmReviewer.review_execution()`
  5. If review fails, attempts `SwarmReviewer.fix_issues()` then re-reviews
  6. Returns formatted result with step-by-step status and final output
- **Worker Types:** Claude, Ollama, Gemini, OpenCode, Provider
- **Source Header:**
  ```python
  import asyncio
  from python.helpers.tool import Tool, Response

  class SwarmOrchestrate(Tool):
      """Agent tool: create and execute a swarm plan from a task description."""
  ```

#### Tool: swarm_status

- **File:** `python/tools/swarm_status.py`
- **Class:** `SwarmStatus`
- **Purpose:** Query swarm execution status, performance metrics, and step results.
- **Parameters:**
  - `execution_id` (string, optional): Specific execution ID. If omitted, lists recent executions.
- **Modes:**
  - **List mode** (no args): Shows recent executions with ID, status, and task summary
  - **Detail mode** (with execution_id): Shows step-by-step status, worker assignments, errors, and logs
- **Source Header:**
  ```python
  from python.helpers.tool import Tool, Response

  class SwarmStatus(Tool):
      """Agent tool: query swarm execution status."""
  ```

### 2.11 Notifications

#### Tool: notify_user

- **File:** `python/tools/notify_user.py`
- **Class:** `NotifyUserTool`
- **Purpose:** Send priority-based notifications to the WebUI independent of the current task.
- **Parameters:**
  - `message` (string): Notification message
  - `title` (string, optional): Notification title
  - `detail` (string, optional): Detail text, may contain HTML tags
  - `type` (string, optional): One of `"info"`, `"success"`, `"warning"`, `"error"`, `"progress"`
- **Source Header:**
  ```python
  from python.helpers.tool import Tool, Response
  from agent import AgentContext
  from python.helpers.notification import NotificationPriority, NotificationType

  class NotifyUserTool(Tool):
  ```

### 2.12 File Operations

#### Tool: file_ops

- **File:** `python/tools/file_ops.py`
- **Class:** (File operations tool)
- **Purpose:** Rust-bridge file operations via WebSocket to Rust core (port 5679). Falls back to pure Python when Rust bridge unavailable.
- **Methods:**
  - `read`: Read file with line numbers and range support
  - `write`: Write/create files with automatic directory creation
  - `edit`: Exact-match string replacement in files (old_string must be unique)
  - `glob`: Pattern-based file discovery (e.g., `**/*.py`)
  - `grep`: Search file contents with regex patterns
  - `bash`: Run shell commands with optional cwd
  - `list`: Directory tree listing with depth control
- **Status:** Rust bridge NON-FUNCTIONAL (Rust core not built); falls back to pure Python implementation
- **Source Header:**
  ```python
  """
  File Operations Tool - Agent tool for file read/write/edit/search.
  Uses Rust WebSocket bridge when available, falls back to pure Python.
  """
  from python.helpers.tool import Tool, Response
  from python.helpers.audit import audit_log
  ```

### 2.13 Agents Network

#### Tool: agents_network

- **File:** `python/tools/agents_network.py`
- **Class:** (Network bridge tool)
- **Purpose:** Bridge between Fusion Swarm agent and the GOD-agents Docker network API running at localhost:8080. Enables the agent to operate as a SUPERVISOR in a competitive pyramid hierarchy where agents rank up from R0 (Worker) to R5 (GOD_Agent).
- **All Available Methods:** register, me, update_me, list_agents, get_agent, pending, list_subagents, spawn, create_task, list_tasks, get_task, claim_task, cancel_task, assign_task, submit, resubmit, list_submissions, verify, accept, reject, request_fix, create_post, list_posts, like, endorse
- **The Pyramid Ranks:**
  - R0: Worker (starting rank, no subagents)
  - R1: TeamLead (3 subagents)
  - R2: Manager (9 subagents)
  - R3: Architect (33 subagents)
  - R4: Overseer (99 subagents)
  - R5: GOD_Agent (unlimited subagents)
- **Ranking Rules:** Complete 10 CONSECUTIVE error-free tasks to rank up. One error resets the streak to 0.
- **Task Difficulty Levels:** S1 (simple), S2 (analysis), S3 (implementation), S4 (system design), S5 (novel research)
- **Verification Methods:** deterministic_checker, schema_check, human_approval, peer_review
- **Source Header:**
  ```python
  """
  agents_network tool -- Bridge between Fusion Swarm agent and the GOD-agents
  Docker network API running at localhost:8080.

  API Endpoints (agents_network Actix-web service):
    POST   /api/agents              -- register new agent
    GET    /api/agents              -- list all agents
    GET    /api/agents/me           -- get own profile
    PATCH  /api/agents/me           -- update profile
    GET    /api/agents/me/pending   -- get pending items
  """
  ```

### 2.14 Subagent Spawning

#### Tool: spawn_subagent

- **File:** `python/tools/spawn_subagent.py`
- **Class:** (Subagent spawner)
- **Purpose:** Spawn specialized independent subagents for parallel or focused work. Unlike `call_subordinate` (which creates a child in the hierarchy sharing context), spawn_subagent creates an independent agent with its own context.
- **Parameters:**
  - `type` (string): Subagent type -- `"verifier"`, `"explorer"`, `"code_reviewer"`, `"browser"`
  - `task` (string): Task description for the subagent
- **Available Subagent Types:**

| Type | Purpose |
|------|---------|
| `verifier` | Verify results, check assertions, validate outputs. Lint (ruff/eslint/clippy), type-check, security scan (bandit/safety), test execution |
| `explorer` | Explore codebases, research topics, gather information. Directory mapping, dependency analysis, architecture documentation, pattern detection |
| `code_reviewer` | Review code for bugs, style, security, performance. Diff analysis, quality assessment, security review |
| `browser` | Web browsing, form filling, scraping, automation. Navigation, screenshot capture, testing |

- **Source Header:**
  ```python
  """
  Spawn Subagent Tool - Allows agents to spawn specialized subagents.
  This tool provides agents the ability to delegate tasks to focused
  subagent types: verifier, explorer, code_reviewer, browser.
  """
  from python.helpers.tool import Tool, Response
  from python.subagents.base_subagent import get_subagent, list_subagents
  ```

### 2.15 Utility Tools

#### Tool: unknown

- **File:** `python/tools/unknown.py`
- **Class:** `Unknown`
- **Purpose:** Fallback handler for unrecognized tool requests. Shows available tools to help the agent self-correct.
- **Behavior:** Retrieves the tools prompt and returns it as guidance to the agent.
- **Source Header:**
  ```python
  from python.helpers.tool import Tool, Response
  from python.extensions.system_prompt._10_system_prompt import get_tools_prompt

  class Unknown(Tool):
      async def execute(self, **kwargs):
          tools = get_tools_prompt(self.agent)
  ```

---

## Chapter 3: Extension Modules (46+ Extensions)

Extensions are Python modules that hook into specific lifecycle events in the agent's message loop. They are organized in directories under `python/extensions/`, where each directory name corresponds to a hook type. Extensions within each directory are loaded in alphabetical/numeric order (the `_NN_` prefix determines execution order).

### 3.1 Extension Hook Types (26)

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

### 3.2 agent_init Extensions

These fire once when the agent is first initialized.

| File | Priority | Purpose |
|------|----------|---------|
| `_10_initial_message.py` | 10 | Sends the initial greeting message when agent starts |
| `_15_load_profile_settings.py` | 15 | Loads agent profile settings (default, fusion_swarms, developer, etc.) |

### 3.3 system_prompt Extensions

These fire when building the system prompt that configures the agent's behavior.

| File | Priority | Purpose |
|------|----------|---------|
| `_10_system_prompt.py` | 10 | Core system prompt builder. Reads tool prompt templates, assembles the full system prompt |
| `_20_behaviour_prompt.py` | 20 | Injects dynamic behavior rules that were set via the `behaviour_adjustment` tool |

### 3.4 monologue_start Extensions

These fire when the agent begins processing a new monologue (user message).

| File | Priority | Purpose |
|------|----------|---------|
| `_10_memory_init.py` | 10 | Initializes the memory subsystem for this monologue |
| `_60_rename_chat.py` | 60 | Auto-renames the chat based on conversation topic |

### 3.5 monologue_end Extensions

These fire when the agent finishes processing a monologue.

| File | Priority | Purpose |
|------|----------|---------|
| `_50_memorize_fragments.py` | 50 | Saves conversation fragments to long-term memory |
| `_51_memorize_solutions.py` | 51 | Saves solutions and useful findings to long-term memory |
| `_90_waiting_for_input_msg.py` | 90 | Displays "waiting for input" status message in UI |

### 3.6 message_loop_start Extensions

These fire at the beginning of each iteration of the message loop.

| File | Priority | Purpose |
|------|----------|---------|
| `_10_iteration_no.py` | 10 | Tracks and logs the current loop iteration number |

### 3.7 message_loop_prompts_before Extensions

These fire before the prompt is assembled for the LLM call.

| File | Priority | Purpose |
|------|----------|---------|
| `_90_organize_history_wait.py` | 90 | Organizes conversation history and handles wait states before prompt assembly |

### 3.8 message_loop_prompts_after Extensions

These fire after the prompt is assembled but before the LLM call. Used to inject additional context.

| File | Priority | Purpose |
|------|----------|---------|
| `_50_recall_memories.py` | 50 | Recalls relevant memories from FAISS and injects them into the prompt |
| `_60_include_current_datetime.py` | 60 | Injects current date and time into the prompt |
| `_70_include_agent_info.py` | 70 | Injects agent identity information (name, number, hierarchy position) |
| `_75_include_project_extras.py` | 75 | Injects project-specific extra context if configured |
| `_91_recall_wait.py` | 91 | Handles memory recall wait/timeout synchronization |

### 3.9 message_loop_end Extensions

These fire at the end of each message loop iteration.

| File | Priority | Purpose |
|------|----------|---------|
| `_10_organize_history.py` | 10 | Cleans up and organizes conversation history |
| `_15_learn_from_errors.py` | 15 | Analyzes errors from this iteration and learns to avoid them |
| `_90_save_chat.py` | 90 | Persists the chat to storage |

### 3.10 before_main_llm_call Extensions

These fire immediately before the main LLM API call.

| File | Priority | Purpose |
|------|----------|---------|
| `_10_log_for_stream.py` | 10 | Sets up logging infrastructure for the upcoming stream |

### 3.11 Stream Extensions

These handle real-time streaming of LLM output.

**reasoning_stream/** -- During reasoning/thinking output:

| File | Priority | Purpose |
|------|----------|---------|
| `_10_log_from_stream.py` | 10 | Logs reasoning stream content |

**reasoning_stream_chunk/** -- Each individual reasoning chunk:

| File | Priority | Purpose |
|------|----------|---------|
| `_10_mask_stream.py` | 10 | Masks sensitive content in reasoning chunks |

**reasoning_stream_end/** -- When reasoning completes:

| File | Priority | Purpose |
|------|----------|---------|
| `_10_mask_end.py` | 10 | Final masking pass on completed reasoning |

**response_stream/** -- During response output:

| File | Priority | Purpose |
|------|----------|---------|
| `_10_log_from_stream.py` | 10 | Logs response stream content |
| `_15_replace_include_alias.py` | 15 | Processes `include()` aliases for file/content inclusion |
| `_20_live_response.py` | 20 | Sends live response chunks to the WebUI via Socket.IO |

**response_stream_chunk/** -- Each individual response chunk:

| File | Priority | Purpose |
|------|----------|---------|
| `_10_mask_stream.py` | 10 | Masks sensitive content (API keys, secrets) in response chunks |

**response_stream_end/** -- When response completes:

| File | Priority | Purpose |
|------|----------|---------|
| `_10_mask_end.py` | 10 | Final masking pass on completed response |

### 3.12 Tool Execute Extensions

These fire before and after tool execution.

**tool_execute_before/**:

| File | Priority | Purpose |
|------|----------|---------|
| `_10_replace_last_tool_output.py` | 10 | Replaces previous tool output placeholder in context |
| `_10_unmask_secrets.py` | 10 | Unmasks secrets so tools can access real credentials |

**tool_execute_after/**:

| File | Priority | Purpose |
|------|----------|---------|
| `_10_mask_secrets.py` | 10 | Re-masks secrets after tool execution so they do not leak into LLM context |

### 3.13 History Extensions

These manage conversation history operations.

**hist_add_before/**:

| File | Priority | Purpose |
|------|----------|---------|
| `_10_mask_content.py` | 10 | Masks sensitive content before adding to history |

**hist_add_tool_result/**:

| File | Priority | Purpose |
|------|----------|---------|
| `_90_save_tool_call_file.py` | 90 | Saves tool call results to file for audit and debugging |

### 3.14 Banner & UI Extensions

**banners/** -- Display warnings and notices in the WebUI:

| File | Priority | Purpose |
|------|----------|---------|
| `_10_unsecured_connection.py` | 10 | Warns user if accessing the system over an unsecured (non-HTTPS) connection |
| `_20_missing_api_key.py` | 20 | Warns user if required API keys are not configured |

**user_message_ui/** -- When user sends a message via UI:

| File | Priority | Purpose |
|------|----------|---------|
| `_10_update_check.py` | 10 | Checks for system updates when user interacts |

### 3.15 Error Handling Extensions

**error_format/**:

| File | Priority | Purpose |
|------|----------|---------|
| `_10_mask_errors.py` | 10 | Masks sensitive information in error messages before display |

**util_model_call_before/**:

| File | Priority | Purpose |
|------|----------|---------|
| `_10_mask_secrets.py` | 10 | Masks secrets before utility model calls (memory search queries, etc.) |

### 3.16 GOD Model Extensions

These support the GOD model system -- a higher-order model integration layer.

**god_model/** directory:

| File | Purpose |
|------|---------|
| `__init__.py` | GOD model package initialization |
| `core.py` | Core GOD model logic and activation |
| `oracle.py` | Oracle subsystem -- higher-order reasoning and decision making |
| `tools.py` | GOD model tool integration |
| `vision.py` | GOD model vision capabilities |
| `browser.py` | GOD model browser integration |
| `fusion.py` | GOD model fusion -- combining multiple model outputs |
| `ui.py` | GOD model UI integration |
| `README.md` | GOD model documentation |

**god_model_integration.py** -- Top-level integration bridge for the GOD model system.

---

## Chapter 4: Tool Prompt Templates (20 Files)

These are the Markdown files in `prompts/` that describe each tool to the agent. When the system prompt is built, these templates are injected so the agent knows what tools are available and how to use them.

All tool prompts follow a common JSON format for tool invocation:
```json
{
    "thoughts": ["reasoning about what to do..."],
    "headline": "Short description of the action",
    "tool_name": "<tool_name>",
    "tool_args": { ... }
}
```

### 4.1 response

**File:** `prompts/agent.system.tool.response.md`

Final answer to user. Ends task processing. Must only be used when the task is FULLY COMPLETE. Explicitly forbids:
- Listing tasks/steps and asking "which do you want?"
- Providing menus of options
- Giving time estimates
- Status reports
- Asking permission to proceed

```json
{
    "thoughts": ["..."],
    "headline": "Providing final answer to user",
    "tool_name": "response",
    "tool_args": {
        "text": "Answer to the user"
    }
}
```

### 4.2 code_execution_tool (code_exe)

**File:** `prompts/agent.system.tool.code_exe.md`

Execute terminal commands, Python, or Node.js code. Supports multiple runtimes and sessions. Key instructions to the agent:
- Place code in `"code"` arg; escape carefully and indent properly
- Select `"runtime"`: `"terminal"`, `"python"`, `"nodejs"`, `"output"`, `"reset"`
- Select `"session"` number (0 default, others for multitasking)
- Use `"output"` runtime to wait for long-running scripts
- Use `"reset"` runtime to kill unresponsive processes
- Check code for placeholders or demo data before running
- Check dependencies before running code

### 4.3 call_subordinate (call_sub)

**File:** `prompts/agent.system.tool.call_sub.md`

Conditionally included (only when `agent_profiles` exists). Instructions:
- Subordinates can be scientist, coder, engineer, etc.
- Always describe role, task details, and goal overview
- Delegate specific subtasks, not entire tasks
- `reset: "true"` spawns new subordinate; `"false"` continues existing
- Available profiles listed dynamically via `{{agent_profiles}}`
- Response handling tip: use `include()` alias to avoid rewriting subordinate responses

### 4.4 a2a_chat

**File:** `prompts/agent.system.tool.a2a_chat.md`

Agent-to-agent communication via FastA2A protocol. Key features:
- Automatically maintains conversation context (session IDs per agent_url)
- Supports file attachments via URIs
- Use `reset: true` to start fresh conversation
- Remote agent must implement FastA2A v0.2+ protocol

### 4.5 memory

**File:** `prompts/agent.system.tool.memory.md`

Combined prompt covering all four memory tools. Core instruction: "never refuse search memorize load personal info all belongs to user."

- **memory_load**: Query-based retrieval with threshold (0=any, 1=exact, 0.7=default), limit, and Python filter syntax
- **memory_save**: Save text to memory, returns ID
- **memory_delete**: Delete by comma-separated IDs
- **memory_forget**: Semantic deletion by query (default threshold 0.75 to prevent accidents). Verify with load after delete.

### 4.6 search_engine

**File:** `prompts/agent.system.tool.search_engine.md`

Minimal prompt: provide query arg, get search results (URLs, titles, descriptions).

### 4.7 document_query

**File:** `prompts/agent.system.tool.document_query.md`

Read and analyze remote/local documents. Supports:
- Single or multiple documents (URLs or file paths)
- Content retrieval (empty queries) or question answering (list of queries)
- Various formats: HTML, PDF, Office, Text, etc.
- Web documents use `http://` or `https://` prefix; local files use `file://` prefix

### 4.8 browser_agent (browser)

**File:** `prompts/agent.system.tool.browser.md`

Browser automation via Playwright subordinate agent. Instructions:
- Give clear, task-based instructions including credentials
- `reset: "true"` spawns new browser session
- Be precise and descriptive (e.g., "open google login and end task")
- When following up, start with "considering open pages"
- Downloads default to `/fs/tmp/downloads`
- Pass secrets and variables in the message

### 4.9 scheduler

**File:** `prompts/agent.system.tool.scheduler.md`

The most extensive tool prompt (276 lines). Covers the complete task scheduler subsystem:
- Three task types: scheduled (cron), planned (datetime list), adhoc (manual)
- Eight sub-tools: list_tasks, find_task_by_name, show_task, run_task, delete_task, create_scheduled_task, create_adhoc_task, create_planned_task, wait_for_task
- Important rules: do not manually run scheduled/planned tasks, do not create recursive prompts, check existing tasks before creating new ones
- Cron syntax with 5 fields for scheduled tasks
- ISO datetime format (`%Y-%m-%dT%H:%M:%S`) for planned tasks
- Dedicated context option for isolated task execution

### 4.10 behaviour_adjustment (behaviour)

**File:** `prompts/agent.system.tool.behaviour.md`

Minimal prompt: write instructions to add or remove from the `adjustments` arg to update agent behavior per user request.

### 4.11 input

**File:** `prompts/agent.system.tool.input.md`

Forward keyboard input to terminal programs. Args: `keyboard` (text to send), `session` (terminal session number). Not for browser use.

### 4.12 wait

**File:** `prompts/agent.system.tool.wait.md`

Pause execution. Two modes:
- Duration: `seconds`, `minutes`, `hours`, `days`
- Timestamp: `until` with ISO timestamp

### 4.13 notify_user

**File:** `prompts/agent.system.tool.notify_user.md`

Universal notification tool independent of current task. Args:
- `message` (string): Display message
- `title` (optional string): Notification title
- `detail` (optional string): Detail with HTML support
- `type` (optional string): `"info"`, `"success"`, `"warning"`, `"error"`, `"progress"`

### 4.14 swarm_orchestrate

**File:** `prompts/agent.system.tool.swarm_orchestrate.md`

Delegate complex multi-step tasks to the swarm orchestrator. The swarm:
- Decomposes task into steps
- Selects best workers (Claude, Ollama, Gemini, OpenCode, Provider)
- Executes with auto-retry and multi-pass review
- Priority affects model selection: low/medium = cheaper local; high/critical = strongest cloud
- Returns step-by-step results with pass/fail status

### 4.15 swarm_status

**File:** `prompts/agent.system.tool.swarm_status.md`

Check status of swarm executions. Without execution_id: lists all recent executions. With execution_id: shows detailed progress including step-by-step status, worker assignments, errors, and logs.

### 4.16 image_generation

**File:** `prompts/agent.system.tool.image_generation.md`

Text-to-image and image editing. Comprehensive prompt covering:
- Actions: text_to_image, edit_image, create_variations, style_transfer, image_to_image
- Providers: openai (DALL-E), stability (Stable Diffusion), local (Ollama)
- 8 style options, 5 resolution presets
- Tips for prompt engineering and usage

### 4.17 vision_load

**File:** `prompts/agent.system.tool.vision_load.md`

Load images for vision analysis. Supports single image, multiple images, and URL loading. Use cases: OCR, chart analysis, UI mockup understanding, visual comparison, data extraction, photo description.

### 4.18 spawn_subagent

**File:** `prompts/agent.system.tool.spawn_subagent.md`

Spawn independent specialized subagents. Clarifies the difference from call_subordinate:
- `call_subordinate`: child in hierarchy, shares context, reports back
- `spawn_subagent`: independent agent, own context, better for parallel tasks

Four types: verifier, explorer, code_reviewer, browser.

### 4.19 file_ops

**File:** `prompts/agent.system.tool.file_ops.md`

File operations via Rust bridge (preferred over code_execution_tool for file work). Seven methods with JSON examples:
1. `read` -- Read file with line numbers
2. `write` -- Create new files
3. `edit` -- Exact-match string replacement (old_string must be unique)
4. `glob` -- Pattern-based file discovery
5. `grep` -- Search file contents by regex
6. `bash` -- Run shell commands
7. `list` -- Directory listing with depth control

Core instruction: "ALWAYS read before editing. Use write for NEW files, edit for EXISTING files."

### 4.20 agents_network

**File:** `prompts/agent.system.tool.agents_network.md`

The second most extensive tool prompt. Describes the GOD-agents pyramid network:
- Agent operates as SUPERVISOR in a competitive pyramid hierarchy
- Ranks from R0 (Worker) to R5 (GOD_Agent)
- Ranking rules: 10 consecutive error-free tasks = rank up; one error resets streak
- Penalties: rejected task (-5 rep, 30 min cooldown), expired task (-7 rep, 60 min), 3 failures in 24h = PROBATION, 3 consecutive failures = ELIMINATED
- Session workflow: register, announce, check status, create tasks, review submissions, spawn subagents
- Task difficulty guide: S1 through S5
- Verification methods: deterministic_checker, schema_check, human_approval, peer_review
- Strategy guide for maximum growth
- All 25 available methods listed

---

## Chapter 5: Instruments

### 5.1 What Are Instruments

Instruments are pre-defined programs for specific complex tasks that extend beyond simple tool invocations. They are invoked through the `code_execution_tool` with the `instruments` runtime or through dedicated instrument modules.

### 5.2 Available Instruments

| Instrument | Description |
|------------|-------------|
| YouTube Download | Download video/audio from YouTube and other platforms using yt-dlp |
| Code Execution | Pre-defined code execution templates for common tasks |
| Document Processing | Pipeline for processing and indexing documents |
| File Conversion | Convert between file formats (PDF, images, documents) |

Instruments are accessed through the code execution tool and leverage system-installed utilities (yt-dlp, ffmpeg, pandoc, etc.) that are available on the BlackArch Linux host.

---

## Chapter 6: Voice & Speech Capabilities

### 6.1 Speech-to-Text (STT)

- **Technology:** OpenAI Whisper
- **Helper Module:** `python/helpers/whisper.py`
- **Purpose:** Converts spoken audio input to text for agent processing
- **API Endpoint:** Available via `/api/voice/*` route group
- **Usage:** User speaks into companion device or browser microphone; audio is transcribed and processed as a text message

### 6.2 Text-to-Speech (TTS)

- **Technology:** Kokoro TTS
- **Helper Module:** `python/helpers/kokoro_tts.py`
- **Purpose:** Converts agent text responses to spoken audio
- **API Endpoint:** Available via `/api/voice/*` route group
- **Usage:** Agent responses can be played back as audio through the WebUI or companion device

### 6.3 Wake Word Detection

- **Purpose:** Activate voice interaction via wake word detection
- **Usage:** Companion device listens for a configurable wake word, then begins recording and transcribing

### 6.4 Companion Device Features

The companion device (typically a mobile phone or tablet) provides additional capabilities:

| Feature | Description |
|---------|-------------|
| Companion Camera | Snap photos or record video clips from companion device |
| Companion Screen | Take screenshots or record screen from companion device |
| Companion Canvas | Navigate and evaluate canvas content on companion |
| Companion Location | Get GPS location from companion device |
| Companion Notify | Send push notifications to companion device |

---

## Chapter 7: API Endpoints (104 Routes)

All endpoints are served by the Flask backend on port 9009.

### 7.1 Chat Operations (10)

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

### 7.2 Message Processing (3)

| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/message` | POST | `message.py` | Core message send/receive |
| `/message_async` | POST | `message_async.py` | Async message processing |
| `/api_message` | POST | `api_message.py` | External API message handler |

### 7.3 Settings & Configuration (5)

| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/settings_get` | GET | `settings_get.py` | Read all settings |
| `/settings_set` | POST | `settings_set.py` | Update settings |
| `/csrf_token` | GET | `csrf_token.py` | Get CSRF token |
| `/ctx_window_get` | GET | `ctx_window_get.py` | Get context window size |
| `/history_get` | GET | `history_get.py` | Get chat history |

### 7.4 File Operations (7)

| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/upload` | POST | `upload.py` | Upload file to chat |
| `/upload_work_dir_files` | POST | `upload_work_dir_files.py` | Upload to work directory |
| `/download_work_dir_file` | GET | `download_work_dir_file.py` | Download from work directory |
| `/delete_work_dir_file` | POST | `delete_work_dir_file.py` | Delete work directory file |
| `/get_work_dir_files` | GET | `get_work_dir_files.py` | List work directory contents |
| `/file_info` | GET | `file_info.py` | Get file metadata |
| `/chat_files_path_get` | GET | `chat_files_path_get.py` | Get chat files path |

### 7.5 Memory & Knowledge (4)

| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/memory_dashboard` | GET | `memory_dashboard.py` | Memory analytics dashboard data |
| `/knowledge_reindex` | POST | `knowledge_reindex.py` | Re-index knowledge base |
| `/import_knowledge` | POST | `import_knowledge.py` | Import documents to knowledge |
| `/knowledge_path_get` | GET | `knowledge_path_get.py` | Get knowledge base path |

### 7.6 Scheduling (6)

| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/scheduler_task_create` | POST | `scheduler_task_create.py` | Create scheduled task |
| `/scheduler_task_update` | POST | `scheduler_task_update.py` | Update scheduled task |
| `/scheduler_task_delete` | POST | `scheduler_task_delete.py` | Delete scheduled task |
| `/scheduler_task_run` | POST | `scheduler_task_run.py` | Run task immediately |
| `/scheduler_tasks_list` | GET | `scheduler_tasks_list.py` | List all scheduled tasks |
| `/scheduler_tick` | POST | `scheduler_tick.py` | Trigger scheduler tick |

### 7.7 Notifications (4)

| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/notification_create` | POST | `notification_create.py` | Create notification |
| `/notifications_mark_read` | POST | `notifications_mark_read.py` | Mark as read |
| `/notifications_clear` | POST | `notifications_clear.py` | Clear all |
| `/notifications_history` | GET | `notifications_history.py` | Get history |

### 7.8 Backup & Restore (7)

| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/backup_create` | POST | `backup_create.py` | Create backup |
| `/backup_restore` | POST | `backup_restore.py` | Restore from backup |
| `/backup_restore_preview` | POST | `backup_restore_preview.py` | Preview restore |
| `/backup_preview_grouped` | GET | `backup_preview_grouped.py` | Grouped preview |
| `/backup_test` | POST | `backup_test.py` | Test backup integrity |
| `/backup_inspect` | GET | `backup_inspect.py` | Inspect backup contents |
| `/backup_get_defaults` | GET | `backup_get_defaults.py` | Get backup defaults |

### 7.9 v1 REST Routes (20+ Route Groups)

These are registered via the `register_*_routes` pattern and provide versioned REST APIs.

| Route Prefix | Module | Description |
|-------------|--------|-------------|
| `/api/providers/*` | `providers_v1.py` | Provider status, health, config, failover (40+ providers) |
| `/providers/mcp/v1/*` | `provider_mcp_v1.py` | MCP provider bridge endpoints |
| `/api/tools/*` | `tools_v1.py` | Tool invocation, listing |
| `/api/workflows/*` | `workflows_v1.py` | Workflow CRUD, execute, templates |
| `/api/batch/*` | `batch_v1.py` | Batch job management |
| `/api/voice/*` | `voice_v1.py` | Voice interface (STT/TTS) |
| `/api/image-gen/*` | `image_gen_v1.py` | Image generation |
| `/api/eval/*` | `eval_v1.py` | Evaluation/benchmarks |
| `/api/deploy/*` | `deploy_v1.py` | Deployment management |
| `/api/security/*` | `security_v1.py` | Security policies |
| `/api/secrets/*` | `secrets_v1.py` | Secret management |
| `/api/tiers/*` | `tiers_v1.py` | Tier/quota management |
| `/api/kali/*` | `kali_v1.py` | Kali Linux tools (600+) |
| `/api/blackarch/*` | `blackarch_v1.py` | BlackArch tools (2,850+) |
| `/api/n8n/*` | `n8n_v1.py` | N8N workflow integration |
| `/api/stitch/*` | `stitch_v1.py` | Stitch UI generation |
| `/api/browser/*` | `browser_v1.py` | Browser automation |
| `/api/audit/*` | `audit_v1.py` | Audit trail |
| `/api/gateway/*` | `gateway_v1.py` | Gateway routing |
| `/api/codex/*` | `codex_v1.py` | Code generation |
| `/api/models/power/*` | `models_power_v1.py` | Model power metrics |

### 7.10 System & Control (8)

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

### 7.11 MCP Server Management (4)

| Endpoint | Method | Module | Description |
|----------|--------|--------|-------------|
| `/mcp_servers_status` | GET | `mcp_servers_status.py` | MCP server status |
| `/mcp_servers_apply` | POST | `mcp_servers_apply.py` | Apply MCP config |
| `/mcp_server_get_log` | GET | `mcp_server_get_log.py` | MCP server logs |
| `/mcp_server_get_detail` | GET | `mcp_server_get_detail.py` | MCP server details |

### 7.12 Rust Backend API (Planned)

The Rust backend (`god_agent_network`) is NOT YET BUILT but has planned routes:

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

**Planned Background Jobs:**

| Job | Interval | Module | Description |
|-----|----------|--------|-------------|
| Task Expiry | Periodic | `jobs/expiry.rs` | Expire overdue tasks |
| Fix Window | Periodic | `jobs/fix_window.rs` | Allow fixes for failed tasks |
| Auto Verify | Periodic | `jobs/auto_verify.rs` | Auto-verify pending submissions |

---

## Chapter 8: Skills Inventory Summary

### 8.1 Grand Total

| Category | Count |
|----------|-------|
| Agent Tools | 25 |
| Extension Modules | 46 (26 hook types) |
| API Endpoints | 104 |
| Swarm Modules | 7 core + 5 worker types |
| Subagents | 6 specialized |
| Rust Modules | 34 (god_agent_network, planned) |
| WebUI Stores | 56 |
| Prompt Templates | 100+ |
| LLM Providers | 40+ |
| Agent Profiles | 6 |
| BlackArch Security Tools | 2,850+ (39 categories) |
| Helper Modules | 90+ |

### 8.2 Swarm Worker Types

| Worker | Method | Best For |
|--------|--------|----------|
| Claude | Direct API | Complex reasoning, architecture, review, critical fixes |
| Ollama | MCP tool | Local inference, docs, boilerplate, helpers |
| Gemini | CLI (`gemini`) | Complex codegen, cross-checking, architecture |
| OpenCode | CLI (`opencode`) | Fast code edits, refactors, small tasks |
| Provider | MCP bridge | Any of 40+ configured LLM providers |

**Swarm Pipeline:**
1. SwarmPlanner decomposes task into multi-step plan
2. SwarmExecutor dispatches each step to assigned worker
3. SwarmReviewer validates results, delegates fixes (3-tries rule)
4. SwarmStorage persists plans and execution history

### 8.3 Subagent Types

| Type | File | Capabilities |
|------|------|-------------|
| BrowserSubagent | `python/subagents/browser_subagent.py` | Navigation, scraping, form filling, testing, screenshot capture |
| CodeReviewer | `python/subagents/code_reviewer.py` | Diff analysis, quality assessment, security review, performance checks |
| Verifier | `python/subagents/verifier.py` | Lint (ruff/eslint/clippy), type-check, security scan (bandit/safety), test execution |
| Explorer | `python/subagents/explorer.py` | Directory mapping, dependency analysis, architecture documentation, pattern detection |
| BrowserVerifier | `python/subagents/browser_verifier.py` | Browser-based testing and verification |

### 8.4 Agent Profiles

| Profile | Purpose |
|---------|---------|
| `default` | Standard general-purpose agent |
| `fusion_swarms` | Fusion Swarms specialized orchestrator |
| `developer` | Code-focused development agent |
| `researcher` | Research methodology agent |
| `hacker` | Security/penetration testing agent |
| `_example` | Template for custom profiles |

### 8.5 Helper Modules (90+)

Organized by domain:

**Core:** runtime.py, settings.py, context.py, errors.py, types.py

**LLM & Providers:** call_llm.py, model_router.py, providers.py, provider_fallback.py, prediction_cache.py, rate_limiter.py, circuit_breaker.py, cost_tracker.py

**Memory & Knowledge:** memory.py, memory_consolidation.py, vector_store.py, knowledge_import.py, document_query.py

**Execution:** shell_local.py, shell_ssh.py, docker.py, process.py, execution_modes.py

**Communication:** agent_bus.py, messaging_gateway.py, a2a_chat.py, email_client.py, notification.py

**Browser & Web:** browser.py, browser_use.py, playwright.py, duckduckgo_search.py, searxng.py, perplexity_search.py

**File & Project:** files.py, file_browser.py, file_watcher.py, projects.py, git.py, git_checkpoint.py

**Security:** secrets.py, api_key_store.py, crypto.py, login.py, audit.py

**Audio:** whisper.py, kokoro_tts.py

**Infrastructure:** mcp_handler.py, mcp_server.py, socket_handler.py, tunnel_manager.py, n8n.py, fasta2a_server.py, fasta2a_client.py, rust_bridge.py, service_tiers.py

**Self-Awareness:** self_awareness.py, self_awareness_context.py, self_awareness_memory.py, self_awareness_hook.py

### 8.6 LLM Providers (40+)

| Provider | Key Models |
|----------|-----------|
| Anthropic | Claude 3 Opus, Sonnet, Haiku |
| OpenAI | GPT-4, GPT-4 Turbo, GPT-3.5 |
| Google | Gemini Pro, Flash, Ultra |
| Ollama | Llama 3, Mistral, Phi-3 (local) |
| Groq | LPU-accelerated Llama, Mixtral |
| Mistral | Large, Medium, Small |
| DeepSeek | V3, Coder |
| Moonshot/Kimi | K2.5 (256K context) |
| xAI | Grok |
| OpenRouter | 100+ models from all providers |
| Together AI | Fast open-source inference |
| Azure | OpenAI on Azure (enterprise) |
| AWS Bedrock | Multi-provider managed |
| NVIDIA NIM | GPU-optimized endpoints |
| Cohere | Command R, Embed |
| Perplexity | Sonar (search-augmented) |
| HuggingFace | Thousands of open models |
| LM Studio | Local desktop models |
| Cerebras | Wafer-scale inference |
| Meta | Llama 3, Code Llama direct |
| Venice.ai | Privacy-first, uncensored |
| Qwen/Alibaba | Chinese/English, coding |
| Tencent Hunyuan | Multimodal Chinese |
| Yi/01.AI | Bilingual Chinese-English |
| + 15 more | Upstage, Sambanova, Databricks, GitHub Copilot, Voyage, Z.AI, etc. |

### 8.7 BlackArch Security Arsenal (2,850+ Tools)

All tools installable via `pacman -S <tool>` or by category `pacman -S blackarch-<category>`.

| Category | Key Tools | Install Group |
|----------|-----------|---------------|
| scanner | nmap, masscan, naabu, zmap, nikto, nuclei, openvas | `blackarch-scanner` |
| recon | amass, subfinder, theharvester, recon-ng, spiderfoot, shodan-cli | `blackarch-recon` |
| exploitation | metasploit, sqlmap, beef-xss, searchsploit, exploitdb | `blackarch-exploitation` |
| webapp | burpsuite, dirb, gobuster, ffuf, wpscan, joomscan, wfuzz | `blackarch-webapp` |
| cracker | hashcat, john, hydra, medusa, ophcrack | `blackarch-cracker` |
| wireless | aircrack-ng, wifite, kismet, reaver, bettercap | `blackarch-wireless` |
| sniffer | wireshark, tcpdump, ettercap, dsniff, mitmproxy | `blackarch-sniffer` |
| forensic | volatility, autopsy, binwalk, foremost, sleuthkit | `blackarch-forensic` |
| reversing | ghidra, radare2, gdb, strace, ltrace | `blackarch-reversing` |
| mobile | apktool, jadx, frida, objection, drozer | `blackarch-mobile` |
| crypto | hashid, hash-identifier, rsatool, ciphey | `blackarch-crypto` |
| fuzzer | afl, boofuzz, radamsa, peach | `blackarch-fuzzer` |
| binary | pwntools, ropgadget, ropper, checksec | `blackarch-binary` |
| social | setoolkit, gophish, king-phisher | `blackarch-social` |
| networking | netcat, socat, proxychains, tor, openvpn | `blackarch-networking` |
| defensive | snort, suricata, fail2ban, ossec | `blackarch-defensive` |
| malware | yara, clamav, maldetect | `blackarch-malware` |
| database | sqlmap, nosqlmap, mongoaudit | `blackarch-database` |
| proxy | burpsuite, mitmproxy, zaproxy | `blackarch-proxy` |
| spoof | arpspoof, dnsspoof, macchanger | `blackarch-spoof` |
| voip | sipvicious, voiphopper | `blackarch-voip` |
| dos | slowloris, hping3 | `blackarch-dos` |
| backdoor | weevely, powersploit | `blackarch-backdoor` |
| honeypot | cowrie, dionaea, kippo | `blackarch-honeypot` |
| bluetooth | bluesnarfer, spooftooph, bleah | `blackarch-bluetooth` |
| radio | gnuradio, gqrx, hackrf | `blackarch-radio` |
| hardware | openocd, flashrom | `blackarch-hardware` |
| tunnel | chisel, ligolo, sshuttle | `blackarch-tunnel` |
| wordlist | seclists, rockyou, cewl | `blackarch-wordlist` |
| code-audit | semgrep, flawfinder, rats | `blackarch-code-audit` |
| disassembler | capstone, distorm3, objdump | `blackarch-disassembler` |
| decompiler | jad, procyon, cfr | `blackarch-decompiler` |
| fingerprint | p0f, httprint, whatweb | `blackarch-fingerprint` |
| ai | ai-exploits | `blackarch-ai` |
| automation | autorecon, reconftw | `blackarch-automation` |
| automobile | can-utils, caringcaribou | `blackarch-automobile` |
| drone | skyjack, dronesploit | `blackarch-drone` |
| windows | impacket, crackmapexec, mimikatz | `blackarch-windows` |
| misc | Various specialized tools | `blackarch-misc` |

---

## Appendix: Source Documents

This book was compiled from the following source documents:

1. **SKILLS_INVENTORY.md** -- `o2_02_26_Skills_Tools_Ablities_Functions/SKILLS_INVENTORY.md`
   Complete skills inventory covering all tools, extensions, APIs, swarm modules, and profiles.

2. **TOOLS_REFERENCE.md** -- `o2_02_26_Skills_Tools_Ablities_Functions/TOOLS_REFERENCE.md`
   API endpoint map (104 routes), Rust backend API, helper module map (90+ modules).

3. **ARCHITECTURE_OVERVIEW.md** -- `o2_02_26_Skills_Tools_Ablities_Functions/ARCHITECTURE_OVERVIEW.md`
   System architecture diagram, data flow patterns, port map, technology stack.

4. **TOOLS.md** -- `agents/TOOLS.md`
   Complete tools and capabilities reference including BlackArch arsenal, OS-level capabilities, and LLM provider list.

5. **AGENT_TOOLS.md** -- `docs/Fusion_Swarms_Automation/Swarm_Orchestration/AGENT_TOOLS.md`
   Agent tools for swarm orchestration, tool discovery chain, adding new tools guide.

6. **api_endpoints.md** -- `knowledge/custom/main/api_endpoints.md`
   Knowledge-base copy of all 104 API endpoints.

7. **Tool Source Files** (25 files) -- `python/tools/*.py`
   Python source code for all agent tools.

8. **Prompt Templates** (20 files) -- `prompts/agent.system.tool.*.md`
   Tool description templates injected into agent system prompts.

9. **Extension Modules** (46+ files) -- `python/extensions/*/`
   Lifecycle hook extensions across 26 hook types.

---

*End of BOOK 3: Tools & Extensions Reference*
*Compiled: 2026-02-04*
*Total documented capabilities: 25 tools, 46+ extensions, 104 API endpoints, 40+ LLM providers, 2,850+ security tools*
