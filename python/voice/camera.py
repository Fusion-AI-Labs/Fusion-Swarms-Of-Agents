"""
Camera Integration - OpenCV-based capture and frame analysis.

Provides camera access for visual interaction and analysis.
"""

import asyncio
import logging
import os
from typing import Any, Dict, Optional

logger = logging.getLogger("FusionCamera")


class CameraCapture:
    """
    Camera capture and analysis using OpenCV.

    Supports single frame capture, continuous recording,
    and frame-by-frame analysis via vision models.
    """

    def __init__(self, device_index: int = 0, resolution: tuple = (1280, 720)):
        self.device_index = device_index
        self.resolution = resolution
        self._cap = None

    def open(self) -> bool:
        """Open the camera device."""
        try:
            import cv2
            self._cap = cv2.VideoCapture(self.device_index)
            if self._cap.isOpened():
                self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
                self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
                logger.info(f"Camera opened (device={self.device_index})")
                return True
            return False
        except ImportError:
            logger.error("OpenCV (cv2) not installed")
            return False
        except Exception as e:
            logger.error(f"Camera open error: {e}")
            return False

    def close(self):
        """Release the camera."""
        if self._cap:
            self._cap.release()
            self._cap = None

    def capture_frame(self, output_path: str = "/tmp/fusion_camera_frame.jpg") -> Optional[str]:
        """Capture a single frame and save to file."""
        try:
            import cv2
            if not self._cap or not self._cap.isOpened():
                self.open()
            if not self._cap:
                return None

            ret, frame = self._cap.read()
            if ret:
                cv2.imwrite(output_path, frame)
                return output_path
            return None
        except Exception as e:
            logger.error(f"Frame capture error: {e}")
            return None

    async def capture_and_analyze(self, prompt: str = "Describe what you see") -> Dict[str, Any]:
        """Capture a frame and analyze it with a vision model."""
        frame_path = self.capture_frame()
        if not frame_path:
            return {"error": "Failed to capture frame"}

        try:
            from python.helpers.call_llm import call_llm
            result = await call_llm(
                prompt=prompt,
                images=[frame_path],
            )
            return {
                "frame": frame_path,
                "analysis": result,
            }
        except Exception as e:
            return {"frame": frame_path, "error": str(e)}

    def record_video(
        self,
        output_path: str = "/tmp/fusion_camera_recording.mp4",
        duration_seconds: int = 10,
        fps: int = 30,
    ) -> Optional[str]:
        """Record video for a specified duration."""
        try:
            import cv2
            if not self._cap or not self._cap.isOpened():
                self.open()
            if not self._cap:
                return None

            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            out = cv2.VideoWriter(
                output_path, fourcc, fps,
                (int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                 int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))),
            )

            frames_total = fps * duration_seconds
            for _ in range(frames_total):
                ret, frame = self._cap.read()
                if ret:
                    out.write(frame)

            out.release()
            return output_path
        except Exception as e:
            logger.error(f"Video recording error: {e}")
            return None

    def list_devices(self) -> list:
        """List available camera devices."""
        devices = []
        try:
            import cv2
            for i in range(10):
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    devices.append({
                        "index": i,
                        "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                        "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                    })
                    cap.release()
        except ImportError:
            pass
        return devices


# Singleton
_camera: Optional[CameraCapture] = None


def get_camera(**kwargs) -> CameraCapture:
    global _camera
    if _camera is None:
        _camera = CameraCapture(**kwargs)
    return _camera
