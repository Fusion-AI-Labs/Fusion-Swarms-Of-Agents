## image_generation — Text-to-Image and Image Editing

Generate, edit, and transform images using AI providers.

### Capabilities
- **text_to_image**: Generate images from text descriptions.
- **edit_image**: Modify existing images with text instructions.
- **create_variations**: Generate variations of an existing image.
- **style_transfer**: Apply artistic styles to images.
- **image_to_image**: Transform one image into another guided by a prompt.

### Providers
- `openai` — DALL-E models (best for photorealistic, creative)
- `stability` — Stable Diffusion (best for artistic, fine control)
- `local` — Local Ollama vision models (offline, fast, lower quality)

### Styles
`natural`, `vivid`, `anime`, `photorealistic`, `watercolor`, `oil_painting`, `pixel_art`, `sketch`

### Usage

#### Generate an image from text
```json
{
  "tool_name": "image_generation",
  "tool_args": {
    "action": "text_to_image",
    "prompt": "A futuristic city at sunset with flying cars",
    "style": "photorealistic",
    "provider": "openai",
    "resolution": "1024x1024"
  }
}
```

#### Edit an existing image
```json
{
  "tool_name": "image_generation",
  "tool_args": {
    "action": "edit_image",
    "image_path": "/path/to/image.png",
    "prompt": "Add a rainbow in the sky",
    "provider": "openai"
  }
}
```

#### Create variations
```json
{
  "tool_name": "image_generation",
  "tool_args": {
    "action": "create_variations",
    "image_path": "/path/to/image.png",
    "count": 3,
    "provider": "stability"
  }
}
```

#### Style transfer
```json
{
  "tool_name": "image_generation",
  "tool_args": {
    "action": "style_transfer",
    "image_path": "/path/to/photo.jpg",
    "style": "watercolor",
    "provider": "stability"
  }
}
```

### Resolution Presets
- `256x256` — thumbnail / preview
- `512x512` — standard
- `1024x1024` — high quality (default)
- `1024x1792` — portrait
- `1792x1024` — landscape

### Tips
- Be specific in prompts: include subject, setting, lighting, mood, composition.
- For edits, describe what to change, not the whole scene.
- Use `style` parameter to control artistic direction without lengthy prompt engineering.
- Generated images are saved to the working directory unless a path is specified.
