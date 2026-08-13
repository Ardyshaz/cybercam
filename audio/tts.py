"""Offline Windows SAPI voice synthesis."""
from __future__ import annotations

class VoiceSynthesizer:
    def __init__(self,rate=0,volume=85):
        import comtypes.client
        self.voice=comtypes.client.CreateObject("SAPI.SpVoice");self.voice.Rate=rate;self.voice.Volume=volume
    def speak(self,text):self.voice.Speak(text)
    def start(self,text):self.voice.Speak(text,1)  # SVSFlagsAsync
    def done(self,timeout_ms=25):return bool(self.voice.WaitUntilDone(timeout_ms))
    def stop(self):self.voice.Speak("",3)  # async + purge pending speech
