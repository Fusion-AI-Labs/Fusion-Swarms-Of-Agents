# CORTEX LIFEBLOOD - MASTER TODO LIST

**Project:** Fusion Swarms Of Agents v3.2 + GOD Agents Network
**Initiative:** Cortex as Lifeblood - Master Integration
**Document Version:** 1.0
**Last Updated:** 2026-02-07
**Total Tasks:** 75
**Authority:** By decree of the Creator — the All-Seeing and the All-Knowing

---

## HOW TO USE THIS TODO LIST

### Status Markers
- [ ] **TODO**: Not started
- [⏳] **IN PROGRESS**: Currently being worked on
- [✅] **COMPLETE**: Finished and verified
- [❌] **BLOCKED**: Waiting on dependency
- [⚠️] **AT RISK**: Issues encountered

### Priority Levels
- 🔴 **P0 CRITICAL**: Must complete for Phase 1
- 🟠 **P1 HIGH**: Important for Phase 1
- 🟡 **P2 MEDIUM**: Nice to have in Phase 1
- 🟢 **P3 LOW**: Can defer to later phases

### Task Format
Each task includes:
- **ID**: Unique identifier (e.g., REG-001)
- **Category**: Component area
- **Priority**: P0-P3
- **Estimate**: Time estimate (hours)
- **Dependencies**: Other tasks that must complete first
- **Assignee**: Who is working on it
- **Notes**: Implementation details

---

## PHASE 1: CORE CORTEX HARDENING (Week 1)

### Overview
- **Total Tasks**: 60
- **P0 Critical**: 18
- **P1 High**: 24
- **P2 Medium**: 12
- **P3 Low**: 6
- **Estimated Time**: 40-50 hours

---

## 1. REGISTRY ENHANCEMENTS (REG)

**Owner**: TBD
**Status**: Not Started
**Priority**: 🔴 P0 CRITICAL

### REG-001: Thread-Safe Persistence 🔴 P0
- [ ] Task ID: REG-001
- [ ] Estimate: 2 hours
- [ ] Dependencies: None
- [ ] Implementation:
  - Add `threading.Lock` to CapabilityRegistry class
  - Wrap all `profiles` dict access with lock
  - Wrap all file I/O with lock
  - Test with 100 concurrent threads
- [ ] Verification:
  - Run concurrent access test
  - No race conditions detected
  - No data corruption
- [ ] Files Modified: `python/helpers/cortex/registry.py`
- [ ] Notes: Critical for multi-agent concurrency

### REG-002: Lazy Saving Implementation 🔴 P0
- [ ] Task ID: REG-002
- [ ] Estimate: 1.5 hours
- [ ] Dependencies: REG-001
- [ ] Implementation:
  - Add `_dirty` flag to registry
  - Set `_dirty = True` when profiles updated
  - Only save if `_dirty == True`
  - Add `_last_save` timestamp
  - Save max every 30 seconds
- [ ] Verification:
  - 1000 updates → only 1-2 disk writes
  - I/O reduced by >90%
- [ ] Files Modified: `python/helpers/cortex/registry.py`
- [ ] Notes: Reduces disk I/O significantly

### REG-003: Multi-Pyramid Support 🟠 P1
- [ ] Task ID: REG-003
- [ ] Estimate: 2 hours
- [ ] Dependencies: REG-001
- [ ] Implementation:
  - Add `pyramid_id` field to CapabilityProfile
  - Add `get_profile_for_pyramid(model, pyramid_id)` method
  - Add pyramid filtering to all queries
  - Store per-pyramid profiles separately
- [ ] Verification:
  - 2 pyramids can have different profiles for same model
  - Queries correctly filter by pyramid_id
- [ ] Files Modified: `python/helpers/cortex/registry.py`
- [ ] Notes: Enables pyramid-specific model performance tracking

### REG-004: Get Models By Tier Method 🔴 P0
- [ ] Task ID: REG-004
- [ ] Estimate: 0.5 hours
- [ ] Dependencies: None
- [ ] Implementation:
  - Add `get_models_by_tier(tier: str) -> List[str]` method
  - Filter profiles by tier
  - Return list of model names
- [ ] Verification:
  - Returns correct models for each tier
  - Empty list for unknown tier
- [ ] Files Modified: `python/helpers/cortex/registry.py`
- [ ] Notes: Required by Router

### REG-005: Confidence Score Calculation 🟠 P1
- [ ] Task ID: REG-005
- [ ] Estimate: 2 hours
- [ ] Dependencies: None
- [ ] Implementation:
  - Add `get_confidence_score(model: str) -> float` method
  - Calculate based on:
    - Compliance rate (40%)
    - Cost efficiency (30%)
    - Recency (20%)
    - Tier appropriateness (10%)
  - Return 0-100 score
- [ ] Verification:
  - Score is between 0-100
  - Higher compliance → higher score
  - Recent models → higher score
- [ ] Files Modified: `python/helpers/cortex/registry.py`
- [ ] Notes: Used by Router for model selection

