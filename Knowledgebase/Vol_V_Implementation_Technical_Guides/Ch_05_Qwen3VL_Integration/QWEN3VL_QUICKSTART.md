# Qwen3-VL Quick Reference

## One-Line Usage

```python
# Spawn visual UI designer
spawn_subagent("visual_ui_designer", task="replicate", image="screenshot.png")
```

## Available Commands

| Task | Command |
|------|---------|
| Screenshot → Code | `spawn_subagent("visual_ui_designer", task="ui_replication", image="design.png")` |
| Compare designs | `spawn_subagent("visual_ui_designer", task="design_comparison", images=["ref.png", "impl.png"])` |
| Extract components | `spawn_subagent("visual_ui_designer", task="component_extraction", image="ui.png")` |
| Get design system | `spawn_subagent("visual_ui_designer", task="design_system", image="screenshot.png")` |

## Model Selection

```yaml
# Fast (local)
chat_model: {provider: qwen3vl, name: qwen3-vl:4b}

# Balanced (local)
chat_model: {provider: qwen3vl, name: qwen3-vl:8b}

# Maximum quality (cloud)
chat_model: {provider: qwen3vl, name: qwen3-vl-235b-a22b-instruct}
```

## Ollama Direct Test

```bash
ollama run qwen3-vl:8b "Convert this UI to HTML" --image screenshot.png
```

## Python Direct Test

```python
from python.providers.qwen3vl_adapter import Qwen3VLProvider
p = Qwen3VLProvider()
response = p.chat_completion("Describe this image", images=["test.png"])
```

---

*Quick reference - see full guide: `Qwen3VL_Integration_Guide.md`*
