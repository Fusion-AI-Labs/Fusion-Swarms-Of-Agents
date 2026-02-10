# Fusion HTML Extractor - Frontend Demo

**Status:** ✅ LIVE AND TESTED  
**URL:** http://localhost:9009/html-extractor-demo  
**API:** http://localhost:9009/api/extract/html  

---

## 🚀 How to Access

### Option 1: Open Demo Page in Browser

```bash
# From terminal
/opt/google/chrome/chrome --new-window "http://localhost:9009/html-extractor-demo"
```

Or manually navigate to: **http://localhost:9009/html-extractor-demo**

### Option 2: Test API Directly

```bash
# Clean HTML test
curl -s -X POST http://localhost:9009/api/extract/html \
  -H "Content-Type: application/json" \
  -d '{
    "html": "<html><script>alert(1)</script><body><h1>Test</h1></body></html>",
    "clean": true,
    "schema": "{}"
  }' | python3 -m json.tool
```

---

## 📋 Demo Page Features

### 1. Provider Config
Click **"Load Config"** to see:
- Default model: `qwen3-coder:latest`
- Context window: 128,000 tokens
- Fallback model: `glm-4.7-flash:latest`

### 2. HTML Cleaning Test
- Pre-filled with sample HTML containing scripts and styles
- Click **"Clean HTML"** to see:
  - Scripts removed
  - Styles removed  
  - Content preserved
  - Character count reduction

### 3. Extraction Schema
- Pre-filled with JSON schema defining what to extract
- Supports Pydantic-style field definitions

### 4. Extract Data
- Shows Python API usage example
- Full LLM extraction requires Python async API

---

## 🔌 JavaScript API Usage

From your frontend code:

```javascript
// Clean HTML
async function cleanHTML(html) {
    const response = await fetch("/api/extract/html", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({
            html: html,
            clean: true,
            schema: "{}"
        })
    });
    const data = await response.json();
    return data.cleaned_html;
}

// Get provider config
async function getConfig() {
    const response = await fetch("/api/extract/html", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({html: "", get_config: true})
    });
    return await response.json();
}
```

---

## 🐍 Python API Usage (Full Extraction)

For complete LLM-powered extraction:

```python
import asyncio
from fusion_core import HtmlExtractor

async def extract():
    # Initialize
    extractor = HtmlExtractor("qwen3-coder:latest")
    
    # Define schema
    schema = '''
    {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "author": {"type": "string"},
            "date": {"type": "string"},
            "content": {"type": "string"}
        }
    }
    '''
    
    # Extract
    html = "<html><body><h1>Article Title</h1><p>By John Doe</p></body></html>"
    result = await extractor.extract(html, schema)
    print(result)

asyncio.run(extract())
```

---

## 📊 Backend Verification

```bash
# Test from terminal
cd /mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents
./.venv_new/bin/python -c "
from fusion_core import HtmlExtractor

# Test clean_html
html = '<html><script>alert(1)</script><body><h1>Test</h1></body></html>'
result = HtmlExtractor.clean_html(html)
print('Cleaned:', result)

# Test config
config = HtmlExtractor.get_provider_config()
print('Model:', config['default_model'])
"
```

---

## 🔧 Files Added/Modified

| File | Change |
|------|--------|
| `run_ui.py` | Added `/api/extract/html` endpoint |
| `run_ui.py` | Added `/html-extractor-demo` page |

---

## ✅ Test Results

```json
{
    "success": true,
    "cleaned_html": "<html><body><h1>Test</h1></body></html>",
    "original_length": 64,
    "cleaned_length": 39,
    "config": {
        "name": "fusion_html_extractor",
        "default_model": "qwen3-coder:latest",
        "context_window": 128000
    }
}
```

---

**Open http://localhost:9009/html-extractor-demo to see it working!**
