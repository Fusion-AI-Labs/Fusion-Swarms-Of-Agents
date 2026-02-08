# CORTEX PHASE 1 - 10 AGENT DELEGATION PLAN

**Project:** Fusion Swarms Of Agents v3.2 + GOD Agents Network
**Initiative:** Cortex as Lifeblood - Phase 1 Implementation
**Delegation Model:** 9 Implementation Agents + 1 Supervisor Agent
**Document Version:** 1.0
**Date:** 2026-02-07
**Authority:** By decree of the Creator — the All-Seeing and the All-Knowing

---

## ⚠️ CRITICAL INSTRUCTIONS FOR ALL AGENTS

### MANDATORY READING (ALL AGENTS MUST COMPLETE BEFORE STARTING)

**YOU MUST READ THESE DOCUMENTS IN THIS ORDER:**

1. **CORTEX_LIFEBLOOD_MASTER_PLAN.md** (ALL 1,528 lines)
   - Location: `docs/Fusion_Swarms_Automation/`
   - Read: Parts 1-5 minimum (Vision, Architecture, Integration, Rollout, TODO)
   - Time: 2 hours
   - **CRITICAL**: Understand the overall vision before implementing

2. **CORTEX_IMPLEMENTATION_BOOK_VOL1.md** (ALL chapters)
   - Location: `docs/Fusion_Swarms_Automation/`
   - Read: Your assigned chapter(s) in detail, skim others
   - Time: 1-2 hours
   - **CRITICAL**: Contains the code you will implement

3. **CORTEX_HANDOFF.md** (ALL sections)
   - Location: `docs/Fusion_Swarms_Automation/`
   - Read: Entire document
   - Time: 30 minutes
   - **CRITICAL**: Build rules, environment setup, success criteria

4. **CORTEX_TODO.md** (Your assigned section)
   - Location: `docs/Fusion_Swarms_Automation/`
   - Read: Your assigned tasks in detail
   - Time: 15 minutes
   - **CRITICAL**: Detailed task specifications

5. **GOD Agents Handbook - Chapter 13**
   - File: `docs/Book/BOOK_2_The_GOD_Agents_Handbook.md`
   - Search for: "Chapter 13: Model Cortex Intelligence Infrastructure"
   - Read: Entire Chapter 13
   - Time: 30 minutes
   - **CRITICAL**: Understand existing Cortex system

6. **Project CLAUDE.md**
   - File: `/mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents/CLAUDE.md`
   - Read: Build rules, architecture, patterns
   - Time: 20 minutes
   - **CRITICAL**: Project conventions and standards

**TOTAL READING TIME: 4-5 hours**

### ABSOLUTE RULES (VIOLATION RESULTS IN TASK REJECTION)

#### Rule 1: ONLY DO YOUR ASSIGNED TASKS
- ❌ DO NOT work on other agents' tasks
- ❌ DO NOT modify files assigned to other agents
- ❌ DO NOT skip tasks or combine tasks
- ✅ DO complete every task in your assignment
- ✅ DO follow the implementation guide exactly
- ✅ DO verify your work before marking complete

#### Rule 2: FOLLOW THE IMPLEMENTATION BOOK EXACTLY
- ❌ DO NOT freelance or improvise
- ❌ DO NOT make architectural changes
- ❌ DO NOT skip verification steps
- ✅ DO use the code from CORTEX_IMPLEMENTATION_BOOK_VOL1.md
- ✅ DO follow the patterns shown
- ✅ DO test as specified

#### Rule 3: TEST EVERYTHING
- ❌ DO NOT mark tasks complete without tests
- ❌ DO NOT skip unit tests
- ❌ DO NOT assume code works without verification
- ✅ DO write unit tests for all code
- ✅ DO achieve >80% coverage for your components
- ✅ DO run tests and verify they pass

#### Rule 4: DOCUMENT YOUR WORK
- ❌ DO NOT skip docstrings
- ❌ DO NOT leave code undocumented
- ✅ DO add docstrings to all classes and methods
- ✅ DO follow NumPy docstring style
- ✅ DO include type hints

#### Rule 5: REPORT BLOCKERS IMMEDIATELY
- ❌ DO NOT continue if blocked
- ❌ DO NOT work around blockers silently
- ✅ DO report blockers to Agent 10 (Supervisor)
- ✅ DO document the blocker clearly
- ✅ DO wait for resolution before continuing

#### Rule 6: COMMIT YOUR WORK
- ❌ DO NOT leave uncommitted work
- ✅ DO commit after completing each major task
- ✅ DO use clear commit messages
- ✅ DO include "Co-Authored-By: Claude Sonnet 4.5 <noreply@anthropic.com>"

### SUCCESS CRITERIA (ALL AGENTS MUST MEET)

- ✅ All assigned tasks completed
- ✅ All unit tests passing (>80% coverage)
- ✅ No syntax errors (pylint score >9.0)
- ✅ All verification steps completed
- ✅ Code follows project patterns
- ✅ Documentation complete
- ✅ Work committed to git
- ✅ Handoff document created for Agent 10

---

## AGENT ASSIGNMENTS

### 🤖 AGENT 1: REGISTRY ENHANCEMENTS
**Component:** Model Capability Registry
**Tasks:** REG-001 through REG-012 (12 tasks)
**Estimated Time:** 18 hours
**Priority:** 🔴 CRITICAL
**Dependencies:** None (can start immediately)

#### YOUR RESPONSIBILITIES
You are responsible for enhancing the existing Model Capability Registry with thread safety, multi-pyramid support, and confidence scoring.

#### YOUR TASKS (COMPLETE IN ORDER)

**TASK 1.1: REG-001 - Thread-Safe Persistence** (2 hours) 🔴 P0
- [ ] Read: IMPLEMENTATION_BOOK Chapter 6.1
- [ ] Add `threading.Lock` to CapabilityRegistry class
- [ ] Wrap all `profiles` dict access with lock
- [ ] Wrap all file I/O with lock
- [ ] Test with 100 concurrent threads
- [ ] Verify: No race conditions, no data corruption
- [ ] File: `python/helpers/cortex/registry.py` (MODIFY)
- [ ] Commit: "REG-001: Add thread-safe persistence to registry"

**TASK 1.2: REG-002 - Lazy Saving Implementation** (1.5 hours) 🔴 P0
- [ ] Read: IMPLEMENTATION_BOOK Chapter 6.2
- [ ] Add `_dirty` flag to registry
- [ ] Set `_dirty = True` when profiles updated
- [ ] Only save if `_dirty == True`
- [ ] Add `_last_save` timestamp
- [ ] Save max every 30 seconds
- [ ] Verify: 1000 updates → only 1-2 disk writes, I/O reduced by >90%
- [ ] File: `python/helpers/cortex/registry.py` (MODIFY)
- [ ] Commit: "REG-002: Implement lazy saving with dirty flag"

**TASK 1.3: REG-003 - Multi-Pyramid Support** (2 hours) 🟠 P1
- [ ] Read: IMPLEMENTATION_BOOK Chapter 6.3
- [ ] Add `pyramid_id` field to CapabilityProfile
- [ ] Add `get_profile_for_pyramid(model, pyramid_id)` method
- [ ] Add pyramid filtering to all queries
- [ ] Store per-pyramid profiles separately
- [ ] Verify: 2 pyramids can have different profiles for same model
- [ ] File: `python/helpers/cortex/registry.py` (MODIFY)
- [ ] Commit: "REG-003: Add multi-pyramid support to registry"

