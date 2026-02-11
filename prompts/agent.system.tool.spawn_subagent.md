## spawn_subagent — Spawn Specialized Subagents

Create independent subagents with specialized roles for parallel or focused work.

### Difference from call_subordinate
- `call_subordinate`: Creates a child agent in the current hierarchy. The child shares context and reports back.
- `spawn_subagent`: Creates an independent agent with its own context. Better for parallel tasks that don't need shared state.

### Available Subagent Types

| Type | Purpose |
|------|---------|
| `verifier` | Verify results, check assertions, validate outputs |
| `explorer` | Explore codebases, research topics, gather information |
| `code_reviewer` | Review code for bugs, style, security, performance |
| `browser` | Web browsing, form filling, scraping, automation |
| `visual_ui_designer` | Convert screenshots/designs to HTML/CSS/JS using Qwen3-VL vision model |

### Usage

#### Spawn a verifier
```json
{
  "tool_name": "spawn_subagent",
  "tool_args": {
    "type": "verifier",
    "task": "Verify that the API endpoint /api/users returns valid JSON with 'id', 'name', 'email' fields"
  }
}
```

#### Spawn an explorer
```json
{
  "tool_name": "spawn_subagent",
  "tool_args": {
    "type": "explorer",
    "task": "Find all files in the project that handle authentication and list their purposes"
  }
}
```

#### Spawn a code reviewer
```json
{
  "tool_name": "spawn_subagent",
  "tool_args": {
    "type": "code_reviewer",
    "task": "Review /src/auth/login.py for security vulnerabilities and suggest fixes"
  }
}
```

#### Spawn a browser agent
```json
{
  "tool_name": "spawn_subagent",
  "tool_args": {
    "type": "browser",
    "task": "Navigate to https://example.com/docs and extract the API reference table"
  }
}
```

#### Spawn a visual UI designer (Qwen3-VL powered)
```json
{
  "tool_name": "spawn_subagent",
  "tool_args": {
    "type": "visual_ui_designer",
    "task": "Replicate this website design",
    "image_path": "/path/to/screenshot.png",
    "framework": "react"
  }
}
```

**Note:** `visual_ui_designer` accepts `image_path` (single) or `images` (array) as parameters.

**Visual UI Designer Task Types:**
- `ui_replication` - Convert screenshot to HTML/CSS/JS code
- `design_comparison` - Compare reference vs implementation
- `component_extraction` - Extract UI components from images
- `design_system` - Create design tokens from screenshots
- `responsive_analysis` - Analyze responsive breakpoints

**Available Models:**
- `qwen3-vl:4b` - Fast, 3GB VRAM (edge/prototyping)
- `qwen3-vl:8b` - Best local quality, 6GB VRAM (recommended)
- `qwen3-vl:235b-instruct-cloud` - Maximum quality via cloud API

### When to Use
- Use `spawn_subagent` when you need **parallel** independent work on separate subtasks.
- Use `call_subordinate` when you need a child agent that **reports back** results to you directly.
- Prefer subagents for tasks that are self-contained and don't need your ongoing context.
- Each subagent type has optimized prompts and tool access for its specialty.