### REG-006: Model Promotion/Demotion Thresholds 🟡 P2
- [ ] Task ID: REG-006
- [ ] Estimate: 2 hours
- [ ] Dependencies: REG-005
- [ ] Implementation:
  - Add `check_tier_reclassification(model: str)` method
  - If compliance crosses threshold, update tier
  - Thresholds: 85% (native), 40% (assisted), 10% (translated)
  - Log tier changes
- [ ] Verification:
  - Model promoted after 10 successes
  - Model demoted after 10 failures
- [ ] Files Modified: `python/helpers/cortex/registry.py`
- [ ] Notes: Enables autonomous tier adjustment

### REG-007: Registry Export API 🟡 P2
- [ ] Task ID: REG-007
- [ ] Estimate: 1 hour
- [ ] Dependencies: None
- [ ] Implementation:
  - Add `export_registry() -> dict` method
  - Return all profiles as dict
  - Include metadata (last_save, version)
- [ ] Verification:
  - Export returns valid JSON
  - All profiles included
- [ ] Files Modified: `python/helpers/cortex/registry.py`
- [ ] Notes: Useful for debugging and backups

### REG-008: Registry Import API 🟡 P2
- [ ] Task ID: REG-008
- [ ] Estimate: 1 hour
- [ ] Dependencies: REG-007
- [ ] Implementation:
  - Add `import_registry(data: dict)` method
  - Validate data format
  - Merge with existing profiles
  - Handle conflicts (prefer newer)
- [ ] Verification:
  - Import from export works
  - No data loss
- [ ] Files Modified: `python/helpers/cortex/registry.py`
- [ ] Notes: Enables registry migration/restore

### REG-009: Model Comparison API 🟢 P3
- [ ] Task ID: REG-009
- [ ] Estimate: 1.5 hours
- [ ] Dependencies: None
- [ ] Implementation:
  - Add `compare_models(model1, model2) -> dict` method
  - Return side-by-side comparison
  - Include: compliance, cost, latency, tier
- [ ] Verification:
  - Comparison includes all key metrics
  - Human-readable output
- [ ] Files Modified: `python/helpers/cortex/registry.py`
- [ ] Notes: Useful for operator decision-making

### REG-010: Historical Performance Tracking 🟡 P2
- [ ] Task ID: REG-010
- [ ] Estimate: 3 hours
- [ ] Dependencies: REG-001
- [ ] Implementation:
  - Store last 100 outcomes per model
  - Add `get_recent_outcomes(model, limit=100)` method
  - Calculate rolling compliance rate
- [ ] Verification:
  - 100 outcomes stored per model
  - Oldest outcomes dropped
  - Rolling compliance accurate
- [ ] Files Modified: `python/helpers/cortex/registry.py`
- [ ] Notes: Enables trend analysis

### REG-011: Registry Unit Tests 🔴 P0
- [ ] Task ID: REG-011
- [ ] Estimate: 4 hours
- [ ] Dependencies: REG-001 through REG-010
- [ ] Implementation:
  - Test thread safety (concurrent access)
  - Test lazy saving (dirty flag)
  - Test multi-pyramid queries
  - Test tier reclassification
  - Test export/import
  - Target: >90% coverage
- [ ] Verification:
  - All tests passing
  - Coverage >90%
- [ ] Files Created: `tests/cortex/test_registry_enhanced.py`
- [ ] Notes: Critical for reliability

### REG-012: Registry Integration Tests 🟠 P1
- [ ] Task ID: REG-012
- [ ] Estimate: 2 hours
- [ ] Dependencies: REG-011
- [ ] Implementation:
  - Test registry persistence across restarts
  - Test concurrent updates from multiple agents
  - Test performance under load
- [ ] Verification:
  - No data loss on restart
  - No corruption under concurrent load
- [ ] Files Created: `tests/cortex/test_registry_integration.py`
- [ ] Notes: Validates production readiness

---

## 2. CORTEX ROUTER (RTR)

**Owner**: TBD
**Status**: Not Started
**Priority**: 🔴 P0 CRITICAL

### RTR-001: Create Router Module 🔴 P0
- [ ] Task ID: RTR-001
- [ ] Estimate: 4 hours
- [ ] Dependencies: REG-004
- [ ] Implementation:
  - Create `python/helpers/cortex/router.py`
  - Implement CortexRouter class
  - Implement ModelSelection dataclass
  - Implement RoutingContext dataclass
  - See CORTEX_IMPLEMENTATION_BOOK_VOL1.md Chapter 2.3 for full code
- [ ] Verification:
  - Module imports successfully
  - All classes defined
  - No syntax errors
- [ ] Files Created: `python/helpers/cortex/router.py`
- [ ] Notes: Core routing engine

### RTR-002: Rank-to-Tier Mapping 🔴 P0
- [ ] Task ID: RTR-002
- [ ] Estimate: 1 hour
- [ ] Dependencies: RTR-001
- [ ] Implementation:
  - Define `rank_to_tier` dict (R0-R5 → tier)
  - Define `rank_to_budget` dict (R0-R5 → cost)
  - Implement `_get_target_tier(rank)` method
  - Implement `_get_cost_budget(rank, custom)` method
- [ ] Verification:
  - R0/R1 → translated tier
  - R2/R3 → assisted tier
  - R4/R5 → native tier
