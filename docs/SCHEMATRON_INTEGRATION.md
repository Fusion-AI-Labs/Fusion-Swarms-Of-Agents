# Schematron-3B Integration Guide

Complete guide for integrating Inference.net's Schematron-3B/8B models into Fusion Swarms for HTML-to-JSON extraction.

## Overview

**Schematron** is a specialized model series for converting HTML into structured JSON that conforms to a provided schema. It's particularly useful for:

- Web scraping and data extraction
- Converting web pages to structured records
- Web-augmented RAG (Retrieval-Augmented Generation)
- Data ingestion pipelines

### Model Variants

| Model | Size | Context | Best For |
|-------|------|---------|----------|
| Schematron-3B | 3B params | 128K tokens | **Recommended default** - best cost/quality ratio |
| Schematron-8B | 8B params | 128K tokens | Harder/longer pages, marginal quality improvement (~2x cost) |

## System Requirements

### Minimum Requirements
- **GPU**: NVIDIA GPU with 8GB+ VRAM (for 3B model)
- **RAM**: 16GB system RAM
- **Storage**: ~6GB for 3B model, ~16GB for 8B model
- **OS**: Linux (tested on Arch Linux)

### Recommended (Your System)
- ✅ **GPU**: NVIDIA RTX 4090 Laptop (16GB VRAM) - **Excellent**
- ✅ **RAM**: 94GB - **More than sufficient**
- ✅ **CPU**: Intel i9-14900HX - **Excellent**

### Model VRAM Requirements

| Configuration | VRAM Required | Speed |
|---------------|---------------|-------|
| FP16 (default) | ~8GB | Fast |
| 8-bit quantized | ~5GB | Fast |
| 4-bit quantized | ~3.5GB | Moderate |

## Installation

### Step 1: Install Dependencies

```bash
# Activate your virtual environment
cd /mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents
source .venv/bin/activate  # or .venv_new/bin/activate

# Install required packages
pip install transformers torch huggingface-hub lxml pydantic

# Optional: For 4-bit/8-bit quantization (saves VRAM)
pip install bitsandbytes accelerate

# Optional: For monitoring GPU usage
pip install intel-gpu-tools  # If using Intel GPU
```

### Step 2: Verify Installation

```bash
python -c "import torch; print(f'PyTorch: {torch.__version__}'); print(f'CUDA: {torch.cuda.is_available()}')"
python -c "from python.helpers.schematron_extractor import SchematronExtractor; print('✓ Schematron extractor imported')"
```

### Step 3: Download Model (First Run)

The model will download automatically on first use, or you can pre-download:

```python
from huggingface_hub import snapshot_download

# Download 3B model (~6GB)
snapshot_download(repo_id="inference-net/Schematron-3B", local_dir="./models/schematron-3b")

# Or download 8B model (~16GB)
snapshot_download(repo_id="inference-net/Schematron-8B", local_dir="./models/schematron-8b")
```

## Quick Start

### Basic Usage

```python
from python.helpers.schematron_extractor import extract_from_html
from pydantic import BaseModel

# Define your schema
class Product(BaseModel):
    name: str
    price: float
    description: str | None = None

# Extract from HTML
html = """
<html>
<body>
    <h1>Super Widget</h1>
    <p>Price: $29.99</p>
    <p>The best widget ever made.</p>
</body>
</html>
"""

product = extract_from_html(html, Product)
print(product)  # Product(name='Super Widget', price=29.99, description='The best widget ever made.')
```

### Advanced Usage with Context Manager

```python
from python.helpers.schematron_extractor import SchematronExtractor
from pydantic import BaseModel

class Article(BaseModel):
    title: str
    author: str
    content: str

# Using context manager for automatic cleanup
with SchematronExtractor("inference-net/Schematron-3B") as extractor:
    article = extractor.extract(html_content, Article)
    print(article.title)
```

### Memory-Efficient Usage (8-bit/4-bit)

