from __future__ import annotations
from dataclasses import dataclass
import random
import cv2

@dataclass
class Particle:
    x:float;y:float;vx:float;vy:float;life:float;color:tuple

class ParticleSystem:
    def __init__(self,limit=220):self.limit=limit;self.items=[]
    def emit(self,x,y,count,speed=100,color=(255,255,0),direction=None):
        for _ in range(min(count,max(0,self.limit-len(self.items)))):
            if direction is None: vx,vy=random.uniform(-speed,speed),random.uniform(-speed,speed)
            else:
                vx=-direction[0]*random.uniform(.25,.65)+random.uniform(-speed*.12,speed*.12)
                vy=-direction[1]*random.uniform(.25,.65)+random.uniform(-speed*.12,speed*.12)
            self.items.append(Particle(x,y,vx,vy,random.uniform(.3,1),color))
    def update(self,dt):
        for p in self.items:p.x+=p.vx*dt;p.y+=p.vy*dt;p.vx*=.96;p.vy*=.96;p.life-=dt
        self.items=[p for p in self.items if p.life>0]
    def render(self,frame):
        for p in self.items:cv2.circle(frame,(int(p.x),int(p.y)),max(1,int(3*p.life)),p.color,-1,cv2.LINE_AA)
    def trim(self,limit):
        if len(self.items)>limit:self.items=self.items[-limit:]
