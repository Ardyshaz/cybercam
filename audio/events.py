"""Named audio events and their local playback policies."""
from __future__ import annotations
from dataclasses import dataclass,field
from enum import Enum,auto
import time

class AudioEventType(Enum):
    VOICE_WAKE=auto();VOICE_COMMAND_RECEIVED=auto();VOICE_PROCESSING=auto();VOICE_SUCCESS=auto();VOICE_ERROR=auto()
    FACE_LOCKED=auto();FACE_LOST=auto();HAND_DETECTED=auto();GESTURE_ENTER=auto();GESTURE_EXIT=auto()
    OBJECT_DETECTED=auto();OBJECT_IDENTIFIED=auto();OBJECT_TRACKING_LOCKED=auto();OBJECT_SIGNAL_LOST=auto()
    SCAN_START=auto();SCAN_COMPLETE=auto();SYSTEM_ARMED=auto();SYSTEM_PAUSED=auto();PROTOCOL_INITIALIZED=auto()
    RED_ALERT=auto();PRESET_CHANGED=auto();PRIVACY_ACTIVE=auto();PRIVACY_HOLD=auto();PRIVACY_SHIELD_ENGAGED=auto();SYSTEM_ERROR=auto()
    BLADE_CHARGE=auto();BLADE_ACTIVATE=auto();BLADE_DEACTIVATE=auto();BLADE_SWING=auto();BLADE_TARGET_LOCK=auto();BLADE_ERROR=auto()

@dataclass(frozen=True,slots=True)
class EventPolicy:
    effect:str|None; speech:str|None=None; priority:int=4; cooldown:float=1; gain:float=1; interruptible:bool=True; group:str="system"

POLICIES={
 AudioEventType.VOICE_WAKE:EventPolicy("wake",None,8,1.5,1,False,"voice"),
 AudioEventType.VOICE_COMMAND_RECEIVED:EventPolicy("confirm",None,6,.5),AudioEventType.VOICE_PROCESSING:EventPolicy("processing",None,6,.5),
 AudioEventType.VOICE_SUCCESS:EventPolicy("success","Command acknowledged.",7,1),AudioEventType.VOICE_ERROR:EventPolicy("error","Unable to execute command.",9,1,1,False),
 AudioEventType.FACE_LOCKED:EventPolicy("target_lock",None,4,3,group="face"),AudioEventType.FACE_LOST:EventPolicy("cancel",None,7,2,group="face"),
 AudioEventType.HAND_DETECTED:EventPolicy("gesture_confirm",None,2,2,group="gesture"),AudioEventType.GESTURE_ENTER:EventPolicy("gesture_confirm",None,4,1,group="gesture"),
 AudioEventType.GESTURE_EXIT:EventPolicy(None,None,1,1,group="gesture"),AudioEventType.OBJECT_DETECTED:EventPolicy("scan_beep",None,3,2,group="object"),
 AudioEventType.OBJECT_IDENTIFIED:EventPolicy("scan_complete",None,4,2,group="object"),AudioEventType.OBJECT_TRACKING_LOCKED:EventPolicy("target_lock",None,5,2,group="object"),
 AudioEventType.OBJECT_SIGNAL_LOST:EventPolicy("cancel",None,3,2,group="object"),AudioEventType.SCAN_START:EventPolicy("scan_start",None,3,1,group="object"),
 AudioEventType.SCAN_COMPLETE:EventPolicy("scan_complete",None,4,1,group="object"),AudioEventType.SYSTEM_ARMED:EventPolicy("energy_pulse","System armed.",6,2),
 AudioEventType.SYSTEM_PAUSED:EventPolicy("cancel","System paused.",6,2),AudioEventType.PROTOCOL_INITIALIZED:EventPolicy("success","Code protocol initialized.",8,2,1,False),
 AudioEventType.RED_ALERT:EventPolicy("alert","Red alert activated.",10,2,1,False),AudioEventType.PRESET_CHANGED:EventPolicy("select",None,4,.5),
 AudioEventType.PRIVACY_ACTIVE:EventPolicy("confirm",None,9,2,1,False,"privacy"),AudioEventType.PRIVACY_HOLD:EventPolicy("warning",None,9,2,1,False,"privacy"),
 AudioEventType.PRIVACY_SHIELD_ENGAGED:EventPolicy("shield",None,10,2,1,False,"privacy"),AudioEventType.SYSTEM_ERROR:EventPolicy("error",None,10,2,1,False),
 AudioEventType.BLADE_CHARGE:EventPolicy("blade_charge",None,5,1,group="blade"),AudioEventType.BLADE_ACTIVATE:EventPolicy("blade_activate",None,6,1,group="blade"),
 AudioEventType.BLADE_DEACTIVATE:EventPolicy("blade_deactivate",None,5,1,group="blade"),AudioEventType.BLADE_SWING:EventPolicy("blade_swing",None,5,.45,group="blade"),
 AudioEventType.BLADE_TARGET_LOCK:EventPolicy("blade_target_lock",None,6,1,group="blade"),AudioEventType.BLADE_ERROR:EventPolicy("error",None,7,1,group="blade"),
}

@dataclass(order=True,slots=True)
class AudioEvent:
    sort_index:tuple=field(init=False,repr=False);priority:int=0
    type:AudioEventType=field(default=AudioEventType.VOICE_SUCCESS,compare=False);payload:dict=field(default_factory=dict,compare=False)
    key:str|None=field(default=None,compare=False);scheduled:float=field(default=0,compare=False);created:float=field(default_factory=time.monotonic,compare=False)
    def __post_init__(self):
        policy=POLICIES[self.type]
        if not self.priority:self.priority=policy.priority
        self.sort_index=(-self.priority,self.scheduled or self.created)