```python
# For limited VRAM - use 8-bit quantization
with SchematronExtractor(
    "inference-net/Schematron-3B",
    load_in_8bit=True
) as extractor:
    result = extractor.extract(html, schema)

# For very limited VRAM - use 4-bit quantization
with SchematronExtractor(
    "inference-net/Schematron-3B", 
    load_in_4bit=True
) as extractor:
    result = extractor.extract(html, schema)
```

## Integration Patterns

### Pattern 1: Web Scraping Pipeline

```python
from python.helpers.schematron_extractor import SchematronExtractor
import requests

class WebScraper:
    def __init__(self):
        self.extractor = SchematronExtractor("inference-net/Schematron-3B")
        self.extractor.load()
    
    def scrape(self, url: str, schema: type):
        response = requests.get(url)
        return self.extractor.extract(response.text, schema)
    
    def close(self):
        self.extractor.unload()

# Usage
scraper = WebScraper()
try:
    product = scraper.scrape("https://example.com/product", Product)
finally:
    scraper.close()
```

### Pattern 2: Batch Processing

```python
with SchematronExtractor("inference-net/Schematron-3B") as extractor:
    html_pages = [page1, page2, page3, ...]
    results = extractor.extract_batch(
        html_items=html_pages,
        schema=Product,
        batch_size=5
    )
```

### Pattern 3: Web-Augmented RAG

```python
from python.helpers.schematron_extractor import extract_from_html

def augment_with_web_search(query: str, search_results: list):
    """
    Enhance RAG with structured web extraction.
    
    Test Results from Schematron paper:
    - GPT-5 Nano alone: 8.54% accuracy
    - GPT-5 Nano + Schematron + web search: 82.87% accuracy
    - Nearly 10x improvement!
    """
    class WebFact(BaseModel):
        facts: list[str]
        sources: list[str]
        confidence: str
    
    all_facts = []
    for result_html in search_results:
        facts = extract_from_html(result_html, WebFact)
        all_facts.extend(facts.facts)
    
    return all_facts
```

## Best Practices

### 1. HTML Preprocessing

Always clean HTML before extraction:

```python
from python.helpers.schematron_extractor import HTMLCleaner

cleaner = HTMLCleaner()
clean_html = cleaner.clean(raw_html)

# The extractor does this automatically when clean_html=True
result = extractor.extract(html, schema, clean_html=True)
```

### 2. Schema Design

- Be explicit in field descriptions
- Use Optional fields for uncertain data
- Provide examples in descriptions

```python
from pydantic import BaseModel, Field

class Product(BaseModel):
    name: str = Field(description="Product title/name as shown on page")
    price: float = Field(description="Current price in USD (numbers only)")
    original_price: float | None = Field(
        None, 
        description="Original price if item is on sale"
    )
```

### 3. Temperature and Sampling

- **Always use temperature=0.0** for deterministic extraction
- **Always use do_sample=False** unless you need variation

```python
result = extractor.extract(
    html=html,
    schema=schema,
    temperature=0.0,      # Deterministic
    do_sample=False,      # No randomness
    max_new_tokens=8192   # Adjust based on expected output size
)
```

### 4. Error Handling

```python
try:
    result = extractor.extract(html, schema)
except ValueError as e:
    # JSON parsing failed
    print(f"Extraction failed: {e}")
except RuntimeError as e:
    # Model not loaded or other runtime error
    print(f"Runtime error: {e}")
```

### 5. VRAM Management

```python
# Option 1: Use context manager (automatic cleanup)
with SchematronExtractor("inference-net/Schematron-3B") as extractor:
    result = extractor.extract(html, schema)
# Model automatically unloaded here

# Option 2: Manual management
extractor = SchematronExtractor("inference-net/Schematron-3B")
extractor.load()
try:
    result = extractor.extract(html, schema)
finally:
    extractor.unload()  # Explicit cleanup
```

## Configuration Options

### Device Selection

```python
# Auto-detect (default: CUDA if available, else CPU)
extractor = SchematronExtractor("inference-net/Schematron-3B")

# Force CPU
extractor = SchematronExtractor("inference-net/Schematron-3B", device="cpu")

# Specific GPU
extractor = SchematronExtractor("inference-net/Schematron-3B", device="cuda:0")
```

### Memory Management