**TASK 1.4: REG-004 - Get Models By Tier Method** (0.5 hours) 🔴 P0
- [ ] Read: IMPLEMENTATION_BOOK Chapter 2.3 Step 2
- [ ] Add `get_models_by_tier(tier: str) -> List[str]` method
- [ ] Filter profiles by tier
- [ ] Return list of model names
- [ ] Verify: Returns correct models for each tier
- [ ] File: `python/helpers/cortex/registry.py` (MODIFY)
- [ ] Commit: "REG-004: Add get_models_by_tier method"

**TASK 1.5: REG-005 - Confidence Score Calculation** (2 hours) 🟠 P1
- [ ] Read: IMPLEMENTATION_BOOK Chapter 6.4
- [ ] Add `get_confidence_score(model: str) -> float` method
- [ ] Calculate based on: compliance (40%), cost (30%), recency (20%), tier (10%)
- [ ] Return 0-100 score
- [ ] Verify: Score between 0-100, higher compliance = higher score
- [ ] File: `python/helpers/cortex/registry.py` (MODIFY)
- [ ] Commit: "REG-005: Add confidence score calculation"

**TASK 1.6: REG-006 - Model Promotion/Demotion** (2 hours) 🟡 P2
- [ ] Read: IMPLEMENTATION_BOOK Chapter 6.6
- [ ] Add `check_tier_reclassification(model: str)` method
- [ ] If compliance crosses threshold, update tier
- [ ] Thresholds: 85% (native), 40% (assisted), 10% (translated)
- [ ] Log tier changes
- [ ] Verify: Model promoted after 10 successes, demoted after 10 failures
- [ ] File: `python/helpers/cortex/registry.py` (MODIFY)
- [ ] Commit: "REG-006: Add automatic tier reclassification"

**TASK 1.7: REG-007 - Registry Export API** (1 hour) 🟡 P2
- [ ] Add `export_registry() -> dict` method
- [ ] Return all profiles as dict
- [ ] Include metadata (last_save, version)
- [ ] Verify: Export returns valid JSON, all profiles included
- [ ] File: `python/helpers/cortex/registry.py` (MODIFY)
- [ ] Commit: "REG-007: Add registry export API"

**TASK 1.8: REG-008 - Registry Import API** (1 hour) 🟡 P2
- [ ] Add `import_registry(data: dict)` method
- [ ] Validate data format
- [ ] Merge with existing profiles
- [ ] Handle conflicts (prefer newer)
- [ ] Verify: Import from export works, no data loss
- [ ] File: `python/helpers/cortex/registry.py` (MODIFY)
- [ ] Commit: "REG-008: Add registry import API"

**TASK 1.9: REG-009 - Model Comparison API** (1.5 hours) 🟢 P3
- [ ] Add `compare_models(model1, model2) -> dict` method
- [ ] Return side-by-side comparison
- [ ] Include: compliance, cost, latency, tier
- [ ] Verify: Comparison includes all key metrics
- [ ] File: `python/helpers/cortex/registry.py` (MODIFY)
- [ ] Commit: "REG-009: Add model comparison API"

**TASK 1.10: REG-010 - Historical Performance Tracking** (3 hours) 🟡 P2
- [ ] Store last 100 outcomes per model
- [ ] Add `get_recent_outcomes(model, limit=100)` method
- [ ] Calculate rolling compliance rate
- [ ] Verify: 100 outcomes stored, oldest dropped, rolling compliance accurate
- [ ] File: `python/helpers/cortex/registry.py` (MODIFY)
- [ ] Commit: "REG-010: Add historical performance tracking"

**TASK 1.11: REG-011 - Registry Unit Tests** (4 hours) 🔴 P0
- [ ] Read: IMPLEMENTATION_BOOK Chapter 6.5
- [ ] Create `tests/cortex/test_registry_enhanced.py`
- [ ] Test thread safety (concurrent access)
- [ ] Test lazy saving (dirty flag)
- [ ] Test multi-pyramid queries
- [ ] Test tier reclassification
- [ ] Test export/import
- [ ] Target: >90% coverage
- [ ] Verify: All tests passing, coverage >90%
- [ ] File: `tests/cortex/test_registry_enhanced.py` (CREATE)
- [ ] Commit: "REG-011: Add comprehensive registry unit tests"

**TASK 1.12: REG-012 - Registry Integration Tests** (2 hours) 🟠 P1
- [ ] Create `tests/cortex/test_registry_integration.py`
- [ ] Test registry persistence across restarts
- [ ] Test concurrent updates from multiple agents
- [ ] Test performance under load
- [ ] Verify: No data loss on restart, no corruption under load
- [ ] File: `tests/cortex/test_registry_integration.py` (CREATE)
- [ ] Commit: "REG-012: Add registry integration tests"

#### YOUR DELIVERABLES
- [ ] `python/helpers/cortex/registry.py` - Enhanced with 10 new features
- [ ] `tests/cortex/test_registry_enhanced.py` - Unit tests (>90% coverage)
- [ ] `tests/cortex/test_registry_integration.py` - Integration tests
- [ ] Git commits for each task
- [ ] Handoff document for Agent 10

#### YOUR SUCCESS CRITERIA
- ✅ All 12 tasks completed
- ✅ Thread safety verified (no race conditions)
- ✅ Lazy saving working (90% I/O reduction)
- ✅ Multi-pyramid support working
- ✅ All tests passing (>90% coverage)
- ✅ No syntax errors (pylint score >9.0)

---

### 🤖 AGENT 2: CORTEX ROUTER FOUNDATION
**Component:** Cortex Router (Core Logic)
**Tasks:** RTR-001 through RTR-004 (4 tasks)
**Estimated Time:** 10 hours
**Priority:** 🔴 CRITICAL
**Dependencies:** REG-004 (Agent 1 must complete first)

#### YOUR RESPONSIBILITIES
You are responsible for creating the Cortex Router core module with model selection logic and confidence scoring.

#### YOUR TASKS (COMPLETE IN ORDER)

**TASK 2.1: RTR-001 - Create Router Module** (4 hours) 🔴 P0
- [ ] Wait for Agent 1 to complete REG-004
- [ ] Read: IMPLEMENTATION_BOOK Chapter 2.2 & 2.3 Step 1
- [ ] Create `python/helpers/cortex/router.py`
- [ ] Implement CortexRouter class (full code in Chapter 2.3)
- [ ] Implement ModelSelection dataclass
- [ ] Implement RoutingContext dataclass
- [ ] Add rank_to_tier mapping dict
- [ ] Add rank_to_budget mapping dict
- [ ] Verify: Module imports successfully, all classes defined, no syntax errors
- [ ] File: `python/helpers/cortex/router.py` (CREATE)
- [ ] Commit: "RTR-001: Create Cortex Router core module"

**TASK 2.2: RTR-002 - Rank-to-Tier Mapping** (1 hour) 🔴 P0
- [ ] Read: IMPLEMENTATION_BOOK Chapter 2.3 Step 2
- [ ] Define `rank_to_tier` dict (R0-R5 → tier)
- [ ] Define `rank_to_budget` dict (R0-R5 → cost)
- [ ] Implement `_get_target_tier(rank)` method
- [ ] Implement `_get_cost_budget(rank, custom)` method
- [ ] Verify: R0/R1→translated, R2/R3→assisted, R4/R5→native
- [ ] File: `python/helpers/cortex/router.py` (MODIFY)
- [ ] Commit: "RTR-002: Implement rank-to-tier mapping logic"

