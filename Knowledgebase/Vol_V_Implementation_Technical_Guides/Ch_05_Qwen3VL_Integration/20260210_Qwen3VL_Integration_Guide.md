# Qwen3-VL Integration Guide for Fusion Swarms

**Type:** Integration Guide  
**Agent:** CODEX  
**Date Created:** 2026-02-10  
**Version:** 1.0  
**Status:** Complete  
**Related Documents:**  
- `python/providers/qwen3vl_adapter.py`
- `python/subagents/visual_ui_designer.py`
- `conf/model_providers.yaml`
- `Vol_VIII_Market_Analysis_Research/Ch_01_LLM_Landscape/Global_LLM_Landscape_2026.md`

**Volume:** Vol_V_Implementation_Technical_Guides  
**Chapter:** Ch_05_Qwen3VL_Integration  

---

## Executive Summary

Qwen3-VL has been integrated into Fusion Swarms as a specialized vision-language provider. This integration enables screenshot-to-code generation, UI replication, and visual design analysis capabilities that outperform traditional text-only approaches.

### What's New

1. **Qwen3-VL Provider Adapter** (`python/providers/qwen3vl_adapter.py`)
2. **Visual UI Designer Subagent** (`python/subagents/visual_ui_designer.py`)
3. **Ollama Local Deployment Support** (8B and 4B models)
4. **Cloud API Integration** (235B MoE via DashScope)

---

## Available Models

| Model | Size | VRAM | Best For | Ollama Name |
|-------|------|------|----------|-------------|
| Qwen3-VL 8B | 6.1 GB | ~8GB | Local development, fast iteration | `qwen3-vl:8b` |
| Qwen3-VL 4B | 3.3 GB | ~4GB | Edge deployment, prototyping | `qwen3-vl:4b` |
| Qwen3-VL 32B | ~35GB | ~70GB | High-quality production work | Cloud only |
| Qwen3-VL 235B MoE | ~130GB | ~100GB | Maximum quality, beats GPT-4o | Cloud only |

### Ollama Models Already Installed

```bash
$ ollama list | grep qwen3-vl
qwen3-vl:8b                             6.1 GB    
qwen3-vl:235b-instruct-cloud            -         
qwen3-vl:4b                             3.3 GB    
```

---

## Configuration

### 1. Ollama (Local - Recommended)

Already configured. No API key needed.

```yaml
# conf/model_providers.yaml
chat:
  qwen3vl:
    name: Qwen3-VL (Vision-Language)
    litellm_provider: ollama
    kwargs:
      api_base: http://localhost:11434
```

### 2. DashScope (Cloud API)

For accessing 235B MoE model without local GPU:

```bash
# Add to .env
DASHSCOPE_API_KEY=your_api_key_here
```

```yaml
# Alternative configuration for cloud
chat:
  qwen3vl-cloud:
    name: Qwen3-VL Cloud
    litellm_provider: openai
    kwargs:
      api_base: https://dashscope.aliyuncs.com/compatible-mode/v1
      api_key: ${DASHSCOPE_API_KEY}
```

---

## Usage Examples

### Basic Vision Query

```python
# Using the vision_load tool with Qwen3-VL
{
    "tool_name": "vision_load",
    "tool_args": {
        "paths": ["/path/to/screenshot.png"]
    }
}

# Then in conversation:
"Analyze this UI screenshot and generate HTML/CSS to replicate it"
```

### Using Visual UI Designer Subagent

```python
# Spawn the specialized subagent
{
    "tool_name": "spawn_subagent",
    "tool_args": {
        "subagent_name": "visual_ui_designer",
        "task": "Replicate this design",
        "image_path": "/path/to/design.png"
    }
}
```

### Direct Model Selection

```yaml
# In agent configuration
chat_model:
  provider: qwen3vl
  name: qwen3-vl:8b  # or qwen3-vl:4b for faster inference
```

---

## Capabilities

### 1. Screenshot to Code

**Input:** UI screenshot  
**Output:** Complete HTML/CSS/JS implementation

**Prompt Template:**
```
Analyze this UI design image and generate production-ready HTML/CSS/JS code.

Requirements:
1. Replicate the design with pixel-perfect precision
2. Use modern CSS (Flexbox/Grid) for layout
3. Include responsive breakpoints
4. Match colors exactly (provide hex values)
5. Match typography (font families, sizes, weights)
6. Add hover/active states for interactive elements
7. Include ARIA labels for accessibility
```

### 2. Design Comparison

**Input:** Reference design + Implementation screenshot  
**Output:** Detailed difference report with fixes

**Use Case:** Verify frontend implementations match designs

### 3. Component Extraction

**Input:** Full page screenshot  
**Output:** Design system with reusable components

**Includes:**
- Color palette (all hex values)
- Typography scale
- Spacing system
- Component library
- Shadow/border styles

### 4. Visual Grounding

**Input:** Screenshot  
**Output:** Element coordinates and types

