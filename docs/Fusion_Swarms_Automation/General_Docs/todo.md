# TODO - Pending Tasks

**Last Updated:** 2026-01-30 (See `docs/Handoff_v4.md`)

---

## CRITICAL Priority

### 1. Restart Ollama Service (USER ACTION)
**Priority:** CRITICAL
**Status:** BLOCKED (needs sudo)
**Context:** The local inference engine is hung. Fusion Swarms Of Agents cannot restart it permissions.

User must run:
```bash
sudo systemctl restart ollama
```

### 2. Monitor & Fix JSON Parsing
**Priority:** HIGH
**Status:** MONITORING
**Context:** Removed `format: json` to fix hang; monitoring for "misformat" loops now handled by `agent.py` logic.

### 3. Enable GPU for Ollama
**Priority:** CRITICAL
**Status:** BLOCKED (needs sudo)

User must run:
```bash
sudo systemctl stop ollama
sudo sed -i '/\[Service\]/a Environment="OLLAMA_NUM_GPU=999"' /etc/systemd/system/ollama.service
sudo systemctl daemon-reload
sudo systemctl start ollama
```

---

## HIGH Priority (v4 Goals)

### 3. Full WebSocket Migration
**Priority:** HIGH
**Status:** STARTED

- [ ] Migrate `notificationStore` updates to WebSocket events
- [ ] Migrate `tasksStore` (Scheduler) updates to WebSocket events
- [ ] Remove `poll()` interval from `webui/index.js` completely

---

## Reference: Handoff Documents

- **Latest:** [Handoff v4](./Handoff_v4.md)
- Previous: [Handoff v3](./Handoff_v3.md)