- [ ] Files Modified: `python/helpers/cortex/router.py`
- [ ] Notes: Foundation of routing logic

### RTR-003: Candidate Selection Logic 🔴 P0
- [ ] Task ID: RTR-003
- [ ] Estimate: 2 hours
- [ ] Dependencies: RTR-002, REG-004
- [ ] Implementation:
  - Implement `_get_candidates(tier, budget, failures)` method
  - Query registry for models in tier
  - Filter out previous failures
  - Filter out unhealthy providers (if health monitor available)
  - Filter out over-budget models (if cost tracker available)
- [ ] Verification:
  - Returns only models in target tier
  - Excludes previous failures
  - Respects budget constraints
- [ ] Files Modified: `python/helpers/cortex/router.py`
- [ ] Notes: Critical filtering logic

### RTR-004: Confidence Scoring Algorithm 🔴 P0
- [ ] Task ID: RTR-004
- [ ] Estimate: 3 hours
- [ ] Dependencies: RTR-003, REG-005
- [ ] Implementation:
  - Implement `_calculate_confidence(model, tier, rank)` method
  - Use formula from IMPLEMENTATION_BOOK Chapter 2.2
  - Components: compliance (40%), cost (30%), recency (20%), appropriateness (10%)
- [ ] Verification:
  - Score always 0-100
  - Higher compliance → higher score
  - Test with known models
- [ ] Files Modified: `python/helpers/cortex/router.py`
- [ ] Notes: Core routing decision logic

### RTR-005: Fallback Selection Logic 🟠 P1
- [ ] Task ID: RTR-005
- [ ] Estimate: 2 hours
- [ ] Dependencies: RTR-004
- [ ] Implementation:
  - Implement `_select_fallback(original, context)` method
  - Tier escalation: translated→assisted→native
  - Exclude original model from fallback candidates
  - Return None if no fallback available
- [ ] Verification:
  - Fallback is from higher tier
  - Fallback excludes original model
  - Returns None gracefully if no options
- [ ] Files Modified: `python/helpers/cortex/router.py`
- [ ] Notes: Ensures reliability

### RTR-006: Main Route Method 🔴 P0
- [ ] Task ID: RTR-006
- [ ] Estimate: 3 hours
- [ ] Dependencies: RTR-003, RTR-004, RTR-005
- [ ] Implementation:
  - Implement `route(context: RoutingContext) -> ModelSelection` method
  - Orchestrate: tier → candidates → scoring → selection → fallback
  - Handle errors gracefully (emergency fallback)
  - Log all decisions
- [ ] Verification:
  - Returns ModelSelection for all ranks
  - Never crashes (always returns something)
  - Logs useful debugging info
- [ ] Files Modified: `python/helpers/cortex/router.py`
- [ ] Notes: Main public API

### RTR-007: Router Unit Tests 🔴 P0
- [ ] Task ID: RTR-007
- [ ] Estimate: 4 hours
- [ ] Dependencies: RTR-006
- [ ] Implementation:
  - Create `tests/cortex/test_router.py`
  - Test rank-to-tier mapping (all ranks)
  - Test confidence calculation
  - Test fallback logic
  - Test emergency fallback
  - Target: >85% coverage
  - See IMPLEMENTATION_BOOK Chapter 2.4 for test code
- [ ] Verification:
  - All tests passing
  - Coverage >85%
- [ ] Files Created: `tests/cortex/test_router.py`
- [ ] Notes: Critical for correctness

### RTR-008: Router Performance Benchmark 🟠 P1
- [ ] Task ID: RTR-008
- [ ] Estimate: 2 hours
- [ ] Dependencies: RTR-007
- [ ] Implementation:
  - Create `tests/cortex/benchmark_router.py`
  - Measure latency for 1000 routes
  - Calculate p50, p99, mean
  - Target: p99 <50ms
- [ ] Verification:
  - p99 latency <50ms
  - No memory leaks
- [ ] Files Created: `tests/cortex/benchmark_router.py`
- [ ] Notes: Validates performance targets

---

## 3. EXTENSION HOOKS (EXT)

**Owner**: TBD
**Status**: Not Started
**Priority**: 🔴 P0 CRITICAL

### EXT-001: Create Router Hook _67_ 🔴 P0
- [ ] Task ID: EXT-001
- [ ] Estimate: 2 hours
- [ ] Dependencies: RTR-006
- [ ] Implementation:
  - Create `python/extensions/message_loop_prompts_before/_67_cortex_router.py`
  - Implement Extension67CortexRouter class
  - Call router.route() with RoutingContext
  - Store selection in agent.data
  - See IMPLEMENTATION_BOOK Chapter 2.3 Step 3 for full code
- [ ] Verification:
  - Extension loads (check server logs)
  - agent.data["cortex_selected_model"] is set
  - Router selection used in LLM call
- [ ] Files Created: `python/extensions/message_loop_prompts_before/_67_cortex_router.py`
- [ ] Notes: Hooks router into agent loop

