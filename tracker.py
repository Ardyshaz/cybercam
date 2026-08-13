"""MediaPipe Face Landmarker adapter and smoothed face transforms."""
from __future__ import annotations

import logging
import math
import os
import threading
from dataclasses import dataclass, replace
from pathlib import Path

import cv2
import numpy as np

LOG = logging.getLogger(__name__)


@dataclass(slots=True)
class FaceTransform:
    x: float
    y: float
    width: float
    height: float
    roll: float
    yaw: float = 0.0
    pitch: float = 0.0
    timestamp_ms: int = 0

    @property
    def area(self) -> float:
        return self.width * self.height


def smooth_transform(previous: FaceTransform | None, current: FaceTransform, weight: float) -> FaceTransform:
    if previous is None:
        return replace(current)
    blend = lambda old, new: weight * old + (1.0 - weight) * new
    return FaceTransform(*(blend(getattr(previous, field), getattr(current, field))
                           for field in ("x", "y", "width", "height", "roll", "yaw", "pitch")),
                         timestamp_ms=current.timestamp_ms)


def select_largest(faces: list[FaceTransform]) -> FaceTransform | None:
    return max(faces, key=lambda face: face.area, default=None)


def next_timestamp_ms(candidate: int, previous: int) -> int:
    """Return a timestamp that satisfies MediaPipe's strict monotonic contract."""
    return max(candidate, previous + 1)


def landmarks_to_transform(landmarks, width: int, height: int, timestamp_ms: int) -> FaceTransform:
    xs = np.array([point.x * width for point in landmarks])
    ys = np.array([point.y * height for point in landmarks])
    left_eye = np.mean([(landmarks[i].x * width, landmarks[i].y * height) for i in (33, 133)], axis=0)
    right_eye = np.mean([(landmarks[i].x * width, landmarks[i].y * height) for i in (362, 263)], axis=0)
    roll = math.degrees(math.atan2(right_eye[1] - left_eye[1], right_eye[0] - left_eye[0]))
    nose = landmarks[1]
    eye_mid_x = (left_eye[0] + right_eye[0]) / 2
    eye_mid_y = (left_eye[1] + right_eye[1]) / 2
    face_w, face_h = float(xs.max() - xs.min()), float(ys.max() - ys.min())
    yaw = float((nose.x * width - eye_mid_x) / max(face_w, 1) * 90)
    pitch = float((nose.y * height - eye_mid_y) / max(face_h, 1) * 90 - 12)
    return FaceTransform(float((xs.min() + xs.max()) / 2), float((ys.min() + ys.max()) / 2),
                         face_w, face_h, roll, yaw, pitch, timestamp_ms)


class FaceTracker:
    def __init__(self, model_path: str, max_faces: int, inference_width: int, smoothing: float):
        if not Path(model_path).is_file():
            raise FileNotFoundError(f"MediaPipe model missing: {model_path}")
        Path("logs/matplotlib").mkdir(parents=True, exist_ok=True)
        os.environ.setdefault("MPLCONFIGDIR", str(Path("logs/matplotlib").resolve()))
        import mediapipe as mp
        self.mp = mp
        self.inference_width = inference_width
        self.smoothing = smoothing
        self._lock = threading.Lock()
        self._faces: list[FaceTransform] = []
        self._primary: FaceTransform | None = None
        self._last_submitted_timestamp_ms = -1
        options = mp.tasks.vision.FaceLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=model_path),
            running_mode=mp.tasks.vision.RunningMode.LIVE_STREAM,
            num_faces=max_faces,
            min_face_detection_confidence=0.5,
            min_face_presence_confidence=0.5,
            min_tracking_confidence=0.5,
            output_facial_transformation_matrixes=True,
            result_callback=self._callback,
        )
        self.landmarker = mp.tasks.vision.FaceLandmarker.create_from_options(options)
        LOG.info("MediaPipe Face Landmarker initialized from %s", model_path)

    def _callback(self, result, output_image, timestamp_ms: int) -> None:
        h, w = output_image.numpy_view().shape[:2]
        scale = self._source_width / w, self._source_height / h
        faces = [landmarks_to_transform(points, w, h, timestamp_ms) for points in result.face_landmarks]
        for face in faces:
            face.x *= scale[0]; face.width *= scale[0]
            face.y *= scale[1]; face.height *= scale[1]
        primary = select_largest(faces)
        with self._lock:
            self._faces = faces
            if primary is not None:
                self._primary = smooth_transform(self._primary, primary, self.smoothing)

    def submit(self, frame_bgr: np.ndarray, timestamp_ms: int) -> None:
        h, w = frame_bgr.shape[:2]
        self._source_width, self._source_height = w, h
        scale = min(1.0, self.inference_width / w)
        resized = cv2.resize(frame_bgr, (int(w * scale), int(h * scale))) if scale < 1 else frame_bgr
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        image = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
        timestamp_ms = next_timestamp_ms(timestamp_ms, self._last_submitted_timestamp_ms)
        self._last_submitted_timestamp_ms = timestamp_ms
        self.landmarker.detect_async(image, timestamp_ms)

    def latest(self) -> tuple[FaceTransform | None, list[FaceTransform]]:
        with self._lock:
            return (replace(self._primary) if self._primary else None,
                    [replace(face) for face in self._faces])

    def recenter(self) -> None:
        with self._lock:
            self._primary = None

    def close(self) -> None:
        self.landmarker.close()
