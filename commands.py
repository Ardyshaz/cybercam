"""Debounced gesture/voice controls limited to decorative CyberCam state."""
from __future__ import annotations

class GestureCommandController:
    def __init__(self,cooldown=1.5):self.cooldown=cooldown;self.active={};self.last={};self.selected=None
    def update(self,hands,now):
        actions=[];seen=set()
        for hand in hands:
            key=hand.id;gesture=hand.gesture;seen.add(key);previous=self.active.get(key,"NONE")
            if gesture not in {"NONE",previous} and now-self.last.get(gesture,-1e9)>=self.cooldown:
                actions.append((gesture,hand));self.last[gesture]=now
            self.active[key]=gesture
        for key in set(self.active)-seen:self.active.pop(key,None)
        return actions