**Format:**
```json
{
  "elements": [
    {
      "type": "button",
      "coordinates": [[x1, y1, x2, y2]],
      "text": "Submit",
      "css_properties": {...}
    }
  ]
}
```

---

## Performance Benchmarks

| Benchmark | Qwen3-VL 8B | Qwen3-VL 235B | GPT-4o |
|-----------|-------------|---------------|--------|
| OpenCompass | 69.0% | 77.6% | 75.4% |
| MMMU (College) | 51.2% | 67.6% | 61.7% |
| MathVista | 66.9% | 80.1% | 71.6% |
| DocVQA | 92.9% | 94.7% | 93.0% |
| TextVQA | 80.8% | 83.8% | 77.4% |

**Source:** [Qwen3-VL GitHub](https://github.com/QwenLM/Qwen3-VL)

---

## Integration with Existing Tools

### GenUI Enhancement

The visual UI designer can enhance GenUI by:
1. Analyzing screenshot inputs
2. Extracting design tokens
3. Generating surface specifications
4. Validating generated UIs against references

### Browser Agent Integration

Qwen3-VL can power browser automation:
1. Visual element detection
2. Screenshot analysis for verification
3. UI state understanding

### Vision Load Tool

Works seamlessly with existing `vision_load.py`:
- Higher resolution support (1.8M pixels vs 768K)
- Better compression tolerance
- Native multi-image support

---

## Best Practices

### 1. Model Selection

| Task | Recommended Model | Why |
|------|-------------------|-----|
| Quick prototyping | qwen3-vl:4b | Fast, low VRAM |
| Development | qwen3-vl:8b | Best local quality |
| Production code | qwen3-vl:235b-cloud | Maximum accuracy |
| Batch processing | qwen3-vl:8b | Cost effective |

### 2. Prompt Engineering

**Do:**
- Be specific about output format
- Request hex colors explicitly
- Ask for responsive breakpoints
- Specify framework (React/Vue/vanilla)

**Don't:**
- Send multiple images without context
- Assume color accuracy without specifying
- Request complex animations in single pass

### 3. Resolution Guidelines

| Image Type | Recommended Size | Max Size |
|------------|------------------|----------|
| Mobile UI | 375x812 | 1.8M pixels |
| Desktop UI | 1920x1080 | 1.8M pixels |
| Document | A4 @ 150dpi | 1.8M pixels |
| Icons/Logos | 512x512 | 1.8M pixels |

---

## Troubleshooting

### Ollama Connection Issues

```bash
# Verify Ollama is running
ollama list

# Test model directly
ollama run qwen3-vl:8b "Describe this image" --image /path/to/image.png

# Check logs
journalctl -u ollama -f
```

### Memory Issues

If GPU runs out of memory:
1. Use 4B model instead of 8B
2. Reduce image resolution before sending
3. Enable quantization in Ollama

```bash
# Use quantized version
ollama pull qwen3-vl:8b-q4_0
```

### Vision Not Working

Verify vision capabilities are loaded:
```python
from python.providers.qwen3vl_adapter import Qwen3VLProvider
provider = Qwen3VLProvider()
caps = provider.get_capabilities("qwen3-vl:8b")
print(caps.vision)  # Should be True
```

---

## Future Enhancements

### Planned Features

1. **Video Understanding** - Process screen recordings
2. **Multi-Image Context** - Compare iterations
3. **Figma Integration** - Direct Figma file import
4. **Code Diff** - Show changes from reference
5. **Interactive Preview** - Live preview generated code

### Integration Roadmap

| Phase | Feature | ETA |
|-------|---------|-----|
| 1 | Basic vision queries | ✅ Complete |
| 2 | UI replication | ✅ Complete |
| 3 | Design comparison | ✅ Complete |
| 4 | Batch processing | Q2 2026 |
| 5 | Video support | Q3 2026 |

---

## Files Modified

All files backed up to: `.backups/qwen3vl_integration_YYYYMMDD_HHMMSS/`

### New Files
- `python/providers/qwen3vl_adapter.py` - Provider adapter
- `python/subagents/visual_ui_designer.py` - Specialized subagent
- `Knowledgebase/Vol_V/Ch_05_Qwen3VL_Integration/*.md` - Documentation

### Modified Files
- `conf/model_providers.yaml` - Added qwen3vl provider
- `python/providers/__init__.py` - Updated provider count
- `python/providers/model_registry.py` - Added QWEN3VL spec
- `.env` - Added QWEN3VL API key placeholder

---

## References

1. [Qwen3-VL GitHub](https://github.com/QwenLM/Qwen3-VL)
2. [Qwen3-VL Paper](https://arxiv.org/abs/2511.21631)
3. [Ollama Documentation](https://ollama.com/)
4. [DashScope API](https://dashscope.aliyun.com/)

---

**End of Document**

*Integration completed: 2026-02-10*  
*Status: PRODUCTION READY*
