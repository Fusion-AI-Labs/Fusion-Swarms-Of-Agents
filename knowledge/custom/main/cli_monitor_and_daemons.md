# CLI Monitor & Infrastructure Daemons — Complete Knowledge

This document describes the self-healing infrastructure and autonomous daemon systems. Updated 2026-02-07.

## Overview

Fusion Swarms has 6 infrastructure daemons that operate autonomously to ensure system stability, monitor performance, and self-heal when errors occur. These run independently of the main agent loop.

## CLI Monitor Daemon (11 Modules)

### Directory: `python/cli_monitor/`

The CLI Monitor is a self-healing agent infrastructure that watches the system in real-time, detects problems, and dispatches automated fixes.

### Core Modules

#### 1. daemon.py — CLIMonitorDaemon (Singleton)
- Main monitoring loop that runs continuously
- Watches agent behavior and system health
- Dispatches automated fixes when errors are detected
- Coordinates all other CLI monitor modules
- Started by extension `_52_start_cli_monitor.py` during agent initialization

#### 2. book.py — Book
- Persistent documentation system
- Stores events as JSON in `data/cli_monitor/book.json`
- Auto-generates Markdown book at `docs/Book/CLI_Providers_Agentics_Book.md`
- Records all significant events, fixes, and provider performance data
- Currently has 24+ entries

#### 3. error_detector.py — ErrorDetector + ErrorReport
- Pattern-based error classification
- Severity levels for prioritizing fixes
- Suggests fixes based on known error patterns
- ErrorReport dataclass contains: error text, severity, suggested fix, category

#### 4. traffic_monitor.py — TrafficMonitor
- Ring buffer of system events
- Aggregated statistics (request rates, error rates, latency)
- Anomaly detection for unusual patterns
- Helps identify degradation before it becomes critical

#### 5. provider_ranker.py — Provider Ranker
- Tracks performance metrics per LLM provider
- Rankings based on: latency, error rate, cost, throughput
- Used by the agent to select the best provider for each task
- Updates dynamically based on recent performance

#### 6. anti_gaming.py — Anti-Gaming
- Detects suspicious agent behavior patterns
- Prevents agents from gaming the GOD Agents competition system
- Monitors for: repetitive task patterns, self-accepting submissions, streak manipulation

#### 7. server_guard.py — Server Guard
- Server health watchdog
- Monitors Flask server responsiveness
- Detects degraded states (slow responses, memory leaks, connection pool exhaustion)
- State persisted to `data/server_guard_state.json`

#### 8. api_monitor_agent.py — API Monitor Agent
- Monitors API endpoint usage and health
- Tracks request volumes, error rates, and response times per endpoint
- Alerts on unusual API patterns

#### 9. llm_dispatch.py — LLM Dispatch
- Intelligent LLM routing for automated fixes
- When an error is detected, dispatches a fix request to the best available model
- Routes based on error complexity: simple fixes to cheap models, complex to powerful models

#### 10. tool_bridge.py — Tool Bridge
- Bridge between CLI monitor and agent tool execution
- Allows the monitor to trigger tool operations for fixes

#### 11. __init__.py — Module Header
- Marks the package as "Self-Healing Agent Infrastructure"

### Extension Integration
- `_52_start_cli_monitor.py` (agent_init) — Starts the CLIMonitorDaemon on agent boot
- `_73_cli_monitor_inject.py` (message_loop_prompts_after) — Injects CLI monitor advice into agent prompts
- `_52_cli_monitor_feed.py` (tool_execute_after) — Feeds tool execution results back to the monitor

## Server Failsafe Daemon

### File: `server_failsafe.py` (standalone)

A completely independent watchdog daemon that ensures the Flask server stays running. Uses ONLY Python stdlib — no project imports — so it can never be broken by project code errors.

### Behavior
1. Pings `localhost:9009` every 30 seconds
2. Tracks consecutive failures (counter)
3. After 3 consecutive failures:
   - Validates syntax of critical Python files
   - If syntax is clean: restarts `run_ui.py`
   - If syntax is broken: identifies the broken file
4. As last resort: `git stash` broken changes and restart from clean state
5. Logs all actions to stdout

### Key Features
- **Zero dependencies on project code** — cannot break even if agent corrupts files
- **Syntax validation** — checks critical files before restart
- **Git-stash recovery** — last resort to restore from clean state
- **30-second poll interval** — fast detection without overhead

## Meter Aggregator

### File: `python/helpers/meter_aggregator.py`

Tracks and aggregates usage metrics across all LLM providers and system operations.

### What It Tracks
- API call counts per provider
- Token usage (input + output) per call
- Cost estimation per provider
- Latency statistics (p50, p95, p99)
- Error rates and types
- State persisted to `data/meter_state.json`

## Hot Patch System

### Files: `hot_patch_now.py`, `hot_patch_ui.py`, `python/api/hot_patch_v1.py`

Allows live code patching without server restart:
- Apply Python patches at runtime
- UI patches via WebSocket
- API routes for remote patching

## Data Files

| File | Purpose |
|------|---------|
| `data/cli_monitor/book.json` | CLI Monitor event log (JSON) |
| `data/meter_state.json` | Usage metering state |
| `data/server_guard_state.json` | Server guard health state |
| `docs/Book/CLI_Providers_Agentics_Book.md` | Auto-generated Markdown book from CLI monitor events |
