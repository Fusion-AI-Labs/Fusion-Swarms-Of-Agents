# Agent Dashboard Integration Guide

**Date:** 2026-02-09
**Status:** COMPLETE

## Overview

Agents can now tool-call dashboard UI components and control the browser for automated tasks. The main agent (agent 0) has full authority to control all dashboard features.

## Components Created

### 1. Dashboard Controller Tool
**File:** `python/tools/dashboard_controller.py`

Main tool that agents use to control the dashboard UI.

**Capabilities:**
- Navigate to any dashboard page (22 available pages)
- Interact with UI components (click, fill, select, toggle)
- Get/set dashboard state
- Open/close browsers
- Take screenshots
- Execute JavaScript
- Generate videos, images, manage characters

**Usage:**
```python
# In agent code or extension
from python.tools.dashboard_controller import DashboardController

tool = DashboardController(agent=agent, context=context)

# Navigate to video studio
await tool.execute(
    action="navigate",
    page="video_studio"
)

# Generate a video
await tool.execute(
    action="video_studio",
    operation="generate",
    prompt="A futuristic city at night",
    duration=5,
    selected_models=["venice-hd"]
)

# Take screenshot
await tool.execute(
    action="screenshot",
    full_page=True
)

# Open browser for automation
await tool.execute(
    action="open_browser",
    url="http://localhost:9009/video-studio",
    headless=False
)
```

### 2. Dashboard Tools Registry
**File:** `python/tools/dashboard_tools_registry.py`

Registers 9 specialized dashboard tools with proper schemas for agent function calling.

**Available Tools:**
| Tool | Description |
|------|-------------|
| `open_video_studio` | Open video generation interface |
| `generate_video` | Generate video with parameters |
| `open_image_gen` | Open image generation interface |
| `generate_image` | Generate image with parameters |
| `open_character_mode` | Open character mode interface |
| `manage_characters` | Character management (CRUD) |
| `open_model_selector` | Open model selection UI |
| `browser_automation` | Launch browser for tasks |
| `dashboard_screenshot` | Capture dashboard state |

**Schema Example:**
```json
{
  "name": "generate_video",
  "description": "Generate video using the Video Studio",
  "parameters": {
    "prompt": "Description of video to generate",
    "duration": 5,
    "selected_models": ["model-id"],
    "start_image": null,
    "end_image": null,
    "audio_enabled": false
  }
}
```

### 3. Browser Dashboard Tool
**File:** `python/tools/browser_dashboard.py`

Specialized browser automation for dashboard pages.

**Methods:**
- `navigate` - Navigate to URLs with auth
- `click` - Click elements
- `fill` - Fill form inputs
- `screenshot` - Take screenshots
- `screenshot_widget` - Screenshot specific widgets
- `execute_js` - Execute JavaScript
- `extract_data` - Extract table/chart data
- `upload/download` - File operations

**Usage:**
```python
# Navigate and interact
await tool.execute(
    method="navigate",
    url="http://localhost:9009/video-studio"
)

# Click element
await tool.execute(
    method="click",
    selector="button.generate-btn"
)

# Fill form
await tool.execute(
    method="fill",
    selector="textarea.prompt-input",
    value="A beautiful sunset"
)

# Extract chart data
await tool.execute(
    method="extract_data",
    extraction_type="chart",
    selector="#revenue-chart"
)
```

### 4. UI Automation Helper
**File:** `python/helpers/ui_automation.py`

Low-level dashboard automation with Alpine.js store integration.

**Classes:**
- `DashboardController` - High-level dashboard control
- `BrowserManager` - Browser session management

**Store Integration:**
- Access 62 Alpine.js stores
- Send events to stores
- Read store state
- Navigate between pages

**Usage:**
```python
from python.helpers.ui_automation import DashboardController

ctrl = DashboardController(browser=browser)

# Open page
await ctrl.open_page("video_studio")

# Get store state
state = await ctrl.get_store_state("videoStudio")

# Send event to store
await ctrl.send_store_event(
    "videoStudio",
    "generate-video",
    {"prompt": "test"}
)

# Execute JavaScript
result = await ctrl.execute_javascript("return window.dashboardData")
```

### 5. Agent Dashboard API
**File:** `python/api/agent_dashboard_v1.py`

REST API endpoints for agent-dashboard communication.

**Endpoints:**
```
GET  /api/agent/dashboard/pages      - List available pages
POST /api/agent/dashboard/open       - Open specific page
GET  /api/agent/dashboard/state/<store>  - Get store state
POST /api/agent/dashboard/action     - Execute action
POST /api/agent/dashboard/browser    - Launch browser
GET  /api/agent/dashboard/screenshot - Take screenshot
GET  /api/agent/dashboard/sessions   - List active sessions
```

**Authentication:**
- Session-based (WebUI)
- Bearer token
- API key header

### 6. Agent.py Updates
**File:** `agent.py`

Main agent controller updated with dashboard authority.

