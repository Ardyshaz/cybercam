"""Priority, cooldown, ducking and telemetry for local audio."""
from __future__ import annotations
import heapq,logging,queue,threading,time
from .events import AudioEvent,AudioEventType,POLICIES
from .effects import generate
from .mixer import AudioMixer
from .tts import VoiceSynthesizer

class AudioEngine:
 def __init__(self,config,preset_getter=lambda:"cyberpunk",clock=time.monotonic):
  self.cfg=config;self.preset_getter=preset_getter;self.clock=clock;self.queue=queue.PriorityQueue(maxsize=config.queue_limit);self.stop_event=threading.Event();self.last={};self.last_type={};self.pending=set();self.log=logging.getLogger("audio");self.current=None;self.tts=None;self.last_queue_warning=-1e9;self.metrics={"submitted":0,"played":0,"dropped":0,"coalesced":0,"evicted":0,"queue_latency_ms":[],"tts_ms":[]}
  try:self.mixer=AudioMixer(config.master_volume*config.sfx_volume,config.audio_output_device)
  except Exception as exc:self.log.warning("Audio output unavailable: %s",exc);self.mixer=None
  self.thread=threading.Thread(target=self._run,name="cybercam-audio",daemon=True);self.thread.start();self.log.info("Local audio engine initialized")
 def emit(self,event_type,payload=None,key=None,scheduled=0):
  if not self.cfg.enabled:return False
  policy=POLICIES[event_type]
  if policy.group=="gesture" and not self.cfg.gesture_sounds:return False
  if policy.group=="object" and not self.cfg.object_sounds:return False
  if policy.group=="face" and not self.cfg.face_transition_sounds:return False
  if policy.group=="privacy" and not self.cfg.privacy_sounds:return False
  now=self.clock();identity=key or event_type.name
  if identity in getattr(self,"pending",set()):self.metrics["coalesced"]=self.metrics.get("coalesced",0)+1;return False
  if now-self.last.get(identity,-1e9)<policy.cooldown:return False
  if policy.group in {"gesture","object","face"} and now-getattr(self,"last_type",{}).get(event_type,-1e9)<policy.cooldown:return False
  event=AudioEvent(type=event_type,payload=payload or {},key=identity,scheduled=scheduled)
  if self.current and event.priority>self.current.priority and POLICIES[self.current.type].interruptible:
   if self.mixer:self.mixer.stop()
  critical=event.priority>=8
  if not critical and self.queue.qsize()>=max(1,self.queue.maxsize-3):self.metrics["dropped"]+=1;return False
  if critical and self.queue.full():
   with self.queue.mutex:
    candidates=[item for item in self.queue.queue if item.priority<event.priority]
    if candidates:
     victim=min(candidates,key=lambda item:(item.priority,-item.created));self.queue.queue.remove(victim);heapq.heapify(self.queue.queue);self.queue.unfinished_tasks=max(0,self.queue.unfinished_tasks-1);getattr(self,"pending",set()).discard(victim.key);self.metrics["evicted"]+=1;self.queue.not_full.notify()
  try:
   self.queue.put_nowait(event);self.last[identity]=now;getattr(self,"last_type",{})[event_type]=now;getattr(self,"pending",set()).add(identity);self.metrics["submitted"]+=1;return True
  except queue.Full:
   self.metrics["dropped"]+=1
   if now-getattr(self,"last_queue_warning",-1e9)>=5:self.log.warning("Audio event queue saturated; non-critical events are being coalesced");self.last_queue_warning=now
   return False
 def _speech(self,event,policy):
  if not self.cfg.voice_responses:return None
  if event.type in {AudioEventType.OBJECT_DETECTED,AudioEventType.OBJECT_IDENTIFIED,AudioEventType.OBJECT_TRACKING_LOCKED} and not self.cfg.object_voice:return None
  return event.payload.get("speech",policy.speech)
 def _run(self):
  com=None
  if self.cfg.voice_responses:
   try:
    import comtypes as com;com.CoInitialize();self.tts=VoiceSynthesizer(self.cfg.tts_rate,int(self.cfg.master_volume*self.cfg.voice_volume*100))
   except Exception as exc:self.log.warning("Offline TTS disabled: %s",exc)
  while not self.stop_event.is_set():
   try:event=self.queue.get(timeout=.2)
   except queue.Empty:continue
   delay=(event.scheduled or 0)-self.clock()
   if delay>0:
    self.queue.put(event);self.queue.task_done();self.stop_event.wait(min(.05,delay));continue
   policy=POLICIES[event.type];self.current=event;self.metrics["queue_latency_ms"].append(max(0,(self.clock()-event.created)*1000))
   try:
    speech=self._speech(event,policy)
    gain=policy.gain*(self.cfg.duck_volume if speech and self.cfg.audio_ducking else 1)
    effect=policy.effect
    if event.type==AudioEventType.GESTURE_ENTER:
     effect={"OPEN_PALM":"gesture_confirm","POINTING":"target_lock","POINTING_UP":"target_lock","PINCH":"select","CLOSED_FIST":"energy_pulse","VICTORY":"confirm","OK":"confirm","WAVE":"ack"}.get(event.payload.get("gesture"),effect)
    if effect and self.mixer:self.mixer.play(generate(effect,self.preset_getter()),gain=gain)
    if speech and self.tts:
     start=self.clock();self.tts.start(speech)
     while not self.tts.done(25) and not self.stop_event.is_set():
      with self.queue.mutex:next_event=self.queue.queue[0] if self.queue.queue else None
      if next_event and next_event.priority>event.priority:self.tts.stop();break
     self.metrics["tts_ms"].append((self.clock()-start)*1000)
    self.metrics["played"]+=1
   except Exception:self.log.exception("Audio event playback failed")
   finally:self.current=None;getattr(self,"pending",set()).discard(event.key);self.queue.task_done()
  if com:com.CoUninitialize()
 def set_master_volume(self,value):
  self.cfg.master_volume=max(0,min(1,value))
  if self.mixer:self.mixer.set_volume(self.cfg.master_volume*self.cfg.sfx_volume)
 def close(self):
  self.stop_event.set()
  if self.mixer:self.mixer.stop()
  self.thread.join(timeout=2)
