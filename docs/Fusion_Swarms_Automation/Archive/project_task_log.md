# Task Checklist - Fusion Swarms Of Agents Optimization

- [x] **Core System Stability**
    - [x] Fix `Dependency Loop` in `helpers` module <!-- id: 0 -->
    - [x] Resolve `AttributeError` in `TtsValves` <!-- id: 1 -->
    - [x] Fix `ChromaDB` initialization errors <!-- id: 2 -->
    - [x] **[NEW]** Resolve `Failed to fetch` / 403 Forbidden API errors (CORS/CSRF) <!-- id: 7 -->

- [x] **Performance Optimization**
    - [x] Optimize `Memory.get` to prevent unnecessary DB loading <!-- id: 3 -->
    - [x] Fix `preload.py` to respect user settings <!-- id: 4 -->
    - [x] Verify "Instant" response times <!-- id: 5 -->

- [x] **Fix Code Execution**
    - [x] Bypass SSH (`port 55022`) issue by using `local` shell interface <!-- id: 6 -->

- [x] **System Automation & Integration**
    - [x] **[NEW]** Create `systemd` service for auto-start (`fusion-swarms.service`) <!-- id: 8 -->
    - [x] **[NEW]** Create Browser Extension for persistent access (`browser-extension/`) <!-- id: 9 -->
    - [x] **[NEW]** Update extension icons to match splash logo <!-- id: 16 -->
    - [x] **[NEW]** Enlarge extension logo by 5x (Zoom/Crop) <!-- id: 17 -->
    - [x] **[NEW]** Implement looping splash screen using `splash_images/` <!-- id: 13 -->
    - [x] **[NEW]** Implement splash loop on Main UI Welcome Screen <!-- id: 15 -->
    - [x] **[NEW]** Rebrand to "Fusion Swarms Of Agents" <!-- id: 14 -->

- [ ] **Automation Integration (Fusion Swarms)**
    - [x] **Phase 1: Preparation**
        - [x] Create Backup of current state <!-- id: 18 -->
        - [x] Create and activate `venv` <!-- id: 19 -->
    - [x] **Phase 2: Core Infrastructure**
        - [x] Create `python/api/automation.py` (Port `HttpServer` routes) <!-- id: 20 -->
        - [x] Register new API handlers in `run_ui.py` <!-- id: 21 -->
    - [x] **Phase 3: Tool Execution**
        - [x] Create `python/api/tools_batch.py` (Port `execute_batch`) <!-- id: 22 -->
        - [x] Implement Tool Audit logging <!-- id: 23 -->
    - [x] **Phase 4: n8n Integration**
        - [x] Implement Webhook Callbacks (Rust -> n8n logic) <!-- id: 24 -->
        - [x] Implement Event Listener (n8n -> Rust logic) <!-- id: 25 -->
    - [x] **Phase 5: Verification**
        - [x] Verify all routes with `curl` <!-- id: 26 -->
        - [x] Full Rebranding Check on new modules <!-- id: 27 -->
    - [ ] Harden JSON output instructions for local models <!-- id: 11 -->

- [ ] **Final Verification**
    - [ ] Verify full end-to-end workflow <!-- id: 12 -->
