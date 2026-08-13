from types import SimpleNamespace
import math,cv2,numpy as np
from config import AppConfig,EnergyBladeConfig
from effects.energy_blade import EnergyBladeController,BladeState,COLORS,angle_delta,smooth_angle
from effects.runtime import QualityLevel
from effects.engine import AREffectEngine
from pipeline import sanitize_and_render
from tracker import FaceTransform
from audio.events import AudioEventType,POLICIES
from voice import COMMANDS

def hand(ident="right",gesture="NONE",speed=0,velocity=(0,0),angle=-90):
    wrist=(300.,400.);rad=math.radians(angle);mcp=(wrist[0]+math.cos(rad)*70,wrist[1]+math.sin(rad)*70);pts=[(300.,350.,0)]*21;pts[0]=(*wrist,0);pts[5]=(*mcp,0);pts[9]=(*mcp,0);pts[13]=(*mcp,0);pts[17]=(mcp[0]+40,mcp[1],0);pts[6]=(*mcp,0)
    return SimpleNamespace(id=ident,gesture=gesture,speed=speed,velocity=velocity,palm=(300.,350.),landmarks=pts,fingertips=[(300,340)]*5,handedness=ident,finger_count=0)
def obj(box=(270,20,330,100)):return SimpleNamespace(id=1,label="cell phone",confidence=.8,box=box,velocity=(0,0))

def test_activation_charge_active_and_deactivation_timing():
    events=[];b=EnergyBladeController(EnergyBladeConfig(),lambda n,p:events.append(n));h=hand(gesture="CLOSED_FIST")
    b.update([h],[],0,.03);assert b.state==BladeState.CHARGING
    b.update([h],[],.36,.03);assert b.state==BladeState.ACTIVE and events.count("BLADE_ACTIVATE")==1
    h.gesture="OPEN_PALM";b.update([h],[],.4,.03);assert b.state==BladeState.COOLDOWN
    b.update([h],[],.63,.03);assert b.state==BladeState.OFF

def test_keyboard_activation_with_open_palm_is_not_cancelled_during_charge():
    b=EnergyBladeController(EnergyBladeConfig());h=hand(gesture="OPEN_PALM");assert b.activate(h,0)
    b.update([h],[],.1,.03);assert b.state==BladeState.CHARGING
    b.update([h],[],.36,.03);assert b.state==BladeState.ACTIVE

def test_stable_active_frames_do_not_repeat_activation_audio():
    events=[];b=EnergyBladeController(EnergyBladeConfig(),lambda n,p:events.append(n));h=hand();b.activate(h,0)
    for i in range(100):b.update([h],[],.36+i/30,.03)
    assert events.count("BLADE_CHARGE")==1 and events.count("BLADE_ACTIVATE")==1

def test_last_activated_hand_owns_single_blade():
    b=EnergyBladeController(EnergyBladeConfig());left=hand("left","CLOSED_FIST");right=hand("right","CLOSED_FIST")
    b.update([left,right],[],0,.03);assert b.owner=="left"
    assert b.consumed_hands()=={"left"}

def test_orientation_and_wrapped_smoothing_support_both_hands():
    assert abs(angle_delta(-179,179)-2)<1e-6
    assert abs(angle_delta(smooth_angle(179,-179),179))<2
    for ident in ("left","right"):
        b=EnergyBladeController(EnergyBladeConfig());h=hand(ident,angle=-45);b.activate(h,0);b.update([h],[],.36,.03);assert abs(angle_delta(b.transform.angle,-45))<1

def test_swing_cooldown_and_bounded_trails():
    cfg=EnergyBladeConfig(max_trail_length=5);events=[];b=EnergyBladeController(cfg,lambda n,p:events.append(n));h=hand(speed=900);b.activate(h,0);b.update([h],[],.36,.03)
    for i,angle in enumerate((-30,-140,-20,-150,-10)*20):h=hand(speed=900,angle=angle);b.update([h],[],.4+i*.02,.02,QualityLevel.HIGH)
    assert len(b.trails)<=5 and events.count("BLADE_SWING")<=5

def test_target_alignment_requires_consecutive_lock_frames():
    events=[];b=EnergyBladeController(EnergyBladeConfig(),lambda n,p:events.append(n));h=hand(angle=-90);b.activate(h,0)
    for i in range(3):b.update([h],[obj()],.36+i*.03,.03)
    assert b.target.label=="cell phone" and "BLADE_TARGET_LOCK" in events

def test_preset_colours_and_audio_policies_are_complete():
    assert set(COLORS)=={"cyberpunk","matrix","red_alert","stealth","minimal"}
    for name in ("BLADE_CHARGE","BLADE_ACTIVATE","BLADE_DEACTIVATE","BLADE_SWING","BLADE_TARGET_LOCK","BLADE_ERROR"):assert getattr(AudioEventType,name) in POLICIES
    assert {"activate energy blade","arm blade","deactivate energy blade","blade off","blade status"}<=set(COMMANDS)

def test_dynamic_quality_removes_trails_and_shared_particles_remain_capped():
    cfg=AppConfig();cfg.ai_effects.max_particles=12;engine=AREffectEngine(cfg.ai_effects,blade_config=cfg.energy_blade);h=hand(speed=1000,angle=-90);engine.blade.activate(h,0)
    for i in range(100):
        h=hand(speed=1000,angle=-90+(i%2)*100);engine.update(None,[h],[],.03,18,.36+i*.03)
    engine.blade.update([h],[],4,.03,QualityLevel.MINIMAL)
    assert engine.blade.trails==[] and len(engine.particles.items)<=12

def test_blade_renders_only_on_privacy_sanitized_frame():
    cfg=AppConfig();asset=np.zeros((100,100,4),np.uint8);cv2.rectangle(asset,(25,5),(75,95),(20,10,5,255),-1);raw=np.full((480,640,3),255,np.uint8);face=FaceTransform(320,240,100,130,0);engine=AREffectEngine(cfg.ai_effects,blade_config=cfg.energy_blade);h=hand();engine.update(face,[h],[],.03,30,0);engine.blade.activate(h,0);engine.update(face,[h],[],.36,30,.36)
    out=sanitize_and_render(raw,face,[face],asset,engine,cfg);assert tuple(raw[240,320])==(255,255,255) and tuple(out[240,320])!=(255,255,255)