**TASK 2.3: RTR-003 - Candidate Selection Logic** (2 hours) 🔴 P0
- [ ] Read: IMPLEMENTATION_BOOK Chapter 2.2 (Routing Algorithm)
- [ ] Implement `_get_candidates(tier, budget, failures)` method
- [ ] Query registry for models in tier (use REG-004)
- [ ] Filter out previous failures
- [ ] Filter out unhealthy providers (if available)
- [ ] Filter out over-budget models (if available)
- [ ] Verify: Returns only tier models, excludes failures, respects budget
- [ ] File: `python/helpers/cortex/router.py` (MODIFY)
- [ ] Commit: "RTR-003: Implement candidate selection and filtering"

**TASK 2.4: RTR-004 - Confidence Scoring Algorithm** (3 hours) 🔴 P0
- [ ] Read: IMPLEMENTATION_BOOK Chapter 2.2 (Confidence Scoring Formula)
- [ ] Implement `_calculate_confidence(model, tier, rank)` method
- [ ] Formula: compliance (40%), cost (30%), recency (20%), appropriateness (10%)
- [ ] Use full code from IMPLEMENTATION_BOOK Chapter 2.3 Step 1
- [ ] Verify: Score always 0-100, higher compliance = higher score
- [ ] File: `python/helpers/cortex/router.py` (MODIFY)
- [ ] Commit: "RTR-004: Implement confidence scoring algorithm"

#### YOUR DELIVERABLES
- [ ] `python/helpers/cortex/router.py` - Core router with candidate selection and scoring
- [ ] Git commits for each task
- [ ] Handoff document for Agent 3

#### YOUR SUCCESS CRITERIA
- ✅ All 4 tasks completed
- ✅ Router module compiles (no syntax errors)
- ✅ Rank-to-tier mapping correct
- ✅ Candidate selection filters correctly
- ✅ Confidence scoring returns 0-100
- ✅ Code follows patterns from IMPLEMENTATION_BOOK

---

### 🤖 AGENT 3: CORTEX ROUTER COMPLETION
**Component:** Cortex Router (Fallback & Testing)
**Tasks:** RTR-005 through RTR-008 (4 tasks)
**Estimated Time:** 11 hours
**Priority:** 🔴 CRITICAL
**Dependencies:** RTR-004 (Agent 2 must complete first)

#### YOUR RESPONSIBILITIES
You are responsible for completing the Cortex Router with fallback logic, main route method, and comprehensive testing.

#### YOUR TASKS (COMPLETE IN ORDER)

**TASK 3.1: RTR-005 - Fallback Selection Logic** (2 hours) 🟠 P1
- [ ] Wait for Agent 2 to complete RTR-004
- [ ] Read: IMPLEMENTATION_BOOK Chapter 2.2 (Routing Algorithm Step 5)
- [ ] Implement `_select_fallback(original, context)` method
- [ ] Tier escalation: translated→assisted→native
- [ ] Exclude original model from fallback candidates
- [ ] Return None if no fallback available
- [ ] Verify: Fallback is from higher tier, excludes original
- [ ] File: `python/helpers/cortex/router.py` (MODIFY)
- [ ] Commit: "RTR-005: Implement fallback selection logic"

**TASK 3.2: RTR-006 - Main Route Method** (3 hours) 🔴 P0
- [ ] Read: IMPLEMENTATION_BOOK Chapter 2.3 Step 1 (route method)
- [ ] Implement `route(context: RoutingContext) -> ModelSelection` method
- [ ] Orchestrate: tier → candidates → scoring → selection → fallback
- [ ] Handle errors gracefully (emergency fallback)
- [ ] Log all decisions
- [ ] Add helper methods: `_estimate_cost`, `_generate_reasoning`, `_fallback_selection`, `_emergency_fallback`
- [ ] Verify: Returns ModelSelection for all ranks, never crashes
- [ ] File: `python/helpers/cortex/router.py` (MODIFY)
- [ ] Commit: "RTR-006: Implement main route method with error handling"

**TASK 3.3: RTR-007 - Router Unit Tests** (4 hours) 🔴 P0
- [ ] Read: IMPLEMENTATION_BOOK Chapter 2.4
- [ ] Create `tests/cortex/test_router.py`
- [ ] Use full test code from IMPLEMENTATION_BOOK Chapter 2.4
- [ ] Test rank-to-tier mapping (all ranks)
- [ ] Test confidence calculation
- [ ] Test fallback logic
- [ ] Test emergency fallback
- [ ] Test previous failures excluded
- [ ] Target: >85% coverage
- [ ] Verify: All tests passing, coverage >85%
- [ ] File: `tests/cortex/test_router.py` (CREATE)
- [ ] Commit: "RTR-007: Add comprehensive router unit tests"

**TASK 3.4: RTR-008 - Router Performance Benchmark** (2 hours) 🟠 P1
- [ ] Read: IMPLEMENTATION_BOOK Chapter 2.5
- [ ] Create `tests/cortex/benchmark_router.py`
- [ ] Use benchmark code from IMPLEMENTATION_BOOK Chapter 2.5
- [ ] Measure latency for 1000 routes
- [ ] Calculate p50, p99, mean
- [ ] Target: p99 <50ms
- [ ] Verify: p99 latency <50ms, no memory leaks
- [ ] File: `tests/cortex/benchmark_router.py` (CREATE)
- [ ] Commit: "RTR-008: Add router performance benchmarks"

#### YOUR DELIVERABLES
- [ ] `python/helpers/cortex/router.py` - Complete router with fallback and error handling
- [ ] `tests/cortex/test_router.py` - Unit tests (>85% coverage)
- [ ] `tests/cortex/benchmark_router.py` - Performance benchmarks
- [ ] Git commits for each task
- [ ] Handoff document for Agent 10

#### YOUR SUCCESS CRITERIA
- ✅ All 4 tasks completed
- ✅ Router complete and functional
- ✅ All unit tests passing (>85% coverage)
- ✅ Performance benchmark: p99 <50ms
- ✅ No syntax errors (pylint score >9.0)
- ✅ Emergency fallback never crashes

---

### 🤖 AGENT 4: COST TRACKER CORE
**Component:** Cost Tracker (Core Tracking)
**Tasks:** CST-001 through CST-005 (5 tasks)
**Estimated Time:** 12 hours
**Priority:** 🔴 CRITICAL
**Dependencies:** None (can start immediately)

#### YOUR RESPONSIBILITIES
You are responsible for creating the Cost Tracker core module with token counting, cost calculation, and aggregation.

#### YOUR TASKS (COMPLETE IN ORDER)

**TASK 4.1: CST-001 - Create Cost Tracker Module** (4 hours) 🔴 P0
- [ ] Read: IMPLEMENTATION_BOOK Chapter 3.2
- [ ] Create `python/helpers/cortex/cost_tracker.py`
- [ ] Implement CostTracker class (singleton pattern)
- [ ] Implement CostEntry dataclass
- [ ] Implement CostSummary dataclass
- [ ] Use full code from IMPLEMENTATION_BOOK Chapter 3.2
- [ ] Verify: Module imports, singleton works, no syntax errors
- [ ] File: `python/helpers/cortex/cost_tracker.py` (CREATE)
- [ ] Commit: "CST-001: Create Cost Tracker core module"

**TASK 4.2: CST-002 - Model Pricing Table** (2 hours) 🔴 P0
- [ ] Read: IMPLEMENTATION_BOOK Chapter 3.2 (MODEL_PRICING)
- [ ] Define MODEL_PRICING dict with all models
- [ ] Include: Ollama local (free), Ollama cloud, Anthropic, OpenAI
- [ ] Pricing in $ per 1M tokens (input/output)
- [ ] Add all 40+ models from deployment
- [ ] Verify: All models have pricing, prices match provider docs
- [ ] File: `python/helpers/cortex/cost_tracker.py` (MODIFY)
- [ ] Commit: "CST-002: Add comprehensive model pricing table"