```python
# Limit memory per GPU
extractor = SchematronExtractor(
    "inference-net/Schematron-3B",
    max_memory={"cuda:0": "14GiB", "cpu": "50GiB"}
)

# 8-bit quantization (saves ~50% VRAM)
extractor = SchematronExtractor(
    "inference-net/Schematron-3B",
    load_in_8bit=True
)

# 4-bit quantization (saves ~75% VRAM)
extractor = SchematronExtractor(
    "inference-net/Schematron-3B",
    load_in_4bit=True
)
```

## Performance Benchmarks

Based on the Schematron paper and community reports:

| Task | Schematron-3B | Schematron-8B | GPT-4.1 |
|------|---------------|---------------|---------|
| HTML-to-JSON Quality | 4.41/5 | 4.64/5 | 4.74/5 |
| Web-Augmented SimpleQA | 82.87% | 85.58% | N/A |
| Inference Speed | Fast | Moderate | API-limited |
| Cost (vs Schematron-3B) | 1x | 2x | Higher |

## Troubleshooting

### Issue: CUDA Out of Memory

```python
# Solution 1: Use 8-bit quantization
extractor = SchematronExtractor(
    "inference-net/Schematron-3B",
    load_in_8bit=True
)

# Solution 2: Use 4-bit quantization
extractor = SchematronExtractor(
    "inference-net/Schematron-3B",
    load_in_4bit=True
)

# Solution 3: Reduce max_new_tokens
result = extractor.extract(html, schema, max_new_tokens=2048)
```

### Issue: Model Download Stuck

```bash
# Set HuggingFace cache directory
export HF_HOME=/mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents/cache/huggingface

# Or in Python
import os
os.environ["HF_HOME"] = "/mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents/cache/huggingface"
```

### Issue: Slow First Inference

The first inference includes model compilation. Subsequent calls will be faster.

```python
# Warm up the model
dummy_html = "<html><body><h1>Test</h1></body></html>"
dummy_schema = {"type": "object", "properties": {"title": {"type": "string"}}}

extractor.extract(dummy_html, dummy_schema)  # First call is slow
extractor.extract(dummy_html, dummy_schema)  # Second call is fast
```

### Issue: JSON Parsing Errors

```python
# Get raw output for debugging
raw = extractor.extract(html, schema, return_raw=True)
print(raw)  # Inspect the raw model output

# Try extracting JSON from markdown code blocks
import re
json_match = re.search(r'```json\s*([\s\S]*?)\s*```', raw)
if json_match:
    parsed = json.loads(json_match.group(1))
```

## Testing

Run the test suite:

```bash
# Basic tests (no model download)
pytest tests/test_schematron_integration.py -v

# Integration tests (requires GPU and model download)
pytest tests/test_schematron_integration.py -v --run-integration
```

## Examples

See `python/helpers/schematron_examples.py` for complete working examples:

1. **Product Extraction** - E-commerce scraping
2. **News Articles** - Content extraction
3. **Search Results** - Web-augmented RAG
4. **Batch Processing** - Multiple pages
5. **Web Scraping Pipeline** - Full integration

Run examples:

```bash
cd /mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents
python python/helpers/schematron_examples.py
```

## References

- **Model Page**: https://huggingface.co/inference-net/Schematron-3B
- **Paper/Blog**: Search for "Schematron inference.net announcement"
- **Base Model**: meta-llama/Llama-3.2-3B-Instruct
- **License**: See model page for specific license terms

## Support

For issues with:
- **Model behavior**: Open issue at https://huggingface.co/inference-net/Schematron-3B/discussions
- **Integration code**: Check Fusion Swarms documentation
- **Performance**: Ensure GPU drivers are up to date (`nvidia-smi`)

## Files Added

```
python/helpers/schematron_extractor.py   # Main integration module
python/helpers/schematron_examples.py    # Usage examples
tests/test_schematron_integration.py     # Test suite
docs/SCHEMATRON_INTEGRATION.md           # This guide
```

---

**Note**: Schematron-3B is optimized for schema-guided HTML extraction. For general text generation tasks, use other models like Llama-3 or GPT-4.
