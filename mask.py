"""Privacy-safe mask and placeholder rendering."""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from tracker import FaceTransform

_MASK_CACHE: dict[tuple[int,int,int], tuple[np.ndarray,np.ndarray]] = {}

def _cached_layers(asset: np.ndarray, width: int, height: int):
    # Quantization prevents tiny tracking-scale changes from rebuilding expensive
    # morphology every frame while remaining visually sub-pixel at webcam scale.
    width=max(16,int(round(width/8)*8));height=max(16,int(round(height/8)*8));key=(id(asset),width,height)
    if key in _MASK_CACHE:return _MASK_CACHE[key]
    resized=cv2.resize(asset,(width,height),interpolation=cv2.INTER_AREA)
    alpha=resized[:,:,3];close_size=max(5,int(min(width,height)*.035)|1);edge_size=max(3,int(min(width,height)*.012)|1)
    shield=cv2.morphologyEx(alpha,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(close_size,close_size)))
    shield=cv2.dilate(shield,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(edge_size,edge_size)))
    underlay=np.zeros_like(resized);underlay[:,:,:3]=(12,7,18);underlay[:,:,3]=shield
    if len(_MASK_CACHE)>=64:_MASK_CACHE.pop(next(iter(_MASK_CACHE)))
    _MASK_CACHE[key]=(resized,underlay)
    return resized,underlay


def load_mask(path: str | Path) -> np.ndarray:
    image = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if image is None or image.ndim != 3 or image.shape[2] != 4:
        raise ValueError(f"Mask must be an RGBA PNG: {path}")
    alpha = image[:, :, 3]
    if max(int(alpha[0, 0]), int(alpha[0, -1]), int(alpha[-1, 0]), int(alpha[-1, -1])) > 20:
        raise ValueError("Mask corners must be transparent")
    if np.count_nonzero(alpha > 240) < alpha.size * 0.20:
        raise ValueError("Mask has insufficient opaque coverage")
    return image


def privacy_placeholder(width: int, height: int, message: str = "PRIVACY SHIELD ACTIVE") -> np.ndarray:
    frame = np.zeros((height, width, 3), np.uint8)
    frame[:] = (18, 8, 25)
    for x in range(0, width, 48):
        cv2.line(frame, (x, 0), (max(0, x - height), height), (45, 18, 55), 1)
    center = (width // 2, height // 2)
    cv2.circle(frame, center, min(width, height) // 5, (180, 50, 220), 3)
    cv2.putText(frame, "CYBERCAM", (center[0] - 150, center[1] - 8),
                cv2.FONT_HERSHEY_DUPLEX, 1.5, (255, 230, 30), 2, cv2.LINE_AA)
    cv2.putText(frame, message, (center[0] - 170, center[1] + 38),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (220, 80, 255), 1, cv2.LINE_AA)
    return frame


def _alpha_overlay(frame: np.ndarray, overlay: np.ndarray, x: int, y: int) -> None:
    h, w = overlay.shape[:2]
    x1, y1, x2, y2 = max(0, x), max(0, y), min(frame.shape[1], x + w), min(frame.shape[0], y + h)
    if x1 >= x2 or y1 >= y2:
        return
    ox1, oy1 = x1 - x, y1 - y
    crop = overlay[oy1:oy1 + y2 - y1, ox1:ox1 + x2 - x1]
    alpha = crop[:, :, 3:4].astype(np.float32) / 255.0
    frame[y1:y2, x1:x2] = (crop[:, :, :3] * alpha + frame[y1:y2, x1:x2] * (1-alpha)).astype(np.uint8)


def render_face_mask(frame: np.ndarray, face: FaceTransform, asset: np.ndarray, scale: float = 1.0,
                     x_offset: int = 0, y_offset: int = 0, decorative: bool = True) -> np.ndarray:
    target_w = max(16, int(face.width * 1.55 * scale * (1 + min(abs(face.yaw), 45) / 180)))
    target_h = max(16, int(face.height * 1.55 * scale))
    center = (int(face.x + x_offset), int(face.y + y_offset))
    if decorative:
        resized,underlay = _cached_layers(asset,target_w,target_h)
        target_h,target_w=resized.shape[:2]
        # Landmark roll is measured in image coordinates (Y grows downward), while
        # OpenCV's affine angle has the opposite visual sign. Negate it so the
        # helmet tilts with the head instead of mirroring the head roll.
        matrix = cv2.getRotationMatrix2D((target_w / 2, target_h / 2), -face.roll, 1.0)
        rotated = cv2.warpAffine(resized, matrix, (target_w, target_h), flags=cv2.INTER_LINEAR,
                                 borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        # Build the privacy shield from the helmet's alpha silhouette instead of a
        # large ellipse. Closing seals small decorative gaps; slight dilation keeps
        # a narrow safety margin without creating a visible circular halo.
        underlay = cv2.warpAffine(underlay, matrix, (target_w, target_h), flags=cv2.INTER_LINEAR,
                                  borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        x = center[0] - target_w // 2
        y = center[1] - target_h // 2
        _alpha_overlay(frame, underlay, x, y)
        _alpha_overlay(frame, rotated, x, y)
    else:
        # F1 removes only decoration; strict privacy still uses a fitted head shield.
        axes = (int(target_w * .34), int(target_h * .46))
        cv2.ellipse(frame, center, axes, -face.roll, 0, 360, (12, 7, 18), -1, cv2.LINE_AA)
    return frame


def cover_secondary_faces(frame: np.ndarray, faces: list[FaceTransform], primary: FaceTransform | None) -> None:
    for face in faces:
        if primary and abs(face.x-primary.x) < primary.width*.2 and abs(face.y-primary.y) < primary.height*.2:
            continue
        cv2.ellipse(frame, (int(face.x), int(face.y)),
                    (max(10, int(face.width*.8)), max(10, int(face.height*.8))),
                    -face.roll, 0, 360, (12, 7, 18), -1, cv2.LINE_AA)