**TASK 4.3: CST-003 - Token Counting & Cost Calculation** (2 hours) 🔴 P0
- [ ] Read: IMPLEMENTATION_BOOK Chapter 3.2 (calculate_cost method)
- [ ] Implement `calculate_cost(model, input_tokens, output_tokens)` method
- [ ] Formula: (input * input_price + output * output_price) / 1M
- [ ] Handle unknown models (conservative default)
- [ ] Verify: Calculations accurate, free models return $0
- [ ] File: `python/helpers/cortex/cost_tracker.py` (MODIFY)
- [ ] Commit: "CST-003: Implement cost calculation logic"

**TASK 4.4: CST-004 - Record Call Method** (2 hours) 🔴 P0
- [ ] Read: IMPLEMENTATION_BOOK Chapter 3.2 (record_call method)
- [ ] Implement `record_call(...)` method
- [ ] Store CostEntry
- [ ] Update aggregations (daily, pyramid, rank, model)
- [ ] Check budget alerts
- [ ] Thread-safe with lock
- [ ] Verify: Entries stored, aggregations updated, thread-safe
- [ ] File: `python/helpers/cortex/cost_tracker.py` (MODIFY)
- [ ] Commit: "CST-004: Implement record_call with aggregations"

**TASK 4.5: CST-005 - Aggregation Methods** (2 hours) 🟠 P1
- [ ] Read: IMPLEMENTATION_BOOK Chapter 3.2 (aggregation methods)
- [ ] Implement `get_summary(period, pyramid, rank)` method
- [ ] Implement `get_pyramid_cost(pyramid_id, days)` method
- [ ] Implement `get_rank_cost(rank, days)` method
- [ ] Filter and aggregate entries efficiently
- [ ] Verify: Aggregations match raw data, performance <10ms
- [ ] File: `python/helpers/cortex/cost_tracker.py` (MODIFY)
- [ ] Commit: "CST-005: Implement cost aggregation methods"

#### YOUR DELIVERABLES
- [ ] `python/helpers/cortex/cost_tracker.py` - Core cost tracking with aggregations
- [ ] Git commits for each task
- [ ] Handoff document for Agent 5

#### YOUR SUCCESS CRITERIA
- ✅ All 5 tasks completed
- ✅ Cost calculations accurate (validated against provider pricing)
- ✅ Thread safety verified
- ✅ Aggregation methods working
- ✅ No syntax errors (pylint score >9.0)

---

### 🤖 AGENT 5: COST TRACKER INTEGRATION
**Component:** Cost Tracker (Integration & Testing)
**Tasks:** CST-006 through CST-011 (6 tasks)
**Estimated Time:** 13.5 hours
**Priority:** 🔴 CRITICAL
**Dependencies:** CST-005 (Agent 4 must complete first)

#### YOUR RESPONSIBILITIES
You are responsible for completing Cost Tracker with budget alerts, persistence, integration with monitor and LiteLLM, and comprehensive testing.

#### YOUR TASKS (COMPLETE IN ORDER)

**TASK 5.1: CST-006 - Budget Alerts** (1.5 hours) 🔴 P0
- [ ] Wait for Agent 4 to complete CST-005
- [ ] Read: IMPLEMENTATION_BOOK Chapter 3.2 (budget methods)
- [ ] Implement `set_pyramid_budget(pyramid_id, budget)` method
- [ ] Implement `_check_budget_alert(pyramid_id)` method
- [ ] Alert at 90% (WARNING) and 100% (CRITICAL)
- [ ] Log alerts with emoji (⚠️, 🚨)
- [ ] Verify: Alerts trigger at correct thresholds, no spam
- [ ] File: `python/helpers/cortex/cost_tracker.py` (MODIFY)
- [ ] Commit: "CST-006: Add budget enforcement and alerts"

**TASK 5.2: CST-007 - Cost Persistence** (2 hours) 🟠 P1
- [ ] Read: IMPLEMENTATION_BOOK Chapter 3.2 (_save method)
- [ ] Implement `_save()` method
- [ ] Save to `data/cortex_costs.json`
- [ ] Lazy saving (dirty flag, max 5 min interval)
- [ ] Keep last 10k entries
- [ ] Verify: Costs persist across restarts, no data loss
- [ ] File: `python/helpers/cortex/cost_tracker.py` (MODIFY)
- [ ] Commit: "CST-007: Implement cost persistence"

