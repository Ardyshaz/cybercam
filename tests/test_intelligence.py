from types import SimpleNamespace
import cv2,numpy as np
from commands import GestureCommandController
from config import AppConfig
from effects.placement import boundary_point,overlap,place_callout
from effects.presets import ORDER,cycle_preset
from effects.runtime import EventFeed,ObjectScanManager,QualityController,QualityLevel,context_label,smooth_point
from effects.particles import ParticleSystem
from effects.engine import AREffectEngine
from pipeline import sanitize_and_render
from tracker import FaceTransform

def hand(gesture="NONE",palm=(100,100),speed=0,ident=1):return SimpleNamespace(id=ident,gesture=gesture,palm=palm,speed=speed)
def obj(ident=1,box=(90,90,140,160),velocity=(0,0),label="cell phone",confidence=.9):return SimpleNamespace(id=ident,box=box,velocity=velocity,label=label,confidence=confidence)

def test_quality_degrades_and_recovers_with_hysteresis():
    q=QualityController()
    for _ in range(3):q.update(18,.99)
    assert q.level==QualityLevel.HIGH
    q.update(18,.1);assert q.level==QualityLevel.MINIMAL
    for _ in range(5):q.update(30,1)
    assert q.level==QualityLevel.LOW

def test_event_feed_expiry_and_fade():
    feed=EventFeed(2);feed.add("A",0);feed.add("B",1);feed.add("C",2)
    assert [x.text for x in feed.active(2)]==["B","C"]
    assert feed.items[0].alpha(6) < 1
    assert feed.active(9)==[]

def test_object_scan_lifecycle_and_cancel():
    scans=ObjectScanManager(.5);scans.update([obj()],0)
    assert scans.states[1].phase(.3)=="INITIALIZING SCAN"
    assert scans.states[1].phase(2)=="TRACKING LOCKED"
    scans.update([],2);assert scans.states[1].phase(2)=="SIGNAL LOST"
    scans.update([],2.6);assert 1 not in scans.states

def test_collision_solver_avoids_anchor_and_screen_edges():
    anchor=(90,90,140,140);box=place_callout(anchor,(70,30),(300,200),[anchor])
    assert overlap(box,anchor)==0
    assert box[0]>=0 and box[1]>=0 and box[2]<=300 and box[3]<=200
    point=boundary_point(box,(115,115));assert box[0]<=point[0]<=box[2]

def test_anchor_smoothing_is_between_positions():
    p=smooth_point((0,0),(100,100),.05)
    assert 0<p[0]<100 and p[0]==p[1]

def test_context_classification_is_conservative():
    assert context_label([],[])=="ENVIRONMENT MONITORING"
    assert context_label([hand("PINCH")],[])=="MANIPULATION"
    assert context_label([hand(palm=(105,105))],[obj()])=="DEVICE INTERACTION"
    assert context_label([hand("POINTING")],[obj()])=="TARGETING"

def test_gesture_command_enter_and_cooldown():
    c=GestureCommandController(1.5)
    assert c.update([hand("OPEN_PALM")],0)[0][0]=="OPEN_PALM"
    assert c.update([hand("OPEN_PALM")],.2)==[]
    c.update([hand("NONE")],.3)
    assert c.update([hand("OPEN_PALM")],1)==[]
    assert c.update([hand("OPEN_PALM")],2)==[]  # still active, no repeated command

def test_presets_cycle_in_declared_order():
    value=ORDER[0]
    for expected in ORDER[1:]:value=cycle_preset(value);assert value==expected
    assert cycle_preset(value)==ORDER[0]

def test_directional_particles_trail_behind_motion():
    particles=ParticleSystem(5);particles.emit(0,0,5,100,direction=(1000,0))
    assert all(p.vx<0 for p in particles.items)
    particles.trim(2);assert len(particles.items)==2

def test_point_selects_and_pinch_drag_moves_object_callout():
    cfg=AppConfig().ai_effects;engine=AREffectEngine(cfg);objects=[obj(1,(10,10,30,30)),obj(2,(200,200,240,240))]
    engine.update(None,[],objects,.03,30,1)
    assert engine.select_nearest_object((225,225))==2
    engine.drag_selected((300,300));assert engine.manual_callouts[2]==(328,259)

def test_pointing_auto_acquires_nearest_target_once_and_reports_loss():
    cfg=AppConfig().ai_effects;events=[];engine=AREffectEngine(cfg,lambda kind,text:events.append((kind,text)))
    pointing=hand("POINTING",(220,220));pointing.fingertips=[(0,0),(225,225)];pointing.velocity=(0,0);pointing.handedness="right";pointing.landmarks=[(0,0,0)]*21;pointing.finger_count=1
    targets=[obj(1,(10,10,30,30)),obj(2,(200,200,240,240))]
    engine.update(None,[pointing],targets,.03,30,1);engine.update(None,[pointing],targets,.03,30,1.1)
    assert engine.selected_id==2 and [kind for kind,_ in events].count("target_acquired")==1
    engine.update(None,[pointing],[],.03,30,1.2)
    assert engine.selected_id is None and events[-1][0]=="target_lost"

def test_all_decorative_feature_combinations_keep_privacy_mask():
    raw=np.full((240,320,3),255,np.uint8);asset=np.zeros((100,100,4),np.uint8);cv2.rectangle(asset,(25,5),(75,95),(20,10,5,255),-1)
    face=FaceTransform(160,120,80,100,0)
    for enabled in (False,True):
        cfg=AppConfig();cfg.ai_effects.enabled=enabled;cfg.ai_effects.voice_commands=enabled;cfg.ai_effects.gesture_commands=enabled
        out=sanitize_and_render(raw,face,[face],asset,None,cfg,decorative=False)
        assert tuple(out[120,160]) != (255,255,255)
