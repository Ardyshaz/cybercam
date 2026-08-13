"""Optional local Vosk wake-word and allowlisted command recognizer."""
from __future__ import annotations
from dataclasses import dataclass
from array import array
import json,logging,queue,threading,time
from pathlib import Path

COMMANDS=("initiate coding protocol","status report","system status","show hud","hide hud","enable particles","disable particles","activate cyber mode","cyberpunk mode","matrix mode","red alert","stealth mode","minimal mode","activate energy blade","arm blade","deactivate energy blade","blade off","blade status")
@dataclass(slots=True)
class VoiceResult:type:str;text:str=""

class VoiceCommandWorker:
 def __init__(self,model_path,device=None,wake_cooldown=1.5,command_window=4):
  try:
   import sounddevice as sd
   from vosk import KaldiRecognizer,Model
  except ImportError as exc:raise RuntimeError("optional Vosk voice dependency is not installed") from exc
  if not Path(model_path).is_dir():raise RuntimeError(f"voice model missing: {model_path}")
  grammar=["jarvis"]+[f"jarvis {x}" for x in COMMANDS]+list(COMMANDS)+["[unk]"]
  self.sd=sd;self.device=device;self.audio=queue.Queue(maxsize=32);self.results=queue.SimpleQueue();self.stop_event=threading.Event();self.wake_cooldown=wake_cooldown;self.command_window=command_window;self.last_wake=-1e9;self.armed_until=0;self.signal_peak=0.0
  self.recognizer=KaldiRecognizer(Model(str(model_path)),16000,json.dumps(grammar));self.thread=threading.Thread(target=self._run,name="cybercam-voice",daemon=True);self.thread.start()
 def _audio(self,indata,frames,time_info,status):
  samples=array('h',bytes(indata));self.signal_peak=max((abs(value) for value in samples),default=0)/32768
  try:self.audio.put_nowait(bytes(indata))
  except queue.Full:pass
 def _wake(self,now):
  if now-self.last_wake>=self.wake_cooldown:self.last_wake=now;self.armed_until=now+self.command_window;self.results.put(VoiceResult("WAKE"))
 def _consume(self,text,now):
  words=text.strip().lower();has_wake=words=="jarvis" or words.startswith("jarvis ")
  if has_wake:self._wake(now);words=words.removeprefix("jarvis").strip()
  if words in COMMANDS and (has_wake or now<=self.armed_until):self.results.put(VoiceResult("COMMAND",words));self.armed_until=0
  elif words and now<=self.armed_until and words not in {"jarvis","[unk]"}:self.results.put(VoiceResult("ERROR",words))
 def _run(self):
  try:
   with self.sd.RawInputStream(samplerate=16000,blocksize=4000,device=self.device,dtype="int16",channels=1,callback=self._audio):
    while not self.stop_event.is_set():
     try:data=self.audio.get(timeout=.2)
     except queue.Empty:continue
     now=time.monotonic()
     if self.recognizer.AcceptWaveform(data):self._consume(json.loads(self.recognizer.Result()).get("text",""),now)
     else:
      partial=json.loads(self.recognizer.PartialResult()).get("partial","")
      if partial=="jarvis":self._wake(now)
  except Exception:logging.getLogger("voice").exception("Local voice worker stopped")
 def poll(self):
  out=[]
  while True:
   try:out.append(self.results.get_nowait())
   except queue.Empty:return out
 def signal_active(self):return self.signal_peak>.001
 def close(self):self.stop_event.set();self.thread.join(timeout=1)
