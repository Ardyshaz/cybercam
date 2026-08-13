"""Configuration loading and validation for CyberCam."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class AIEffectsConfig:
    enabled: bool = True
    hands_enabled: bool = True
    gestures_enabled: bool = True
    objects_enabled: bool = True
    effects_enabled: bool = True
    particles_enabled: bool = True
    hud_enabled: bool = True
    face_effects_enabled: bool = True
    object_detection_fps: int = 8
    object_inference_size: int = 416
    object_candidate_confidence: float = 0.25
    object_minimum_confidence: float = 0.38
    object_confirmation_frames: int = 2
    hand_tracking_fps: int = 15
    minimum_confidence: float = 0.65
    gesture_hold_frames: int = 3
    gesture_release_frames: int = 4
    object_hold_ms: int = 500
    max_particles: int = 220
    visual_intensity: str = "balanced"
    gesture_model_path: str = "models/gesture_recognizer.task"
    object_model_path: str = "models/efficientdet_lite0.tflite"
    smart_hud: bool = True
    hud_anchoring: bool = True
    hud_collision_avoidance: bool = True
    object_scanning: bool = True
    context_engine: bool = True
    event_console: bool = True
    gesture_commands: bool = False
    voice_commands: bool = False
    dynamic_quality: bool = True
    profiling_enabled: bool = True
    visual_preset: str = "cyberpunk"
    command_cooldown_seconds: float = 1.5
    voice_model_path: str = "models/vosk-model-small-en-us-0.15"
    voice_device_index: int | None = None

    def validate(self) -> "AIEffectsConfig":
        for name in ("enabled", "hands_enabled", "gestures_enabled", "objects_enabled", "effects_enabled",
                     "particles_enabled", "hud_enabled", "face_effects_enabled", "smart_hud",
                     "hud_anchoring", "hud_collision_avoidance", "object_scanning", "context_engine",
                     "event_console", "gesture_commands", "voice_commands", "dynamic_quality",
                     "profiling_enabled"):
            if type(getattr(self, name)) is not bool:
                raise ValueError(f"ai_effects.{name} must be true or false")
        if not 1 <= self.object_detection_fps <= 30: raise ValueError("object_detection_fps must be 1..30")
        if self.object_inference_size not in {320,384,416,512,640}: raise ValueError("invalid object_inference_size")
        if not 0 <= self.object_candidate_confidence <= self.object_minimum_confidence <= 1: raise ValueError("invalid object confidence thresholds")
        if not 1 <= self.object_confirmation_frames <= 10: raise ValueError("object_confirmation_frames must be 1..10")
        if not 1 <= self.hand_tracking_fps <= 30: raise ValueError("hand_tracking_fps must be 1..30")
        if not 0 <= self.minimum_confidence <= 1: raise ValueError("minimum_confidence must be 0..1")
        if not 1 <= self.gesture_hold_frames <= 30: raise ValueError("gesture_hold_frames must be 1..30")
        if not 1 <= self.gesture_release_frames <= 30: raise ValueError("gesture_release_frames must be 1..30")
        if not 0 <= self.object_hold_ms <= 5000: raise ValueError("object_hold_ms must be 0..5000")
        if not 0 <= self.max_particles <= 1000: raise ValueError("max_particles must be 0..1000")
        if self.visual_intensity not in {"minimal", "balanced", "maximum"}: raise ValueError("invalid visual_intensity")
        if self.visual_preset not in {"cyberpunk", "matrix", "red_alert", "stealth", "minimal"}: raise ValueError("invalid visual_preset")
        if not .25 <= self.command_cooldown_seconds <= 10: raise ValueError("command_cooldown_seconds must be .25..10")
        if self.voice_device_index is not None and self.voice_device_index < 0: raise ValueError("voice_device_index must be null or >= 0")
        return self

@dataclass(slots=True)
class AudioConfig:
    enabled: bool = True
    master_volume: float = .75
    sfx_volume: float = .65
    voice_volume: float = .85
    voice_responses: bool = True
    gesture_sounds: bool = True
    object_sounds: bool = True
    object_voice: bool = False
    face_transition_sounds: bool = True
    privacy_sounds: bool = True
    audio_ducking: bool = True
    duck_volume: float = .30
    tts_rate: int = -1
    audio_output_device: int | None = None
    queue_limit: int = 12
    wake_cooldown: float = 1.5
    command_window_seconds: float = 4.0

    def validate(self):
        for name in ("enabled","voice_responses","gesture_sounds","object_sounds","object_voice","face_transition_sounds","privacy_sounds","audio_ducking"):
            if type(getattr(self,name)) is not bool:raise ValueError(f"audio.{name} must be true or false")
        for name in ("master_volume","sfx_volume","voice_volume","duck_volume"):
            if not 0<=getattr(self,name)<=1:raise ValueError("audio volumes must be 0..1")
        if not -10<=self.tts_rate<=10:raise ValueError("audio.tts_rate must be -10..10")
        if self.audio_output_device is not None and self.audio_output_device<0:raise ValueError("audio.audio_output_device must be null or >= 0")
        if not 1<=self.queue_limit<=50:raise ValueError("audio.queue_limit must be 1..50")
        if not .5<=self.wake_cooldown<=10 or not 1<=self.command_window_seconds<=15:raise ValueError("invalid audio voice timing")
        return self

@dataclass(slots=True)
class EnergyBladeConfig:
    enabled: bool = True
    gesture_activation: bool = True
    keyboard_activation: bool = True
    voice_activation: bool = True
    swing_effects: bool = True
    target_alignment: bool = True
    motion_trails: bool = True
    particles: bool = True
    hud: bool = True
    sound: bool = True
    power_simulation: bool = True
    max_trail_length: int = 18
    swing_cooldown_ms: int = 450
    activation_ms: int = 350
    deactivation_ms: int = 220
    hand_loss_grace_ms: int = 250
    alignment_cone_degrees: float = 12
    lock_cone_degrees: float = 6
    target_lock_frames: int = 3
    swing_speed: float = 650
    swing_angular_velocity: float = 220

    def validate(self):
        for name in ("enabled","gesture_activation","keyboard_activation","voice_activation","swing_effects","target_alignment","motion_trails","particles","hud","sound","power_simulation"):
            if type(getattr(self,name)) is not bool:raise ValueError(f"energy_blade.{name} must be true or false")
        if not 0<=self.max_trail_length<=60:raise ValueError("energy_blade.max_trail_length must be 0..60")
        if not 100<=self.swing_cooldown_ms<=3000:raise ValueError("invalid blade swing cooldown")
        if not 100<=self.activation_ms<=1500 or not 100<=self.deactivation_ms<=1000:raise ValueError("invalid blade animation duration")
        if not 0<=self.hand_loss_grace_ms<=2000:raise ValueError("invalid blade hand loss grace")
        if not 1<=self.lock_cone_degrees<=self.alignment_cone_degrees<=45:raise ValueError("invalid blade target cones")
        if not 1<=self.target_lock_frames<=20:raise ValueError("invalid blade target lock frames")
        if not 100<=self.swing_speed<=3000 or not 30<=self.swing_angular_velocity<=1500:raise ValueError("invalid blade swing thresholds")
        return self


@dataclass(slots=True)
class AppConfig:
    camera_index: int = 0
    width: int = 1280
    height: int = 720
    fps: int = 30
    mirror: bool = True
    privacy_mode: bool = True
    mask_enabled: bool = True
    mask_scale: float = 1.0
    mask_x_offset: int = 0
    mask_y_offset: int = 0
    smoothing: float = 0.75
    model_path: str = "models/face_landmarker.task"
    mask_path: str = "assets/cyber_mask.png"
    camera_backend: str = "auto"
    inference_width: int = 640
    tracking_hold_ms: int = 150
    reacquire_frames: int = 3
    max_faces: int = 4
    ai_effects: AIEffectsConfig = field(default_factory=AIEffectsConfig)
    audio: AudioConfig = field(default_factory=AudioConfig)
    energy_blade: EnergyBladeConfig = field(default_factory=EnergyBladeConfig)

    def validate(self) -> "AppConfig":
        if self.camera_index < 0:
            raise ValueError("camera_index must be >= 0")
        if self.width < 320 or self.height < 240:
            raise ValueError("width/height must be at least 320x240")
        if not 1 <= self.fps <= 120:
            raise ValueError("fps must be between 1 and 120")
        if not 0 <= self.smoothing < 1:
            raise ValueError("smoothing must be in [0, 1)")
        if not 0.5 <= self.mask_scale <= 3:
            raise ValueError("mask_scale must be between 0.5 and 3")
        if self.inference_width < 160:
            raise ValueError("inference_width must be >= 160")
        if not 0 <= self.tracking_hold_ms <= 2000:
            raise ValueError("tracking_hold_ms must be in [0, 2000]")
        if not 1 <= self.reacquire_frames <= 30:
            raise ValueError("reacquire_frames must be in [1, 30]")
        if not 1 <= self.max_faces <= 10:
            raise ValueError("max_faces must be in [1, 10]")
        if self.camera_backend not in {"auto", "dshow", "msmf"}:
            raise ValueError("camera_backend must be auto, dshow, or msmf")
        self.ai_effects.validate()
        self.audio.validate()
        self.energy_blade.validate()
        return self


def load_config(path: str | Path) -> AppConfig:
    path = Path(path)
    raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    allowed = set(AppConfig.__dataclass_fields__)
    unknown = set(raw) - allowed
    if unknown:
        raise ValueError(f"Unknown config keys: {', '.join(sorted(unknown))}")
    ai_raw = raw.pop("ai_effects", {})
    audio_raw = raw.pop("audio", {})
    blade_raw = raw.pop("energy_blade", {})
    if not isinstance(ai_raw, dict): raise ValueError("ai_effects must be an object")
    ai_allowed = set(AIEffectsConfig.__dataclass_fields__)
    unknown_ai = set(ai_raw) - ai_allowed
    if unknown_ai: raise ValueError(f"Unknown ai_effects keys: {', '.join(sorted(unknown_ai))}")
    if not isinstance(audio_raw,dict):raise ValueError("audio must be an object")
    aliases={"effects_volume":"sfx_volume","tts_volume":"voice_volume","tts_enabled":"voice_responses","output_device_index":"audio_output_device"}
    for old,new in aliases.items():
        if old in audio_raw and new not in audio_raw:audio_raw[new]=audio_raw.pop(old)
    audio_raw.pop("effects_enabled",None);audio_raw.pop("announce_detections",None)
    unknown_audio=set(audio_raw)-set(AudioConfig.__dataclass_fields__)
    if unknown_audio:raise ValueError(f"Unknown audio keys: {', '.join(sorted(unknown_audio))}")
    if not isinstance(blade_raw,dict):raise ValueError("energy_blade must be an object")
    unknown_blade=set(blade_raw)-set(EnergyBladeConfig.__dataclass_fields__)
    if unknown_blade:raise ValueError(f"Unknown energy_blade keys: {', '.join(sorted(unknown_blade))}")
    cfg = AppConfig(**raw, ai_effects=AIEffectsConfig(**ai_raw), audio=AudioConfig(**audio_raw), energy_blade=EnergyBladeConfig(**blade_raw))
    for name in ("mirror", "privacy_mode", "mask_enabled"):
        if type(getattr(cfg, name)) is not bool:
            raise ValueError(f"{name} must be true or false")
    return cfg.validate()


def save_config(path: str | Path, config: AppConfig) -> None:
    path = Path(path)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(asdict(config), indent=2) + "\n", encoding="utf-8")
    temp.replace(path)
