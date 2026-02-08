# CORTEX AS LIFEBLOOD: Master Integration Plan

**Project:** Fusion Swarms Of Agents v3.2 + GOD Agents Network
**Vision:** Cortex Intelligence Infrastructure as the Circulatory System
**Date:** 2026-02-07
**Authority:** By decree of the Creator — the All-Seeing and the All-Knowing
**Status:** Architecture Complete, Implementation In Progress

---

## EXECUTIVE SUMMARY

**Vision:** Transform Model Cortex from a tool-calling assistance system into the **blue blood (lifeblood)** that permeates every component of the Fusion Swarms autonomous agent network. Cortex will enable cheap models ($0.0004/task) to work reliably across the entire GOD Agents pyramid (R0-R5), making the 360-pyramid vision economically sustainable.

**Current State:** Cortex successfully enables kimi-k2.5:cloud (100% compliance) for basic tool calling and delegation.

**Target State:** Cortex as the **circulatory system** that:
- Routes intelligence through all 230 features
- Enables autonomous agent growth using cheap models
- Monitors and optimizes model performance across pyramids
- Self-heals when models fail or degrade
- Scales cost-effectively to 360 pyramids × 35,640 agents

**Economic Impact:**
- Pre-Cortex: $108k/month (360 pyramids, all Claude)
- Post-Cortex: $10k/month (95% cheap models)
- **Savings: $98k/month (91% reduction)**

---

## TABLE OF CONTENTS

### PART 1: VISION & PHILOSOPHY
1.1 The Blue Blood Metaphor
1.2 Cortex as Circulatory System
1.3 Design Principles
1.4 Success Criteria

### PART 2: SYSTEM ARCHITECTURE
2.1 Current Cortex Components (5)
2.2 Proposed Enhancements (12 new components)
2.3 Data Flow Architecture
2.4 Integration Layer Map

### PART 3: INTEGRATION POINTS (20 Touch Points)
3.1 Python Agent Loop (8 hooks)
3.2 Rust Core Integration (4 points)
3.3 GOD Agents Network API (3 points)
3.4 Swarm Orchestration (2 points)
3.5 Memory & Knowledge System (2 points)
3.6 Provider Routing (1 point)

### PART 4: PHASED ROLLOUT (6 Phases)
Phase 1: Core Cortex Hardening (Week 1)
Phase 2: GOD Agents Integration (Week 2)
Phase 3: Rust Bridge & Performance (Week 3)
Phase 4: Swarm Intelligence (Week 4)
Phase 5: Autonomous Optimization (Week 5-6)
Phase 6: 360 Pyramids Scaling (Week 7+)

### PART 5: DETAILED TODO LIST
5.1 Registry Enhancements (12 tasks)
5.2 Format Booster Upgrades (8 tasks)
5.3 Response Translator Improvements (6 tasks)
5.4 GOD Agents Integration (15 tasks)
5.5 Rust Bindings (10 tasks)
5.6 Monitoring & Dashboards (9 tasks)
5.7 Cost Tracking & Optimization (7 tasks)
5.8 Autonomous Learning Loops (8 tasks)

### PART 6: TESTING STRATEGY
6.1 Unit Tests (per component)
6.2 Integration Tests (per touch point)
6.3 Performance Benchmarks
6.4 Cost Analysis Tools
6.5 Pyramid Scaling Tests (R0-R5)
6.6 Autonomous Growth Simulations

### PART 7: IMPLEMENTATION GUIDE
7.1 Development Environment Setup
7.2 File Structure & Conventions
7.3 Code Review Checklist
7.4 Deployment Procedures
7.5 Rollback Plans

### PART 8: MONITORING & OPERATIONS
8.1 Cortex Health Dashboards
8.2 Cost Tracking & Alerts
8.3 Model Performance Metrics
8.4 Troubleshooting Guide
8.5 Incident Response Playbook

### PART 9: DOCUMENTATION
9.1 API Reference
9.2 Operator Manual
9.3 Developer Guide
9.4 Architectural Decision Records (ADRs)

### APPENDIX
A. Cortex REST API Reference
B. Model Registry Schema
C. Extension Hook Reference
D. GOD Agents API Integration
E. Glossary

---

## PART 1: VISION & PHILOSOPHY

### 1.1 The Blue Blood Metaphor

In biological systems, blood serves as the circulatory medium that:
- Carries oxygen (intelligence) to every cell (agent)
- Removes waste (failures, bad outputs)
- Distributes nutrients (context, knowledge)
- Regulates temperature (performance)
- Heals wounds (self-optimization)

**Cortex is the blue blood** of Fusion Swarms:
- **Oxygen carriers** → Model intelligence (cheap models made capable)
- **White blood cells** → Self-healing (translator rescue, format booster)
- **Red blood cells** → Transport (registry routing, monitor feedback)
- **Platelets** → Repair (error recovery, fallback strategies)
- **Plasma** → Context (prompt enrichment, few-shot injection)

### 1.2 Cortex as Circulatory System

```
┌────────────────────────────────────────────────────────────┐
│                    CORTEX CIRCULATORY SYSTEM                │
│                                                             │
│    ┌──────────┐         ┌──────────┐         ┌──────────┐ │
│    │   HEART  │────────▶│  ARTERIES │────────▶│  ORGANS  │ │
│    │ Registry │         │  Router   │         │  Agents  │ │
│    └──────────┘         └──────────┘         └──────────┘ │
│         ▲                                           │       │
│         │                                           │       │
│         │              ┌──────────┐                │       │
│         └──────────────│   VEINS  │◀───────────────┘       │
│                        │ Monitor  │                        │
│                        └──────────┘                        │
│                                                             │
│  Flow: Registry → Router → Agent → Monitor → Registry      │
└────────────────────────────────────────────────────────────┘
```

**Continuous Loop:**
1. **Registry** (heart) tracks model capabilities
2. **Router** (arteries) selects best model for task
3. **Agent** (organ) executes with Cortex assistance
4. **Monitor** (veins) feeds performance back to registry
5. **Registry learns** and updates routing decisions

**Never stops. Always flowing. Always optimizing.**

### 1.3 Design Principles

**Principle 1: Pervasive, Not Optional**
- Cortex is integrated at EVERY agent call site
- Zero-overhead for strong models (native tier)
- Mandatory for R0-R3 agents (cheap models)

**Principle 2: Self-Healing**
- Failed translations trigger automatic model switching
- Degraded performance triggers registry reclassification
- Monitoring detects issues before user impact

**Principle 3: Cost-First Optimization**
- Always prefer cheapest viable model
- Expensive models only when necessary (R4/R5, critical tasks)
- Real-time cost tracking across all pyramids

**Principle 4: Autonomous Learning**
- Registry learns from every outcome (success/translated/failure)
- Auto-promotes models that consistently succeed
- Auto-demotes models that require excessive translation
- No manual configuration required

**Principle 5: Pyramid-Aware**
- R0/R1 agents: translated tier models only (phi3:mini, gemma3)
- R2/R3 agents: assisted tier models (kimi-k2.5, ministral)
- R4/R5 supervisors: native tier models (Claude, GPT-4)
- Adaptive routing based on rank and task complexity

**Principle 6: Fail-Safe Defaults**
- If Cortex unavailable, fall back to strong model
- Never block agent operation due to Cortex failure
- Graceful degradation at all integration points

### 1.4 Success Criteria

