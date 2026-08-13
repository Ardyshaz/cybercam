"""OpenCV physical-camera discovery and capture."""
from __future__ import annotations

import logging
from dataclasses import dataclass

import cv2

LOG = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class CameraInfo:
    index: int
    name: str
    width: int
    height: int
    fps: float


def _backend(name: str) -> int:
    return {"dshow": cv2.CAP_DSHOW, "msmf": cv2.CAP_MSMF}.get(name, cv2.CAP_ANY)


def camera_names() -> list[str]:
    try:
        from pygrabber.dshow_graph import FilterGraph
        return list(FilterGraph().get_input_devices())
    except Exception as exc:
        LOG.warning("Could not enumerate DirectShow device names: %s", exc)
        return []


def is_virtual_camera(name: str) -> bool:
    lowered = name.lower()
    return any(word in lowered for word in ("virtual", "ndi", "vmix", "obs", "poly camera pro"))


def list_cameras(limit: int = 32, backend: str = "auto") -> list[CameraInfo]:
    found: list[CameraInfo] = []
    names = camera_names()
    probe_count = min(limit, len(names)) if names else min(limit, 10)
    for index in range(probe_count):
        cap = cv2.VideoCapture(index, _backend("dshow" if backend == "auto" else backend))
        if cap.isOpened():
            ok, _ = cap.read()
            if ok:
                found.append(CameraInfo(index, names[index] if index < len(names) else f"Camera {index}",
                                        int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                                        int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                                        cap.get(cv2.CAP_PROP_FPS)))
        cap.release()
    return found


class Camera:
    FALLBACKS = ((1280, 720), (960, 540), (640, 480))

    def __init__(self, index: int, width: int, height: int, fps: int, backend: str = "auto"):
        self.index, self.requested_fps = index, fps
        names = camera_names()
        self.name = names[index] if index < len(names) else f"Camera {index}"
        self.cap = None
        backends = ("dshow", "msmf") if backend == "auto" else (backend,)
        sizes = tuple(dict.fromkeys(((width, height), *self.FALLBACKS)))
        for backend_name in backends:
            for w, h in sizes:
                cap = cv2.VideoCapture(index, _backend(backend_name))
                # Some Windows camera drivers fall to 1 FPS when their already-correct
                # default mode is redundantly rewritten. Preserve a matching native mode.
                native_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                native_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                if (native_w, native_h) != (w, h):
                    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
                    cap.set(cv2.CAP_PROP_FPS, fps)
                ok, _ = cap.read()
                if ok:
                    self.cap = cap
                    self.backend = backend_name
                    self.width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    self.height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    measured = cap.get(cv2.CAP_PROP_FPS)
                    self.fps = measured if measured > 0 else float(fps)
                    LOG.info("Camera %s (%s) opened via %s at %sx%s %.1f FPS", index, self.name,
                             backend_name, self.width, self.height, self.fps)
                    return
                cap.release()
        raise RuntimeError(f"Unable to open camera index {index}")

    def read(self):
        if self.cap is None:
            return False, None
        return self.cap.read()

    def close(self) -> None:
        if self.cap is not None:
            self.cap.release()
            self.cap = None
