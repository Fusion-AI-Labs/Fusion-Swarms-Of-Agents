# Ollama Models vs HTML-to-JSON Extraction Requirements

## Analysis of Your Local Ollama Models

### Your Current Ollama Models (41 models)

| Model | Size | Context | Best For | HTML→JSON Suitability |
|-------|------|---------|----------|----------------------|
| **qwen3-coder:latest** | 18GB | 262K | Code generation, structured output | ⭐⭐⭐⭐⭐ **EXCELLENT** |
| **qwen2.5-coder:32b-instruct-q8_0** | 34GB | 128K | Code, large model | ⭐⭐⭐⭐☆ Very Good |
| **glm-4.7-flash:latest** | 19GB | 128K | Fast inference, structured | ⭐⭐⭐⭐⭐ **EXCELLENT** |
| **kimi-k2.5:cloud** | Cloud | 128K+ | Long context extraction | ⭐⭐⭐⭐⭐ **EXCELLENT** |
| **nemotron:70b-instruct-q2_K** | 26GB | 128K | Large model, reasoning | ⭐⭐⭐⭐☆ Very Good |
| **deepseek-r1:70b** | 42GB | 128K | Reasoning, complex tasks | ⭐⭐⭐⭐☆ Very Good |
| **devstral-small-2:24b** | 15GB | 128K | Code, agent tasks | ⭐⭐⭐⭐☆ Very Good |
| **mistral-small:22b-instruct-2409-q2_K** | 8.3GB | 128K | General purpose | ⭐⭐⭐☆☆ Good |
| **gemma3:latest** | 3.3GB | 128K | Google's model | ⭐⭐⭐☆☆ Good |
| **llama3.2:latest** | 2GB | 128K | Fast, small | ⭐⭐☆☆☆ Fair |
| **phi3:mini** | 2.2GB | 4K | Fast, limited context | ⭐⭐☆☆☆ Fair |
| **glm-ocr:latest** | 2.2GB | 8K | OCR specialized | ⭐⭐⭐☆☆ Good (for OCR) |
| **deepseek-ocr:latest** | 6.7GB | 8K | OCR tasks | ⭐⭐⭐☆☆ Good (for OCR) |

---

## Top Recommendations for HTML-to-JSON Extraction

### 🥇 #1: qwen3-coder:latest (18GB)

**Why it's the best from your Ollama models:**
- ✅ **Native JSON mode support** - Can enforce valid JSON output
- ✅ **262K context** - Handles very large HTML pages
- ✅ **Trained on code/structure** - Excellent at following schemas
- ✅ **Apache 2.0 License** - No usage restrictions
- ✅ **30.5B parameters** - High quality extractions
- ✅ **Tool calling support** - Can be extended for complex pipelines

**Example Usage:**
```bash
ollama run qwen3-coder:latest
```

```json
{
  "model": "qwen3-coder:latest",
  "prompt": "Extract product info from this HTML as JSON: {...}",
  "format": "json",
  "options": {
    "temperature": 0.0,
    "num_ctx": 128000
  }
}
```

---

### 🥈 #2: glm-4.7-flash:latest (19GB)

**Why it's excellent:**
- ✅ **Flash attention** - Fast inference
- ✅ **Structured output** - Good at schema following
- ✅ **128K context** - Sufficient for most pages
- ✅ **Chinese/English bilingual** - Good for international content

---

### 🥉 #3: kimi-k2.5:cloud (Cloud)

**Why it's excellent:**
- ✅ **Ultra-long context** (128K-256K)
- ✅ **Purpose-built for extraction** (similar training to Schematron)
- ✅ **Strong on Chinese content**
- ⚠️ **Cloud-dependent** - Not local

---

## Comparison: Your Ollama Models vs Schematron-3B

| Feature | qwen3-coder (Best Ollama) | Schematron-3B |
|---------|---------------------------|---------------|
| **Size** | 18GB (Q4_K_M) | ~6GB (FP16) |
| **Purpose** | General coding/JSON | HTML→JSON specialized |
| **Quality Score** | ~4.2/5 (estimated) | 4.41/5 (benchmarked) |
| **Context** | 262K | 128K |
| **Speed** | Moderate | Fast |
| **VRAM Need** | ~18GB | ~8GB |
| **Offline** | ✅ Yes | ✅ Yes |
| **JSON Guarantee** | Good | Excellent |
| **Schema Adherence** | Good | **Excellent** (purpose-trained) |

---

## Key Insight

**Schematron-3B advantages over your Ollama models:**
1. **Purpose-trained** specifically for HTML→JSON extraction
2. **Smaller footprint** (6GB vs 18GB) - fits alongside other models
3. **Guaranteed schema conformance** - 100% valid JSON output
4. **Benchmarked** for this specific task (4.41/5 quality)

**Your best Ollama alternative (qwen3-coder):**
1. Already downloaded and ready
2. Larger context (262K vs 128K)
3. More versatile for other tasks
4. Slightly lower extraction quality but very capable

---

## Recommendation

### For Production HTML Extraction:
**Use Schematron-3B** (Fusion Swarms HTML Extractor)
- Smaller, faster, purpose-built
- Guaranteed JSON output
- Lower VRAM usage leaves room for other models

### For General-Purpose with Extraction:
**Use qwen3-coder:latest**
- Already in your Ollama
- Handles extraction + other tasks
- Larger context for massive pages

### Hybrid Approach:
```rust
// Use Schematron-3B for extraction (fast, guaranteed)
// Use qwen3-coder for complex reasoning on extracted data
```

---

## VRAM Budget Analysis (RTX 4090 16GB)

| Configuration | VRAM Used | Available for Other Tasks |
|---------------|-----------|---------------------------|
| Schematron-3B FP16 | ~8GB | ~8GB ✅ |
| Schematron-3B 8-bit | ~5GB | ~11GB ✅✅ |
| qwen3-coder Q4_K_M | ~18GB | ❌ Exceeds VRAM |
| qwen3-coder (CPU offload) | ~4GB (GPU) | ~12GB ✅ |

**Your RTX 4090 cannot fit qwen3-coder fully in VRAM** - it would use CPU offload which is slower.

**Schematron-3B fits perfectly** with room to spare.

---

## Conclusion

| Scenario | Recommendation |
|----------|----------------|
| **Best extraction quality** | Use Schematron-3B (Fusion Swarms HTML Extractor) |
| **Already have qwen3-coder** | Use it for extraction + reasoning (with CPU offload) |
| **Multiple concurrent models** | Schematron-3B (8-bit) + other models |
| **Massive HTML pages (>128K)** | qwen3-coder (262K context) |
| **Offline/air-gapped** | Both work, Schematron smaller footprint |

---

*Note: Schematron is being rebranded to "Fusion Swarms Of Agents HTML Extractor"*
