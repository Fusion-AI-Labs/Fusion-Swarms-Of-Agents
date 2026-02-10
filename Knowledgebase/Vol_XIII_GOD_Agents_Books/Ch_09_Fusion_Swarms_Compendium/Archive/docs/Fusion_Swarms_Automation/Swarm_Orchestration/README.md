# Swarm Orchestration System

Multi-model swarm orchestration for Fusion Swarms Of Agents. Decomposes complex tasks into steps, dispatches them to the optimal worker (Claude, Ollama, Gemini CLI, OpenCode CLI, or any of 30+ LLM providers), executes with retry logic, and runs multi-pass review loops.

## Quick Links

| Document | Description |
|----------|-------------|
| [Architecture](ARCHITECTURE.md) | System design, data flow, component overview |
| [Workers](WORKERS.md) | All worker types, model selection, dispatch logic |
| [API Reference](API_REFERENCE.md) | REST endpoints, request/response schemas |
| [Agent Tools](AGENT_TOOLS.md) | How the agent uses swarm_orchestrate and swarm_status |
| [Dashboard](DASHBOARD.md) | WebUI dashboard, store, real-time updates |
| [File Map](FILE_MAP.md) | Every file created/modified, with purpose |

## Overview

The swarm system adds a plan-execute-review pipeline on top of the existing agent framework:

```
User Task
    |
    v
SwarmPlanner  -->  decomposes into 1-6 SwarmSteps
    |
    v
SwarmExecutor -->  dispatches each step to the best worker
    |                  |-- ClaudeWorker   (LLM via call_llm)
    |                  |-- OllamaWorker   (local models via HTTP API)
    |                  |-- GeminiWorker   (Gemini CLI subprocess)
    |                  |-- OpenCodeWorker (OpenCode CLI subprocess)
    |                  |-- ProviderWorker (any of 30+ LLM providers)
    |
    v
SwarmReviewer -->  Claude reviews outputs, flags issues
    |
    v
Fix Loop      -->  up to 3 retries with cheaper workers, then Claude escalates
    |
    v
Result        -->  returned to agent or REST API caller
```

## Status

Implemented and wired into the application:

- Data models, storage, and configuration
- 5 worker types covering 30+ LLM providers
- Planner with dynamic model discovery
- Executor with retry logic and SocketIO progress events
- Reviewer with multi-pass fix loop
- Agent tools (swarm_orchestrate, swarm_status) in system prompt
- REST API at `/swarms/v1/*`
- WebUI dashboard (Automation > Swarms)
- MCP bridge for all provider adapters
