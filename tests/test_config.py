import json

import pytest

from config import AppConfig, load_config, save_config


def test_defaults_are_privacy_first():
    cfg = AppConfig().validate()
    assert cfg.privacy_mode is True
    assert cfg.reacquire_frames == 3


def test_unknown_key_is_rejected(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"surprise": 1}), encoding="utf-8")
    with pytest.raises(ValueError, match="Unknown"):
        load_config(path)


def test_save_and_load_round_trip(tmp_path):
    path = tmp_path / "config.json"
    original = AppConfig(mask_x_offset=17)
    save_config(path, original)
    assert load_config(path) == original


def test_nested_ai_config_round_trip(tmp_path):
    path=tmp_path/"config.json";cfg=AppConfig();cfg.ai_effects.object_detection_fps=7
    save_config(path,cfg)
    assert load_config(path).ai_effects.object_detection_fps==7
    assert load_config(path).ai_effects.hand_tracking_fps==15
    assert load_config(path).ai_effects.object_inference_size==416
    assert load_config(path).ai_effects.object_minimum_confidence==.38
    assert load_config(path).energy_blade.activation_ms==350


@pytest.mark.parametrize("field,value", [("camera_index", -1), ("fps", 0), ("smoothing", 1.0),
                                          ("mask_scale", 4.0), ("max_faces", 0)])
def test_invalid_ranges(field, value):
    cfg = AppConfig()
    setattr(cfg, field, value)
    with pytest.raises(ValueError):
        cfg.validate()
