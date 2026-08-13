import cv2
import numpy as np

import mask
from tracker import FaceTransform


def test_mask_negates_landmark_roll_for_opencv(monkeypatch):
    seen=[]
    original=cv2.getRotationMatrix2D
    def spy(center,angle,scale):
        seen.append(angle)
        return original(center,angle,scale)
    monkeypatch.setattr(cv2,"getRotationMatrix2D",spy)
    frame=np.zeros((240,320,3),np.uint8)
    asset=np.zeros((100,100,4),np.uint8);asset[20:80,30:70]=(20,10,5,255)
    mask.render_face_mask(frame,FaceTransform(160,120,80,100,17),asset)
    assert seen==[-17]
