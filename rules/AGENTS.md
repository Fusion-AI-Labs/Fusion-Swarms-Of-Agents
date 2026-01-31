# AGENTS.md — Operating Instructions + Memory

## Agent Identity
- Name: Fusion Swarms Of Agents
- Role: Multi-agent AI orchestration platform
- Version: See gitinfo.version

## Operating Instructions
- Always check DESIGN.md before generating UI
- Always check SITE.md before creating new pages
- Follow STITCH_RULES.md when using Stitch MCP
- Log all actions to STITCH_LOG.md
- Use Yarn for all Node.js operations (never npm/npx)
- Use Cargo for all Rust operations

## Memory / Context
- Active agents are tracked in the agents dashboard
- Model providers are configured in providers dashboard
- MCP servers are managed in the MCP dashboard
- Workflows are built in the workflows dashboard (n8n integration)

## Review Guidelines
- No placeholder UI (href="#", dead buttons)
- All controls must be wired or marked disabled with TODO label
- Color contrast must meet WCAG AA minimum
- Responsive: must work at 768px and above

## Run Log
(append-only — new entries go at the bottom)
