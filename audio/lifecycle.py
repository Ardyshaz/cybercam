"""Converts stable vision/privacy transitions into one-shot named events."""
from __future__ import annotations
from .events import AudioEventType as E

class AudioLifecycle:
 def __init__(self,emit):self.emit=emit;self.face=False;self.privacy=None;self.gestures={};self.objects={}
 def update(self,face_locked,privacy_state,hands,objects,scan_states,now):
  if face_locked!=self.face:self.emit(E.FACE_LOCKED if face_locked else E.FACE_LOST);self.face=face_locked
  if privacy_state!=self.privacy:
   mapping={"TRACKING":E.PRIVACY_ACTIVE,"HOLDING":E.PRIVACY_HOLD,"PRIVACY":E.PRIVACY_SHIELD_ENGAGED,"CAMERA ERROR":E.SYSTEM_ERROR}
   if privacy_state in mapping:self.emit(mapping[privacy_state])
   self.privacy=privacy_state
  seen=set()
  for hand in hands:
   seen.add(hand.id);old=self.gestures.get(hand.id,"NONE")
   if hand.id not in self.gestures:self.emit(E.HAND_DETECTED,key=f"hand:{hand.id}")
   if hand.gesture!=old:
    if old!="NONE":self.emit(E.GESTURE_EXIT,{"gesture":old},f"gesture-exit:{hand.id}:{old}")
    if hand.gesture!="NONE":self.emit(E.GESTURE_ENTER,{"gesture":hand.gesture},f"gesture:{hand.id}:{hand.gesture}")
   self.gestures[hand.id]=hand.gesture
  for ident in set(self.gestures)-seen:self.gestures.pop(ident,None)
  visible={o.id for o in objects}
  for obj in objects:
   phase=scan_states[obj.id].phase(now) if obj.id in scan_states else "TRACKING LOCKED";old=self.objects.get(obj.id)
   if old is None:self.emit(E.OBJECT_DETECTED,{"label":obj.label},f"object:{obj.id}");self.emit(E.SCAN_START,key=f"scan:{obj.id}")
   if phase in {"CLASS IDENTIFIED","TRACKING LOCKED"} and old not in {"CLASS IDENTIFIED","TRACKING LOCKED"}:self.emit(E.OBJECT_IDENTIFIED,{"label":obj.label,"speech":f"{obj.label} identified."},f"identified:{obj.id}")
   if phase=="TRACKING LOCKED" and old!="TRACKING LOCKED":self.emit(E.OBJECT_TRACKING_LOCKED,key=f"locked:{obj.id}");self.emit(E.SCAN_COMPLETE,key=f"complete:{obj.id}")
   self.objects[obj.id]=phase
  for ident in set(self.objects)-visible:self.emit(E.OBJECT_SIGNAL_LOST,key=f"lost:{ident}");self.objects.pop(ident,None)