**New Methods:**
```python
# Check if agent has dashboard access
agent.has_dashboard_access()  # Only agent 0 returns True

# Call dashboard tool
response = await agent.call_dashboard_tool(
    tool_name="generate_video",
    params={"prompt": "test", "duration": 5}
)

# Get dashboard info
info = agent.get_dashboard_info()
```

**Authority Enforcement:**
- Only main agent (agent 0) has full authority
- Subordinate agents get "Permission Denied"
- All dashboard calls validated before execution

## How Agents Use Dashboard Tools

### 1. Tool Discovery
Agents automatically discover dashboard tools via the tool extraction system:
```python
# In agent loop
tools = agent.get_tools()
# Returns: [..., "generate_video", "open_image_gen", "browser_automation", ...]
```

### 2. Tool Execution
Agent executes tool through standard tool system:
```python
# Agent receives instruction: "Generate a video of a sunset"
# Calls tool:
response = await agent.get_tool("generate_video").execute(
    prompt="A beautiful sunset over the ocean",
    duration=5,
    selected_models=["venice-hd"]
)
```

### 3. Browser Automation
Agent can bring up browser for complex tasks:
```python
# Agent instruction: "Go to video studio and check generation status"
response = await agent.get_tool("browser_automation").execute(
    method="navigate",
    url="http://localhost:9009/video-studio"
)

# Take screenshot to verify
screenshot = await agent.get_tool("browser_automation").execute(
    method="screenshot"
)
```

### 4. Direct Dashboard Control
Main agent can directly call dashboard methods:
```python
# In agent code (only works for agent 0)
if agent.number == 0:
    result = await agent.call_dashboard_tool(
        "open_video_studio",
        {}
    )
```

## Example Agent Workflows

### Workflow 1: Generate Video with Preview
```python
# Agent opens video studio
await agent.get_tool("open_video_studio").execute()

# Agent generates video
result = await agent.get_tool("generate_video").execute(
    prompt="A futuristic robot walking",
    duration=5
)

# Wait for completion
await asyncio.sleep(result["estimated_time"])

# Take screenshot of result
screenshot = await agent.get_tool("browser_automation").execute(
    method="screenshot",
    selector=".completed-videos"
)

# Return video URL to user
return f"Video generated: {result['video_url']}"
```

### Workflow 2: Character Management
```python
# Open character mode
await agent.get_tool("open_character_mode").execute()

# Select character
await agent.get_tool("manage_characters").execute(
    action="select",
    character_id="char_123"
)

# Enable reasoning
await agent.get_tool("manage_characters").execute(
    action="toggle_reasoning",
    enabled=True
)

# Get character insights
insights = await agent.get_tool("manage_characters").execute(
    action="get_insights",
    character_id="char_123"
)
```

### Workflow 3: Browser Research
```python
# Open browser to external site
await agent.get_tool("browser_automation").execute(
    method="navigate",
    url="https://example.com/data"
)

# Extract data
data = await agent.get_tool("browser_automation").execute(
    method="extract_data",
    extraction_type="table",
    selector="#data-table"
)

# Return to dashboard
await agent.get_tool("open_video_studio").execute()
```

## Security & Authority

### Authority Levels
1. **Main Agent (Agent 0)** - Full dashboard control
2. **Subordinate Agents** - No dashboard access (read-only via API)
3. **External Tools** - API key authentication required

### Permission Checks
```python
# In agent.py
if not self._check_dashboard_authority():
    return Response(
        message="Permission denied: Only main agent can control dashboard",
        break_loop=False
    )
```

## Files Modified/Created

### New Files (6)
1. `python/tools/dashboard_controller.py` - Main controller tool
2. `python/tools/dashboard_tools_registry.py` - Tool registry
3. `python/tools/browser_dashboard.py` - Browser automation
4. `python/helpers/ui_automation.py` - UI automation helper
5. `python/api/agent_dashboard_v1.py` - REST API
6. `docs/AGENT_DASHBOARD_INTEGRATION.md` - This guide

### Modified Files (1)
1. `agent.py` - Added dashboard authority and tool calling

## Testing

### Test Dashboard Tool Access
```python
# In Python console
from agent import AgentContext

agent = AgentContext(number=0)
print(agent.has_dashboard_access())  # True

# Try calling tool
response = await agent.call_dashboard_tool(
    "open_video_studio",
    {}
)
print(response)
```

### Test API Endpoints
```bash
# List dashboard pages
curl http://localhost:9009/api/agent/dashboard/pages

# Open video studio
curl -X POST http://localhost:9009/api/agent/dashboard/open \
  -H "Content-Type: application/json" \
  -d '{"page": "video_studio"}'

# Take screenshot
curl http://localhost:9009/api/agent/dashboard/screenshot?page=video_studio
```

## Integration Status

✅ **Dashboard Controller Tool** - Complete
✅ **Tool Registry (9 tools)** - Complete
✅ **Browser Automation** - Complete
✅ **UI Automation Helper** - Complete
✅ **Agent Dashboard API** - Complete
✅ **Agent Authority System** - Complete
✅ **Alpine.js Store Integration** - Complete

**All components integrated and ready for agent use.**