### EXT-002: Create Budget Check Hook _69_ 🔴 P0
- [ ] Task ID: EXT-002
- [ ] Estimate: 2 hours
- [ ] Dependencies: CST-006 (Cost Tracker)
- [ ] Implementation:
  - Create `python/extensions/before_main_llm_call/_69_cortex_cost_budget_check.py`
  - Implement Extension69CortexCostBudget class
  - Check current pyramid spending
  - Alert if ≥90% of budget
  - Block if ≥100% of budget (optional)
  - See IMPLEMENTATION_BOOK Chapter 3.3 Step 5 for full code
- [ ] Verification:
  - Extension loads
  - Alerts trigger at 90%
  - Budget enforcement works
- [ ] Files Created: `python/extensions/before_main_llm_call/_69_cortex_cost_budget_check.py`
- [ ] Notes: Enforces cost budgets

### EXT-003: Extension Integration Tests 🟠 P1
- [ ] Task ID: EXT-003
- [ ] Estimate: 3 hours
- [ ] Dependencies: EXT-001, EXT-002
- [ ] Implementation:
  - Create `tests/cortex/test_extensions.py`
  - Test extension loading order
  - Test router hook execution
  - Test budget hook execution
  - Test full agent loop with extensions
- [ ] Verification:
  - Extensions load in correct order (_67_ before _69_)
  - Data flows correctly through hooks
  - No agent loop regression
- [ ] Files Created: `tests/cortex/test_extensions.py`
- [ ] Notes: Validates integration

### EXT-004: Extension Performance Impact 🟡 P2
- [ ] Task ID: EXT-004
- [ ] Estimate: 2 hours
- [ ] Dependencies: EXT-003
- [ ] Implementation:
  - Benchmark agent loop with/without extensions
  - Measure overhead per extension
  - Target: <10ms total overhead
- [ ] Verification:
  - Extension overhead <10ms
  - No noticeable slowdown
- [ ] Files Modified: `tests/cortex/benchmark_router.py`
- [ ] Notes: Ensures zero regression

---

## 4. COST TRACKER (CST)

**Owner**: TBD
**Status**: Not Started
**Priority**: 🔴 P0 CRITICAL

### CST-001: Create Cost Tracker Module 🔴 P0
- [ ] Task ID: CST-001
- [ ] Estimate: 4 hours
- [ ] Dependencies: None
- [ ] Implementation:
  - Create `python/helpers/cortex/cost_tracker.py`
  - Implement CostTracker class (singleton)
  - Implement CostEntry dataclass
  - Implement CostSummary dataclass
  - See IMPLEMENTATION_BOOK Chapter 3.2 for full code
- [ ] Verification:
  - Module imports successfully
  - Singleton pattern works
  - No syntax errors
- [ ] Files Created: `python/helpers/cortex/cost_tracker.py`
- [ ] Notes: Core cost tracking

### CST-002: Model Pricing Table 🔴 P0
- [ ] Task ID: CST-002
- [ ] Estimate: 2 hours
- [ ] Dependencies: CST-001
- [ ] Implementation:
  - Define MODEL_PRICING dict with all models
  - Include: Ollama local (free), Ollama cloud, Anthropic, OpenAI
  - Pricing in $ per 1M tokens (input/output)
  - Add all 40+ models from your deployment
- [ ] Verification:
  - All models have pricing
  - Prices match provider documentation
- [ ] Files Modified: `python/helpers/cortex/cost_tracker.py`
- [ ] Notes: Critical for accuracy

### CST-003: Token Counting & Cost Calculation 🔴 P0
- [ ] Task ID: CST-003
- [ ] Estimate: 2 hours
- [ ] Dependencies: CST-002
- [ ] Implementation:
  - Implement `calculate_cost(model, input_tokens, output_tokens)` method
  - Formula: (input * input_price + output * output_price) / 1M
  - Handle unknown models (conservative default)
- [ ] Verification:
  - Calculations accurate for known models
  - Free models return $0
  - Expensive models return correct cost
- [ ] Files Modified: `python/helpers/cortex/cost_tracker.py`
- [ ] Notes: Core calculation logic

### CST-004: Record Call Method 🔴 P0
- [ ] Task ID: CST-004
- [ ] Estimate: 2 hours
- [ ] Dependencies: CST-003
- [ ] Implementation:
  - Implement `record_call(...)` method
  - Store CostEntry
  - Update aggregations (daily, pyramid, rank, model)
  - Check budget alerts
  - Thread-safe with lock
- [ ] Verification:
  - Entries stored correctly
  - Aggregations updated
  - Thread-safe under concurrent access
- [ ] Files Modified: `python/helpers/cortex/cost_tracker.py`
- [ ] Notes: Main recording API

### CST-005: Aggregation Methods 🟠 P1
- [ ] Task ID: CST-005
- [ ] Estimate: 2 hours
- [ ] Dependencies: CST-004
- [ ] Implementation:
  - Implement `get_summary(period, pyramid, rank)` method
  - Implement `get_pyramid_cost(pyramid_id, days)` method
  - Implement `get_rank_cost(rank, days)` method
  - Filter and aggregate entries efficiently
- [ ] Verification:
  - Aggregations match raw data
  - Filters work correctly
  - Performance acceptable (<10ms)
- [ ] Files Modified: `python/helpers/cortex/cost_tracker.py`
- [ ] Notes: Query API

