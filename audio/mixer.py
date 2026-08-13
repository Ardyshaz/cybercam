from __future__ import annotations
import threading,time

class AudioMixer:
    def __init__(self,volume=.65,device=None):
        import sounddevice as sd
        self.sd,self.volume,self.device=sd,max(0,min(1,volume)),device;self._lock=threading.Lock();self._stopped=False
        if device is not None:
            try:sd.query_devices(device,"output")
            except Exception:self.device=None
    def set_volume(self,value):self.volume=max(0,min(1,value))
    def play(self,samples,rate=44100,gain=1):
        with self._lock:self._stopped=False;self.sd.play(samples*self.volume*gain,rate,device=self.device,blocking=False)
        duration=len(samples)/rate;end=time.monotonic()+duration
        while time.monotonic()<end and not self._stopped:time.sleep(.01)
    def stop(self):
        self._stopped=True
        try:self.sd.stop()
        except Exception:pass
