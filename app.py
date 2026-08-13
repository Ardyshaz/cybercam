"""CyberCam entry point."""
from __future__ import annotations

import argparse
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import sys
import time

import cv2

from camera import Camera, is_virtual_camera, list_cameras
from config import load_config, save_config
from mask import cover_secondary_faces, load_mask, privacy_placeholder, render_face_mask
from tracker import FaceTracker
from virtual_camera import VirtualCamera
from vision import GestureTracker, ObjectTracker
from effects import AREffectEngine
from pipeline import sanitize_and_render
from profiler import PipelineProfiler
from commands import GestureCommandController
from effects.presets import cycle_preset
from voice import VoiceCommandWorker
from audio import AudioEngine
from audio.events import AudioEventType as AE
from audio.lifecycle import AudioLifecycle


def configure_logging() -> None:
    Path("logs").mkdir(exist_ok=True)
    handler = RotatingFileHandler("logs/cybercam.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=[handler, logging.StreamHandler()])


def parse_args():
    parser = argparse.ArgumentParser(description="Local privacy-first cyberpunk virtual webcam")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--camera", type=int)
    parser.add_argument("--list-cameras", action="store_true")
    parser.add_argument("--preview-only", action="store_true")
    return parser.parse_args()


def draw_hud(frame, status: str, fps: float, face_detected: bool, hands=None, objects=None) -> None:
    hands,objects=hands or [],objects or []
    cv2.rectangle(frame, (12, 12), (420, 180), (12, 7, 18), -1)
    lines = ("CYBERCAM", f"STATUS: {status}", f"FPS: {fps:4.1f}",
             f"FACE: {'MASKED' if face_detected else 'NOT DETECTED'}",
             f"HAND: {hands[0].handedness.upper()+' / '+hands[0].gesture if hands else 'NONE'}",
             f"OBJECT: {objects[0].label.upper()+' '+format(objects[0].confidence,'.0%') if objects else 'NONE'}",
             "AI: LOCAL  PRIVACY: ACTIVE")
    for i, line in enumerate(lines):
        color = (255, 230, 30) if i == 0 else (220, 80, 255)
        cv2.putText(frame, line, (24, 36 + 23*i), cv2.FONT_HERSHEY_SIMPLEX,
                    .65 if i == 0 else .5, color, 1, cv2.LINE_AA)


def main() -> int:
    args = parse_args()
    configure_logging()
    log = logging.getLogger("cybercam")
    cfg = load_config(args.config)
    if not cfg.privacy_mode:
        log.warning("privacy_mode=false ignored; CyberCam always enforces privacy-safe output")
        cfg.privacy_mode = True
    if args.camera is not None:
        cfg.camera_index = args.camera
    if args.list_cameras:
        cameras = list_cameras(backend=cfg.camera_backend)
        if not cameras:
            print("No cameras detected")
        for item in cameras:
            kind = "virtual" if is_virtual_camera(item.name) else "physical"
            print(f"[{item.index}] {item.name} ({kind}) - {item.width}x{item.height} @ {item.fps:.1f} FPS")
        return 0
    asset = load_mask(cfg.mask_path)
    camera = tracker = output = gesture_tracker = object_tracker = voice_worker = audio_engine = None
    try:
        try:
            camera = Camera(cfg.camera_index, cfg.width, cfg.height, cfg.fps, cfg.camera_backend)
        except RuntimeError:
            available = list_cameras(backend=cfg.camera_backend)
            if not available:
                raise
            physical = [item for item in available if not is_virtual_camera(item.name)]
            if not physical:
                raise RuntimeError("No working physical camera found; refusing recursive virtual-camera input")
            fallback_index = physical[0].index
            log.warning("Configured camera %s unavailable; automatically selecting camera %s",
                        cfg.camera_index, fallback_index)
            camera = Camera(fallback_index, cfg.width, cfg.height, cfg.fps, cfg.camera_backend)
        tracker = FaceTracker(cfg.model_path, cfg.max_faces, cfg.inference_width, cfg.smoothing)
        ai=cfg.ai_effects
        if ai.enabled and ai.hands_enabled:
            try: gesture_tracker=GestureTracker(ai.gesture_model_path,ai.minimum_confidence,ai.gesture_hold_frames,ai.gesture_release_frames,ai.hand_tracking_fps)
            except Exception: log.exception("Optional hand/gesture module disabled")
        if ai.enabled and ai.objects_enabled:
            try: object_tracker=ObjectTracker(ai.object_model_path,ai.object_minimum_confidence,ai.object_detection_fps,ai.object_hold_ms,ai.object_inference_size,ai.object_candidate_confidence,ai.object_confirmation_frames)
            except Exception: log.exception("Optional object module disabled")
        try:audio_engine=AudioEngine(cfg.audio,lambda:ai.visual_preset) if cfg.audio.enabled else None
        except Exception as exc:log.warning("Audio engine disabled: %s",exc)
        def audio_event(kind,text):
            if not audio_engine:return
            mapping={"object":AE.OBJECT_DETECTED,"detection":AE.HAND_DETECTED,"success":AE.VOICE_SUCCESS,"warning":AE.RED_ALERT,"select":AE.GESTURE_ENTER,"activation":AE.VOICE_COMMAND_RECEIVED,"ack":AE.VOICE_SUCCESS,"target_acquired":AE.OBJECT_TRACKING_LOCKED,"target_lost":AE.OBJECT_SIGNAL_LOST}
            audio_engine.emit(mapping.get(kind,AE.VOICE_SUCCESS),{"speech":text.title()} if kind in {"success","warning"} else None,text)
        def blade_audio(name,payload):
            if audio_engine and cfg.energy_blade.sound:audio_engine.emit(getattr(AE,name),payload,key=name+(":"+str(payload.get("label",""))))
        effects=AREffectEngine(ai,audio_event,cfg.energy_blade,blade_audio)
        effects.audio_enabled=audio_engine is not None;effects.voice_enabled=cfg.audio.voice_responses
        lifecycle=AudioLifecycle(lambda event,payload=None,key=None:audio_engine.emit(event,payload,key) if audio_engine else False)
        profiler=PipelineProfiler(enabled=ai.profiling_enabled)
        gesture_commands=GestureCommandController(ai.command_cooldown_seconds)
        if ai.voice_commands:
            try: voice_worker=VoiceCommandWorker(ai.voice_model_path,ai.voice_device_index,cfg.audio.wake_cooldown,cfg.audio.command_window_seconds);effects.listening=True;log.info("Local voice commands initialized; listening_device=%s",ai.voice_device_index if ai.voice_device_index is not None else "Windows default")
            except Exception as exc: log.warning("Voice commands disabled: %s",exc);ai.voice_commands=False
        if not args.preview_only:
            output = VirtualCamera(camera.width, camera.height, cfg.fps)
        mask_enabled, show_hud = cfg.mask_enabled, True
        stable_count, last_valid_ms, last_detection_ts = 0, -10_000, -1
        last_primary = None
        frame_count, fps_value, fps_epoch = 0, 0.0, time.perf_counter(); previous_loop=time.perf_counter()
        log.info("CyberCam startup complete; privacy_mode=%s", cfg.privacy_mode)
        while True:
            hands,objects=[],[]
            with profiler.stage("camera"):
                ok, raw = camera.read()
            now_ms = time.monotonic_ns() // 1_000_000
            if not ok:
                safe = privacy_placeholder(camera.width, camera.height, "CAMERA DISCONNECTED")
                status, detected = "CAMERA ERROR", False
            else:
                if cfg.mirror:
                    raw = cv2.flip(raw, 1)
                with profiler.stage("inference_submit"):
                    tracker.submit(raw, now_ms)
                    if ai.enabled and ai.hands_enabled and gesture_tracker: gesture_tracker.submit(raw,now_ms)
                    if ai.enabled and ai.objects_enabled and object_tracker: object_tracker.submit(raw,now_ms)
                with profiler.stage("snapshot"):
                    primary, faces = tracker.latest()
                    hands=gesture_tracker.latest() if gesture_tracker and ai.enabled and ai.hands_enabled else []
                    objects=object_tracker.latest() if object_tracker and ai.enabled and ai.objects_enabled else []
                if not ai.gestures_enabled:
                    for hand in hands: hand.gesture="NONE"
                if ai.gesture_commands:
                    blade_candidates={h.id for h in hands if effects.blade and cfg.energy_blade.gesture_activation and (h.id in effects.blade.consumed_hands() or (effects.blade.state.value=="OFF" and h.gesture in {"CLOSED_FIST","PINCH"}))}
                    command_hands=[h for h in hands if h.id not in blade_candidates]
                    for gesture,hand in gesture_commands.update(command_hands,time.monotonic()):
                        if gesture=="OPEN_PALM":ai.smart_hud=True;effects.notify("SYSTEM HUD ONLINE","activation")
                        elif gesture=="CLOSED_FIST":ai.smart_hud=False;effects.notify("DECORATIVE HUD HIDDEN","ack")
                        elif gesture=="VICTORY":ai.visual_preset=cycle_preset(ai.visual_preset);effects.notify(f"PRESET: {ai.visual_preset.upper()}","success")
                        elif gesture=="WAVE":effects.notify("SIGNAL ACKNOWLEDGED","ack")
                        elif gesture in {"POINTING","POINTING_UP"}:effects.select_nearest_object(hand.fingertips[1])
                        elif gesture=="PINCH":effects.notify("INTERFACE CONTROL","select")
                        elif gesture=="OK":effects.notify("SELECTION CONFIRMED","success")
                    for hand in hands:
                        if hand.gesture=="PINCH":effects.drag_selected(hand.palm)
                if voice_worker:
                    effects.mic_active=voice_worker.signal_active()
                    for result in voice_worker.poll():
                        if result.type=="WAKE":
                            effects.set_jarvis("VOICE CHANNEL ACTIVE");effects.notify("JARVIS ONLINE")
                            if audio_engine:audio_engine.emit(AE.VOICE_WAKE)
                            continue
                        if result.type=="ERROR":
                            effects.set_jarvis("COMMAND NOT RECOGNIZED");
                            if audio_engine:audio_engine.emit(AE.VOICE_ERROR)
                            continue
                        command=result.text;effects.set_jarvis("PROCESSING");effects.notify(f"VOICE COMMAND: {command.upper()}")
                        if audio_engine:audio_engine.emit(AE.VOICE_COMMAND_RECEIVED);audio_engine.emit(AE.VOICE_PROCESSING,scheduled=time.monotonic()+.12)
                        if command.endswith("show hud"):ai.smart_hud=True
                        elif command.endswith("hide hud"):ai.smart_hud=False
                        elif command.endswith("enable particles"):ai.particles_enabled=True
                        elif command.endswith("disable particles"):ai.particles_enabled=False
                        elif command.endswith("activate cyber mode") or command.endswith("cyberpunk mode"):ai.visual_preset="cyberpunk"
                        elif command.endswith("matrix mode"):ai.visual_preset="matrix"
                        elif command.endswith("red alert"):
                            ai.visual_preset="red_alert";effects.notify("RED ALERT ACTIVE")
                            if audio_engine:audio_engine.emit(AE.RED_ALERT,{"speech":"Red alert activated."})
                        elif command.endswith("stealth mode"):ai.visual_preset="stealth"
                        elif command.endswith("minimal mode"):ai.visual_preset="minimal"
                        elif command.endswith("initiate coding protocol"):
                            effects.start_protocol();effects.notify("CODING PROTOCOL INITIALIZING")
                            if audio_engine:
                                audio_engine.emit(AE.SCAN_START,scheduled=time.monotonic()+.35)
                                audio_engine.emit(AE.PROTOCOL_INITIALIZED,scheduled=time.monotonic()+1.65)
                        elif command in {"status report","system status"}:
                            if audio_engine:audio_engine.emit(AE.VOICE_SUCCESS,{"speech":"All systems nominal."})
                        elif command in {"activate energy blade","arm blade"} and cfg.energy_blade.voice_activation:
                            ok=effects.blade_activate(hands);
                            if audio_engine:audio_engine.emit(AE.VOICE_SUCCESS if ok else AE.BLADE_ERROR,{"speech":"Energy blade activated." if ok else "Unable to arm blade."},key="blade-voice-on")
                        elif command in {"deactivate energy blade","blade off"} and cfg.energy_blade.voice_activation:
                            ok=effects.blade_deactivate();
                            if audio_engine:audio_engine.emit(AE.VOICE_SUCCESS if ok else AE.BLADE_ERROR,{"speech":"Energy blade deactivated." if ok else "Energy blade already offline."},key="blade-voice-off")
                        elif command=="blade status":
                            state=effects.blade.state.value.lower() if effects.blade else "offline"
                            if audio_engine:audio_engine.emit(AE.VOICE_SUCCESS,{"speech":f"Blade status {state}."},key="blade-status")
                        if audio_engine and not command.endswith("initiate coding protocol") and not command.endswith("red alert"):
                            replies={"show hud":"HUD online.","hide hud":"HUD offline.","enable particles":"Particle system enabled.","disable particles":"Particle system disabled.","activate cyber mode":"Cyber mode activated.","cyberpunk mode":"Cyber mode activated.","matrix mode":"Matrix mode activated.","stealth mode":"Stealth mode activated.","minimal mode":"Minimal mode activated."}
                            if command in replies:audio_engine.emit(AE.VOICE_SUCCESS,{"speech":replies[command]},key=f"reply:{command}",scheduled=time.monotonic()+.25)
                fresh = primary is not None and bool(faces)
                if fresh:
                    if primary.timestamp_ms != last_detection_ts:
                        stable_count += 1
                        last_detection_ts = primary.timestamp_ms
                    last_valid_ms, last_primary = now_ms, primary
                else:
                    stable_count = 0
                may_show_live = fresh and stable_count >= cfg.reacquire_frames
                holding = last_primary is not None and now_ms - last_valid_ms <= cfg.tracking_hold_ms
                if may_show_live or holding:
                    chosen = primary if may_show_live else last_primary
                    current=time.perf_counter();effects.update(chosen,hands,objects,current-previous_loop,fps_value or cfg.fps,current,profiler.snapshot());previous_loop=current
                    with profiler.stage("privacy_ar"):
                        safe=sanitize_and_render(raw,chosen,faces,asset,effects,cfg,mask_enabled)
                    status, detected = ("TRACKING" if may_show_live else "HOLDING"), may_show_live
                elif cfg.privacy_mode:
                    safe = privacy_placeholder(camera.width, camera.height)
                    status, detected = "PRIVACY", False
                else:
                    safe, status, detected = raw.copy(), "NO FACE", False
            lifecycle.update(detected,status,locals().get("hands",[]),locals().get("objects",[]),effects.scans.states,time.perf_counter())
            frame_count += 1
            elapsed = time.perf_counter() - fps_epoch
            if elapsed >= 1:
                fps_value, frame_count, fps_epoch = frame_count / elapsed, 0, time.perf_counter()
            if show_hud and not (ai.enabled and ai.hud_enabled and ai.smart_hud):
                draw_hud(safe, status, fps_value, detected,locals().get("hands",[]),locals().get("objects",[]))
            if output:
                with profiler.stage("virtual_camera"): output.send(safe)
            with profiler.stage("preview"): cv2.imshow("CYBERCAM - Privacy Safe Preview", safe)
            key = cv2.waitKeyEx(1)
            if key == 27:
                break
            if key == 0x700000: mask_enabled = not mask_enabled  # F1 Windows
            elif key == 0x710000: cfg.mirror = not cfg.mirror
            elif key == 0x720000: tracker.recenter()
            elif key == 0x730000: show_hud = not show_hud
            elif key == 0x740000: ai.enabled = not ai.enabled
            elif key == 0x750000: ai.hands_enabled = not ai.hands_enabled
            elif key == 0x760000: ai.objects_enabled = not ai.objects_enabled
            elif key == 0x770000: ai.particles_enabled = not ai.particles_enabled
            elif key == 0x780000:
                ai.visual_preset=cycle_preset(ai.visual_preset);effects.notify(f"PRESET: {ai.visual_preset.upper()}")
                if audio_engine:audio_engine.emit(AE.PRESET_CHANGED,key=f"preset:{ai.visual_preset}")
            elif key == 0x790000: ai.smart_hud=not ai.smart_hud
            elif key == 0x7A0000: ai.event_console=not ai.event_console
            elif key == 0x7B0000: ai.context_engine=not ai.context_engine
            elif key in (ord('g'),ord('G')): ai.gesture_commands=not ai.gesture_commands;effects.notify(f"GESTURE COMMANDS {'ON' if ai.gesture_commands else 'OFF'}")
            elif key in (ord('v'),ord('V')):
                if voice_worker:voice_worker.close();voice_worker=None;ai.voice_commands=False;effects.listening=False;effects.notify("VOICE COMMANDS OFF");log.info("Local voice listener disabled")
                else:
                    try:voice_worker=VoiceCommandWorker(ai.voice_model_path,ai.voice_device_index,cfg.audio.wake_cooldown,cfg.audio.command_window_seconds);ai.voice_commands=True;effects.listening=True;effects.notify("VOICE COMMANDS ON");log.info("Local voice listener enabled")
                    except Exception as exc:log.warning("Voice commands unavailable: %s",exc);effects.notify("VOICE MODULE UNAVAILABLE")
            elif key in (ord('a'),ord('A')):
                cfg.audio.enabled=not cfg.audio.enabled
                if cfg.audio.enabled and audio_engine is None:
                    try:audio_engine=AudioEngine(cfg.audio,lambda:ai.visual_preset);effects.audio_enabled=True;effects.event_sink=audio_event;effects.notify("AUDIO ENGINE ONLINE","activation")
                    except Exception as exc:log.warning("Audio engine unavailable: %s",exc);cfg.audio.enabled=False
                elif not cfg.audio.enabled and audio_engine:
                    audio_engine.close();audio_engine=None;effects.audio_enabled=False
            elif key in (ord('b'),ord('B')):
                if cfg.energy_blade.keyboard_activation:
                    before=effects.blade.state.value if effects.blade else "OFF";ok=effects.toggle_blade();after=effects.blade.state.value if effects.blade else "OFF"
                    if ok:effects.notify("BLADE ARMING" if after=="CHARGING" else "BLADE DEACTIVATING");log.info("Energy blade keyboard toggle: %s -> %s",before,after)
                    else:effects.notify("BLADE ERROR: SHOW ONE HAND");log.warning("Energy blade toggle ignored: no tracked hand available")
            elif key in (ord('t'),ord('T')): cfg.audio.voice_responses=not cfg.audio.voice_responses;effects.voice_enabled=cfg.audio.voice_responses;effects.notify(f"VOICE RESPONSES {'ON' if cfg.audio.voice_responses else 'OFF'}")
            elif key == ord('['):
                cfg.audio.master_volume=max(0,cfg.audio.master_volume-.05)
                if audio_engine:audio_engine.set_master_volume(cfg.audio.master_volume)
            elif key == ord(']'):
                cfg.audio.master_volume=min(1,cfg.audio.master_volume+.05)
                if audio_engine:audio_engine.set_master_volume(cfg.audio.master_volume)
            elif key == ord('1'): ai.face_effects_enabled = not ai.face_effects_enabled
            elif key == ord('2'): ai.hands_enabled = not ai.hands_enabled
            elif key == ord('3'): ai.objects_enabled = not ai.objects_enabled
            elif key == ord('4'): ai.gestures_enabled = not ai.gestures_enabled
            elif key in (ord('+'), ord('=')): cfg.mask_scale = min(3, cfg.mask_scale + .05)
            elif key in (ord('-'), ord('_')): cfg.mask_scale = max(.5, cfg.mask_scale - .05)
            elif key == 2424832: cfg.mask_x_offset -= 5
            elif key == 2555904: cfg.mask_x_offset += 5
            elif key == 2490368: cfg.mask_y_offset -= 5
            elif key == 2621440: cfg.mask_y_offset += 5
        cfg.mask_enabled = mask_enabled
        save_config(args.config, cfg)
        return 0
    except KeyboardInterrupt:
        log.info("CyberCam stopped by user")
        return 0
    except Exception:
        log.exception("Fatal CyberCam error")
        return 1
    finally:
        if output: output.close()
        if audio_engine: audio_engine.close()
        if voice_worker: voice_worker.close()
        if object_tracker: object_tracker.close()
        if gesture_tracker: gesture_tracker.close()
        if tracker: tracker.close()
        if camera: camera.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    sys.exit(main())