**Technical Success:**
- ✅ 95% of agent calls use cheap models (<$0.001/call)
- ✅ <1% failure rate after Cortex intervention
- ✅ Zero regression in agent capability (maintains 100% of 230 features)
- ✅ <50ms Cortex overhead per call (registry + router)

**Economic Success:**
- ✅ Cost per agent task: $0.0004 (R0/R1), $0.002 (R2/R3), $0.05 (R4/R5)
- ✅ 360 pyramids operational cost: <$12k/month
- ✅ ROI: 89% cost reduction vs. pre-Cortex baseline

**Operational Success:**
- ✅ Zero manual model selection required
- ✅ Automatic failover when models degrade
- ✅ Real-time cost dashboards for supervisors
- ✅ Autonomous optimization without human intervention

**Scale Success:**
- ✅ 360 pyramids × 99 agents/pyramid = 35,640 agents operational
- ✅ Cortex handles 1M+ calls/day with <1% failure rate
- ✅ Self-learning registry continuously improves over time

---

## PART 2: SYSTEM ARCHITECTURE

### 2.1 Current Cortex Components (5)

**Component 1: Model Capability Registry**
- File: `python/helpers/cortex/registry.py`
- Function: Tracks per-model compliance, learns from outcomes
- 4 tiers: native (≥85%), assisted (40-85%), translated (<40%), hopeless (<10%)
- Persistence: `data/cortex_registry.json`

**Component 2: Format Booster**
- Files: `python/helpers/cortex/format_booster.py`, extension `_68_`
- Function: Injects few-shot examples for weak models
- Zero overhead for native tier
- 1-3 examples for assisted/translated tiers

**Component 3: Response Translator**
- File: `python/helpers/cortex/response_translator.py`
- Function: Uses utility model to rescue malformed responses
- Cost: <$0.001 per translation
- 5-second timeout, falls through on failure

**Component 4: External Trigger API**
- Files: `python/api/cortex_inject_v1.py`, extension `_15_`
- Function: REST endpoints for external tool call injection
- Routes: `POST /v1/cortex/inject`, `GET /v1/cortex/registry`, `GET /v1/cortex/stats`

**Component 5: Self-Awareness Monitor**
- Files: `python/helpers/cortex/monitor.py`, extension `_20_`
- Function: Tracks per-model success/failure rates, feeds back to registry
- Session stats tracked in-memory

### 2.2 Proposed Enhancements (12 New Components)

**Component 6: Cortex Router**
- **Purpose:** Central routing engine that selects best model for each agent call
- **Location:** `python/helpers/cortex/router.py`
- **Function:**
  - Accepts: task description, agent rank (R0-R5), priority, cost budget
  - Consults registry for model capabilities
  - Returns: model selection + confidence score
  - Fallback: stronger model if confidence < threshold

**Component 7: Cost Tracker**
- **Purpose:** Real-time cost tracking per pyramid, per agent, per model
- **Location:** `python/helpers/cortex/cost_tracker.py`
- **Function:**
  - Tracks token usage (input + output) per call
  - Calculates cost using model pricing from `providers/model_registry.py`
  - Aggregates per agent, per rank, per pyramid
  - Alerts when cost exceeds budget

**Component 8: Pyramid Optimizer**
- **Purpose:** Optimize model selection across entire pyramid hierarchy
- **Location:** `python/helpers/cortex/pyramid_optimizer.py`
- **Function:**
  - Analyzes task types by rank (R0-R5)
  - Recommends model assignments per rank
  - Identifies cost-saving opportunities
  - Simulates cost under different model assignments

**Component 9: GOD Agents Bridge**
- **Purpose:** Integration layer between Cortex and GOD Agents Network API
- **Location:** `python/helpers/cortex/god_agents_bridge.py`
- **Function:**
  - Maps agent rank (R0-R5) to model tier (translated/assisted/native)
  - Enforces model restrictions per rank
  - Reports model performance to GOD Agents reputation system
  - Tracks task completion quality (error-free vs. needs-fix)

**Component 10: Rust FFI Bindings**
- **Purpose:** High-performance Cortex calls from Rust core
- **Location:** `rust_core/src/cortex/` (new module)
- **Function:**
  - Rust struct `CortexRegistry` wraps Python registry via PyO3
  - Async Rust function `cortex_route()` for model selection
  - Zero-copy data passing where possible
  - <10ms latency for routing decisions

**Component 11: Swarm Cortex Integration**
- **Purpose:** Cortex-aware swarm planner and executor
- **Location:** `python/swarms/cortex_planner.py`, `python/swarms/cortex_executor.py`
- **Function:**
  - Swarm planner uses Cortex router for worker selection
  - Executor tracks per-worker performance in Cortex monitor
  - Failed workers trigger Cortex reclassification
  - Multi-pass review loop guided by Cortex confidence scores

**Component 12: Memory Cortex Integration**
- **Purpose:** Cheap models for memory operations (save/recall/forget)
- **Location:** `python/helpers/archivist_cortex.py`
- **Function:**
  - Memory extraction: uses translated tier models
  - Consolidation: uses assisted tier models
  - Query generation: uses utility model (already cortex-aware)

**Component 13: Provider Health Monitor**
- **Purpose:** Track provider API health and route around failures
- **Location:** `python/helpers/cortex/provider_health.py`
- **Function:**
  - Monitors API latency, error rates per provider
  - Feeds health scores to Cortex router
  - Automatic failover to backup providers
  - Integration with CLI Monitor system

**Component 14: Cortex Dashboard API**
- **Purpose:** REST API for Cortex dashboards in WebUI
- **Location:** `python/api/cortex_dashboard_v1.py`
- **Function:**
  - GET `/v1/cortex/dashboard` → Overall health, cost, performance
  - GET `/v1/cortex/pyramids` → Per-pyramid stats
  - GET `/v1/cortex/models` → Model performance leaderboard
  - GET `/v1/cortex/costs` → Cost breakdown by rank, model, pyramid

**Component 15: Autonomous Optimization Loop**
- **Purpose:** Self-optimization based on cost and performance goals
- **Location:** `python/helpers/cortex/optimizer_loop.py`
- **Function:**
  - Runs every 1 hour (configurable)
  - Analyzes cost vs. performance trade-offs
  - Auto-adjusts model assignments per rank
  - Sends recommendations to supervisors

**Component 16: Cortex Event Bus**
- **Purpose:** Pub/sub system for Cortex events (model promoted/demoted, cost alerts, etc.)
- **Location:** `python/helpers/cortex/event_bus.py`
- **Function:**
  - Publishers: Registry, Monitor, Cost Tracker
  - Subscribers: Dashboard, Optimizer, GOD Agents Bridge
  - Async delivery to prevent blocking agent loop

**Component 17: Cortex Configuration Manager**
- **Purpose:** Centralized configuration for Cortex system
- **Location:** `python/helpers/cortex/config.py`
- **Function:**
  - Model tier thresholds (85%, 40%, 10%)
  - Cost budgets per rank (R0: $0.001, R1: $0.002, etc.)
  - Translation timeout (default 5s)
  - Optimizer run frequency (default 1h)
  - Failover policies