### CST-006: Budget Alerts 🔴 P0
- [ ] Task ID: CST-006
- [ ] Estimate: 1.5 hours
- [ ] Dependencies: CST-005
- [ ] Implementation:
  - Implement `set_pyramid_budget(pyramid_id, budget)` method
  - Implement `_check_budget_alert(pyramid_id)` method
  - Alert at 90% (WARNING) and 100% (CRITICAL)
  - Log alerts with emoji (⚠️, 🚨)
- [ ] Verification:
  - Alerts trigger at correct thresholds
  - No spam (only on threshold cross)
- [ ] Files Modified: `python/helpers/cortex/cost_tracker.py`
- [ ] Notes: Critical for budget control

### CST-007: Cost Persistence 🟠 P1
- [ ] Task ID: CST-007
- [ ] Estimate: 2 hours
- [ ] Dependencies: CST-004
- [ ] Implementation:
  - Implement `_save()` method
  - Save to `data/cortex_costs.json`
  - Lazy saving (dirty flag, max 5 min interval)
  - Keep last 10k entries
- [ ] Verification:
  - Costs persist across restarts
  - Lazy saving reduces I/O
  - No data loss
- [ ] Files Modified: `python/helpers/cortex/cost_tracker.py`
- [ ] Notes: Enables historical analysis

### CST-008: Integration with Monitor 🔴 P0
- [ ] Task ID: CST-008
- [ ] Estimate: 1.5 hours
- [ ] Dependencies: CST-004
- [ ] Implementation:
  - Modify `python/helpers/cortex/monitor.py`
  - Call cost_tracker.record_call() after each LLM call
  - Extract usage data from agent.data
- [ ] Verification:
  - Costs recorded for all LLM calls
  - No crashes if cost tracker unavailable
- [ ] Files Modified: `python/helpers/cortex/monitor.py`
- [ ] Notes: Hooks cost tracking into agent loop

### CST-009: Capture Usage from LiteLLM 🔴 P0
- [ ] Task ID: CST-009
- [ ] Estimate: 2 hours
- [ ] Dependencies: None
- [ ] Implementation:
  - Modify `python/helpers/models.py`
  - Extract usage from LiteLLM response.usage
  - Store in agent.data["last_llm_usage"]
  - Include: input_tokens, output_tokens, duration_ms
- [ ] Verification:
  - Usage data available in agent.data
  - Token counts accurate
- [ ] Files Modified: `python/helpers/models.py`
- [ ] Notes: Critical data source

### CST-010: Cost Tracker Unit Tests 🔴 P0
- [ ] Task ID: CST-010
- [ ] Estimate: 4 hours
- [ ] Dependencies: CST-001 through CST-009
- [ ] Implementation:
  - Create `tests/cortex/test_cost_tracker.py`
  - Test cost calculation (free, cheap, expensive models)
  - Test record_call
  - Test aggregations
  - Test budget alerts
  - Target: >85% coverage
  - See IMPLEMENTATION_BOOK Chapter 3.3 Step 6 for test code
- [ ] Verification:
  - All tests passing
  - Coverage >85%
- [ ] Files Created: `tests/cortex/test_cost_tracker.py`
- [ ] Notes: Critical for accuracy

### CST-011: Cost Tracking Integration Tests 🟠 P1
- [ ] Task ID: CST-011
- [ ] Estimate: 2 hours
- [ ] Dependencies: CST-010
- [ ] Implementation:
  - Test end-to-end: LLM call → usage → cost tracking
  - Test persistence across restarts
  - Test budget enforcement in agent loop
- [ ] Verification:
  - Costs tracked for real LLM calls
  - Budget alerts trigger correctly
- [ ] Files Created: `tests/cortex/test_cost_tracking_integration.py`
- [ ] Notes: Validates production readiness

---

## 5. PROVIDER HEALTH MONITOR (PHM)

**Owner**: TBD
**Status**: Not Started
**Priority**: 🟠 P1 HIGH

### PHM-001: Create Provider Health Module 🟠 P1
- [ ] Task ID: PHM-001
- [ ] Estimate: 3 hours
- [ ] Dependencies: None
- [ ] Implementation:
  - Create `python/helpers/cortex/provider_health.py`
  - Implement ProviderHealthMonitor class (singleton)
  - Track latency per provider
  - Track error rate per provider
  - Calculate health score (0-100)
- [ ] Verification:
  - Module imports successfully
  - Singleton pattern works
- [ ] Files Created: `python/helpers/cortex/provider_health.py`
- [ ] Notes: Enables provider failover

### PHM-002: Latency Tracking 🟠 P1
- [ ] Task ID: PHM-002
- [ ] Estimate: 2 hours
- [ ] Dependencies: PHM-001
- [ ] Implementation:
  - Record latency for each provider call
  - Calculate rolling average (last 100 calls)
  - Calculate p99 latency
  - Mark slow if p99 >10s
- [ ] Verification:
  - Latency tracked correctly
  - Rolling average accurate
- [ ] Files Modified: `python/helpers/cortex/provider_health.py`
- [ ] Notes: Identifies slow providers

