import numpy as np
import pytest
from audio.effects import EFFECTS,generate,PRESET_GAIN
from audio.events import AudioEvent,AudioEventType,POLICIES
from audio.lifecycle import AudioLifecycle
from effects.runtime import ScanState
from types import SimpleNamespace
from voice import VoiceCommandWorker
import queue,time
from config import AppConfig,AudioConfig

def test_generated_effects_are_finite_mono_audio():
    for name in EFFECTS:
        samples=generate(name)
        assert samples.dtype==np.float32 and samples.ndim==1 and len(samples)>100
        assert np.isfinite(samples).all() and np.max(np.abs(samples))<=1

def test_audio_event_priority_order():
    low=AudioEvent(priority=1,type=AudioEventType.HAND_DETECTED);high=AudioEvent(priority=9,type=AudioEventType.PRIVACY_SHIELD_ENGAGED)
    assert high<low

def test_audio_configuration_is_local_safe_default():
    cfg=AppConfig().validate().audio
    assert cfg.enabled and cfg.voice_responses and cfg.object_sounds
    assert cfg.audio_output_device is None

@pytest.mark.parametrize("field,value",[("sfx_volume",1.1),("tts_rate",20),("queue_limit",0),("audio_output_device",-1)])
def test_audio_configuration_rejects_invalid_values(field,value):
    cfg=AudioConfig();setattr(cfg,field,value)
    with pytest.raises(ValueError):cfg.validate()

def test_privacy_has_higher_priority_than_decorative_events():
    assert POLICIES[AudioEventType.PRIVACY_SHIELD_ENGAGED].priority>POLICIES[AudioEventType.GESTURE_ENTER].priority

def test_100_active_gesture_frames_emit_one_enter_sound():
    events=[];life=AudioLifecycle(lambda event,payload=None,key=None:events.append(event))
    hand=SimpleNamespace(id="right",gesture="OPEN_PALM")
    for frame in range(100):life.update(True,"TRACKING",[hand],[],{},frame/30)
    assert events.count(AudioEventType.GESTURE_ENTER)==1

def test_object_tracking_for_ten_seconds_does_not_repeat_detection():
    events=[];life=AudioLifecycle(lambda event,payload=None,key=None:events.append(event));obj=SimpleNamespace(id=7,label="cell phone")
    state=ScanState(0,0)
    for second in range(11):state.last_seen=second;life.update(True,"TRACKING",[],[obj],{7:state},second)
    assert events.count(AudioEventType.OBJECT_DETECTED)==1
    assert events.count(AudioEventType.OBJECT_IDENTIFIED)==1

def test_wake_and_command_window_without_microphone():
    worker=VoiceCommandWorker.__new__(VoiceCommandWorker);worker.results=__import__('queue').SimpleQueue();worker.wake_cooldown=1.5;worker.command_window=4;worker.last_wake=-1e9;worker.armed_until=0
    worker._consume("jarvis",0);worker._consume("jarvis",.2);worker._consume("show hud",1)
    results=[]
    while not worker.results.empty():results.append(worker.results.get())
    assert [r.type for r in results]==["WAKE","COMMAND"]

def test_preset_audio_mapping_changes_gain():
    assert PRESET_GAIN["red_alert"]>PRESET_GAIN["cyberpunk"]>PRESET_GAIN["stealth"]

def test_event_submission_is_non_blocking_and_cooldown_deduplicates():
    from audio.engine import AudioEngine
    engine=AudioEngine.__new__(AudioEngine);engine.cfg=AppConfig().audio;engine.queue=queue.PriorityQueue(12);engine.last={};engine.last_type={};engine.pending=set();engine.clock=lambda:10;engine.current=None;engine.metrics={"submitted":0,"dropped":0,"coalesced":0,"evicted":0}
    start=time.perf_counter();assert engine.emit(AudioEventType.GESTURE_ENTER,{"gesture":"OPEN_PALM"},"same")
    assert not engine.emit(AudioEventType.GESTURE_ENTER,{"gesture":"OPEN_PALM"},"same")
    assert time.perf_counter()-start<.02 and engine.queue.qsize()==1

def test_pending_duplicate_is_coalesced_before_queue_fills():
    from audio.engine import AudioEngine
    engine=AudioEngine.__new__(AudioEngine);engine.cfg=AppConfig().audio;engine.queue=queue.PriorityQueue(4);engine.last={};engine.last_type={};engine.pending=set();engine.clock=lambda:20;engine.current=None;engine.metrics={"submitted":0,"dropped":0,"coalesced":0,"evicted":0}
    assert engine.emit(AudioEventType.OBJECT_TRACKING_LOCKED,key="same-object")
    for _ in range(100):assert not engine.emit(AudioEventType.OBJECT_TRACKING_LOCKED,key="same-object")
    assert engine.queue.qsize()==1 and engine.metrics["coalesced"]==100
