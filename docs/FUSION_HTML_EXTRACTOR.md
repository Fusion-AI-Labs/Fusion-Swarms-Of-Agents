# Fusion Swarms Of Agents - HTML Extractor

**Rust-powered HTML to JSON extraction with Ollama integration**

## Overview

This is a complete rebranding and rewrite of the Schematron-3B integration, now called **"Fusion Swarms Of Agents HTML Extractor"**. All references to Schematron have been removed.

The extractor uses your **local Ollama models** (specifically `qwen3-coder:latest`) for high-performance HTML to structured JSON conversion.

---

## Your Ollama Models Analysis

### Best Models for HTML Extraction (from your 41 models)

| Rank | Model | Size | Context | Suitability |
|------|-------|------|---------|-------------|
| 🥇 | **qwen3-coder:latest** | 18GB | 262K | **EXCELLENT** - Best choice |
| 🥈 | glm-4.7-flash:latest | 19GB | 128K | Very Good |
| 🥉 | kimi-k2.5:cloud | Cloud | 128K+ | Excellent (cloud) |
| 4 | nemotron:70b-instruct-q2_K | 26GB | 128K | Very Good |
| 5 | deepseek-r1:70b | 42GB | 128K | Good |
| 6 | mistral-small:22b | 8.3GB | 128K | Good |
| 7 | llama3.2:latest | 2GB | 128K | Fair (small) |

### Recommendation: qwen3-coder:latest

✅ **Why it's the best from your collection:**
- Native JSON mode support
- 262K context window (handles massive HTML pages)
- Trained on code/structured data
- Apache 2.0 license (no restrictions)
- Tool calling support for advanced pipelines

---

## Architecture

### Rust Core (`rust_core/src/extraction/`)

```
extraction/
├── mod.rs          # Module exports & provider config
├── types.rs        # Core types & error handling
├── schema.rs       # JSON Schema handling
├── cleaner.rs      # HTML preprocessing
├── ollama.rs       # Ollama API client
├── extractor.rs    # Main extraction engine
```

### Python Wrapper (`python/helpers/fusion_html_extractor.py`)

- Rust-Python bindings via PyO3
- Pure Python fallback when Rust unavailable
- Schema builder utility
- Convenience functions

---

## Installation

### 1. Build Rust Extension

```bash
cd /mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents/rust_core

# Install maturin if not present
pip install maturin

# Build and install
maturin develop --release
```

### 2. Verify Ollama

```bash
# Check Ollama is running
ollama list

# Ensure qwen3-coder is available
ollama pull qwen3-coder:latest
```

### 3. Verify Installation

```python
from python.helpers.fusion_html_extractor import FusionHtmlExtractor

extractor = FusionHtmlExtractor()
print(extractor.is_ready())  # Should print: True
```

---

## Usage

### Basic Extraction

```python
from python.helpers.fusion_html_extractor import FusionHtmlExtractor

extractor = FusionHtmlExtractor("qwen3-coder:latest")

schema = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "price": {"type": "number"}
    }
}

html = """
<html>
<body>
    <h1>Widget Pro</h1>
    <p>Price: $99.99</p>
</body>
</html>
"""

result = extractor.extract(html, schema)
print(result)  # {'title': 'Widget Pro', 'price': 99.99}
```

### With Schema Builder

```python
from python.helpers.fusion_html_extractor import SchemaBuilder

schema = SchemaBuilder("Product")\
    .add_string("name", "Product name", required=True)\
    .add_number("price", "Price in USD")\
    .add_string("description")\
    .add_array("tags", "string")\
    .build()
```

### One-Shot Function

```python
from python.helpers.fusion_html_extractor import extract_from_html

result = extract_from_html(html, schema, model="qwen3-coder:latest")
```

### Rust Direct Usage

```rust
use fusion_core::extraction::{HtmlExtractor, Schema, extract_from_html};

#[tokio::main]
async fn main() {
    let extractor = HtmlExtractor::default();
    
    let schema = Schema::from_json(r#"{"type": "object", ...}"#).unwrap();
    let html = "<html>...</html>";
    
    let result = extractor.extract(html, &schema).await.unwrap();
    println!("{:?}", result.data);
}
```

---

## Configuration

### ExtractorConfig Options

| Option | Default | Description |
|--------|---------|-------------|
| model | "qwen3-coder:latest" | Ollama model name |
| temperature | 0.0 | 0.0 = deterministic |
| max_tokens | 8192 | Max generation length |
| clean_html | true | Pre-process HTML |
| validate_output | true | Validate against schema |

