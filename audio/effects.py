"""Cached WAV loader with generated local fallback and preset styling."""
from __future__ import annotations
from pathlib import Path
import wave,numpy as np
RATE=44100
ALIASES={"boot":"activation","confirm":"success","cancel":"shutdown","scan_start":"scan","scan_beep":"ack","scan_complete":"success","system_online":"activation","system_ready":"success","alert":"warning","error":"warning","wake":"activation","processing":"scan","thinking":"scan","gesture_confirm":"ack","target_lock":"select","energy_pulse":"warning","shield":"shutdown","blade_charge":"scan","blade_activate":"activation","blade_deactivate":"shutdown","blade_swing":"select","blade_target_lock":"success"}
PATHS={"boot":"ui","confirm":"ui","cancel":"ui","select":"ui","scan_start":"scanner","scan_beep":"scanner","scan_complete":"scanner","system_online":"system","system_ready":"system","warning":"system","alert":"system","error":"system","wake":"ai","processing":"ai","thinking":"ai","success":"ai","gesture_confirm":"gestures","target_lock":"gestures","energy_pulse":"gestures","shield":"system","activation":"ai","scan":"scanner","ack":"ui","shutdown":"system","blade_charge":"blade","blade_activate":"blade","blade_deactivate":"blade","blade_swing":"blade","blade_target_lock":"blade"}
PRESET_GAIN={"cyberpunk":1,"matrix":.8,"red_alert":1.1,"stealth":.35,"minimal":.55}
def _tone(freq,duration,volume=.25,sweep=0):
 t=np.arange(int(RATE*duration),dtype=np.float32)/RATE;phase=2*np.pi*(freq*t+sweep*t*t/(2*max(duration,1e-3)));env=np.minimum(1,t/.015)*np.minimum(1,(duration-t)/.06);return (np.sin(phase)*env*volume).astype(np.float32)
def _join(*parts):return np.concatenate(parts).astype(np.float32)
GENERATED={"activation":lambda:_join(_tone(620,.09,.22,500),_tone(1180,.13,.2)),"scan":lambda:_tone(280,.32,.16,1300),"success":lambda:_join(_tone(660,.1,.2),_tone(880,.1,.2),_tone(1320,.18,.22)),"warning":lambda:_join(_tone(190,.18,.25),np.zeros(int(RATE*.06),np.float32),_tone(150,.24,.25)),"select":lambda:_join(_tone(900,.06,.17),_tone(1350,.08,.18)),"ack":lambda:_tone(760,.1,.16,280),"shutdown":lambda:_tone(850,.24,.18,-650)}
_CACHE={}
def generate(name,preset="cyberpunk"):
 key=(name,preset)
 if key in _CACHE:return _CACHE[key]
 path=Path("assets/audio")/PATHS.get(name,"ui")/(name+".wav")
 try:
  with wave.open(str(path),"rb") as wav:
   raw=wav.readframes(wav.getnframes());data=np.frombuffer(raw,dtype=np.int16).astype(np.float32)/32768
 except Exception:
  base=ALIASES.get(name,name);data=GENERATED.get(base,GENERATED["ack"])()
 data=(data*PRESET_GAIN.get(preset,1)).clip(-1,1).astype(np.float32);_CACHE[key]=data;return data
EFFECTS=GENERATED