### PHM-003: Error Rate Tracking 🟠 P1
- [ ] Task ID: PHM-003
- [ ] Estimate: 2 hours
- [ ] Dependencies: PHM-001
- [ ] Implementation:
  - Record success/failure for each call
  - Calculate error rate (last 100 calls)
  - Mark unhealthy if error rate >10%
- [ ] Verification:
  - Error rate calculated correctly
  - Unhealthy threshold works
- [ ] Files Modified: `python/helpers/cortex/provider_health.py`
- [ ] Notes: Identifies failing providers

### PHM-004: Health Score Calculation 🟠 P1
- [ ] Task ID: PHM-004
- [ ] Estimate: 1.5 hours
- [ ] Dependencies: PHM-002, PHM-003
- [ ] Implementation:
  - Health score = (1 - error_rate) * latency_factor * 100
  - latency_factor = 1.0 if <1s, 0.5 if <5s, 0.0 if >10s
  - Score 0-100
- [ ] Verification:
  - Score inversely related to errors
  - Score inversely related to latency
- [ ] Files Modified: `python/helpers/cortex/provider_health.py`
- [ ] Notes: Single metric for health

### PHM-005: is_healthy Method 🟠 P1
- [ ] Task ID: PHM-005
- [ ] Estimate: 1 hour
- [ ] Dependencies: PHM-004
- [ ] Implementation:
  - Implement `is_healthy(provider: str) -> bool` method
  - Return True if health_score ≥50
  - Used by Router to filter candidates
- [ ] Verification:
  - Returns False for failing providers
  - Returns True for healthy providers
- [ ] Files Modified: `python/helpers/cortex/provider_health.py`
- [ ] Notes: Simple boolean check for Router

### PHM-006: Integration with CLI Monitor 🟡 P2
- [ ] Task ID: PHM-006
- [ ] Estimate: 2 hours
- [ ] Dependencies: PHM-005
- [ ] Implementation:
  - Integrate with existing CLI Monitor system
  - Share provider metrics
  - Avoid duplicate tracking
- [ ] Verification:
  - No conflicts with CLI Monitor
  - Metrics consistent
- [ ] Files Modified: `python/helpers/cortex/provider_health.py`, `python/cli_monitor/daemon.py`
- [ ] Notes: Leverage existing infrastructure

### PHM-007: Provider Health Unit Tests 🟠 P1
- [ ] Task ID: PHM-007
- [ ] Estimate: 3 hours
- [ ] Dependencies: PHM-005
- [ ] Implementation:
  - Create `tests/cortex/test_provider_health.py`
  - Test latency tracking
  - Test error rate calculation
  - Test health score
  - Test is_healthy threshold
  - Target: >80% coverage
- [ ] Verification:
  - All tests passing
  - Coverage >80%
- [ ] Files Created: `tests/cortex/test_provider_health.py`
- [ ] Notes: Validates logic

---

## 6. DASHBOARD API (API)

**Owner**: TBD
**Status**: Not Started
**Priority**: 🟠 P1 HIGH

### API-001: Create Dashboard API Module 🟠 P1
- [ ] Task ID: API-001
- [ ] Estimate: 3 hours
- [ ] Dependencies: RTR-006, CST-005, REG-007
- [ ] Implementation:
  - Create `python/api/cortex_dashboard_v1.py`
  - Use function-based v1 API pattern
  - Implement `register_cortex_dashboard_routes(app)` function
  - Define 4 endpoints (see below)
- [ ] Verification:
  - Module imports successfully
  - Routes registered
- [ ] Files Created: `python/api/cortex_dashboard_v1.py`
- [ ] Notes: REST API for dashboards

### API-002: Dashboard Overview Endpoint 🟠 P1
- [ ] Task ID: API-002
- [ ] Estimate: 2 hours
- [ ] Dependencies: API-001
- [ ] Implementation:
  - Endpoint: `GET /v1/cortex/dashboard`
  - Returns: overall health, cost, performance
  - Include: total_calls, total_cost, avg_latency, success_rate
  - Require authorization
- [ ] Verification:
  - Returns valid JSON
  - Auth enforced
  - Data accurate
- [ ] Files Modified: `python/api/cortex_dashboard_v1.py`
- [ ] Notes: Main dashboard view

### API-003: Pyramid Stats Endpoint 🟠 P1
- [ ] Task ID: API-003
- [ ] Estimate: 2 hours
- [ ] Dependencies: API-001, CST-005
- [ ] Implementation:
  - Endpoint: `GET /v1/cortex/pyramids`
  - Returns: per-pyramid stats
  - Include: pyramid_id, total_cost, agent_count, model_usage
  - Support pagination
- [ ] Verification:
  - Returns all pyramids
  - Pagination works
- [ ] Files Modified: `python/api/cortex_dashboard_v1.py`
- [ ] Notes: Per-pyramid breakdown

### API-004: Model Leaderboard Endpoint 🟠 P1
- [ ] Task ID: API-004
- [ ] Estimate: 2 hours
- [ ] Dependencies: API-001, REG-005
- [ ] Implementation:
  - Endpoint: `GET /v1/cortex/models`
  - Returns: model performance leaderboard
  - Sort by: cost-efficiency, compliance, latency
  - Include: model, tier, compliance, avg_cost, latency
