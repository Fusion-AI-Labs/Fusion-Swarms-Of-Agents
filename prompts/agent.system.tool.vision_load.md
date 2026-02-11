## vision_load — Load Images for Vision Analysis

Load images into context for visual understanding, OCR, diagram analysis, and image-based Q&A.

**Vision Model: Qwen3-VL (Alibaba)**
- Superior visual understanding compared to GPT-4V on many benchmarks
- Native high-resolution support (up to 1.8M pixels)
- Specialized for UI/code generation from screenshots
- Available models via Ollama: `qwen3-vl:4b`, `qwen3-vl:8b`, `qwen3-vl:235b-instruct-cloud`

### Usage

#### Load a single image
```json
{
  "tool_name": "vision_load",
  "tool_args": {
    "paths": ["/path/to/image.png"]
  }
}
```

#### Load multiple images
```json
{
  "tool_name": "vision_load",
  "tool_args": {
    "paths": [
      "/path/to/screenshot1.png",
      "/path/to/diagram.jpg",
      "/path/to/chart.png"
    ]
  }
}
```

### Behavior
- Images are automatically compressed if they exceed the model's size limits.
- Supported formats: PNG, JPG, JPEG, GIF, BMP, WebP, SVG (rasterized).
- Multiple images can be loaded in a single call for comparison or multi-image analysis.
- After loading, describe what you need analyzed — the image is now in your context.

### When to Use
- Reading text from screenshots or photos (OCR).
- Analyzing charts, graphs, or diagrams.
- Understanding UI mockups or wireframes.
- Comparing visual differences between images.
- Extracting data from tables in image form.
- Describing or captioning photos.
- Converting screenshots to HTML/CSS/JS code (with Qwen3-VL).

### Qwen3-VL Specific Use Cases
| Task | How to Use |
|------|------------|
| Screenshot → Code | Load image, then ask "Generate HTML/CSS to replicate this design" |
| Design Comparison | Load two images, ask "Compare these designs and list differences" |
| Component Extraction | Load image, ask "Extract all UI components with CSS properties" |
| Visual Analysis | Load image, ask "Describe the layout, colors, and typography" |
