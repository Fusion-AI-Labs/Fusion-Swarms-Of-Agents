"""
Image Generation Engine — IMG-001 through IMG-008.

Provider-agnostic image generation supporting text→image, editing,
variations, style transfer, resolution control, batch generation,
image→image transforms, and generation history.
"""

import asyncio
import base64
import io
import json
import logging
import os
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionImageGen")


@dataclass
class ImageGenConfig:
    """Configuration for image generation."""
    prompt: str = ""
    negative_prompt: str = ""
    model: str = ""  # Provider-specific model name
    provider: str = ""  # "openai", "stability", "ollama", "local"
    width: int = 1024
    height: int = 1024
    quality: str = "standard"  # "standard", "hd"
    style: str = "natural"  # "natural", "vivid", "anime", "photorealistic"
    n: int = 1  # Number of images
    seed: Optional[int] = None
    guidance_scale: float = 7.5
    steps: int = 30
    mask: Optional[str] = None  # Base64 mask for editing
    init_image: Optional[str] = None  # Base64 source image for img2img/editing


@dataclass
class GeneratedImage:
    """A generated image result."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:12])
    data: str = ""  # Base64-encoded image data
    url: Optional[str] = None  # URL if hosted
    format: str = "png"
    width: int = 0
    height: int = 0
    prompt: str = ""
    model: str = ""
    provider: str = ""
    style: str = ""
    cost_estimate: float = 0.0
    latency_ms: float = 0.0
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)


class ImageGenerationEngine:
    """
    Provider-agnostic image generation engine.

    Supports OpenAI (DALL-E, GPT-Image), Stability AI, local
    Stable Diffusion/Flux via Ollama, and other backends.
    """

    def __init__(self):
        self._history: List[GeneratedImage] = []
        self._max_history = 1000
        self._provider_manager = None

    def _get_pm(self):
        if self._provider_manager is None:
            try:
                from python.providers.failover import get_provider_manager
                self._provider_manager = get_provider_manager()
            except Exception:
                pass
        return self._provider_manager

    # --- IMG-001: Text → Image ---

    async def text_to_image(self, config: ImageGenConfig) -> List[GeneratedImage]:
        """Generate images from text prompt."""
        provider = config.provider or self._detect_provider(config.model)

        if provider == "openai":
            return await self._openai_generate(config)
        elif provider == "stability":
            return await self._stability_generate(config)
        elif provider in ("local", "ollama"):
            return await self._local_generate(config)
        else:
            return await self._openai_generate(config)

    # --- IMG-002: Image Editing ---

    async def edit_image(self, config: ImageGenConfig) -> List[GeneratedImage]:
        """Edit an image with prompt and optional mask."""
        if not config.init_image:
            raise ValueError("init_image required for editing")
        provider = config.provider or "openai"

        if provider == "openai":
            return await self._openai_edit(config)
        else:
            return await self._openai_edit(config)

    # --- IMG-003: Image Variations ---

    async def create_variations(self, config: ImageGenConfig) -> List[GeneratedImage]:
        """Generate variations of an existing image."""
        if not config.init_image:
            raise ValueError("init_image required for variations")
        config.prompt = config.prompt or "Generate a variation of this image"
        return await self.text_to_image(config)

    # --- IMG-004: Style Transfer ---

    STYLE_PROMPTS = {
        "natural": "",
        "vivid": "vibrant, colorful, high contrast, dramatic lighting",
        "anime": "anime style, cel shaded, manga illustration",
        "photorealistic": "photorealistic, ultra high detail, DSLR photography, 8K",
        "watercolor": "watercolor painting style, soft edges, artistic",
        "oil_painting": "oil painting on canvas, textured brushstrokes",
        "pixel_art": "pixel art style, retro gaming aesthetic",
        "sketch": "pencil sketch, hand drawn, charcoal drawing",
    }

    async def style_transfer(self, config: ImageGenConfig) -> List[GeneratedImage]:
        """Apply a style preset to the generation."""
        style_suffix = self.STYLE_PROMPTS.get(config.style, "")
        if style_suffix:
            config.prompt = f"{config.prompt}, {style_suffix}"
        return await self.text_to_image(config)

    # --- IMG-005: Resolution Control ---

    PRESET_SIZES = {
        "square_sm": (512, 512),
        "square": (1024, 1024),
        "square_lg": (2048, 2048),
        "landscape": (1792, 1024),
        "portrait": (1024, 1792),
        "wide": (1920, 1080),
        "banner": (2560, 640),
    }

    def set_resolution_preset(self, config: ImageGenConfig, preset: str) -> ImageGenConfig:
        """Apply a resolution preset to the config."""
        if preset in self.PRESET_SIZES:
            config.width, config.height = self.PRESET_SIZES[preset]
        return config

    # --- IMG-006: Batch Generation ---

    async def batch_generate(self, configs: List[ImageGenConfig], concurrency: int = 3) -> List[List[GeneratedImage]]:
        """Generate multiple images in parallel."""
        sem = asyncio.Semaphore(concurrency)

        async def gen_one(cfg: ImageGenConfig) -> List[GeneratedImage]:
            async with sem:
                return await self.text_to_image(cfg)

        tasks = [gen_one(c) for c in configs]
        return await asyncio.gather(*tasks, return_exceptions=False)

    # --- IMG-007: Image → Image ---

    async def image_to_image(self, config: ImageGenConfig) -> List[GeneratedImage]:
        """Transform an existing image using vision+generation pipeline."""
        if not config.init_image:
            raise ValueError("init_image required for img2img")

        # Use vision model to describe the image, then generate
        pm = self._get_pm()
        if pm and not config.prompt:
            from python.providers.base import ContentPart, GenerationConfig, UnifiedMessage
            msgs = [UnifiedMessage(
                role="user",
                content=[
                    ContentPart(type="text", data="Describe this image in detail for image generation."),
                    ContentPart(type="image_base64", data=config.init_image, mime_type="image/png"),
                ],
            )]
            cfg = GenerationConfig(max_tokens=200, temperature=0.3)
            try:
                resp = await pm.generate(msgs, cfg)
                config.prompt = resp.text
            except Exception:
                pass

        return await self.text_to_image(config)

    # --- IMG-008: Generation History ---

    def get_history(self, limit: int = 50) -> List[Dict]:
        return [
            {
                "id": img.id, "prompt": img.prompt, "model": img.model,
                "provider": img.provider, "style": img.style,
                "width": img.width, "height": img.height,
                "cost": img.cost_estimate, "created_at": img.created_at,
            }
            for img in self._history[-limit:]
        ]

    def get_image(self, image_id: str) -> Optional[GeneratedImage]:
        for img in self._history:
            if img.id == image_id:
                return img
        return None

    def _record(self, images: List[GeneratedImage]):
        self._history.extend(images)
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history:]

    # --- Provider Implementations ---

    async def _openai_generate(self, config: ImageGenConfig) -> List[GeneratedImage]:
        """Generate via OpenAI DALL-E / GPT-Image API."""
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))
            start = time.time()

            model = config.model or "gpt-image-1"
            kwargs: Dict[str, Any] = {
                "model": model,
                "prompt": config.prompt,
                "n": config.n,
                "size": f"{config.width}x{config.height}",
            }
            if config.quality:
                kwargs["quality"] = config.quality
            if config.style and config.style in ("natural", "vivid"):
                kwargs["style"] = config.style

            resp = await client.images.generate(**kwargs)
            latency = (time.time() - start) * 1000

            results = []
            for item in resp.data:
                img = GeneratedImage(
                    data=item.b64_json or "",
                    url=getattr(item, "url", None),
                    width=config.width, height=config.height,
                    prompt=config.prompt, model=model,
                    provider="openai", style=config.style,
                    latency_ms=latency,
                )
                results.append(img)
            self._record(results)
            return results
        except Exception as e:
            logger.error(f"OpenAI image generation failed: {e}")
            raise

    async def _openai_edit(self, config: ImageGenConfig) -> List[GeneratedImage]:
        """Edit via OpenAI images API."""
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))
            start = time.time()

            image_bytes = base64.b64decode(config.init_image)
            kwargs: Dict[str, Any] = {
                "model": config.model or "gpt-image-1",
                "prompt": config.prompt,
                "image": image_bytes,
                "n": config.n,
                "size": f"{config.width}x{config.height}",
            }
            if config.mask:
                kwargs["mask"] = base64.b64decode(config.mask)

            resp = await client.images.edit(**kwargs)
            latency = (time.time() - start) * 1000

            results = []
            for item in resp.data:
                img = GeneratedImage(
                    data=item.b64_json or "",
                    url=getattr(item, "url", None),
                    width=config.width, height=config.height,
                    prompt=config.prompt, model=config.model or "gpt-image-1",
                    provider="openai", style=config.style, latency_ms=latency,
                )
                results.append(img)
            self._record(results)
            return results
        except Exception as e:
            logger.error(f"OpenAI image edit failed: {e}")
            raise

    async def _stability_generate(self, config: ImageGenConfig) -> List[GeneratedImage]:
        """Generate via Stability AI API."""
        try:
            import aiohttp
            api_key = os.environ.get("STABILITY_API_KEY", "")
            start = time.time()

            payload = {
                "text_prompts": [{"text": config.prompt, "weight": 1.0}],
                "cfg_scale": config.guidance_scale,
                "width": config.width,
                "height": config.height,
                "steps": config.steps,
                "samples": config.n,
            }
            if config.negative_prompt:
                payload["text_prompts"].append({"text": config.negative_prompt, "weight": -1.0})
            if config.seed is not None:
                payload["seed"] = config.seed

            engine = config.model or "stable-diffusion-xl-1024-v1-0"
            url = f"https://api.stability.ai/v1/generation/{engine}/text-to-image"

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    json=payload,
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                ) as resp:
                    data = await resp.json()

            latency = (time.time() - start) * 1000
            results = []
            for artifact in data.get("artifacts", []):
                img = GeneratedImage(
                    data=artifact.get("base64", ""),
                    width=config.width, height=config.height,
                    prompt=config.prompt, model=engine,
                    provider="stability", style=config.style,
                    latency_ms=latency,
                )
                results.append(img)
            self._record(results)
            return results
        except ImportError:
            raise ImportError("aiohttp required for Stability AI")
        except Exception as e:
            logger.error(f"Stability AI generation failed: {e}")
            raise

    async def _local_generate(self, config: ImageGenConfig) -> List[GeneratedImage]:
        """Generate via local Stable Diffusion / Flux (placeholder for ComfyUI/A1111 API)."""
        logger.warning("Local image generation not yet configured — returning placeholder")
        return [GeneratedImage(
            prompt=config.prompt,
            provider="local",
            model=config.model or "local",
            width=config.width,
            height=config.height,
            metadata={"status": "local_backend_not_configured"},
        )]

    def _detect_provider(self, model: str) -> str:
        model_lower = (model or "").lower()
        if any(k in model_lower for k in ("dall-e", "gpt-image")):
            return "openai"
        if any(k in model_lower for k in ("stable-diffusion", "sdxl", "sd3")):
            return "stability"
        if any(k in model_lower for k in ("flux", "sd", "comfy")):
            return "local"
        if os.environ.get("OPENAI_API_KEY"):
            return "openai"
        return "local"


# Singleton
_engine: Optional[ImageGenerationEngine] = None


def get_image_engine() -> ImageGenerationEngine:
    global _engine
    if _engine is None:
        _engine = ImageGenerationEngine()
    return _engine