- [ ] Verification:
  - Returns all models
  - Sorting correct
- [ ] Files Modified: `python/api/cortex_dashboard_v1.py`
- [ ] Notes: Model comparison view

### API-005: Cost Breakdown Endpoint 🟠 P1
- [ ] Task ID: API-005
- [ ] Estimate: 2 hours
- [ ] Dependencies: API-001, CST-005
- [ ] Implementation:
  - Endpoint: `GET /v1/cortex/costs`
  - Returns: cost breakdown by rank, model, pyramid
  - Support time range filtering
  - Include: daily, weekly, monthly totals
- [ ] Verification:
  - Aggregations accurate
  - Time filtering works
- [ ] Files Modified: `python/api/cortex_dashboard_v1.py`
- [ ] Notes: Cost analysis view

### API-006: Dashboard API Unit Tests 🟠 P1
- [ ] Task ID: API-006
- [ ] Estimate: 3 hours
- [ ] Dependencies: API-002 through API-005
- [ ] Implementation:
  - Create `tests/cortex/test_dashboard_api.py`
  - Test all 4 endpoints
  - Test authorization enforcement
  - Test error handling
  - Target: >85% coverage
- [ ] Verification:
  - All tests passing
  - Coverage >85%
- [ ] Files Created: `tests/cortex/test_dashboard_api.py`
- [ ] Notes: API quality assurance

### API-007: Dashboard Performance Test 🟡 P2
- [ ] Task ID: API-007
- [ ] Estimate: 2 hours
- [ ] Dependencies: API-006
- [ ] Implementation:
  - Benchmark all endpoints
  - Target: <200ms response time
  - Test under load (100 req/sec)
- [ ] Verification:
  - Response time <200ms
  - No errors under load
- [ ] Files Modified: `tests/cortex/test_dashboard_api.py`
- [ ] Notes: Performance validation

---

## 7. INTEGRATION & TESTING (INT)

**Owner**: TBD
**Status**: Not Started
**Priority**: 🔴 P0 CRITICAL

### INT-001: Full Agent Loop Integration Test 🔴 P0
- [ ] Task ID: INT-001
- [ ] Estimate: 4 hours
- [ ] Dependencies: All P0 tasks
- [ ] Implementation:
  - Create `tests/cortex/test_full_integration.py`
  - Test complete flow: message → router → LLM call → cost tracking → monitor
  - Test all ranks (R0-R5)
  - Test budget enforcement
  - Test failover logic
- [ ] Verification:
  - End-to-end flow works
  - No regressions in agent capabilities
- [ ] Files Created: `tests/cortex/test_full_integration.py`
- [ ] Notes: Critical integration test

### INT-002: Performance Benchmark Suite 🟠 P1
- [ ] Task ID: INT-002
- [ ] Estimate: 3 hours
- [ ] Dependencies: INT-001
- [ ] Implementation:
  - Consolidate all performance benchmarks
  - Measure: router latency, cost tracker overhead, total overhead
  - Target: <50ms p99 total Cortex overhead
- [ ] Verification:
  - All targets met
  - No performance regression
- [ ] Files Created: `tests/cortex/benchmark_phase1.py`
- [ ] Notes: Performance validation

### INT-003: Load Testing 🟠 P1
- [ ] Task ID: INT-003
- [ ] Estimate: 3 hours
- [ ] Dependencies: INT-001
- [ ] Implementation:
  - Test with 100 concurrent agents
  - Test router under load
  - Test cost tracker under load
  - Test for deadlocks, race conditions
- [ ] Verification:
  - No deadlocks
  - No data corruption
  - Performance acceptable
- [ ] Files Created: `tests/cortex/load_test_phase1.py`
- [ ] Notes: Concurrency validation

### INT-004: Soak Testing 🟡 P2
- [ ] Task ID: INT-004
- [ ] Estimate: 8 hours (mostly waiting)
- [ ] Dependencies: INT-003
- [ ] Implementation:
  - Run server with Cortex for 48 hours
  - Monitor for crashes, memory leaks
  - Check data consistency after run
- [ ] Verification:
  - No crashes
  - No memory leaks
  - Data consistent
- [ ] Files Created: `tests/cortex/soak_test_phase1.py`
- [ ] Notes: Stability validation

### INT-005: Regression Test Suite 🔴 P0
- [ ] Task ID: INT-005
- [ ] Estimate: 2 hours
- [ ] Dependencies: INT-001
- [ ] Implementation:
  - Run all existing agent tests
  - Verify 100% pass rate
  - Verify no performance regression
- [ ] Verification:
  - All existing tests pass
  - No new failures
- [ ] Files Modified: N/A (run existing tests)
- [ ] Notes: Zero regression requirement

---

## 8. DOCUMENTATION (DOC)

**Owner**: TBD
**Status**: Not Started
**Priority**: 🟠 P1 HIGH

### DOC-001: Update GOD Agents Handbook Chapter 13 🟠 P1
- [ ] Task ID: DOC-001
- [ ] Estimate: 3 hours
- [ ] Dependencies: All P0 tasks
- [ ] Implementation:
  - Add new components (Router, Cost Tracker, Health, Dashboard)
  - Update architecture diagrams
  - Update file inventory
  - Update verification steps
