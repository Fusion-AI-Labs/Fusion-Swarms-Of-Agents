"""
Screen Recording - Screen capture via ffmpeg/mss.

Captures screen content for visual analysis and recording.
"""

import asyncio
import logging
import os
import shutil
import tempfile
from typing import Optional

logger = logging.getLogger("FusionScreen")


class ScreenCapture:
    """
    Screen capture and recording using mss or ffmpeg.

    Supports single screenshots, region capture,
    and continuous screen recording.
    """

    def __init__(self, backend: str = "auto"):
        self.backend = backend

    def screenshot(
        self,
        output_path: str = "/tmp/fusion_screenshot.png",
        region: dict = None,  # {"left": 0, "top": 0, "width": 1920, "height": 1080}
    ) -> Optional[str]:
        """Take a screenshot of the screen or a region."""
        backend = self.backend
        if backend == "auto":
            backend = self._detect_backend()

        if backend == "mss":
            return self._screenshot_mss(output_path, region)
        elif backend == "ffmpeg":
            return self._screenshot_ffmpeg(output_path)
        return None

    async def record(
        self,
        output_path: str = "/tmp/fusion_screenrecord.mp4",
        duration_seconds: int = 10,
        fps: int = 15,
    ) -> Optional[str]:
        """Record the screen for a duration."""
        backend = self.backend
        if backend == "auto":
            backend = "ffmpeg" if shutil.which("ffmpeg") else "mss"

        if backend == "ffmpeg":
            return await self._record_ffmpeg(output_path, duration_seconds, fps)
        elif backend == "mss":
            return await self._record_mss(output_path, duration_seconds, fps)
        return None

    def _detect_backend(self) -> str:
        try:
            import mss
            return "mss"
        except ImportError:
            pass
        if shutil.which("ffmpeg"):
            return "ffmpeg"
        return "none"

    def _screenshot_mss(self, output_path: str, region: dict = None) -> Optional[str]:
        """Screenshot using mss (Python MSS library)."""
        try:
            import mss
            import mss.tools

            with mss.mss() as sct:
                if region:
                    monitor = region
                else:
                    monitor = sct.monitors[1]  # Primary monitor

                img = sct.grab(monitor)
                mss.tools.to_png(img.rgb, img.size, output=output_path)
                return output_path
        except Exception as e:
            logger.error(f"MSS screenshot error: {e}")
            return None

    def _screenshot_ffmpeg(self, output_path: str) -> Optional[str]:
        """Screenshot using ffmpeg."""
        try:
            import subprocess
            display = os.environ.get("DISPLAY", ":0")
            proc = subprocess.run(
                ["ffmpeg", "-y", "-f", "x11grab", "-video_size", "1920x1080",
                 "-i", display, "-vframes", "1", output_path],
                capture_output=True, timeout=10,
            )
            if proc.returncode == 0:
                return output_path
        except Exception as e:
            logger.error(f"ffmpeg screenshot error: {e}")
        return None

    async def _record_ffmpeg(
        self, output_path: str, duration: int, fps: int
    ) -> Optional[str]:
        """Record screen using ffmpeg."""
        try:
            display = os.environ.get("DISPLAY", ":0")
            proc = await asyncio.create_subprocess_exec(
                "ffmpeg", "-y",
                "-f", "x11grab",
                "-framerate", str(fps),
                "-video_size", "1920x1080",
                "-i", display,
                "-t", str(duration),
                "-c:v", "libx264",
                "-pix_fmt", "yuv420p",
                output_path,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await asyncio.wait_for(proc.wait(), timeout=duration + 10)
            if proc.returncode == 0:
                return output_path
        except Exception as e:
            logger.error(f"ffmpeg record error: {e}")
        return None

    async def _record_mss(
        self, output_path: str, duration: int, fps: int
    ) -> Optional[str]:
        """Record screen using mss + cv2 for video encoding."""
        try:
            import mss
            import cv2
            import time

            with mss.mss() as sct:
                monitor = sct.monitors[1]
                size = (monitor["width"], monitor["height"])
                fourcc = cv2.VideoWriter_fourcc(*"mp4v")
                out = cv2.VideoWriter(output_path, fourcc, fps, size)

                frame_interval = 1.0 / fps
                end_time = time.time() + duration

                while time.time() < end_time:
                    start = time.time()
                    img = sct.grab(monitor)
                    import numpy as np
                    frame = np.array(img)
                    frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
                    out.write(frame)
                    elapsed = time.time() - start
                    if elapsed < frame_interval:
                        await asyncio.sleep(frame_interval - elapsed)

                out.release()
                return output_path
        except Exception as e:
            logger.error(f"MSS record error: {e}")
            return None


# Singleton
_screen: Optional[ScreenCapture] = None


def get_screen_capture(**kwargs) -> ScreenCapture:
    global _screen
    if _screen is None:
        _screen = ScreenCapture(**kwargs)
    return _screen