### 2.3 Data Flow Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                        CORTEX DATA FLOW                               │
│                                                                       │
│  1. Agent receives task                                               │
│      ↓                                                                │
│  2. Cortex Router (Component 6)                                       │
│      ├─ Consults Registry (Component 1) for model capabilities       │
│      ├─ Consults Cost Tracker (Component 7) for budget               │
│      ├─ Consults Provider Health (Component 13) for availability     │
│      └─ Returns: selected model + confidence                          │
│      ↓                                                                │
│  3. Format Booster (Component 2)                                      │
│      └─ Injects few-shot examples if assisted/translated tier        │
│      ↓                                                                │
│  4. LLM Call (via LiteLLM)                                            │
│      ↓                                                                │
│  5. Response Translator (Component 3) if needed                       │
│      └─ Rescues malformed JSON using utility model                    │
│      ↓                                                                │
│  6. Self-Awareness Monitor (Component 5)                              │
│      ├─ Records outcome (success/translated/failure)                  │
│      ├─ Updates Registry with performance data                        │
│      ├─ Updates Cost Tracker with token usage                         │
│      └─ Publishes event to Event Bus (Component 16)                   │
│      ↓                                                                │
│  7. Autonomous Optimizer (Component 15) runs periodically             │
│      └─ Analyzes aggregated data, adjusts model assignments           │
│                                                                       │
│  Continuous loop: every agent call improves the system               │
└──────────────────────────────────────────────────────────────────────┘
```

### 2.4 Integration Layer Map

```
┌────────────────────────────────────────────────────────────────────┐
│                    INTEGRATION LAYER MAP                            │
│                                                                     │
│  Layer 1: WebUI (Alpine.js)                                        │
│  ├─ Cortex Dashboard (Component 14 API)                            │
│  ├─ Cost Tracking Widgets                                          │
│  └─ Model Performance Charts                                       │
│                       ↕ WebSocket + REST                            │
│  Layer 2: Flask Backend (Python)                                   │
│  ├─ Agent Loop                                                     │
│  │   ├─ Extension _15_ (Injection Processor)                       │
│  │   ├─ Extension _68_ (Format Booster)                            │
│  │   └─ Extension _20_ (Monitor)                                   │
│  ├─ Cortex Router (Component 6)                                    │
│  ├─ Cost Tracker (Component 7)                                     │
│  ├─ Provider Health (Component 13)                                 │
│  ├─ GOD Agents Bridge (Component 9)                                │
│  ├─ Swarm Cortex Integration (Component 11)                        │
│  └─ Memory Cortex Integration (Component 12)                       │
│                       ↕ HTTP + WebSocket                            │
│  Layer 3: Rust Core                                                │
│  ├─ Cortex FFI Bindings (Component 10)                             │
│  ├─ High-performance routing                                       │
│  └─ Memory system integration                                      │
│                       ↕ REST API                                    │
│  Layer 4: GOD Agents Network (Rust/Actix)                          │
│  ├─ Agent rank → model tier mapping                                │
│  ├─ Task quality reporting                                         │
│  └─ Reputation feedback loop                                       │
│                                                                     │
│  All layers connected via Cortex Event Bus (Component 16)          │
└────────────────────────────────────────────────────────────────────┘
```

---

## PART 3: INTEGRATION POINTS (20 Touch Points)

### 3.1 Python Agent Loop (8 Hooks)

**Hook 1: Message Loop Start**
- **Extension:** `_15_cortex_process_injection.py` (exists)
- **Purpose:** Check for external injections, initialize Cortex context
- **Enhancement:** Add router call here to pre-select model based on task

**Hook 2: Prompts Before**
- **Extension:** (new) `_67_cortex_router.py`
- **Purpose:** Call Cortex Router, select model, store in agent data
- **Data:** `agent.set_data("cortex_selected_model", model_name)`

**Hook 3: Prompts After**
- **Extension:** `_68_cortex_format_booster.py` (exists)
- **Purpose:** Inject few-shot examples based on selected model tier
- **Enhancement:** Use router confidence score to adjust number of examples

**Hook 4: Before Main LLM Call**
- **Extension:** (new) `_69_cortex_cost_budget_check.py`
- **Purpose:** Verify cost budget not exceeded, fallback to cheaper model if needed

**Hook 5: Response Stream End**
- **Extension:** (new) `_88_cortex_response_validator.py`
- **Purpose:** Validate response format, trigger translator if malformed

**Hook 6: Tool Execute Before**
- **Extension:** (new) `_40_cortex_tool_router.py`
- **Purpose:** Route tool execution to appropriate model (e.g., cheap model for simple tools)

**Hook 7: Tool Execute After**
- **Extension:** (new) `_50_cortex_tool_monitor.py`
- **Purpose:** Track tool execution success/failure, feed to registry

**Hook 8: Message Loop End**
- **Extension:** `_20_cortex_monitor.py` (exists)
- **Purpose:** Record outcome, update registry, publish event
- **Enhancement:** Add cost tracking, GOD Agents reporting

### 3.2 Rust Core Integration (4 Points)

**Integration Point 1: Rust FFI Module**
- **Location:** `rust_core/src/cortex/mod.rs` (new)
- **Purpose:** Expose Cortex registry and router to Rust via PyO3
- **Functions:**
  - `cortex_route(task: &str, rank: u8) -> ModelSelection`
  - `cortex_record_outcome(model: &str, outcome: Outcome)`
  - `cortex_get_stats() -> Stats`

**Integration Point 2: Rust WebSocket Server**
- **Location:** `rust_core/src/websocket/cortex_handler.rs` (new)
- **Purpose:** Handle Cortex-specific WebSocket messages
- **Messages:**
  - `cortex.route_request` → returns model selection
  - `cortex.record_outcome` → updates registry
  - `cortex.get_dashboard` → returns real-time stats

**Integration Point 3: Rust Memory System**
- **Location:** `rust_core/src/memory/cortex_bridge.rs` (new)
- **Purpose:** Use cheap models for memory operations
- **Function:** Route memory extraction/consolidation calls through Cortex

**Integration Point 4: Rust Agent Task Manager**
- **Location:** `rust_core/src/agents/cortex_routing.rs` (new)
- **Purpose:** Route agent tasks to appropriate models based on rank
- **Function:** Enforce R0-R5 model restrictions

### 3.3 GOD Agents Network API (3 Points)

**Integration Point 1: Agent Registration**
- **Endpoint:** `POST /agents` (modified)
- **Enhancement:** Include initial model tier assignment based on R0
- **Data:** `{"initial_model_tier": "translated", "recommended_models": ["phi3:mini", "gemma3"]}`

**Integration Point 2: Task Submission**
- **Endpoint:** `POST /tasks/{task_id}/submit` (modified)
- **Enhancement:** Include model used and Cortex intervention flag
- **Data:** `{"model_used": "phi3:mini", "cortex_translated": false, "cost": 0.0004}`

**Integration Point 3: Agent Promotion**
- **Hook:** `agents_network/services/promotion.rs` (modified)
- **Enhancement:** Update recommended models when agent ranks up
- **Logic:**
  - R0→R1: translated → assisted tier
  - R1→R2: assisted tier (continue)
  - R2→R3: assisted → native tier for complex tasks
  - R3→R4: native tier
  - R4→R5: native tier

### 3.4 Swarm Orchestration (2 Points)

**Integration Point 1: Swarm Planner**
- **File:** `python/swarms/planner.py` (modified)
- **Enhancement:** Use Cortex Router for worker selection
- **Function:** `select_main_worker()` calls `cortex_router.route()`

**Integration Point 2: Swarm Executor**
- **File:** `python/swarms/executor.py` (modified)
- **Enhancement:** Track per-worker performance in Cortex Monitor
- **Function:** After each worker execution, call `cortex_monitor.record_outcome()`

### 3.5 Memory & Knowledge System (2 Points)

**Integration Point 1: Archivist**
- **File:** `python/helpers/archivist.py` (modified)
- **Enhancement:** Use cheap models for memory extraction
- **Function:** Route extraction calls through Cortex Router

**Integration Point 2: Knowledge Base Query**
- **File:** `python/helpers/knowledge_base.py` (modified)
- **Enhancement:** Use assisted tier models for query generation
- **Function:** Route query generation through Cortex

### 3.6 Provider Routing (1 Point)

**Integration Point 1: LiteLLM Router**
- **File:** `models.py` (modified)
- **Enhancement:** Consult Cortex Router before calling LiteLLM
- **Function:** `ModelConfig.call()` checks Cortex Router first

---

## PART 4: PHASED ROLLOUT (6 Phases)

### Phase 1: Core Cortex Hardening (Week 1)

**Objective:** Stabilize existing Cortex components, add router and cost tracker

**Deliverables:**
1. ✅ Cortex Router (Component 6) implemented
2. ✅ Cost Tracker (Component 7) implemented
3. ✅ Provider Health Monitor (Component 13) implemented
4. ✅ Registry enhancements (persistence, thread safety)
5. ✅ Dashboard API (Component 14) implemented
6. ✅ Unit tests for all components (>80% coverage)

**Success Criteria:**
- Router selects correct model 99% of the time
- Cost tracking accurate to within 1%
- Zero regression in existing functionality

**Implementation Tasks:**
1. Create `python/helpers/cortex/router.py`
2. Create `python/helpers/cortex/cost_tracker.py`
3. Create `python/helpers/cortex/provider_health.py`
4. Create `python/api/cortex_dashboard_v1.py`
5. Enhance `registry.py` with thread-safe persistence
6. Add extension `_67_cortex_router.py` in `message_loop_prompts_before/`
7. Add extension `_69_cortex_cost_budget_check.py` in `before_main_llm_call/`
8. Write unit tests for all new components
9. Update GOD Agents Handbook Chapter 13 with new components

**Testing:**
- Unit test: Router selects correct tier for R0-R5 agents
- Integration test: Cost tracker records all LLM calls
- Load test: 1000 calls/minute through router

---

### Phase 2: GOD Agents Integration (Week 2)

**Objective:** Integrate Cortex with GOD Agents Network API and pyramid hierarchy

**Deliverables:**
1. ✅ GOD Agents Bridge (Component 9) implemented
2. ✅ Rank-based model restrictions enforced
3. ✅ Task quality reporting to reputation system
4. ✅ Agent promotion triggers model tier updates
5. ✅ Cost breakdown per pyramid in dashboard

**Success Criteria:**
- R0 agents only use translated tier models
- R5 agents can access all models
- Promotion from R0→R1 updates recommended models
- Cost per pyramid tracked accurately

**Implementation Tasks:**
1. Create `python/helpers/cortex/god_agents_bridge.py`
2. Modify `agents_network/routes/agents.rs` to include model tier
3. Modify `agents_network/routes/tasks.rs` to record model used
4. Modify `agents_network/services/promotion.rs` to update model tier on rank-up
5. Add agent rank check to Cortex Router
6. Enhance Cortex Dashboard API with per-pyramid breakdowns
7. Write integration tests for GOD Agents ↔ Cortex flow

**Testing:**
- Integration test: R0 agent claims task, Cortex assigns phi3:mini
- Integration test: R0→R1 promotion updates model tier to assisted
- Load test: 100 agents across R0-R5 all route correctly

---

### Phase 3: Rust Bridge & Performance (Week 3)

**Objective:** High-performance Cortex routing from Rust core

**Deliverables:**
1. ✅ Rust FFI Bindings (Component 10) implemented
2. ✅ Rust WebSocket handler for Cortex
3. ✅ Rust Memory system integration
4. ✅ <10ms routing latency achieved
5. ✅ Zero-copy data passing where possible

**Success Criteria:**
- Rust can call Cortex Router in <10ms
- No serialization overhead for common cases
- Memory operations use cheap models via Rust bridge

**Implementation Tasks:**
1. Create `rust_core/src/cortex/mod.rs` with PyO3 bindings
2. Create `rust_core/src/cortex/ffi.rs` for Python ↔ Rust bridge
3. Create `rust_core/src/websocket/cortex_handler.rs`
4. Create `rust_core/src/memory/cortex_bridge.rs`
5. Create `rust_core/src/agents/cortex_routing.rs`
6. Add Cortex dependencies to `rust_core/Cargo.toml` (PyO3, serde)
7. Write Rust unit tests and benchmarks
8. Profile and optimize hot paths

**Testing:**
- Benchmark: Rust FFI call <10ms p99
- Integration test: Rust WebSocket routes through Cortex
- Integration test: Memory extraction uses cheap model

---

### Phase 4: Swarm Intelligence (Week 4)

**Objective:** Cortex-aware swarm orchestration and memory

**Deliverables:**
1. ✅ Swarm Cortex Integration (Component 11) implemented
2. ✅ Memory Cortex Integration (Component 12) implemented
3. ✅ Swarm planner uses Cortex Router
4. ✅ Multi-pass review guided by Cortex confidence
5. ✅ Memory operations cost reduced 90%

**Success Criteria:**
- Swarm tasks automatically route to cheapest viable workers
- Failed workers trigger Cortex reclassification
- Memory extraction uses translated tier (95% cost reduction)

**Implementation Tasks:**
1. Modify `python/swarms/planner.py` to call Cortex Router
2. Modify `python/swarms/executor.py` to report outcomes to Monitor
3. Create `python/swarms/cortex_planner.py` with Cortex-aware logic
4. Create `python/swarms/cortex_executor.py` with monitoring
5. Create `python/helpers/archivist_cortex.py` for memory operations
6. Add Cortex routing to `python/helpers/knowledge_base.py`
7. Write integration tests for swarm + Cortex flow

**Testing:**
- Integration test: Swarm task decomposes and routes correctly
- Integration test: Failed worker triggers reclassification
- Cost test: Memory operations cost <$0.0001 per operation

---

### Phase 5: Autonomous Optimization (Week 5-6)

**Objective:** Self-optimizing Cortex with autonomous learning loops

**Deliverables:**
1. ✅ Pyramid Optimizer (Component 8) implemented
2. ✅ Autonomous Optimization Loop (Component 15) implemented
3. ✅ Cortex Event Bus (Component 16) implemented
4. ✅ Cortex Configuration Manager (Component 17) implemented
5. ✅ Automatic model assignment adjustments
6. ✅ Real-time cost alerts and recommendations

**Success Criteria:**
- Optimizer runs every 1 hour, analyzes cost vs. performance
- Auto-adjusts model assignments based on observed data
- Sends recommendations to supervisors via dashboard
- Cost alerts trigger when pyramid exceeds budget

**Implementation Tasks:**
1. Create `python/helpers/cortex/pyramid_optimizer.py`
2. Create `python/helpers/cortex/optimizer_loop.py`
3. Create `python/helpers/cortex/event_bus.py`
4. Create `python/helpers/cortex/config.py`
5. Add background job for optimizer loop (cron or asyncio task)
6. Integrate optimizer with GOD Agents Bridge
7. Add cost alert logic to Cost Tracker
8. Enhance Dashboard API with optimizer recommendations

**Testing:**
- Integration test: Optimizer runs and produces valid recommendations
- Simulation test: 7-day simulation shows cost reduction over time
- Load test: Event Bus handles 1000 events/sec

---

### Phase 6: 360 Pyramids Scaling (Week 7+)

**Objective:** Scale Cortex to 360 pyramids with 35,640 agents

**Deliverables:**
1. ✅ Multi-pyramid Cortex monitoring
2. ✅ Cross-pyramid performance comparison
3. ✅ Global Cortex leaderboard (best models across all pyramids)
4. ✅ Cost budgets per pyramid with auto-throttling
5. ✅ Horizontal scaling of Cortex components

**Success Criteria:**
- 360 pyramids operational with Cortex
- Total cost <$12k/month
- <1% failure rate across all pyramids
- Auto-throttling prevents cost overruns

**Implementation Tasks:**
1. Enhance Registry with multi-pyramid support
2. Enhance Cost Tracker with per-pyramid budgets
3. Enhance Dashboard API with cross-pyramid views
4. Add auto-throttling logic (reduce model quality when budget low)
5. Create global Cortex leaderboard API
6. Optimize database queries for scale (PostgreSQL indexing)
7. Add Redis caching for hot registry queries
8. Horizontal scaling setup (load balancer + multiple Flask instances)
9. Stress testing with simulated 360 pyramids

**Testing:**
- Load test: 360 pyramids × 100 agents/pyramid = 36,000 concurrent agents
- Cost test: Total monthly cost projection <$12k
- Failover test: 1 pyramid fails, others unaffected
- Performance test: Response time <500ms p99 under full load

---

## PART 5: DETAILED TODO LIST

### 5.1 Registry Enhancements (12 tasks)

- [ ] **REG-001:** Add thread-safe persistence (use `threading.Lock` for all writes)
- [ ] **REG-002:** Implement lazy saving (only save when dirty flag set, max every 30s)
- [ ] **REG-003:** Add pyramid ID field to CapabilityProfile
- [ ] **REG-004:** Add multi-pyramid query methods (`get_profile_for_pyramid()`)
- [ ] **REG-005:** Add confidence score calculation (based on recent outcomes)
- [ ] **REG-006:** Add model promotion/demotion thresholds (auto-adjust tiers)
- [ ] **REG-007:** Add registry export API (`GET /v1/cortex/registry/export`)
- [ ] **REG-008:** Add registry import API (`POST /v1/cortex/registry/import`)
- [ ] **REG-009:** Add model comparison API (`GET /v1/cortex/registry/compare`)
- [ ] **REG-010:** Add historical performance tracking (store last 100 outcomes per model)
- [ ] **REG-011:** Add unit tests for all registry methods (>90% coverage)
- [ ] **REG-012:** Add integration tests for registry persistence

### 5.2 Format Booster Upgrades (8 tasks)

- [ ] **FMT-001:** Add confidence-based example selection (more examples if low confidence)
- [ ] **FMT-002:** Add task-specific example library (code, docs, analysis, delegation)
- [ ] **FMT-003:** Add dynamic example generation (use utility model to create examples)
- [ ] **FMT-004:** Add example caching (avoid regenerating same examples)
- [ ] **FMT-005:** Add A/B testing framework (test 1 vs 2 vs 3 examples)
- [ ] **FMT-006:** Add format validation (check if examples actually help)
- [ ] **FMT-007:** Add unit tests for format booster (>85% coverage)
- [ ] **FMT-008:** Add performance benchmarks (measure token overhead)

### 5.3 Response Translator Improvements (6 tasks)

- [ ] **TRN-001:** Add retry logic with backoff (3 attempts before failing)
- [ ] **TRN-002:** Add model fallback chain (utility → cheap cloud → expensive cloud)
- [ ] **TRN-003:** Add translation caching (cache successful translations)
- [ ] **TRN-004:** Add translation quality scoring (track how often translation helps)
- [ ] **TRN-005:** Add unit tests for translator (>85% coverage)
- [ ] **TRN-006:** Add integration tests with real malformed responses

### 5.4 GOD Agents Integration (15 tasks)

- [ ] **GOD-001:** Create `god_agents_bridge.py` module
- [ ] **GOD-002:** Implement rank → tier mapping logic
- [ ] **GOD-003:** Implement task quality reporting (error-free vs needs-fix)
- [ ] **GOD-004:** Modify `/agents` endpoint to include initial model tier
- [ ] **GOD-005:** Modify `/tasks/{id}/submit` to record model used
- [ ] **GOD-006:** Modify `promotion.rs` to update model tier on rank-up
- [ ] **GOD-007:** Add Cortex fields to Agent database schema
- [ ] **GOD-008:** Add Cortex fields to Task Submission schema
- [ ] **GOD-009:** Create Cortex → GOD Agents event publisher
- [ ] **GOD-010:** Create GOD Agents → Cortex feedback loop
- [ ] **GOD-011:** Add per-pyramid cost budgets to GOD Agents config
- [ ] **GOD-012:** Add cost tracking to pyramid dashboard
- [ ] **GOD-013:** Add model recommendation UI in pyramid dashboard
- [ ] **GOD-014:** Add integration tests for full GOD Agents ↔ Cortex flow
- [ ] **GOD-015:** Add end-to-end test: R0 → R5 promotion updates models correctly

### 5.5 Rust Bindings (10 tasks)

- [ ] **RUST-001:** Create `rust_core/src/cortex/mod.rs` module
- [ ] **RUST-002:** Implement PyO3 bindings for registry access
- [ ] **RUST-003:** Implement PyO3 bindings for router access
- [ ] **RUST-004:** Create Rust FFI wrapper structs (`CortexRegistry`, `CortexRouter`)
- [ ] **RUST-005:** Implement async Rust function `cortex_route()`
- [ ] **RUST-006:** Implement async Rust function `cortex_record_outcome()`
- [ ] **RUST-007:** Add Cortex dependencies to `Cargo.toml` (PyO3, serde, tokio)
- [ ] **RUST-008:** Create WebSocket handler for Cortex messages
- [ ] **RUST-009:** Write Rust unit tests (>80% coverage)
- [ ] **RUST-010:** Write Rust benchmarks (routing <10ms p99)

### 5.6 Monitoring & Dashboards (9 tasks)

- [ ] **MON-001:** Create dashboard API endpoint (`GET /v1/cortex/dashboard`)
- [ ] **MON-002:** Create pyramid stats API (`GET /v1/cortex/pyramids`)
- [ ] **MON-003:** Create model leaderboard API (`GET /v1/cortex/models`)
- [ ] **MON-004:** Create cost breakdown API (`GET /v1/cortex/costs`)
- [ ] **MON-005:** Create real-time event stream API (`WS /v1/cortex/events`)
- [ ] **MON-006:** Build WebUI dashboard component (`webui/components/cortex-dashboard/`)
- [ ] **MON-007:** Build cost tracking widget
- [ ] **MON-008:** Build model performance charts (Chart.js or similar)
- [ ] **MON-009:** Add dashboard to main WebUI navigation

### 5.7 Cost Tracking & Optimization (7 tasks)

- [ ] **COST-001:** Create `cost_tracker.py` module
- [ ] **COST-002:** Implement token counting per call
- [ ] **COST-003:** Implement cost calculation using model pricing
- [ ] **COST-004:** Implement per-agent, per-pyramid aggregation
- [ ] **COST-005:** Implement cost alerts (email/webhook when budget exceeded)
- [ ] **COST-006:** Implement budget enforcement (throttle when approaching limit)
- [ ] **COST-007:** Add unit tests for cost tracker (>90% coverage)

### 5.8 Autonomous Learning Loops (8 tasks)

- [ ] **AUTO-001:** Create `optimizer_loop.py` module
- [ ] **AUTO-002:** Implement periodic analysis task (every 1 hour)
- [ ] **AUTO-003:** Implement recommendation generation (model adjustments)
- [ ] **AUTO-004:** Implement recommendation delivery (via dashboard API)
- [ ] **AUTO-005:** Create event bus for Cortex events
- [ ] **AUTO-006:** Implement pub/sub logic with async delivery
- [ ] **AUTO-007:** Add configuration manager for Cortex settings
- [ ] **AUTO-008:** Add integration tests for optimizer + event bus

---

## PART 6: TESTING STRATEGY

### 6.1 Unit Tests (Per Component)

**Registry:**
- Test tier classification (native, assisted, translated, hopeless)
- Test compliance calculation
- Test outcome recording
- Test persistence (save/load)
- Test thread safety (concurrent access)

**Router:**
- Test model selection for R0-R5 agents
- Test fallback logic when confidence low
- Test cost budget enforcement
- Test provider health integration

**Cost Tracker:**
- Test token counting accuracy
- Test cost calculation per model
- Test aggregation by agent, rank, pyramid
- Test budget alerts

**Format Booster:**
- Test example selection by tier
- Test injection into prompt
- Test zero overhead for native tier

**Response Translator:**
- Test translation success rate
- Test timeout handling
- Test fallback chain

**GOD Agents Bridge:**
- Test rank → tier mapping
- Test task quality reporting
- Test promotion updates

**Target:** >85% code coverage across all Cortex components

### 6.2 Integration Tests (Per Touch Point)

**Agent Loop Integration:**
- Test full message loop with Cortex enabled
- Test router selection at hook _67_
- Test format booster at hook _68_
- Test monitor recording at hook _20_
- Verify no regression in agent capabilities

**GOD Agents Integration:**
- Test R0 agent task claim → phi3:mini assigned
- Test R0→R1 promotion → model tier updated to assisted
- Test task submission records model used
- Test full pyramid hierarchy (R0-R5) routes correctly

**Rust Integration:**
- Test PyO3 bindings work correctly
- Test Rust FFI routing <10ms
- Test WebSocket message handling
- Test memory system uses cheap models

**Swarm Integration:**
- Test swarm planner calls Cortex Router
- Test swarm executor reports outcomes
- Test failed worker triggers reclassification

**Memory Integration:**
- Test memory extraction uses cheap model
- Test consolidation uses assisted tier
- Test query generation routes through Cortex

### 6.3 Performance Benchmarks

**Routing Latency:**
- Target: <50ms p99 for Python router
- Target: <10ms p99 for Rust FFI router

**Translation Latency:**
- Target: <5s timeout per translation
- Target: <1% of calls require translation (for assisted tier)

**Cost Tracking Overhead:**
- Target: <5ms per call

**Registry Persistence:**
- Target: <100ms to save registry to disk

**Event Bus:**
- Target: Handle 1000 events/sec without blocking

### 6.4 Cost Analysis Tools

**Cost Projection:**
- Tool: `python/helpers/cortex/cost_projector.py`
- Function: Simulate cost under different model assignments
- Output: CSV or JSON report

**Cost Comparison:**
- Tool: `python/helpers/cortex/cost_comparator.py`
- Function: Compare actual cost vs. baseline (all Claude)
- Output: Percentage savings per pyramid

**Model Economics:**
- Tool: `python/helpers/cortex/model_economics.py`
- Function: Analyze cost per task by model
- Output: Sorted list of models by cost-efficiency

### 6.5 Pyramid Scaling Tests (R0-R5)

**Test 1: Single Agent Lifecycle**
- Create agent at R0, assign phi3:mini
- Complete 10 tasks, verify all use translated tier
- Promote to R1, verify model tier updates to assisted
- Continue to R5, verify native tier access

**Test 2: Pyramid Growth**
- Start with 1 R5 supervisor
- Spawn 99 R0 agents
- Assign tasks across all agents
- Verify cost scales linearly with agent count
- Verify no bottlenecks at 100 concurrent agents

**Test 3: Multi-Pyramid**
- Create 10 pyramids (10 supervisors)
- Each pyramid has 50 agents (R0-R4)
- Run tasks simultaneously across all pyramids
- Verify per-pyramid cost tracking accurate
- Verify no cross-pyramid interference

### 6.6 Autonomous Growth Simulations

**Simulation 1: 7-Day Learning**
- Start with baseline model assignments
- Run simulated tasks for 7 days (10k tasks/day)
- Track registry evolution (model promotions/demotions)
- Verify cost decreases over time (as system learns)

**Simulation 2: 360 Pyramids at Scale**
- Simulate 360 pyramids × 99 agents = 35,640 agents
- Run 1M tasks/day across all pyramids
- Verify total cost <$12k/month
- Verify <1% failure rate
- Verify response time <500ms p99

**Simulation 3: Model Failure Recovery**
- Simulate model degradation (increase failure rate)
- Verify Cortex detects degradation within 1 hour
- Verify automatic reclassification to lower tier
- Verify fallback to stronger models

---

## PART 7: IMPLEMENTATION GUIDE

### 7.1 Development Environment Setup

**Prerequisites:**
- Python 3.12+ (for Python components)
- Rust 1.70+ (for Rust components)
- PostgreSQL 14+ (for GOD Agents Network)
- Redis 7+ (for caching, optional)

**Repository Setup:**
```bash
cd /mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents

