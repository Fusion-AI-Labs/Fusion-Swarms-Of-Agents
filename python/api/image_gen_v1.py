"""
Image Generation API V1 — REST endpoints at /images/v1/*.
"""

import logging
from typing import Any

logger = logging.getLogger("FusionAPI.ImageGen")


def register_image_gen_routes(app: Any):
    """Register image generation REST API routes."""
    from flask import jsonify, request

    @app.route("/images/v1/generate", methods=["POST"])
    async def image_generate():
        """Generate images from text prompt."""
        data = request.get_json(force=True)
        from python.tools.image_generation import ImageGenConfig, get_image_engine
        engine = get_image_engine()
        config = ImageGenConfig(
            prompt=data.get("prompt", ""),
            negative_prompt=data.get("negative_prompt", ""),
            model=data.get("model", ""),
            provider=data.get("provider", ""),
            width=data.get("width", 1024),
            height=data.get("height", 1024),
            quality=data.get("quality", "standard"),
            style=data.get("style", "natural"),
            n=data.get("n", 1),
            seed=data.get("seed"),
        )
        images = await engine.text_to_image(config)
        return jsonify({
            "images": [
                {"id": img.id, "url": img.url, "prompt": img.prompt,
                 "width": img.width, "height": img.height,
                 "provider": img.provider, "model": img.model,
                 "has_data": bool(img.data)}
                for img in images
            ]
        })

    @app.route("/images/v1/history", methods=["GET"])
    def image_history():
        from python.tools.image_generation import get_image_engine
        engine = get_image_engine()
        limit = request.args.get("limit", 50, type=int)
        return jsonify({"history": engine.get_history(limit)})

    @app.route("/images/v1/styles", methods=["GET"])
    def image_styles():
        from python.tools.image_generation import ImageGenerationEngine
        return jsonify({"styles": list(ImageGenerationEngine.STYLE_PROMPTS.keys())})

    @app.route("/images/v1/sizes", methods=["GET"])
    def image_sizes():
        from python.tools.image_generation import ImageGenerationEngine
        return jsonify({"presets": {
            k: {"width": v[0], "height": v[1]}
            for k, v in ImageGenerationEngine.PRESET_SIZES.items()
        }})

    logger.info("Image Generation V1 routes registered")
