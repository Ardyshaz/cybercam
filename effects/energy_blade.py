"""Original procedural CyberCam energy blade state and renderer."""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
import math
import cv2,numpy as np
from .placement import place_callout,boundary_point
from .hud import DARK,WHITE,corners
from .runtime import QualityLevel,smooth_point

class BladeState(Enum):OFF="OFF";CHARGING="CHARGING";ACTIVE="ACTIVE";SWINGING="SWINGING";COOLDOWN="COOLDOWN"
COLORS={"cyberpunk":((255,255,255),(255,240,20),(220,40,255)),"matrix":((230,255,230),(60,255,80),(20,180,40)),"red_alert":((255,255,255),(40,100,255),(20,20,220)),"stealth":((235,235,235),(170,150,110),(100,80,70)),"minimal":((255,255,255),(240,240,240),(180,180,180))}

def angle_delta(a,b):return (a-b+180)%360-180
def smooth_angle(previous,current,weight=.8):return current if previous is None else previous+angle_delta(current,previous)*(1-weight)

@dataclass(slots=True)
class BladeTransform:anchor:tuple[float,float];angle:float;length:float;tip:tuple[float,float]

class EnergyBladeController:
 def __init__(self,cfg,event_sink=None):
  self.cfg=cfg;self.event_sink=event_sink;self.state=BladeState.OFF;self.owner=None;self.state_since=0.;self.last_seen=0.;self.angle=None;self.previous_angle=None;self.previous_time=0.;self.last_swing=-1e9;self.power=100.;self.trails=[];self.gestures={};self.target=None;self.alignment_frames=0;self.hud_origin=None;self.transform=None
 def _event(self,name,payload=None):
  if self.event_sink and self.cfg.sound:self.event_sink(name,payload or {})
 def activate(self,hand,now):
  if hand is None:self._event("BLADE_ERROR");return False
  if self.state!=BladeState.OFF:return False
  self.owner=hand.id;self.gestures[hand.id]=hand.gesture;self.state=BladeState.CHARGING;self.state_since=now;self.last_seen=now;self._event("BLADE_CHARGE");return True
 def deactivate(self,now):
  if self.state==BladeState.OFF:return False
  self.state=BladeState.COOLDOWN;self.state_since=now;self._event("BLADE_DEACTIVATE");return True
 def toggle(self,hands,now):
  if self.state==BladeState.OFF:return self.activate(next((h for h in hands if h.id==self.owner),hands[-1] if hands else None),now)
  return self.deactivate(now)
 def consumed_hands(self):return {self.owner} if self.owner and self.state!=BladeState.OFF else set()
 def _gesture_events(self,hands,now):
  visible=set()
  for hand in hands:
   visible.add(hand.id);old=self.gestures.get(hand.id,"NONE");gesture=hand.gesture
   if gesture!=old and gesture!="NONE" and self.cfg.gesture_activation:
    if self.state==BladeState.OFF and gesture in {"CLOSED_FIST","PINCH"}:self.activate(hand,now)
    elif hand.id==self.owner and self.state in {BladeState.ACTIVE,BladeState.SWINGING} and gesture=="OPEN_PALM":self.deactivate(now)
    elif hand.id==self.owner and self.state in {BladeState.ACTIVE,BladeState.SWINGING} and gesture=="PINCH":self.toggle(hands,now)
   self.gestures[hand.id]=gesture
  for key in set(self.gestures)-visible:self.gestures.pop(key,None)
 def update(self,hands,objects,now,dt,quality=QualityLevel.HIGH):
  self._gesture_events(hands,now);hand=next((h for h in hands if h.id==self.owner),None)
  if hand:self.last_seen=now
  elif self.state!=BladeState.OFF and (now-self.last_seen)*1000>self.cfg.hand_loss_grace_ms:self.deactivate(now)
  if self.state==BladeState.CHARGING and (now-self.state_since)*1000>=self.cfg.activation_ms:self.state=BladeState.ACTIVE;self.state_since=now;self._event("BLADE_ACTIVATE")
  if self.state==BladeState.COOLDOWN and (now-self.state_since)*1000>=self.cfg.deactivation_ms:self.state=BladeState.OFF;self.owner=None;self.transform=None;self.trails.clear();self.target=None
  if not hand or self.state==BladeState.OFF:return
  anchor=tuple(map(float,hand.palm));wrist=hand.landmarks[0][:2];mcp=((hand.landmarks[5][0]+hand.landmarks[9][0]+hand.landmarks[13][0])/3,(hand.landmarks[5][1]+hand.landmarks[9][1]+hand.landmarks[13][1])/3)
  measured=math.degrees(math.atan2(mcp[1]-wrist[1],mcp[0]-wrist[0]));self.previous_angle=self.angle;self.angle=smooth_angle(self.angle,measured);angular=abs(angle_delta(self.angle,self.previous_angle or self.angle))/max(dt,.001)
  palm_width=max(math.hypot(hand.landmarks[5][0]-hand.landmarks[17][0],hand.landmarks[5][1]-hand.landmarks[17][1]),35);full_length=min(520,max(190,palm_width*4.6));progress=1
  if self.state==BladeState.CHARGING:progress=min(1,max(.06,(now-self.state_since)/(self.cfg.activation_ms/1000)))
  elif self.state==BladeState.COOLDOWN:progress=max(0,1-(now-self.state_since)/(self.cfg.deactivation_ms/1000))
  length=full_length*progress;rad=math.radians(self.angle);tip=(anchor[0]+math.cos(rad)*length,anchor[1]+math.sin(rad)*length);self.transform=BladeTransform(anchor,self.angle,length,tip)
  swing=self.cfg.swing_effects and hand.speed>=self.cfg.swing_speed and angular>=self.cfg.swing_angular_velocity and (now-self.last_swing)*1000>=self.cfg.swing_cooldown_ms
  if swing:self.last_swing=now;self.state=BladeState.SWINGING;self.state_since=now;self._event("BLADE_SWING")
  elif self.state==BladeState.SWINGING and now-self.state_since>.16:self.state=BladeState.ACTIVE
  moved=not self.trails or math.hypot(tip[0]-self.trails[-1][1][0],tip[1]-self.trails[-1][1][1])>8
  if self.cfg.motion_trails and quality>QualityLevel.MINIMAL:
   if hand.speed>120 and moved:self.trails.append((anchor,tip,now,hand.speed))
   limit=int(self.cfg.max_trail_length*({QualityLevel.HIGH:1,QualityLevel.MEDIUM:.6,QualityLevel.LOW:.25}.get(quality,0)));self.trails=[trail for trail in self.trails if now-trail[2]<.28][-max(1,limit):]
  else:self.trails.clear()
  self.power=max(92,self.power-min(2,hand.speed/1200)) if self.cfg.power_simulation and hand.speed>200 else min(100,self.power+dt*5)
  self._align(objects)
 def _align(self,objects):
  old=self.target;self.target=None
  if not self.cfg.target_alignment or not self.transform:return
  ax,ay=self.transform.anchor;rad=math.radians(self.transform.angle);ux,uy=math.cos(rad),math.sin(rad);best=None
  for obj in objects:
   cx,cy=(obj.box[0]+obj.box[2])/2,(obj.box[1]+obj.box[3])/2;dx,dy=cx-ax,cy-ay;distance=max(math.hypot(dx,dy),1);dot=(dx*ux+dy*uy)/distance
   if dot<=0:continue
   angle=math.degrees(math.acos(max(-1,min(1,dot))))
   if angle<=self.cfg.alignment_cone_degrees and (best is None or angle<best[0]):best=(angle,obj)
  if best:
   angle,obj=best;self.target=obj;self.alignment_frames=self.alignment_frames+1 if angle<=self.cfg.lock_cone_degrees else 0
   if self.alignment_frames==self.cfg.target_lock_frames:self._event("BLADE_TARGET_LOCK",{"label":obj.label})
  else:self.alignment_frames=0
 def render(self,frame,preset,quality,obstacles=()):
  if self.state==BladeState.OFF or not self.transform:return None
  core,body,glow=COLORS.get(preset,COLORS["cyberpunk"]);a=self.transform.anchor;t=self.transform.tip;ax,ay=map(int,a);h,w=frame.shape[:2];x1,y1,x2,y2=max(0,ax-18),max(0,ay-18),min(w,ax+19),min(h,ay+19);grip=frame[y1:y2,x1:x2].copy()
  visible=self.trails[-6:] if quality==QualityLevel.HIGH else self.trails[-3:]
  for index,(start,end,created,speed) in enumerate(visible):
   strength=(index+1)/max(len(visible),1);cv2.line(frame,tuple(map(int,start)),tuple(map(int,end)),glow,max(2,int(8*strength)),cv2.LINE_8)
  widths={QualityLevel.HIGH:(22,11,4),QualityLevel.MEDIUM:(16,9,3),QualityLevel.LOW:(10,7,3),QualityLevel.MINIMAL:(0,6,2)}[quality]
  if widths[0]:cv2.line(frame,tuple(map(int,a)),tuple(map(int,t)),glow,widths[0],cv2.LINE_8)
  cv2.line(frame,tuple(map(int,a)),tuple(map(int,t)),body,widths[1],cv2.LINE_8);cv2.line(frame,tuple(map(int,a)),tuple(map(int,t)),core,widths[2],cv2.LINE_AA)
  if quality==QualityLevel.MINIMAL:return None
  rad=math.radians(self.transform.angle);px,py=-math.sin(rad),math.cos(rad);h1=(int(a[0]-px*15),int(a[1]-py*15));h2=(int(a[0]+px*15),int(a[1]+py*15));cv2.line(frame,h1,h2,(35,25,45),12,cv2.LINE_AA);cv2.circle(frame,tuple(map(int,a)),7,body,-1,cv2.LINE_AA);cv2.circle(frame,tuple(map(int,a)),3,core,-1)
  if grip.size:
   mask=np.zeros(grip.shape[:2],np.uint8);cv2.ellipse(mask,(mask.shape[1]//2,mask.shape[0]//2),(8,12),self.transform.angle,0,360,255,-1);roi=frame[y1:y2,x1:x2];np.copyto(roi,grip,where=mask[...,None].astype(bool))
  if not self.cfg.hud:return None
  anchor=(a[0]-20,a[1]-20,a[0]+20,a[1]+20);box=place_callout(anchor,(235,106),(frame.shape[1],frame.shape[0]),obstacles,self.hud_origin);self.hud_origin=smooth_point(self.hud_origin,(box[0],box[1]),.03);x,y=self.hud_origin;box=(x,y,x+235,y+106);start=boundary_point(box,a);cv2.line(frame,tuple(map(int,start)),tuple(map(int,a)),body,1,cv2.LINE_AA);cv2.rectangle(frame,(int(x),int(y)),(int(x+235),int(y+106)),DARK,-1);corners(frame,box,glow,14)
  target=(f"TARGET: {self.target.label.upper()} {'LOCKED' if self.alignment_frames>=self.cfg.target_lock_frames else 'ALIGNING'}" if self.target else "TARGET: NONE")
  for i,text in enumerate(("ENERGY BLADE",f"STATUS: {self.state.value}",f"POWER: {self.power:.0f}%",target)):
   cv2.putText(frame,text,(int(x+10),int(y+23+i*23)),cv2.FONT_HERSHEY_SIMPLEX,.4,body if i==0 else WHITE,1,cv2.LINE_AA)
  return box