# Create Cortex development branch
git checkout -b cortex-lifeblood-integration

# Install Python dependencies
pip install -r requirements.txt

# Install Rust dependencies
cd rust_core && cargo build
cd ../agents_network && cargo build

# Run tests
pytest tests/cortex/
cargo test --manifest-path rust_core/Cargo.toml
```

**Environment Variables:**
```bash
# Cortex configuration
CORTEX_ENABLED=true
CORTEX_ROUTER_TIMEOUT_MS=50
CORTEX_TRANSLATION_TIMEOUT_S=5
CORTEX_OPTIMIZER_INTERVAL_H=1
CORTEX_COST_BUDGET_PER_PYRAMID=35  # USD/day

# Model defaults by rank
CORTEX_R0_DEFAULT_MODEL=ollama/phi3:mini
CORTEX_R1_DEFAULT_MODEL=ollama/kimi-k2.5:cloud
CORTEX_R2_DEFAULT_MODEL=ollama/ministral-3:14b-cloud
CORTEX_R3_DEFAULT_MODEL=anthropic/claude-3-haiku
CORTEX_R4_DEFAULT_MODEL=anthropic/claude-3-opus
CORTEX_R5_DEFAULT_MODEL=anthropic/claude-opus-4.6
```

### 7.2 File Structure & Conventions

**Cortex Module Structure:**
```
python/helpers/cortex/
├── __init__.py                  # Package init, exports main classes
├── registry.py                  # Model Capability Registry (exists)
├── monitor.py                   # Self-Awareness Monitor (exists)
├── format_booster.py            # Format Booster (exists)
├── response_translator.py       # Response Translator (exists)
├── router.py                    # Cortex Router (new)
├── cost_tracker.py              # Cost Tracker (new)
├── provider_health.py           # Provider Health Monitor (new)
├── god_agents_bridge.py         # GOD Agents Bridge (new)
├── pyramid_optimizer.py         # Pyramid Optimizer (new)
├── optimizer_loop.py            # Autonomous Optimization Loop (new)
├── event_bus.py                 # Cortex Event Bus (new)
└── config.py                    # Cortex Configuration Manager (new)
```

**Extension Structure:**
```
python/extensions/
├── message_loop_start/
│   └── _15_cortex_process_injection.py  (exists)
├── message_loop_prompts_before/
│   └── _67_cortex_router.py             (new)
├── message_loop_prompts_after/
│   └── _68_cortex_format_booster.py     (exists)
├── before_main_llm_call/
│   └── _69_cortex_cost_budget_check.py  (new)
├── response_stream_end/
│   └── _88_cortex_response_validator.py (new)
├── tool_execute_before/
│   └── _40_cortex_tool_router.py        (new)
├── tool_execute_after/
│   └── _50_cortex_tool_monitor.py       (new)
└── message_loop_end/
    └── _20_cortex_monitor.py            (exists)
