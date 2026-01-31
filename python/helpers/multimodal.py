"""
Multi-Modal Fusion — MM-001 through MM-008.

Unified multi-modal message building, normalization, cost estimation,
capability mapping, and fallback chains for any provider.
"""

import base64
import io
import logging
import math
import mimetypes
import os
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("FusionMultiModal")

from python.providers.base import ContentPart, Modality, UnifiedMessage


# --- Image processing helpers ---

def _get_image_dimensions(data: bytes) -> Tuple[int, int]:
    """Extract image dimensions from raw bytes (PNG/JPEG header parsing)."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        # PNG
        w = int.from_bytes(data[16:20], "big")
        h = int.from_bytes(data[20:24], "big")
        return w, h
    if data[:2] == b"\xff\xd8":
        # JPEG — scan for SOF marker
        i = 2
        while i < len(data) - 8:
            if data[i] != 0xFF:
                break
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                h = int.from_bytes(data[i + 5:i + 7], "big")
                w = int.from_bytes(data[i + 7:i + 9], "big")
                return w, h
            length = int.from_bytes(data[i + 2:i + 4], "big")
            i += 2 + length
    return 0, 0


# --- MM-001: Unified Input Builder ---

class MultiModalBuilder:
    """
    Build multi-modal messages for any provider.

    Constructs ContentPart lists from text, images, audio, and video
    in a provider-agnostic way.
    """

    def __init__(self):
        self._parts: List[ContentPart] = []
        self._role: str = "user"

    def set_role(self, role: str) -> "MultiModalBuilder":
        self._role = role
        return self

    def add_text(self, text: str) -> "MultiModalBuilder":
        self._parts.append(ContentPart(type="text", data=text))
        return self

    def add_image_url(self, url: str, detail: str = "auto") -> "MultiModalBuilder":
        self._parts.append(ContentPart(type="image_url", data=url, detail=detail))
        return self

    def add_image_base64(self, data: str, mime_type: str = "image/png", detail: str = "auto") -> "MultiModalBuilder":
        self._parts.append(ContentPart(type="image_base64", data=data, mime_type=mime_type, detail=detail))
        return self

    def add_image_file(self, path: str, detail: str = "auto") -> "MultiModalBuilder":
        """Load an image from a file path."""
        mime = mimetypes.guess_type(path)[0] or "image/png"
        with open(path, "rb") as f:
            raw = f.read()
        # MM-002: Auto-normalize
        raw, mime = ImageNormalizer.normalize(raw, mime)
        encoded = base64.b64encode(raw).decode("utf-8")
        self._parts.append(ContentPart(type="image_base64", data=encoded, mime_type=mime, detail=detail))
        return self

    def add_audio(self, data: str, mime_type: str = "audio/wav") -> "MultiModalBuilder":
        self._parts.append(ContentPart(type="audio", data=data, mime_type=mime_type))
        return self

    def add_audio_file(self, path: str) -> "MultiModalBuilder":
        """Load audio from a file path."""
        mime = mimetypes.guess_type(path)[0] or "audio/wav"
        with open(path, "rb") as f:
            raw = f.read()
        raw, mime = AudioNormalizer.normalize(raw, mime)
        encoded = base64.b64encode(raw).decode("utf-8")
        self._parts.append(ContentPart(type="audio", data=encoded, mime_type=mime))
        return self

    def add_video_frames(self, path: str, max_frames: int = 8) -> "MultiModalBuilder":
        """Extract key frames from video and add as images (MM-004)."""
        frames = VideoFrameExtractor.extract(path, max_frames)
        for frame_b64, mime in frames:
            self._parts.append(ContentPart(type="image_base64", data=frame_b64, mime_type=mime))
        return self

    def build(self) -> UnifiedMessage:
        """Build the final UnifiedMessage."""
        return UnifiedMessage(role=self._role, content=list(self._parts))

    def build_parts(self) -> List[ContentPart]:
        return list(self._parts)

    def clear(self) -> "MultiModalBuilder":
        self._parts.clear()
        return self


# --- MM-002: Image Input Normalization ---

class ImageNormalizer:
    """Auto-resize, compress, and encode images to provider requirements."""

    MAX_PIXELS = 768_000  # ~1024x768
    MAX_BYTES = 20 * 1024 * 1024  # 20MB
    QUALITY = 85

    @staticmethod
    def normalize(data: bytes, mime_type: str = "image/png", max_pixels: int = None) -> Tuple[bytes, str]:
        """Normalize an image: resize if too large, compress, ensure valid format."""
        max_px = max_pixels or ImageNormalizer.MAX_PIXELS
        try:
            from PIL import Image
            img = Image.open(io.BytesIO(data))
            w, h = img.size
            if w * h > max_px:
                scale = math.sqrt(max_px / (w * h))
                new_w, new_h = int(w * scale), int(h * scale)
                img = img.resize((new_w, new_h), Image.LANCZOS)
            if img.mode == "RGBA" and mime_type == "image/jpeg":
                img = img.convert("RGB")
            buf = io.BytesIO()
            fmt = "PNG" if "png" in mime_type else "JPEG"
            img.save(buf, format=fmt, quality=ImageNormalizer.QUALITY)
            return buf.getvalue(), f"image/{fmt.lower()}"
        except ImportError:
            return data, mime_type


# --- MM-003: Audio Input Normalization ---

class AudioNormalizer:
    """Convert audio formats to provider-required format."""

    @staticmethod
    def normalize(data: bytes, mime_type: str = "audio/wav", target_format: str = "wav") -> Tuple[bytes, str]:
        """Normalize audio to target format."""
        if target_format in mime_type:
            return data, mime_type
        try:
            import subprocess
            import tempfile
            ext = mime_type.split("/")[-1].replace("mpeg", "mp3")
            with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False) as src:
                src.write(data)
                src_path = src.name
            out_path = src_path.replace(f".{ext}", f".{target_format}")
            subprocess.run(
                ["ffmpeg", "-i", src_path, "-y", out_path],
                capture_output=True, timeout=30,
            )
            with open(out_path, "rb") as f:
                result = f.read()
            os.unlink(src_path)
            os.unlink(out_path)
            return result, f"audio/{target_format}"
        except Exception:
            return data, mime_type


# --- MM-004: Video Frame Extraction ---

class VideoFrameExtractor:
    """Extract key frames from video for vision model analysis."""

    @staticmethod
    def extract(path: str, max_frames: int = 8) -> List[Tuple[str, str]]:
        """Extract evenly-spaced frames from a video file."""
        frames = []
        try:
            import cv2
            cap = cv2.VideoCapture(path)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            if total_frames <= 0:
                return frames
            step = max(1, total_frames // max_frames)
            for i in range(0, total_frames, step):
                if len(frames) >= max_frames:
                    break
                cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                ret, frame = cap.read()
                if ret:
                    _, buf = cv2.imencode(".jpg", frame)
                    b64 = base64.b64encode(buf.tobytes()).decode("utf-8")
                    frames.append((b64, "image/jpeg"))
            cap.release()
        except ImportError:
            logger.warning("OpenCV not available for video frame extraction")
        except Exception as e:
            logger.error(f"Video frame extraction failed: {e}")
        return frames


# --- MM-006: Cost Estimation ---

class CostEstimator:
    """Estimate token/cost for multi-modal inputs before sending."""

    # Approximate token costs per content type
    TOKEN_ESTIMATES = {
        "text": lambda data: len(str(data).split()) * 1.3,
        "image_url": lambda _: 1500,  # ~1500 tokens per image (OpenAI estimate)
        "image_base64": lambda data: min(len(data) // 500, 4000),
        "audio": lambda data: len(data) // 100,
    }

    # Approximate cost per 1K tokens (USD)
    COST_PER_1K = {
        "gpt-4.1": 0.002,
        "gpt-4.1-mini": 0.0004,
        "gpt-4.1-nano": 0.0001,
        "gpt-4o": 0.005,
        "claude-opus-4-5": 0.015,
        "claude-sonnet-4": 0.003,
        "gemini-2.5-flash": 0.00015,
        "gemini-2.5-pro": 0.00125,
    }

    @staticmethod
    def estimate_tokens(parts: List[ContentPart]) -> int:
        total = 0
        for part in parts:
            estimator = CostEstimator.TOKEN_ESTIMATES.get(part.type)
            if estimator:
                total += int(estimator(part.data))
            else:
                total += 100
        return total

    @staticmethod
    def estimate_cost(parts: List[ContentPart], model: str = "") -> Dict[str, Any]:
        tokens = CostEstimator.estimate_tokens(parts)
        base_model = model.split("-202")[0] if "-202" in model else model
        rate = CostEstimator.COST_PER_1K.get(base_model, 0.003)
        cost = (tokens / 1000) * rate
        return {
            "estimated_tokens": tokens,
            "cost_per_1k": rate,
            "estimated_cost_usd": round(cost, 6),
            "model": model,
        }


# --- MM-007: Provider Capability Map ---

PROVIDER_MODALITIES: Dict[str, List[str]] = {
    "openai": ["text", "image", "audio"],
    "anthropic": ["text", "image"],
    "google": ["text", "image", "audio", "video"],
    "ollama": ["text", "image"],
    "openrouter": ["text", "image"],
    "azure": ["text", "image", "audio"],
}


def get_capable_providers(modalities: List[str]) -> List[str]:
    """Return providers that support all requested modalities."""
    return [
        provider
        for provider, supported in PROVIDER_MODALITIES.items()
        if all(m in supported for m in modalities)
    ]


# --- MM-008: Fallback Chains ---

def select_provider_for_modalities(
    required: List[str],
    preferred: Optional[str] = None,
) -> Optional[str]:
    """Select the best provider for the required modalities."""
    capable = get_capable_providers(required)
    if preferred and preferred in capable:
        return preferred
    if capable:
        priority = ["google", "openai", "anthropic", "azure", "openrouter", "ollama"]
        for p in priority:
            if p in capable:
                return p
        return capable[0]
    return None