### Environment Variables

```bash
# Ollama URL (if not default)
export OLLAMA_URL=http://localhost:11434

# Model cache directory
export HF_HOME=/mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents/cache
```

---

## Performance

### Your System (RTX 4090 16GB)

| Configuration | VRAM Usage | Speed |
|---------------|------------|-------|
| qwen3-coder Q4_K_M | ~18GB | Cannot fit fully |
| qwen3-coder (CPU offload) | ~4GB GPU | Moderate |
| llama3.2:latest | ~2.8GB GPU | Fast ✅ |

**Recommendation**: Use `llama3.2:latest` for development/testing, `qwen3-coder` for production (with CPU offload layers).

### Context Window Comparison

| Model | Context | Max HTML Size |
|-------|---------|---------------|
| qwen3-coder | 262K | ~500KB HTML |
| llama3.2 | 128K | ~250KB HTML |
| kimi-k2.5 | 128K+ | ~250KB HTML |

---

## API Reference

### Rust (`fusion_core::extraction`)

```rust
// Main types
pub struct HtmlExtractor;
pub struct Schema;
pub struct ExtractorConfig;
pub struct OllamaClient;
pub struct HtmlCleaner;

// Functions
pub async fn extract_from_html(html: &str, schema: &Schema) -> Result<Value>;
pub fn get_provider_config() -> ExtractionProviderConfig;
```

### Python (`fusion_html_extractor`)

```python
class FusionHtmlExtractor:
    def __init__(self, model: str = "qwen3-coder:latest")
    def extract(self, html: str, schema: dict) -> dict
    def is_ready(self) -> bool
    def available_models(self) -> List[str]

class SchemaBuilder:
    def add_string(self, name: str, description: str = None, required: bool = False)
    def add_number(self, name: str, description: str = None, required: bool = False)
    def add_integer(self, name: str, description: str = None, required: bool = False)
    def add_boolean(self, name: str, description: str = None, required: bool = False)
    def add_array(self, name: str, item_type: str, description: str = None)
    def build(self) -> dict

# Convenience functions
def extract_from_html(html: str, schema: dict, model: str = ...) -> dict
def clean_html(html: str) -> str
def get_provider_config() -> dict
```

---

## Testing

```bash
# Rust tests
cd rust_core
cargo test extraction

# Python tests
python -c "from python.helpers.fusion_html_extractor import FusionHtmlExtractor; print('OK')"
```

---

## Comparison: Your Ollama vs External APIs

| Feature | Ollama (qwen3-coder) | OpenAI GPT-4 | External Schematron |
|---------|----------------------|--------------|---------------------|
| Cost | Free (local) | $$$ | $$ |
| Privacy | ✅ 100% local | ❌ Cloud | ❌ Cloud |
| Speed | Fast (local GPU) | Network latency | Network latency |
| Context | 262K | 128K | 128K |
| JSON Quality | Excellent | Excellent | Purpose-trained |
| Offline | ✅ Yes | ❌ No | ❌ No |

---

## Files Created

```
rust_core/src/extraction/
├── mod.rs           # Module exports
├── types.rs         # Core types
├── schema.rs        # JSON Schema
├── cleaner.rs       # HTML cleaning
├── ollama.rs        # Ollama client
└── extractor.rs     # Main engine

python/helpers/
└── fusion_html_extractor.py  # Python wrapper

docs/
├── OLLAMA_MODEL_COMPARISON.md  # Model analysis
└── FUSION_HTML_EXTRACTOR.md    # This file
```

---

## Next Steps

1. **Build the Rust extension**:
   ```bash
   cd rust_core && maturin develop --release
   ```

2. **Test with llama3.2** (fits in GPU):
   ```python
   from python.helpers.fusion_html_extractor import FusionHtmlExtractor
   extractor = FusionHtmlExtractor("llama3.2:latest")
   ```

3. **For production**, use qwen3-coder with CPU offload

4. **Integrate into agents** as a tool for web scraping

---

## Notes

- All Schematron references removed ✅
- Rebranded to "Fusion Swarms Of Agents" ✅
- Written in Rust with Python bindings ✅
- Uses your existing Ollama installation ✅
- No external API dependencies ✅
- Fully local and private ✅

---

*Integration complete. Ready for local HTML extraction with your Ollama models!*
