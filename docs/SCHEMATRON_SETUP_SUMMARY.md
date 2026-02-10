# Schematron-3B Integration - Setup Summary

## ✅ Installation Complete

I've successfully integrated **Inference.net Schematron-3B** (and 8B) into your Fusion Swarms codebase. Here's what's been set up:

---

## 📁 Files Created

### 1. Core Integration Module
**File**: `python/helpers/schematron_extractor.py`
- Main `SchematronExtractor` class
- HTML cleaning utilities
- Pydantic schema support
- Context manager for automatic resource cleanup
- 4-bit/8-bit quantization support
- Batch processing capabilities

**Key Features**:
```python
# Simple one-shot extraction
from python.helpers.schematron_extractor import extract_from_html
result = extract_from_html(html, MyPydanticModel)

# Context manager (recommended)
with SchematronExtractor("inference-net/Schematron-3B") as extractor:
    result = extractor.extract(html, schema)
```

### 2. Usage Examples
**File**: `python/helpers/schematron_examples.py`

Contains 6 complete examples:
1. **Product Extraction** - E-commerce scraping
2. **News Article Extraction** - Content parsing
3. **Search Results** - Web-augmented RAG (shows 10x improvement!)
4. **Batch Processing** - Multiple pages efficiently
5. **Web Scraping Pipeline** - Full integration pattern
6. **Raw JSON Schema** - Without Pydantic

### 3. CLI Tool
**File**: `bin/schematron-extract`

Command-line interface for quick extractions:
```bash
# From file
schematron-extract -f page.html -s schema.json

# From URL
schematron-extract -u https://example.com -s schema.json

# With quantization (saves VRAM)
schematron-extract -f page.html -s schema.json --8bit

# Pipe HTML
curl -s https://example.com | schematron-extract --stdin -s schema.json
```

### 4. Test Suite
**File**: `tests/test_schematron_integration.py`

Comprehensive tests for:
- HTML cleaning
- Prompt construction
- Schema conversion
- Error handling
- Batch processing
- Context managers

Run with:
```bash
pytest tests/test_schematron_integration.py -v
```

### 5. Documentation
**Files**:
- `docs/SCHEMATRON_INTEGRATION.md` - Complete integration guide
- `docs/SCHEMATRON_SETUP_SUMMARY.md` - This file

---

## 🚀 Quick Start

### 1. Verify Installation

```bash
cd /mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents

# Check dependencies
python -c "from python.helpers.schematron_extractor import SchematronExtractor; print('✓ Ready')"
```

### 2. Basic Usage

```python
from python.helpers.schematron_extractor import extract_from_html
from pydantic import BaseModel

class Product(BaseModel):
    name: str
    price: float

html = """
<html>
<body>
    <h1>Widget Pro</h1>
    <p>Price: $99.99</p>
</body>
</html>
"""

# First run downloads model (~6GB)
product = extract_from_html(html, Product)
print(product)  # Product(name='Widget Pro', price=99.99)
```

### 3. Memory-Efficient Usage

```python
from python.helpers.schematron_extractor import SchematronExtractor

# Use 8-bit quantization (~5GB VRAM instead of ~8GB)
with SchematronExtractor(
    "inference-net/Schematron-3B",
    load_in_8bit=True
) as extractor:
    result = extractor.extract(html, schema)
```

---

## 📊 Your System Compatibility

| Component | Your Spec | Requirement | Status |
|-----------|-----------|-------------|--------|
| GPU | RTX 4090 (16GB) | 8GB+ | ✅ Excellent |
| VRAM | 16GB | 8GB (FP16) | ✅ Can run 3B + 8B |
| RAM | 94GB | 16GB | ✅ More than enough |
| PyTorch | 2.10.0+cu128 | 2.0+ | ✅ Compatible |
| Transformers | 5.1.0 | 4.30+ | ✅ Compatible |

**Recommendations for your system**:
- Use **FP16** (default) for best quality and speed
- Can also load **8B model** simultaneously if needed
- 4-bit quantization not necessary but available for concurrent workloads

---

## 🎯 Model Capabilities

### What Schematron Does
- Converts **HTML → Structured JSON** using a schema
- **128K context window** - handles long pages
- **Schema-conformant output** - always valid JSON
- Specialized for web scraping and data extraction

### Benchmarks (from paper)
| Metric | Schematron-3B | Schematron-8B | GPT-4.1 |
|--------|---------------|---------------|---------|
| HTML→JSON Quality | 4.41/5 | 4.64/5 | 4.74/5 |
| Web-Augmented RAG | 82.87% | 85.58% | N/A |
| Cost (relative) | 1x | 2x | Higher |