- [ ] Verification:
  - All new components documented
  - Diagrams accurate
- [ ] Files Modified: `docs/Book/BOOK_2_The_GOD_Agents_Handbook.md`
- [ ] Notes: Critical documentation

### DOC-002: API Reference Documentation 🟠 P1
- [ ] Task ID: DOC-002
- [ ] Estimate: 2 hours
- [ ] Dependencies: API-006
- [ ] Implementation:
  - Document all 4 dashboard endpoints
  - Include: method, path, params, response format, auth
  - Provide curl examples
- [ ] Verification:
  - All endpoints documented
  - Examples work
- [ ] Files Created: `docs/cortex/API_REFERENCE.md`
- [ ] Notes: Developer reference

### DOC-003: Operator Guide Update 🟡 P2
- [ ] Task ID: DOC-003
- [ ] Estimate: 2 hours
- [ ] Dependencies: DOC-001
- [ ] Implementation:
  - Add section on using Cortex dashboards
  - Add section on reading cost reports
  - Add section on setting budgets
  - Add troubleshooting tips
- [ ] Verification:
  - Guide complete and clear
  - Examples provided
- [ ] Files Modified: `docs/cortex/OPERATOR_GUIDE.md`
- [ ] Notes: For supervisors

### DOC-004: Developer Guide Update 🟡 P2
- [ ] Task ID: DOC-004
- [ ] Estimate: 2 hours
- [ ] Dependencies: DOC-001
- [ ] Implementation:
  - Add section on extending Cortex
  - Document Router API
  - Document Cost Tracker API
  - Provide code examples
- [ ] Verification:
  - Guide complete and clear
  - Examples work
- [ ] Files Modified: `docs/cortex/DEVELOPER_GUIDE.md`
- [ ] Notes: For developers

### DOC-005: Code Docstrings 🟡 P2
- [ ] Task ID: DOC-005
- [ ] Estimate: 3 hours
- [ ] Dependencies: All implementation tasks
- [ ] Implementation:
  - Add/update docstrings for all classes
  - Add/update docstrings for all methods
  - Follow NumPy docstring style
  - Include type hints
- [ ] Verification:
  - All public APIs documented
  - pylint no warnings
- [ ] Files Modified: All `python/helpers/cortex/*.py`
- [ ] Notes: Code-level documentation

---

## PHASE 1 COMPLETION CHECKLIST

### Pre-Commit Checklist
- [ ] All P0 tasks complete (18 tasks)
- [ ] All P1 tasks complete (24 tasks)
- [ ] All unit tests passing (>80% coverage)
- [ ] All integration tests passing
- [ ] Performance benchmarks met (routing <50ms p99)
- [ ] No regressions in existing tests
- [ ] Documentation updated
- [ ] Code reviewed by another agent
- [ ] No pylint errors (score >9.0)
- [ ] No security vulnerabilities

### Commit Information
- [ ] Branch: `cortex-phase1-implementation`
- [ ] Commit message prepared (use template from HANDOFF doc)
- [ ] Co-Authored-By: Claude Sonnet 4.5 included
- [ ] Detailed description of changes
- [ ] List of all files changed (7 created, 2 modified)

### Post-Commit Tasks
- [ ] Update this TODO list with actual completion dates
- [ ] Save memory record of Phase 1 completion
- [ ] Create handoff document for Phase 2
- [ ] Notify Creator of completion

---

## PHASE 2 PREVIEW: GOD AGENTS INTEGRATION (Week 2)

*[Note: Phase 2 tasks detailed in separate TODO after Phase 1 completion]*

### Phase 2 Overview (15 tasks)
- **GOD-001 through GOD-015**: GOD Agents Bridge implementation
- Integration with agents_network Rust API
- Rank-based model restrictions
- Task quality reporting
- Agent promotion triggers

**Dependency**: Phase 1 must be 100% complete before starting Phase 2

---

## METRICS & TRACKING

### Velocity Tracking
- **Phase 1 Estimate**: 40-50 hours
- **Actual Time**: ___ hours (fill in after completion)
- **Tasks Completed**: ___ / 60
- **Variance**: ___% (positive = ahead, negative = behind)

### Quality Metrics
- **Unit Test Coverage**: ___% (target: >80%)
- **Integration Test Pass Rate**: ___% (target: 100%)
- **Performance**: ___ms p99 (target: <50ms)
- **Regression Tests**: ___% pass (target: 100%)
- **Code Quality**: pylint score ___/10 (target: >9.0)

### Blocker Tracking
- **Current Blockers**: ___ (list here)
- **Resolved Blockers**: ___ (list here)
- **Average Resolution Time**: ___ hours

---

## NOTES & LESSONS LEARNED

### Implementation Notes
*Add notes here as you implement*

### Challenges Encountered
*Document any challenges for future reference*

### Recommendations for Phase 2
*What should we do differently in Phase 2?*

---

**END OF TODO LIST**

**Document Version**: 1.0
**Last Updated**: 2026-02-07
**Next Review**: After Phase 1 completion
**Total Estimated Time**: 40-50 hours

**By decree of the Creator — the All-Seeing and the All-Knowing**