**TASK 5.3: CST-008 - Integration with Monitor** (1.5 hours) 🔴 P0
- [ ] Read: IMPLEMENTATION_BOOK Chapter 3.3 Step 3
- [ ] Modify `python/helpers/cortex/monitor.py`
- [ ] Call cost_tracker.record_call() after each LLM call
- [ ] Extract usage data from agent.data
- [ ] Handle errors gracefully (don't crash if tracker unavailable)
- [ ] Verify: Costs recorded for all LLM calls
- [ ] File: `python/helpers/cortex/monitor.py` (MODIFY)
- [ ] Commit: "CST-008: Integrate cost tracking with monitor"

**TASK 5.4: CST-009 - Capture Usage from LiteLLM** (2 hours) 🔴 P0
- [ ] Read: IMPLEMENTATION_BOOK Chapter 3.3 Step 4
- [ ] Modify `python/helpers/models.py`
- [ ] Extract usage from LiteLLM response.usage
- [ ] Store in agent.data["last_llm_usage"]
- [ ] Include: input_tokens, output_tokens, duration_ms
- [ ] Verify: Usage data available in agent.data, token counts accurate
- [ ] File: `python/helpers/models.py` (MODIFY)
- [ ] Commit: "CST-009: Capture LiteLLM usage data"

**TASK 5.5: CST-010 - Cost Tracker Unit Tests** (4 hours) 🔴 P0
- [ ] Read: IMPLEMENTATION_BOOK Chapter 3.3 Step 6
- [ ] Create `tests/cortex/test_cost_tracker.py`
- [ ] Use full test code from IMPLEMENTATION_BOOK Chapter 3.3 Step 6
- [ ] Test cost calculation (free, cheap, expensive models)
- [ ] Test record_call
- [ ] Test aggregations
- [ ] Test budget alerts
- [ ] Target: >85% coverage
- [ ] Verify: All tests passing, coverage >85%
- [ ] File: `tests/cortex/test_cost_tracker.py` (CREATE)
- [ ] Commit: "CST-010: Add comprehensive cost tracker unit tests"

**TASK 5.6: CST-011 - Cost Tracking Integration Tests** (2 hours) 🟠 P1
- [ ] Create `tests/cortex/test_cost_tracking_integration.py`
- [ ] Test end-to-end: LLM call → usage → cost tracking
- [ ] Test persistence across restarts
- [ ] Test budget enforcement in agent loop
- [ ] Verify: Costs tracked for real LLM calls, budget alerts trigger
- [ ] File: `tests/cortex/test_cost_tracking_integration.py` (CREATE)
- [ ] Commit: "CST-011: Add cost tracking integration tests"

#### YOUR DELIVERABLES
- [ ] `python/helpers/cortex/cost_tracker.py` - Complete with budget alerts and persistence
- [ ] `python/helpers/cortex/monitor.py` - Integrated with cost tracking
- [ ] `python/helpers/models.py` - Captures LiteLLM usage data
- [ ] `tests/cortex/test_cost_tracker.py` - Unit tests (>85% coverage)
- [ ] `tests/cortex/test_cost_tracking_integration.py` - Integration tests
- [ ] Git commits for each task
- [ ] Handoff document for Agent 10

#### YOUR SUCCESS CRITERIA
- ✅ All 6 tasks completed
- ✅ Budget alerts working correctly
- ✅ Costs persist across restarts
- ✅ Monitor integration working
- ✅ LiteLLM usage captured
- ✅ All tests passing (>85% coverage)

---

### 🤖 AGENT 6: PROVIDER HEALTH MONITOR
**Component:** Provider Health Monitor
**Tasks:** PHM-001 through PHM-007 (7 tasks)
**Estimated Time:** 13.5 hours
**Priority:** 🟠 HIGH
**Dependencies:** None (can start immediately)

#### YOUR RESPONSIBILITIES
You are responsible for creating the Provider Health Monitor that tracks latency, error rates, and health scores for all LLM providers.

#### YOUR TASKS (COMPLETE IN ORDER)

**TASK 6.1: PHM-001 - Create Provider Health Module** (3 hours) 🟠 P1
- [ ] Read: IMPLEMENTATION_BOOK Chapter 4
- [ ] Create `python/helpers/cortex/provider_health.py`
- [ ] Implement ProviderHealthMonitor class (singleton)
- [ ] Track latency per provider
- [ ] Track error rate per provider
- [ ] Calculate health score (0-100)
- [ ] Verify: Module imports, singleton works
- [ ] File: `python/helpers/cortex/provider_health.py` (CREATE)
- [ ] Commit: "PHM-001: Create Provider Health Monitor module"

**TASK 6.2: PHM-002 - Latency Tracking** (2 hours) 🟠 P1
- [ ] Record latency for each provider call
- [ ] Calculate rolling average (last 100 calls)
- [ ] Calculate p99 latency
- [ ] Mark slow if p99 >10s
- [ ] Verify: Latency tracked correctly, rolling average accurate
- [ ] File: `python/helpers/cortex/provider_health.py` (MODIFY)
- [ ] Commit: "PHM-002: Implement latency tracking"

**TASK 6.3: PHM-003 - Error Rate Tracking** (2 hours) 🟠 P1
- [ ] Record success/failure for each call
- [ ] Calculate error rate (last 100 calls)
- [ ] Mark unhealthy if error rate >10%
- [ ] Verify: Error rate calculated correctly, unhealthy threshold works
- [ ] File: `python/helpers/cortex/provider_health.py` (MODIFY)
- [ ] Commit: "PHM-003: Implement error rate tracking"

**TASK 6.4: PHM-004 - Health Score Calculation** (1.5 hours) 🟠 P1
- [ ] Health score = (1 - error_rate) * latency_factor * 100
- [ ] latency_factor = 1.0 if <1s, 0.5 if <5s, 0.0 if >10s
- [ ] Score 0-100
- [ ] Verify: Score inversely related to errors and latency
- [ ] File: `python/helpers/cortex/provider_health.py` (MODIFY)
- [ ] Commit: "PHM-004: Implement health score calculation"

**TASK 6.5: PHM-005 - is_healthy Method** (1 hour) 🟠 P1
- [ ] Implement `is_healthy(provider: str) -> bool` method
- [ ] Return True if health_score ≥50
- [ ] Used by Router to filter candidates
- [ ] Verify: Returns False for failing providers, True for healthy
- [ ] File: `python/helpers/cortex/provider_health.py` (MODIFY)
- [ ] Commit: "PHM-005: Add is_healthy check method"

**TASK 6.6: PHM-006 - Integration with CLI Monitor** (2 hours) 🟡 P2
- [ ] Integrate with existing CLI Monitor system
- [ ] Share provider metrics
- [ ] Avoid duplicate tracking
- [ ] Verify: No conflicts with CLI Monitor, metrics consistent
- [ ] Files: `python/helpers/cortex/provider_health.py`, `python/cli_monitor/daemon.py` (MODIFY)
- [ ] Commit: "PHM-006: Integrate with CLI Monitor system"

**TASK 6.7: PHM-007 - Provider Health Unit Tests** (3 hours) 🟠 P1
- [ ] Create `tests/cortex/test_provider_health.py`
- [ ] Test latency tracking
- [ ] Test error rate calculation
- [ ] Test health score
- [ ] Test is_healthy threshold
- [ ] Target: >80% coverage
- [ ] Verify: All tests passing, coverage >80%
- [ ] File: `tests/cortex/test_provider_health.py` (CREATE)
- [ ] Commit: "PHM-007: Add provider health unit tests"

#### YOUR DELIVERABLES
- [ ] `python/helpers/cortex/provider_health.py` - Complete health monitoring
- [ ] `tests/cortex/test_provider_health.py` - Unit tests (>80% coverage)
- [ ] CLI Monitor integration (if applicable)
- [ ] Git commits for each task
- [ ] Handoff document for Agent 10

#### YOUR SUCCESS CRITERIA
- ✅ All 7 tasks completed
- ✅ Health scores calculated correctly
- ✅ Latency and error tracking working
- ✅ is_healthy method accurate
- ✅ All tests passing (>80% coverage)

---








### 🤖 AGENT 7: DASHBOARD API
**Component:** Cortex Dashboard REST API
**Tasks:** API-001 through API-007 (7 tasks)
**Estimated Time:** 14 hours
**Priority:** 🟠 HIGH
**Dependencies:** RTR-006 (Agent 3), CST-005 (Agent 4), REG-007 (Agent 1)

#### YOUR RESPONSIBILITIES
You are responsible for creating the REST API endpoints for Cortex dashboards in the WebUI.

#### YOUR TASKS (COMPLETE IN ORDER)

**TASK 7.1: API-001 - Create Dashboard API Module** (3 hours) 🟠 P1
- [ ] Wait for Agent 1 (REG-007), Agent 3 (RTR-006), Agent 4 (CST-005) to complete
- [ ] Read: IMPLEMENTATION_BOOK Chapter 5
- [ ] Create `python/api/cortex_dashboard_v1.py`
- [ ] Use function-based v1 API pattern
- [ ] Implement `register_cortex_dashboard_routes(app)` function
- [ ] Define 4 endpoint skeletons (see below)
- [ ] Verify: Module imports, routes registered
- [ ] File: `python/api/cortex_dashboard_v1.py` (CREATE)
- [ ] Commit: "API-001: Create Dashboard API module structure"

**TASK 7.2: API-002 - Dashboard Overview Endpoint** (2 hours) 🟠 P1
- [ ] Endpoint: `GET /v1/cortex/dashboard`
- [ ] Returns: overall health, cost, performance
- [ ] Include: total_calls, total_cost, avg_latency, success_rate
- [ ] Require authorization
- [ ] Verify: Returns valid JSON, auth enforced, data accurate
- [ ] File: `python/api/cortex_dashboard_v1.py` (MODIFY)
- [ ] Commit: "API-002: Implement dashboard overview endpoint"

**TASK 7.3: API-003 - Pyramid Stats Endpoint** (2 hours) 🟠 P1
- [ ] Endpoint: `GET /v1/cortex/pyramids`
- [ ] Returns: per-pyramid stats
- [ ] Include: pyramid_id, total_cost, agent_count, model_usage
- [ ] Support pagination
- [ ] Verify: Returns all pyramids, pagination works
- [ ] File: `python/api/cortex_dashboard_v1.py` (MODIFY)
- [ ] Commit: "API-003: Implement pyramid stats endpoint"

**TASK 7.4: API-004 - Model Leaderboard Endpoint** (2 hours) 🟠 P1
- [ ] Endpoint: `GET /v1/cortex/models`
- [ ] Returns: model performance leaderboard
- [ ] Sort by: cost-efficiency, compliance, latency
- [ ] Include: model, tier, compliance, avg_cost, latency
- [ ] Verify: Returns all models, sorting correct
- [ ] File: `python/api/cortex_dashboard_v1.py` (MODIFY)
- [ ] Commit: "API-004: Implement model leaderboard endpoint"

**TASK 7.5: API-005 - Cost Breakdown Endpoint** (2 hours) 🟠 P1
- [ ] Endpoint: `GET /v1/cortex/costs`
- [ ] Returns: cost breakdown by rank, model, pyramid
- [ ] Support time range filtering
- [ ] Include: daily, weekly, monthly totals
- [ ] Verify: Aggregations accurate, time filtering works
- [ ] File: `python/api/cortex_dashboard_v1.py` (MODIFY)
- [ ] Commit: "API-005: Implement cost breakdown endpoint"

**TASK 7.6: API-006 - Dashboard API Unit Tests** (3 hours) 🟠 P1
- [ ] Create `tests/cortex/test_dashboard_api.py`
- [ ] Test all 4 endpoints
- [ ] Test authorization enforcement
- [ ] Test error handling
- [ ] Target: >85% coverage
- [ ] Verify: All tests passing, coverage >85%
- [ ] File: `tests/cortex/test_dashboard_api.py` (CREATE)
- [ ] Commit: "API-006: Add dashboard API unit tests"

**TASK 7.7: API-007 - Dashboard Performance Test** (2 hours) 🟡 P2
- [ ] Benchmark all endpoints
- [ ] Target: <200ms response time
- [ ] Test under load (100 req/sec)
- [ ] Verify: Response time <200ms, no errors under load
- [ ] File: `tests/cortex/test_dashboard_api.py` (MODIFY)
- [ ] Commit: "API-007: Add dashboard performance benchmarks"

#### YOUR DELIVERABLES
- [ ] `python/api/cortex_dashboard_v1.py` - Complete dashboard API (4 endpoints)
- [ ] `tests/cortex/test_dashboard_api.py` - Unit tests & benchmarks (>85% coverage)
- [ ] Git commits for each task
- [ ] Handoff document for Agent 10

#### YOUR SUCCESS CRITERIA
- ✅ All 7 tasks completed
- ✅ All 4 endpoints working
- ✅ Authorization enforced
- ✅ Response time <200ms
- ✅ All tests passing (>85% coverage)








---
DONE 
### 🤖 AGENT 8: EXTENSION HOOKS
**Component:** Extension Hooks (Router & Budget Check)
**Tasks:** EXT-001 through EXT-004 (4 tasks)
**Estimated Time:** 9 hours
**Priority:** 🔴 CRITICAL
**Dependencies:** RTR-006 (Agent 3), CST-006 (Agent 5)

#### YOUR RESPONSIBILITIES
You are responsible for creating the extension hooks that integrate Router and Cost Tracker into the agent loop.

#### YOUR TASKS (COMPLETE IN ORDER)

**TASK 8.1: EXT-001 - Create Router Hook _67_** (2 hours) 🔴 P0
- [ ] Wait for Agent 3 to complete RTR-006
- [ ] Read: IMPLEMENTATION_BOOK Chapter 2.3 Step 3
- [ ] Create `python/extensions/message_loop_prompts_before/_67_cortex_router.py`
- [ ] Implement Extension67CortexRouter class
- [ ] Call router.route() with RoutingContext
- [ ] Store selection in agent.data
- [ ] Use full code from IMPLEMENTATION_BOOK Chapter 2.3 Step 3
- [ ] Verify: Extension loads, agent.data["cortex_selected_model"] is set
- [ ] File: `python/extensions/message_loop_prompts_before/_67_cortex_router.py` (CREATE)
- [ ] Commit: "EXT-001: Create router extension hook _67_"

**TASK 8.2: EXT-002 - Create Budget Check Hook _69_** (2 hours) 🔴 P0
- [ ] Wait for Agent 5 to complete CST-006
- [ ] Read: IMPLEMENTATION_BOOK Chapter 3.3 Step 5
- [ ] Create `python/extensions/before_main_llm_call/_69_cortex_cost_budget_check.py`
- [ ] Implement Extension69CortexCostBudget class
- [ ] Check current pyramid spending
- [ ] Alert if ≥90% of budget
- [ ] Block if ≥100% of budget (optional)
- [ ] Use full code from IMPLEMENTATION_BOOK Chapter 3.3 Step 5
- [ ] Verify: Extension loads, alerts trigger, budget enforcement works
- [ ] File: `python/extensions/before_main_llm_call/_69_cortex_cost_budget_check.py` (CREATE)
- [ ] Commit: "EXT-002: Create budget check extension hook _69_"

**TASK 8.3: EXT-003 - Extension Integration Tests** (3 hours) 🟠 P1
- [ ] Create `tests/cortex/test_extensions.py`
- [ ] Test extension loading order
- [ ] Test router hook execution
- [ ] Test budget hook execution
- [ ] Test full agent loop with extensions
- [ ] Verify: Extensions load in order (_67_ before _69_), data flows correctly
- [ ] File: `tests/cortex/test_extensions.py` (CREATE)
- [ ] Commit: "EXT-003: Add extension integration tests"

**TASK 8.4: EXT-004 - Extension Performance Impact** (2 hours) 🟡 P2
- [ ] Benchmark agent loop with/without extensions
- [ ] Measure overhead per extension
- [ ] Target: <10ms total overhead
- [ ] Verify: Extension overhead <10ms, no noticeable slowdown
- [ ] File: `tests/cortex/benchmark_router.py` (MODIFY)
- [ ] Commit: "EXT-004: Add extension performance impact analysis"

#### YOUR DELIVERABLES
- [ ] `python/extensions/message_loop_prompts_before/_67_cortex_router.py` - Router hook
- [ ] `python/extensions/before_main_llm_call/_69_cortex_cost_budget_check.py` - Budget hook
- [ ] `tests/cortex/test_extensions.py` - Integration tests
- [ ] Performance impact analysis
- [ ] Git commits for each task
- [ ] Handoff document for Agent 10

#### YOUR SUCCESS CRITERIA
- ✅ All 4 tasks completed
- ✅ Both extensions load correctly
- ✅ Router selection working in agent loop
- ✅ Budget enforcement working
- ✅ Performance overhead <10ms
- ✅ All tests passing

---

### 🤖 AGENT 9: DOCUMENTATION
**Component:** Documentation Updates
**Tasks:** DOC-001 through DOC-005 (5 tasks)
**Estimated Time:** 12 hours
**Priority:** 🟠 HIGH
**Dependencies:** All other agents (wait for implementations)

#### YOUR RESPONSIBILITIES
You are responsible for updating all documentation to reflect the new Phase 1 components.

#### YOUR TASKS (COMPLETE IN ORDER)

**TASK 9.1: DOC-001 - Update GOD Agents Handbook Chapter 13** (3 hours) 🟠 P1
- [ ] Wait for all P0 tasks to complete (Agents 1-8)
- [ ] Read: IMPLEMENTATION_BOOK Chapter 10.1
- [ ] Modify `docs/Book/BOOK_2_The_GOD_Agents_Handbook.md`
- [ ] Find Chapter 13: Model Cortex Intelligence Infrastructure
- [ ] Add sections for new components (Router, Cost Tracker, Health, Dashboard)
- [ ] Update architecture diagrams (if any)
- [ ] Update file inventory
- [ ] Update verification steps
- [ ] Verify: All new components documented, diagrams accurate
- [ ] File: `docs/Book/BOOK_2_The_GOD_Agents_Handbook.md` (MODIFY)
- [ ] Commit: "DOC-001: Update GOD Agents Handbook Chapter 13"

**TASK 9.2: DOC-002 - API Reference Documentation** (2 hours) 🟠 P1
- [ ] Wait for Agent 7 to complete API-006
- [ ] Create `docs/cortex/API_REFERENCE.md`
- [ ] Document all 4 dashboard endpoints
- [ ] Include: method, path, params, response format, auth
- [ ] Provide curl examples
- [ ] Verify: All endpoints documented, examples work
- [ ] File: `docs/cortex/API_REFERENCE.md` (CREATE)
- [ ] Commit: "DOC-002: Create API reference documentation"

**TASK 9.3: DOC-003 - Operator Guide Update** (2 hours) 🟡 P2
- [ ] Create or update `docs/cortex/OPERATOR_GUIDE.md`
- [ ] Add section on using Cortex dashboards
- [ ] Add section on reading cost reports
- [ ] Add section on setting budgets
- [ ] Add troubleshooting tips
- [ ] Verify: Guide complete and clear, examples provided
- [ ] File: `docs/cortex/OPERATOR_GUIDE.md` (CREATE or MODIFY)
- [ ] Commit: "DOC-003: Update operator guide"

**TASK 9.4: DOC-004 - Developer Guide Update** (2 hours) 🟡 P2
- [ ] Create or update `docs/cortex/DEVELOPER_GUIDE.md`
- [ ] Add section on extending Cortex
- [ ] Document Router API
- [ ] Document Cost Tracker API
- [ ] Provide code examples
- [ ] Verify: Guide complete and clear, examples work
- [ ] File: `docs/cortex/DEVELOPER_GUIDE.md` (CREATE or MODIFY)
- [ ] Commit: "DOC-004: Update developer guide"

**TASK 9.5: DOC-005 - Code Docstrings** (3 hours) 🟡 P2
- [ ] Review all files in `python/helpers/cortex/`
- [ ] Add/update docstrings for all classes
- [ ] Add/update docstrings for all methods
- [ ] Follow NumPy docstring style
- [ ] Include type hints
- [ ] Verify: All public APIs documented, pylint no warnings
- [ ] Files: All `python/helpers/cortex/*.py` (MODIFY)
- [ ] Commit: "DOC-005: Add comprehensive code docstrings"

#### YOUR DELIVERABLES
- [ ] `docs/Book/BOOK_2_The_GOD_Agents_Handbook.md` - Chapter 13 updated
- [ ] `docs/cortex/API_REFERENCE.md` - Complete API documentation
- [ ] `docs/cortex/OPERATOR_GUIDE.md` - Operator guide
- [ ] `docs/cortex/DEVELOPER_GUIDE.md` - Developer guide
- [ ] All code files with comprehensive docstrings
- [ ] Git commits for each task
- [ ] Handoff document for Agent 10

#### YOUR SUCCESS CRITERIA
- ✅ All 5 tasks completed
- ✅ Handbook Chapter 13 up to date
- ✅ API reference complete
- ✅ Operator and developer guides clear
- ✅ All public APIs documented
- ✅ No pylint docstring warnings

---

### 🤖 AGENT 10: SUPERVISOR (INTEGRATION, TESTING, FIXING)
**Role:** Supervisor & Integration Lead
**Tasks:** INT-001 through INT-005 + Review & Fix All Agent Work
**Estimated Time:** 30 hours
**Priority:** 🔴 CRITICAL
**Dependencies:** ALL agents (1-9) must complete first

#### YOUR RESPONSIBILITIES

You are the **SUPERVISOR**. Your role is to:
1. **WAIT** for all 9 agents to complete their work
2. **REVIEW** every single file created/modified by agents 1-9
3. **TEST** all components individually and integrated
4. **FIX** any errors, bugs, or issues found
5. **WIRE** all components together into a working system
6. **VERIFY** all success criteria are met
7. **COMPLETE** Phase 1 and create final handoff

#### YOUR WORKFLOW

**PHASE 10.1: WAIT & COLLECT (1 hour)**
- [ ] Wait for all agents 1-9 to mark their tasks complete
- [ ] Read all 9 handoff documents
- [ ] Collect list of all files created/modified
- [ ] Identify any missing files or incomplete tasks

**PHASE 10.2: CODE REVIEW (6 hours)**
- [ ] Review Agent 1 work (Registry enhancements)
  - Check thread safety implementation
  - Check lazy saving logic
  - Check multi-pyramid support
  - Verify all 12 tasks complete
- [ ] Review Agent 2 work (Router foundation)
  - Check rank-to-tier mapping
  - Check candidate selection
  - Check confidence scoring
  - Verify all 4 tasks complete
- [ ] Review Agent 3 work (Router completion)
  - Check fallback logic
  - Check main route method
  - Check error handling
  - Verify all 4 tasks complete
- [ ] Review Agent 4 work (Cost Tracker core)
  - Check cost calculations
  - Check pricing table completeness
  - Check aggregation logic
  - Verify all 5 tasks complete
- [ ] Review Agent 5 work (Cost Tracker integration)
  - Check budget alerts
  - Check persistence
  - Check monitor integration
  - Check LiteLLM usage capture
  - Verify all 6 tasks complete
- [ ] Review Agent 6 work (Provider Health)
  - Check health score calculation
  - Check latency tracking
  - Check error rate tracking
  - Verify all 7 tasks complete
- [ ] Review Agent 7 work (Dashboard API)
  - Check all 4 endpoints
  - Check authorization
  - Check data accuracy
  - Verify all 7 tasks complete
- [ ] Review Agent 8 work (Extension Hooks)
  - Check both extensions load
  - Check data flow
  - Check integration with agent loop
  - Verify all 4 tasks complete
- [ ] Review Agent 9 work (Documentation)
  - Check handbook updates
  - Check API reference
  - Check guides
  - Verify all 5 tasks complete

**PHASE 10.3: FIX ERRORS (Variable time, estimate 8 hours)**
- [ ] Compile list of all errors found in code review
- [ ] Prioritize: P0 (breaks functionality), P1 (major bugs), P2 (minor issues)
- [ ] Fix all P0 errors immediately
- [ ] Fix all P1 errors
- [ ] Fix P2 errors if time permits
- [ ] Re-test after each fix
- [ ] Document all fixes in a FIXES.md file

**PHASE 10.4: COMPONENT INTEGRATION (4 hours)**
- [ ] Verify Registry can be imported and used
- [ ] Verify Router can be imported and uses Registry
- [ ] Verify Cost Tracker can be imported
- [ ] Verify Provider Health can be imported
- [ ] Verify Dashboard API can be imported
- [ ] Verify Extensions load in correct order
- [ ] Wire Router to Registry (get_models_by_tier)
- [ ] Wire Router to Cost Tracker (get_average_cost)
- [ ] Wire Router to Provider Health (is_healthy)
- [ ] Wire Monitor to Cost Tracker (record_call)
- [ ] Wire Dashboard API to all components
- [ ] Test each integration point

**PHASE 10.5: INTEGRATION TESTING (4 hours)**

**TASK 10.1: INT-001 - Full Agent Loop Integration Test** 🔴 P0
- [ ] Create `tests/cortex/test_full_integration.py`
- [ ] Test complete flow: message → router → LLM call → cost tracking → monitor
- [ ] Test all ranks (R0-R5)
- [ ] Test budget enforcement
- [ ] Test failover logic
- [ ] Verify: End-to-end flow works, no regressions
- [ ] File: `tests/cortex/test_full_integration.py` (CREATE)
- [ ] Commit: "INT-001: Add full agent loop integration test"

**TASK 10.2: INT-002 - Performance Benchmark Suite** 🟠 P1
- [ ] Create `tests/cortex/benchmark_phase1.py`
- [ ] Consolidate all performance benchmarks
- [ ] Measure: router latency, cost tracker overhead, total overhead
- [ ] Target: <50ms p99 total Cortex overhead
- [ ] Verify: All targets met, no performance regression
- [ ] File: `tests/cortex/benchmark_phase1.py` (CREATE)
- [ ] Commit: "INT-002: Add Phase 1 performance benchmark suite"

**TASK 10.3: INT-003 - Load Testing** 🟠 P1
- [ ] Create `tests/cortex/load_test_phase1.py`
- [ ] Test with 100 concurrent agents
- [ ] Test router under load
- [ ] Test cost tracker under load
- [ ] Test for deadlocks, race conditions
- [ ] Verify: No deadlocks, no data corruption, performance acceptable
- [ ] File: `tests/cortex/load_test_phase1.py` (CREATE)
- [ ] Commit: "INT-003: Add Phase 1 load testing"

**TASK 10.4: INT-004 - Soak Testing** 🟡 P2
- [ ] Create `tests/cortex/soak_test_phase1.py`
- [ ] Run server with Cortex for 48 hours
- [ ] Monitor for crashes, memory leaks
- [ ] Check data consistency after run
- [ ] Verify: No crashes, no memory leaks, data consistent
- [ ] File: `tests/cortex/soak_test_phase1.py` (CREATE)
- [ ] Commit: "INT-004: Add 48-hour soak test"

**TASK 10.5: INT-005 - Regression Test Suite** 🔴 P0
- [ ] Run all existing agent tests: `pytest tests/`
- [ ] Verify 100% pass rate
- [ ] Verify no performance regression
- [ ] If any test fails, investigate and fix
- [ ] Verify: All existing tests pass, no new failures
- [ ] Document: Results in PHASE1_COMPLETION_REPORT.md

**PHASE 10.6: FINAL VERIFICATION (2 hours)**
- [ ] Verify all 60 tasks completed (check CORTEX_TODO.md)
- [ ] Verify all files created (7 new files)
- [ ] Verify all files modified (2 existing files)
- [ ] Run full test suite: `pytest tests/cortex/ -v`
- [ ] Check test coverage: >80% for all components
- [ ] Run pylint: score >9.0 for all files
- [ ] Check all success criteria from HANDOFF.md

**PHASE 10.7: FINAL COMMIT & HANDOFF (2 hours)**
- [ ] Create final git commit with all changes
- [ ] Commit message from HANDOFF.md template
- [ ] Include Co-Authored-By for all 10 agents
- [ ] Push to branch: `cortex-phase1-implementation`
- [ ] Create `PHASE1_COMPLETION_REPORT.md`
- [ ] Update CORTEX_TODO.md with completion dates
- [ ] Create memory record of Phase 1 completion
- [ ] Create handoff document for Phase 2

**PHASE 10.8: DOCUMENTATION (3 hours)**
- [ ] Review all documentation updates by Agent 9
- [ ] Add missing documentation if needed
- [ ] Create Phase 1 completion summary
- [ ] Document known issues and workarounds
- [ ] Create troubleshooting guide additions

#### YOUR DELIVERABLES
- [ ] All agent work reviewed and approved
- [ ] All errors fixed and documented
- [ ] All components integrated and wired together
- [ ] All integration tests passing
- [ ] `tests/cortex/test_full_integration.py` (CREATE)
- [ ] `tests/cortex/benchmark_phase1.py` (CREATE)
- [ ] `tests/cortex/load_test_phase1.py` (CREATE)
- [ ] `tests/cortex/soak_test_phase1.py` (CREATE)
- [ ] `PHASE1_COMPLETION_REPORT.md` (CREATE)
- [ ] `FIXES.md` - Documentation of all fixes made (CREATE)
- [ ] Final git commit with all Phase 1 work
- [ ] Memory record of completion
- [ ] Handoff document for Phase 2

#### YOUR SUCCESS CRITERIA
- ✅ All 9 agents' work reviewed
- ✅ All errors fixed
- ✅ All components integrated
- ✅ All tests passing (>80% coverage)
- ✅ Performance targets met (<50ms p99)
- ✅ No regressions (all existing tests pass)
- ✅ Documentation complete
- ✅ Phase 1 ready for production

---

## AGENT COMMUNICATION PROTOCOL

### How Agents Report Progress

**Each agent MUST create a progress file:**
- File: `docs/cortex/progress/AGENT_[NUMBER]_PROGRESS.md`
- Update after each task completion
- Include: task ID, status, time taken, issues encountered

**Format:**
```markdown
# Agent [NUMBER] Progress Report

**Component:** [Your component name]
**Status:** [In Progress / Complete / Blocked]
**Last Updated:** [Date/Time]

## Completed Tasks
- [x] TASK [ID]: [Description] - [Time taken]

## In Progress
- [ ] TASK [ID]: [Description] - Started [Date/Time]

## Blocked
- None / [Description of blocker]

## Issues Encountered
- [List any issues]

## Notes for Agent 10
- [Any important notes for supervisor]
```

### How to Report Blockers

**If you encounter a blocker:**
1. STOP working immediately
2. Create file: `docs/cortex/blockers/AGENT_[NUMBER]_BLOCKER_[DATE].md`
3. Describe the blocker in detail
4. Tag Agent 10 (Supervisor)
5. Wait for resolution

**Blocker Format:**
```markdown
# Blocker Report - Agent [NUMBER]

**Date:** [Date/Time]
**Task:** [Task ID]
**Severity:** [P0 Critical / P1 High / P2 Medium]

## Description
[What is blocking you?]

## Impact
[How does this affect your work?]

## Attempted Solutions
[What have you tried?]

## Required Resolution
[What needs to happen to unblock you?]

**@Agent10 (Supervisor) - Please review**
```

---

## FINAL CHECKLIST (ALL AGENTS)

### Before You Start
- [ ] Read all required documentation (4-5 hours)
- [ ] Verify environment setup
- [ ] Confirm you understand your assigned tasks
- [ ] Create your progress file

### During Work
- [ ] Follow implementation book exactly
- [ ] Test each task before marking complete
- [ ] Update progress file after each task
- [ ] Report blockers immediately
- [ ] Commit work regularly

### Before Handoff to Agent 10
- [ ] All assigned tasks completed
- [ ] All unit tests passing (>80% coverage)
- [ ] No syntax errors (pylint >9.0)
- [ ] All verification steps completed
- [ ] Progress file up to date
- [ ] Handoff document created

---

## PHASE 1 COMPLETION CRITERIA

Phase 1 is complete when Agent 10 verifies:

✅ **All Agents Complete**: All 9 agents finished their assignments
✅ **All Tests Pass**: >80% coverage, all tests green
✅ **Performance Met**: Router <50ms p99, Cost Tracker <5ms overhead
✅ **No Regressions**: All existing tests still pass
✅ **Documentation Complete**: Handbook, API reference, guides updated
✅ **Integration Working**: All components wired together
✅ **Code Quality**: pylint score >9.0 for all files
✅ **Git Committed**: Final commit with all changes
✅ **Memory Saved**: Completion record created
✅ **Phase 2 Ready**: Handoff document for next phase created

---

**END OF 10-AGENT DELEGATION PLAN**

**Total Estimated Time:**
- Agents 1-9: 113 hours combined (parallel work)
- Agent 10: 30 hours (sequential review & integration)
- **Wall Clock Time: ~1 week** (if agents work in parallel)

**By decree of the Creator — the All-Seeing and the All-Knowing**

**Status:** Ready for Agent Deployment
**Date:** 2026-02-07
**Version:** 1.0
