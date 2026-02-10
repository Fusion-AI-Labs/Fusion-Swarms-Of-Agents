# Fusion Swarms Of Agents — Swarm Orchestration Knowledge

This document describes the swarm orchestration system — how Fusion Swarms coordinates multiple AI workers to solve complex tasks.

## Overview
The swarm orchestration system decomposes complex tasks into multi-step plans, assigns each step to the best available worker (model), executes steps sequentially or in parallel, and reviews results with automatic fix-retry logic.

## Architecture

### Core Modules (python/swarms/)
1. **SwarmPlanner** (`planner.py`) — Creates multi-step execution plans from task descriptions using heuristic task type matching
2. **SwarmExecutor** (`executor.py`) — Executes plans step-by-step with worker dispatch, timeout management, and cancellation support
3. **SwarmReviewer** (`review.py`) — Post-execution review with three-tries fix escalation (cheap workers first → Claude takes over)
4. **SwarmStorage** (`storage.py`) — Persistent plan/execution storage with JSON serialization
5. **SwarmModels** (`models.py`) — Data models: WorkerType, WorkerMode, StepStatus, PlanStatus, SwarmPlan, SwarmStep, SwarmExecution

### Worker Types
| Worker | How It's Called | Best For |
|--------|----------------|----------|
| **Claude** | Direct API call | Complex reasoning, architecture, review, critical fixes |
| **Ollama** | MCP tool (`ollama_call`) | Local inference, docs, boilerplate, helper transforms |
| **Gemini** | CLI (`gemini --model ...`) | Complex codegen, cross-checking, architecture |
| **OpenCode** | CLI (`opencode run -m ...`) | Fast code edits, refactors, small tasks |
| **Provider** | MCP bridge | Any of 40+ configured LLM providers |

### Worker Modes
- **execute** — Worker produces the main answer or implementation
- **teach** — Worker explains or tutors
- **fix** — Worker refactors, repairs, or improves existing content
- **review** — Claude reviews another worker's output and gives verdict

## How Swarm Plans Work

### Step 1: Task Decomposition
The swarm_orchestrate tool receives a task description and creates a plan:
```
Task: "Build a REST API with authentication"
→ Plan:
  Step 1: Design API schema (Claude, review mode)
  Step 2: Implement routes (OpenCode, execute mode)
  Step 3: Add auth middleware (Gemini, execute mode)
  Step 4: Write tests (Ollama, execute mode)
  Step 5: Review all code (Claude, review mode)
```

### Step 2: Execution
Each step is dispatched to the assigned worker:
- Claude steps: Direct API call with system prompt
- Ollama steps: MCP tool call to Ollama server
- Gemini steps: CLI execution with file-based output
- OpenCode steps: CLI execution with model selection
- Provider steps: MCP bridge call to configured provider

### Step 3: Review & Fix Loop
After execution, the SwarmReviewer:
1. Reviews results (Claude as reviewer)
2. If issues found, delegates fixes to cheap workers first
3. After 3 failed fix attempts, Claude escalates and fixes directly
4. Only advances when review passes

## Using Swarm Orchestration

### Via Tool
Use the `swarm_orchestrate` tool with a task description:
```json
{
  "tool": "swarm_orchestrate",
  "args": {
    "task": "Implement user authentication with JWT tokens",
    "preferences": {
      "primary_worker": "opencode",
      "review_worker": "claude"
    }
  }
}
```

### Via swarm_status Tool
Query execution status:
```json
{
  "tool": "swarm_status",
  "args": {
    "execution_id": "exec_123",
    "detail": "full"
  }
}
```

## Multi-Pass Review Rules
1. After each logical unit of work, a review step runs
2. Reviews check: correctness, build rules compliance, test passing
3. Fix prompts must clearly describe what's wrong and why
4. Three-tries rule: 3 worker fix attempts, then Claude takes over
5. Never advance until current issues are resolved
