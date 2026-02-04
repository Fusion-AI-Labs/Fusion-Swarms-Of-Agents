## vision_load — Load Images for Vision Analysis

Load images into context for visual understanding, OCR, diagram analysis, and image-based Q&A.

### Usage

#### Load a single image
```json
{
  "tool_name": "vision_load",
  "tool_args": {
    "image_path": "/path/to/image.png"
  }
}
```

#### Load multiple images
```json
{
  "tool_name": "vision_load",
  "tool_args": {
    "image_paths": [
      "/path/to/screenshot1.png",
      "/path/to/diagram.jpg",
      "/path/to/chart.png"
    ]
  }
}
```

#### Load from URL
```json
{
  "tool_name": "vision_load",
  "tool_args": {
    "url": "https://example.com/image.png"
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