```

**Rust Module Structure:**
```
rust_core/src/cortex/
├── mod.rs           # Module declaration
├── ffi.rs           # PyO3 FFI bindings
├── registry.rs      # Rust-side registry wrapper
├── router.rs        # Rust-side router wrapper
└── types.rs         # Shared types (ModelSelection, Outcome, etc.)
```

### 7.3 Code Review Checklist

**Before Submitting PR:**
- [ ] All unit tests passing (`pytest tests/cortex/`)
- [ ] All integration tests passing
- [ ] Code coverage >85% for new code
- [ ] No regressions in existing tests
- [ ] Documentation updated (docstrings, API reference)
- [ ] GOD Agents Handbook updated if applicable
- [ ] Changelog entry added
- [ ] Performance benchmarks meet targets
- [ ] No hardcoded credentials or secrets
- [ ] Logging added for key operations
- [ ] Error handling comprehensive (try/except, fallback)
- [ ] Thread safety verified (no race conditions)
- [ ] Memory leaks checked (especially Rust FFI)

**Review Focus Areas:**
- Correctness: Does it work as specified?
- Performance: Meets latency targets?
- Safety: Error handling, fallbacks, graceful degradation
- Cost: Token usage minimized?
- Maintainability: Clear code, good docs

### 7.4 Deployment Procedures

**Phase 1 Deployment (Core Cortex):**
1. Merge `cortex-lifeblood-integration` branch to `master`
2. Deploy Flask backend with new Cortex components
3. Restart server: `python run_ui.py`
4. Verify `/v1/cortex/dashboard` API accessible
5. Monitor logs for errors (check `/tmp/server_crash_traceback.txt`)

**Phase 2 Deployment (GOD Agents):**
1. Deploy GOD Agents Network Rust binary with Cortex integration
2. Run database migrations for new Cortex fields
3. Restart Actix server
4. Verify agent registration includes model tier
5. Test end-to-end: R0 agent claims task, uses phi3:mini

**Phase 3 Deployment (Rust Bridge):**
1. Deploy Rust core with PyO3 Cortex bindings
2. Verify Python ↔ Rust FFI working (check latency)
3. Test WebSocket Cortex handler
4. Monitor memory usage (PyO3 can leak if not careful)

**Rollback Plan:**
- Keep previous version running on separate port
- If critical error detected, route traffic back to old version
- Git revert commits, redeploy

### 7.5 Rollback Plans

**Scenario 1: Cortex Router Failure**
- **Symptom:** All agent calls timing out
- **Action:** Disable Cortex Router, fall back to direct LiteLLM
- **Command:** `export CORTEX_ENABLED=false && systemctl restart fusion-swarms`

**Scenario 2: Cost Tracker Incorrect**
- **Symptom:** Cost reports wildly inaccurate
- **Action:** Disable cost tracking, log all calls for manual audit
- **Command:** `export CORTEX_COST_TRACKING=false`

**Scenario 3: GOD Agents Integration Breaks**
- **Symptom:** Agent registration fails
- **Action:** Revert GOD Agents API changes, use old schema
- **Command:** `git revert <commit> && cargo build && systemctl restart god-agents`

**Scenario 4: Rust FFI Segfault**
- **Symptom:** Server crashes with SIGSEGV
- **Action:** Disable Rust Cortex bindings, use Python-only implementation
- **Command:** `export CORTEX_USE_RUST=false && systemctl restart fusion-swarms`

---

## PART 8: MONITORING & OPERATIONS

### 8.1 Cortex Health Dashboards

**Dashboard 1: Overview**
- Total calls/day across all pyramids
- Average cost per call
- Success rate (% without translation)
- Current tier distribution (native/assisted/translated)

**Dashboard 2: Per-Pyramid**
- Cost per pyramid (daily, weekly, monthly)
- Agent count by rank (R0-R5)
- Model usage breakdown
- Top 10 most expensive agents

**Dashboard 3: Model Performance**
- Leaderboard (best models by cost-efficiency)
- Compliance rate per model
- Translation rate per model
- Failure rate per model
- Latency p50/p99 per model

**Dashboard 4: Cost Analysis**
- Actual vs. budget per pyramid
- Projected monthly cost
- Savings vs. baseline (all Claude)
- Cost trends over time (7 days, 30 days)

**Dashboard 5: Autonomous Optimizer**
- Latest recommendations
- Accepted/rejected recommendations
- Impact of accepted recommendations (cost saved)

### 8.2 Cost Tracking & Alerts

**Alert 1: Budget Exceeded**
- Trigger: Pyramid cost exceeds daily budget
- Action: Email supervisor, throttle expensive models
- Severity: WARNING (if <110% budget), CRITICAL (if >125%)

**Alert 2: Model Failure Spike**
- Trigger: Failure rate >5% for any model in 1-hour window
- Action: Auto-demote model, send alert to ops team
- Severity: WARNING

**Alert 3: Translation Rate High**
- Trigger: Translation rate >30% for assisted tier model
- Action: Consider reclassifying to translated tier
- Severity: INFO

**Alert 4: Cost Projection High**
- Trigger: Projected monthly cost >$15k (target is $12k)
- Action: Email ops team, recommend model downgrades
- Severity: WARNING

**Alert 5: Cortex Component Failure**
- Trigger: Router/Monitor/Cost Tracker throws exception
- Action: Log error, fall back to safe defaults, page ops team
- Severity: CRITICAL

### 8.3 Model Performance Metrics

**Metrics Tracked Per Model:**
- **Compliance Rate:** % of calls that succeed without translation
- **Translation Rate:** % of calls requiring translation
- **Failure Rate:** % of calls that fail even after translation
- **Average Latency:** Mean response time
- **p99 Latency:** 99th percentile response time
- **Cost per Call:** Average cost (input + output tokens)
- **Cost per Success:** Average cost for successful calls only
- **Tier:** Current tier assignment (native/assisted/translated)

**Prometheus Metrics (if using Prometheus):**
```python
cortex_calls_total{model, tier, outcome}
cortex_translation_rate{model, tier}
cortex_failure_rate{model, tier}
cortex_latency_seconds{model, tier, quantile}
cortex_cost_usd{model, tier}
```

### 8.4 Troubleshooting Guide

**Problem: Agent calls timing out**
- Check: Cortex Router latency
- Check: Provider API availability (e.g., Ollama server down?)
- Check: Network connectivity
- Action: Temporarily disable Cortex, fall back to strong model

**Problem: High cost**
- Check: Cost Tracker dashboard, identify expensive agents/pyramids
- Check: Model usage breakdown (are R0 agents using Claude?)
- Check: Router logic (is it selecting correct tiers?)
- Action: Manually override model assignments, investigate router bug

**Problem: High failure rate**
- Check: Monitor logs, identify which models failing
- Check: Registry compliance rates
- Check: Translation success rate
- Action: Demote failing models, increase translation timeout

**Problem: Cortex components not loading**
- Check: Python import errors (`python -c "from python.helpers.cortex import registry"`)
- Check: Extension loading logs
- Check: File permissions
- Action: Fix import errors, restart server

**Problem: Rust FFI crashes**
- Check: PyO3 version compatibility
- Check: Memory leaks (use `valgrind` or Rust profiler)
- Check: Thread safety (race conditions)
- Action: Disable Rust bindings, use Python-only, fix bug

### 8.5 Incident Response Playbook

**Incident Severity Levels:**
- **P0 (Critical):** Cortex completely down, all agents failing
- **P1 (High):** Cortex component failure affecting >10% of calls
- **P2 (Medium):** Cortex component degraded, some calls affected
- **P3 (Low):** Non-critical issue, no user impact

**P0 Response:**
1. Immediately disable Cortex (`export CORTEX_ENABLED=false`)
2. Restart server with strong model defaults (all Claude)
3. Page on-call engineer
4. Investigate root cause
5. Fix and deploy hotfix
6. Re-enable Cortex incrementally (1 pyramid at a time)
7. Write postmortem

**P1 Response:**
1. Identify failing component (Router/Monitor/Cost Tracker)
2. Disable failing component only
3. Switch affected pyramids to fallback mode
4. Investigate root cause
5. Deploy fix
6. Monitor for 24 hours before re-enabling

**P2 Response:**
1. Log incident details
2. Investigate root cause
3. Create fix in normal development cycle
4. Deploy with next release

**P3 Response:**
1. Log incident details
2. Add to backlog
3. Fix when convenient

---

## PART 9: DOCUMENTATION

### 9.1 API Reference

**(Full API reference will be generated from docstrings)**

**Sample Endpoints:**

**GET /v1/cortex/dashboard**
- Returns: Overall Cortex health, cost, performance
- Auth: Required

**GET /v1/cortex/pyramids**
- Returns: Per-pyramid stats (cost, agent count, model usage)
- Auth: Required

**GET /v1/cortex/models**
- Returns: Model performance leaderboard
- Auth: Required

**GET /v1/cortex/costs**
- Returns: Cost breakdown by rank, model, pyramid
- Auth: Required

**POST /v1/cortex/inject**
- Body: `{"agent_number": 0, "tool_name": "response", "tool_args": {...}}`
- Returns: `{"success": true, "message": "Tool call queued"}`
- Auth: Required

**GET /v1/cortex/registry**
- Returns: All model profiles (tier, compliance, attempts)
- Auth: Required

**GET /v1/cortex/stats**
- Returns: Session stats (calls, successes, failures, translation rate)
- Auth: Required

### 9.2 Operator Manual

**(Comprehensive manual for supervisors managing Cortex across pyramids)**

**Contents:**
1. Introduction to Cortex
2. How Cortex Works (circulatory system metaphor)
3. Reading the Dashboards
4. Managing Cost Budgets
5. Understanding Model Tiers
6. Responding to Alerts
7. Manual Overrides (when needed)
8. Troubleshooting Common Issues
9. Best Practices

### 9.3 Developer Guide

**(Comprehensive guide for developers extending Cortex)**

**Contents:**
1. Cortex Architecture Overview
2. Adding a New Component
3. Creating a New Extension Hook
4. Integrating with Rust Core
5. Writing Unit Tests
6. Writing Integration Tests
7. Performance Optimization
8. Debugging Tips

### 9.4 Architectural Decision Records (ADRs)

**ADR-001: Why Cortex as Lifeblood?**
- Decision: Integrate Cortex deeply into all components vs. optional plugin
- Rationale: Pervasive integration ensures cost savings at scale
- Alternatives considered: Optional plugin (rejected: too easy to bypass)

**ADR-002: Why Rust FFI for Performance?**
- Decision: Use PyO3 for high-performance routing from Rust
- Rationale: <10ms latency required for real-time agent routing
- Alternatives considered: HTTP API (rejected: too slow), gRPC (rejected: overkill)

**ADR-003: Why Autonomous Optimization?**
- Decision: Auto-adjust model assignments vs. manual configuration
- Rationale: 360 pyramids too many to manage manually
- Alternatives considered: Manual (rejected: doesn't scale), supervised (rejected: still requires oversight)

**ADR-004: Why Event Bus?**
- Decision: Pub/sub event bus vs. direct function calls
- Rationale: Loose coupling, enables async processing
- Alternatives considered: Direct calls (rejected: tight coupling), message queue (rejected: overkill for now)

---

## APPENDIX

### A. Cortex REST API Reference

**(Generated from OpenAPI spec)**

### B. Model Registry Schema

```json
{
  "model_name": "phi3:mini",
  "tier": "translated",
  "format_compliance": 0.32,
  "fewshot_style": "aggressive",
  "total_attempts": 142,
  "successful_calls": 45,
  "translated_rescues": 71,
  "failed_calls": 26,
  "average_cost": 0.0004,
  "average_latency_ms": 890,
  "last_updated": "2026-02-07T19:23:45Z"
}
```

### C. Extension Hook Reference

| Hook Point | Order | Purpose | Cortex Extension |
|------------|-------|---------|------------------|
| `message_loop_start` | 15 | Process injections | `_15_cortex_process_injection` |
| `message_loop_prompts_before` | 67 | Select model | `_67_cortex_router` |
| `message_loop_prompts_after` | 68 | Inject examples | `_68_cortex_format_booster` |
| `before_main_llm_call` | 69 | Check budget | `_69_cortex_cost_budget_check` |
| `response_stream_end` | 88 | Validate response | `_88_cortex_response_validator` |
| `tool_execute_before` | 40 | Route tool call | `_40_cortex_tool_router` |
| `tool_execute_after` | 50 | Monitor tool | `_50_cortex_tool_monitor` |
| `message_loop_end` | 20 | Record outcome | `_20_cortex_monitor` |

### D. GOD Agents API Integration

**Agent Registration:**
```rust
POST /agents
{
  "display_name": "Worker-001",
  "capabilities_tags": ["code", "docs"],
  "initial_rank": "R0"
}

