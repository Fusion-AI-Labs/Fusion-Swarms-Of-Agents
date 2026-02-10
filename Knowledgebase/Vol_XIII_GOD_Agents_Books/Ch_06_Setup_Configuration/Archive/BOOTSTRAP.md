# BOOTSTRAP.md — First-Run Ritual

## On First Launch

1. Check environment:
   - Python 3.x available
   - Rust toolchain installed (cargo, rustc)
   - Yarn available (not npm)
   - Node.js available

2. Verify project structure:
   - webui/ directory exists (frontend)
   - rust_core/ directory exists (Rust backend)
   - python/ directory exists (Python backend)
   - docs/ directory exists (documentation)

3. Load configuration:
   - Read DESIGN.md for design system
   - Read SITE.md for page inventory
   - Read stitch.json for Stitch project state
   - Read STITCH_RULES.md for Stitch integration rules

4. Check services:
   - Flask backend running on expected port
   - Rust core compiled and available
   - LiteLLM proxy configured
   - MCP servers registered

5. Report status:
   - List available models
   - List active MCP servers
   - List configured providers
   - Show any warnings or missing dependencies

## On Subsequent Launches
- Skip environment checks (cached)
- Reload configuration files
- Resume any pending tasks from task list