**Key Finding**: Adding Schematron + web search improves GPT-5 Nano accuracy from **8.54% to 82.87%** (nearly 10x improvement!)

---

## 🔧 Integration Patterns

### Pattern 1: One-shot Extraction
```python
from python.helpers.schematron_extractor import extract_from_html
result = extract_from_html(html, schema)
```

### Pattern 2: Reusable Extractor
```python
with SchematronExtractor("inference-net/Schematron-3B") as extractor:
    for html in html_pages:
        result = extractor.extract(html, schema)
```

### Pattern 3: Batch Processing
```python
with SchematronExtractor("inference-net/Schematron-3B") as extractor:
    results = extractor.extract_batch(html_pages, schema)
```

### Pattern 4: Web-Augmented RAG
```python
# Search → Extract → Augment LLM
search_results = search(query)
structured_facts = [extract_from_html(html, FactSchema) for html in search_results]
answer = llm.generate(prompt, context=structured_facts)
```

---

## 💾 Model Storage

### Default Location
Models are cached in HuggingFace's default cache:
- Linux: `~/.cache/huggingface/hub/`
- Custom: Set `HF_HOME` environment variable

### Pre-download
```python
from huggingface_hub import snapshot_download

# Download 3B model (~6GB)
snapshot_download(
    repo_id="inference-net/Schematron-3B",
    local_dir="./models/schematron-3b"
)
```

---

## 🧪 Testing

### Run Tests
```bash
# Unit tests (no model download)
pytest tests/test_schematron_integration.py -v

# Integration tests (requires GPU)
pytest tests/test_schematron_integration.py -v --run-integration
```

### Run Examples
```bash
# View examples
python python/helpers/schematron_examples.py

# Uncomment examples in __main__ to run them
```

---

## 📝 CLI Usage

### Basic Commands
```bash
# Make sure CLI is in PATH
export PATH="/mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents/bin:$PATH"

# Extract from HTML file
schematron-extract -f page.html -s schema.json

# Extract from URL
schematron-extract -u https://example.com -s '{"type":"object","properties":{"title":{"type":"string"}}}'

# Save output
schematron-extract -f page.html -s schema.json -o result.json

# Use 8-bit quantization
schematron-extract -f page.html -s schema.json --8bit
```

---

## 🔗 Integration with Fusion Swarms

The extractor is designed to integrate with your existing provider system:

```python
from python.helpers.schematron_extractor import get_schematron_provider_config

config = get_schematron_provider_config()
# {
#     "name": "schematron",
#     "model": "inference-net/Schematron-3B",
#     "task": "html_to_json_extraction",
#     "context_window": 131072,
#     ...
# }
```

Use in agent tools:
```python
# Define as a tool for agents
def extract_web_data(html: str, schema_description: str) -> dict:
    """Extract structured data from HTML using Schematron."""
    schema = generate_schema_from_description(schema_description)
    return extract_from_html(html, schema)
```

---

## ⚡ Performance Tips

1. **Use Temperature=0.0** - Deterministic output
2. **Clean HTML First** - Remove scripts/styles (done automatically)
3. **Quantize if Needed** - 8-bit saves VRAM with minimal quality loss
4. **Batch Process** - Load model once, process multiple pages
5. **Set Max Tokens** - Adjust based on expected output size

---

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| CUDA OOM | Use `--8bit` or `--4bit` flag |
| Slow first run | Normal - model compilation; subsequent runs faster |
| JSON parse error | Use `return_raw=True` to inspect output |
| Model download fails | Check `HF_HOME` permissions and disk space |
| Import error | Ensure virtual environment is activated |

---

## 📚 Next Steps

1. **Try the examples**: `python python/helpers/schematron_examples.py`
2. **Run tests**: `pytest tests/test_schematron_integration.py -v`
3. **Read the docs**: `docs/SCHEMATRON_INTEGRATION.md`
4. **Experiment**: Use CLI tool for quick tests
5. **Integrate**: Add extraction to your agents/tools

---

## 📖 References

- **Model**: https://huggingface.co/inference-net/Schematron-3B
- **8B Variant**: https://huggingface.co/inference-net/Schematron-8B
- **Base Model**: meta-llama/Llama-3.2-3B-Instruct
- **Paper**: Search "Schematron inference.net"

---

## ✅ Checklist

- [x] Core integration module created
- [x] HTML cleaning utilities
- [x] Pydantic schema support
- [x] Quantization support (4-bit/8-bit)
- [x] Context manager for cleanup
- [x] Batch processing
- [x] CLI tool
- [x] Usage examples
- [x] Test suite
- [x] Documentation
- [x] Verified with your system specs

**Status**: ✅ **Ready to use!**

---

*Integration completed. Start extracting structured data from HTML with Schematron-3B!*
