"""pyvirtualcam output wrapper."""
from __future__ import annotations

import logging

import pyvirtualcam

LOG = logging.getLogger(__name__)


class VirtualCamera:
    def __init__(self, width: int, height: int, fps: float):
        try:
            self.camera = pyvirtualcam.Camera(width=width, height=height, fps=fps,
                                               fmt=pyvirtualcam.PixelFormat.BGR, backend="obs")
        except Exception as exc:
            raise RuntimeError("OBS Virtual Camera is unavailable or busy. Close OBS, or stop OBS's own Virtual Camera.") from exc
        LOG.info("Virtual camera initialized: %s", self.camera.device)

    def send(self, frame) -> None:
        self.camera.send(frame)
        self.camera.sleep_until_next_frame()

    def close(self) -> None:
        self.camera.close()

