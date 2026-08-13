"""Headless benchmark using the installed local inference models and full AR renderer."""
from __future__ import annotations
import sys,time
from pathlib import Path
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from config import load_config
from tracker import FaceTracker,FaceTransform
from vision import GestureTracker,ObjectTracker,HandState,ObjectState
from effects import AREffectEngine
from mask import load_mask
from pipeline import sanitize_and_render

def main(seconds=10):
    cfg=load_config("config.json");ai=cfg.ai_effects;frame=np.zeros((cfg.height,cfg.width,3),np.uint8)
    face=FaceTracker(cfg.model_path,cfg.max_faces,cfg.inference_width,cfg.smoothing);asset=load_mask(cfg.mask_path)
    hands=GestureTracker(ai.gesture_model_path,ai.minimum_confidence,ai.gesture_hold_frames,ai.gesture_release_frames,ai.hand_tracking_fps)
    objects=ObjectTracker(ai.object_model_path,ai.object_minimum_confidence,ai.object_detection_fps,ai.object_hold_ms,ai.object_inference_size,ai.object_candidate_confidence,ai.object_confirmation_frames);effects=AREffectEngine(ai,blade_config=cfg.energy_blade)
    synthetic_face=FaceTransform(cfg.width*.5,cfg.height*.42,220,270,5,4,-2,1)
    landmarks=[(cfg.width*.72,cfg.height*.55,0)]*21
    fingertips=[(cfg.width*.72+i*12,cfg.height*.42-i*5) for i in range(5)]
    synthetic_hands=[HandState("right","right",landmarks,(cfg.width*.72,cfg.height*.55),landmarks[0][:2],fingertips,0,(500,80),506,"OPEN_PALM",.95,5,1)]
    synthetic_objects=[ObjectState(1,"cell phone",.97,(850,300,1030,580),(140,0),1)]
    effects.blade.activate(synthetic_hands[0],0)
    count=0;start=previous=time.perf_counter();stage=[];period=1/cfg.fps;deadline=start;measured_fps=cfg.fps;fps_epoch=start;fps_count=0
    try:
        while time.perf_counter()-start<seconds:
            tick=time.perf_counter();ts=time.monotonic_ns()//1_000_000
            face.submit(frame,ts);hands.submit(frame,ts);objects.submit(frame,ts)
            face.latest();hands.latest();objects.latest()
            effects.update(synthetic_face,synthetic_hands,synthetic_objects,tick-previous,measured_fps,tick)
            sanitize_and_render(frame,synthetic_face,[synthetic_face],asset,effects,cfg,True)
            previous=tick;count+=1;fps_count+=1;stage.append((time.perf_counter()-tick)*1000)
            if tick-fps_epoch>=1:measured_fps=fps_count/(tick-fps_epoch);fps_count=0;fps_epoch=tick
            deadline+=period;remaining=deadline-time.perf_counter()
            if remaining>0:time.sleep(remaining)
        elapsed=time.perf_counter()-start;fps=count/elapsed;ordered=sorted(stage)
        mean=sum(stage)/len(stage);p95=ordered[int(len(ordered)*.95)];capacity=1000/max(mean,1e-6)
        print(f"Intelligence benchmark: {fps:.1f} paced FPS; workload mean {mean:.2f} ms; p95 {p95:.2f} ms; capacity {capacity:.1f} FPS")
        return 0 if fps>=24 and p95<=1000/24 else 2
    finally:objects.close();hands.close();face.close()
if __name__=="__main__":raise SystemExit(main())
