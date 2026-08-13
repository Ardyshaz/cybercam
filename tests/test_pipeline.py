import cv2,numpy as np
from config import AppConfig
from pipeline import sanitize_and_render
from tracker import FaceTransform

class SpyEffect:
    def __init__(self):self.center=None
    def render(self,frame):self.center=tuple(frame[120,160]);return frame

def test_effects_receive_already_privacy_sanitized_frame():
    raw=np.full((240,320,3),255,np.uint8);asset=np.zeros((100,100,4),np.uint8);cv2.rectangle(asset,(25,5),(75,95),(20,10,5,255),-1)
    face=FaceTransform(160,120,80,100,0);spy=SpyEffect()
    out=sanitize_and_render(raw,face,[face],asset,spy,AppConfig())
    assert spy.center != (255,255,255)
    assert tuple(out[120,160]) != (255,255,255)
    assert tuple(raw[120,160]) == (255,255,255)
