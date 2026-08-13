import cv2
import numpy as np
import pytest

from mask import load_mask, privacy_placeholder, render_face_mask
from tracker import FaceTransform


def test_project_mask_is_valid():
    image = load_mask("assets/cyber_mask.png")
    assert image.shape[2] == 4
    assert image[0, 0, 3] <= 20


def test_bad_mask_corners_rejected(tmp_path):
    image = np.full((32, 32, 4), 255, np.uint8)
    path = tmp_path / "bad.png"
    cv2.imwrite(str(path), image)
    with pytest.raises(ValueError, match="corners"):
        load_mask(path)


def test_privacy_underlay_hides_face_even_when_decorative_disabled():
    frame = np.full((240, 320, 3), 255, np.uint8)
    asset = np.zeros((16, 16, 4), np.uint8)
    face = FaceTransform(160, 120, 80, 100, 0)
    render_face_mask(frame, face, asset, decorative=False)
    assert tuple(frame[120, 160]) == (12, 7, 18)
    assert tuple(frame[90, 160]) != (255, 255, 255)


def test_decorative_underlay_follows_asset_silhouette_without_corner_halo():
    frame = np.full((240, 320, 3), 255, np.uint8)
    asset = np.zeros((100, 100, 4), np.uint8)
    cv2.rectangle(asset, (30, 10), (70, 90), (30, 20, 10, 255), -1)
    face = FaceTransform(160, 120, 80, 100, 0)
    render_face_mask(frame, face, asset, decorative=True)
    assert tuple(frame[120, 160]) != (255, 255, 255)
    assert tuple(frame[50, 105]) == (255, 255, 255)


def test_placeholder_contains_no_input_pixels():
    placeholder = privacy_placeholder(320, 240)
    assert placeholder.shape == (240, 320, 3)
