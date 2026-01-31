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
- [ ] Flask server responding on port 5000
- [ ] Rust WebSocket server on port 5679
- [ ] CSRF token generation working
- [ ] SocketIO connections accepted
- [ ] Tool registry loaded

## Environment Requirements
- Python 3.12+ with venv
- Rust 1.85+ (for core)
- Playwright (for browser tools)
- Git (for checkpoints)

## Configuration Hierarchy
1. System defaults (hardcoded)
2. Environment variables
3. Project settings (per-project)
4. User preferences (per-user)
5. Runtime overrides (per-session)
