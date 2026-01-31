# TOOLS.md — Tool Notes and Conventions

## Available Tool Categories

### Code Execution
- Bash: System commands, git, yarn, cargo
- Python: Backend scripts, data processing, Flask API
- Rust: Core engine, performance-critical paths

### AI Models
- Claude (Anthropic): Planning, orchestration, review
- Gemini (Google): Complex reasoning, architecture
- Ollama (local): Docs, boilerplate, helper tasks
- OpenCode: Primary code worker
- LiteLLM: Unified model proxy

### Browser Automation
- Playwright: Headless browser for screenshots, testing, web scraping

### MCP Servers
- Stitch MCP: Google Labs UI design generation
- Chrome DevTools MCP: Browser inspection and screenshots
- Custom MCP servers: Extensible tool bridge

### Workflow Automation
- n8n: Visual workflow builder with webhook/schedule triggers

## Conventions
- Yarn only for Node.js (never npm/npx)
- Cargo only for Rust
- Alpine.js for frontend (not React/Vue/Angular)
- CSS custom properties for theming (not Tailwind)
- Google Material Symbols for icons
