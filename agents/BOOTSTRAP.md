# BOOTSTRAP.md - Agent Initialization Sequence

## Startup Sequence
1. Load agent configuration from context
2. Initialize Rust core connection (WebSocket port 5679)
3. Load tool registry
4. Load active project settings
5. Load memory context
6. Initialize permission policy
7. Ready for interaction

## Health Checks
On startup, verify:
- [ ] Flask server responding on port 9009
- [ ] Socket.IO WebSocket connections accepted
- [ ] CSRF token generation working
- [ ] Tool registry loaded (24 tools)
- [ ] Extension pipeline initialized (46 modules)
- [ ] Memory/FAISS index accessible
- [ ] Knowledge base indexed
- [ ] MCP Hub registered (Ollama + Provider Bridge)
- [ ] Ollama reachable on port 11434 (optional)
- [ ] Rust WebSocket on port 5679 (optional — not yet built)

## Environment Requirements
- Python 3.12+ with venv
- BlackArch Linux (Arch-based)
- Playwright (for browser tools)
- Git (for checkpoints)
- Rust 1.85+ (optional — for god_agent_network core)
- PostgreSQL (optional — for god_agent_network)

## Configuration Hierarchy
1. System defaults (hardcoded)
2. Environment variables
3. Project settings (per-project)
4. User preferences (per-user)
5. Runtime overrides (per-session)
