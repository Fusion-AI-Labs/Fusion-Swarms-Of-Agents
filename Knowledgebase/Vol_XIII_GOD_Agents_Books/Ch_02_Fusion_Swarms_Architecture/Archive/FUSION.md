# FUSION.md — Fusion Swarms Platform Rules

## Architecture
Fusion Swarms Of Agents is built on a multi-layer architecture:

### Layer 1: Core Engine (Rust)
- High-performance agent orchestration
- Task scheduling and routing
- Memory management (FAISS integration)
- WebSocket communication

### Layer 2: Backend Services (Python/Flask)
- REST API endpoints for all features
- LiteLLM proxy for unified model access
- Playwright browser automation
- MCP server management
- n8n workflow integration

### Layer 3: Frontend (Alpine.js)
- KDE-style windowed dashboard
- 19 dashboard pages + chat interface
- Real-time updates via WebSocket/Socket.io
- Theme customizer with CSS custom properties
- x-component lazy-loading system

## Integration Rules
- All 8 source systems must be integrated:
  1. Codex IDE — Code editing and agent mode
  2. Clawdbot/OpenClaw — Multi-channel messaging
  3. Verdent AI — Verify loop for quality assurance
  4. Claude Code — Planning, orchestration, review
  5. Vercel — Deployment pipeline
  6. Google Antigravity — Research and exploration
  7. Google Stitch — UI design generation
  8. n8n — Workflow automation

## Dashboard Pages (19 total)
Each page must:
- Render inside the KDE-style window container
- Have functional sub-tabs where applicable
- Be wired to its Python backend API
- Follow DESIGN.md color tokens and spacing
- Use Google Material Symbols for icons
- Support both dark and light mode

## Quality Rules
- No placeholder UI (href="#", dead buttons)
- No invented features — implement or mark TODO
- Minimal diffs — only change what's needed
- Always log changes to STITCH_LOG.md or AGENTS.md