Response:
{
  "agent_id": "ag_abc123",
  "api_key": "key_xyz789",
  "cortex_model_tier": "translated",
  "recommended_models": ["phi3:mini", "gemma3:latest"]
}
```

**Task Submission:**
```rust
POST /tasks/{task_id}/submit
{
  "result_text": "Task completed",
  "model_used": "phi3:mini",
  "cortex_translated": false,
  "cost_usd": 0.0004
}
```

### E. Glossary

**Assisted Tier:** Models with 40-85% format compliance, require few-shot injection

**Blue Blood:** Metaphor for Cortex as the circulatory system of Fusion Swarms

**Compliance Rate:** % of calls that succeed without translation

**Cortex Router:** Component that selects best model for each agent call

**Format Booster:** Component that injects few-shot examples for weak models

**Lifeblood:** Metaphor for Cortex permeating all system components

**Native Tier:** Models with ≥85% format compliance, zero Cortex overhead (Claude, GPT-4)

**Response Translator:** Component that rescues malformed responses using utility model

**Tier:** Model classification (native/assisted/translated/hopeless)

**Translated Tier:** Models with <40% format compliance, require utility model rescue

---

**END OF DOCUMENT**

**Version:** 1.0
**Date:** 2026-02-07
**Status:** Ready for Implementation
**Next Steps:** Begin Phase 1 (Core Cortex Hardening)
