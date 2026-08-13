"""Deterministic runtime state for the intelligence HUD."""
from __future__ import annotations
from dataclasses import dataclass
from enum import IntEnum
import math


class QualityLevel(IntEnum):
    MINIMAL = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3


class QualityController:
    """FPS quality scaling with delayed recovery to prevent oscillation."""
    def __init__(self):
        self.level = QualityLevel.HIGH
        self._low_time = self._high_time = 0.0

    @staticmethod
    def desired(fps: float) -> QualityLevel:
        if fps < 19: return QualityLevel.MINIMAL
        if fps < 23: return QualityLevel.LOW
        if fps < 27: return QualityLevel.MEDIUM
        return QualityLevel.HIGH

    def update(self, fps: float, dt: float) -> QualityLevel:
        target = self.desired(fps)
        if target < self.level:
            self._low_time += dt; self._high_time = 0
            if self._low_time >= 3:
                self.level = target; self._low_time = 0
        elif target > self.level:
            self._high_time += dt; self._low_time = 0
            if self._high_time >= 5:
                self.level = QualityLevel(self.level + 1); self._high_time = 0
        else:
            self._low_time = self._high_time = 0
        return self.level


@dataclass(slots=True)
class SystemEvent:
    text: str
    created: float
    lifetime: float = 6.0

    def alpha(self, now: float) -> float:
        age = now - self.created
        if age < 0 or age >= self.lifetime: return 0.0
        return min(1.0, (self.lifetime - age) / 2.0)


class EventFeed:
    def __init__(self, maximum: int = 6): self.maximum, self.items = maximum, []
    def add(self, text: str, now: float):
        if self.items and self.items[-1].text == text and now-self.items[-1].created < .75: return
        self.items.append(SystemEvent(text, now)); self.items = self.items[-self.maximum:]
    def active(self, now: float):
        self.items = [item for item in self.items if item.alpha(now) > 0]
        return self.items


@dataclass(slots=True)
class ScanState:
    first_seen: float
    last_seen: float
    lost_since: float | None = None
    def phase(self, now: float) -> str:
        if self.lost_since is not None: return "SIGNAL LOST"
        age=now-self.first_seen
        if age < .25:return "OBJECT DETECTED"
        if age < .55:return "INITIALIZING SCAN"
        if age < .9:return "ANALYZING"
        if age < 1.15:return "CLASS IDENTIFIED"
        return "TRACKING LOCKED"


class ObjectScanManager:
    def __init__(self, hold_seconds: float=.5): self.states={};self.hold=hold_seconds
    def update(self, objects, now: float):
        visible={o.id for o in objects}
        for o in objects:
            state=self.states.setdefault(o.id,ScanState(now,now));state.last_seen=now;state.lost_since=None
        for ident,state in list(self.states.items()):
            if ident not in visible:
                if state.lost_since is None:state.lost_since=now
                elif now-state.lost_since>self.hold:del self.states[ident]
        return self.states


def smooth_point(previous, current, dt: float, responsiveness: float=12):
    if previous is None:return tuple(map(float,current))
    a=1-math.exp(-responsiveness*max(0,dt))
    return (previous[0]+(current[0]-previous[0])*a,previous[1]+(current[1]-previous[1])*a)


def context_label(hands, objects) -> str:
    if not hands:return "ENVIRONMENT MONITORING"
    for h in hands:
        if h.gesture in {"POINTING","POINTING_UP"} and objects:return "TARGETING"
        if h.gesture=="PINCH":return "MANIPULATION"
        for o in objects:
            x1,y1,x2,y2=o.box;px,py=h.palm
            margin=max(x2-x1,y2-y1)*.35
            if x1-margin<=px<=x2+margin and y1-margin<=py<=y2+margin:return "DEVICE INTERACTION"
        if h.speed>650:return "MOTION EVENT"
    return "HAND INTERACTION"
