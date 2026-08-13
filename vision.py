"""Optional local hand/gesture and object vision modules."""
from __future__ import annotations
import logging, math, os, threading
from dataclasses import dataclass, field, replace
from pathlib import Path
import cv2
import numpy as np
from tracker import next_timestamp_ms

LOG = logging.getLogger(__name__)

@dataclass(slots=True)
class HandState:
    id: str; handedness: str; landmarks: list[tuple[float,float,float]]
    palm: tuple[float,float]; wrist: tuple[float,float]; fingertips: list[tuple[float,float]]
    orientation: float; velocity: tuple[float,float] = (0,0); speed: float = 0
    gesture: str = "NONE"; confidence: float = 0; finger_count: int = 0; timestamp_ms: int = 0

@dataclass(slots=True)
class ObjectState:
    id: int; label: str; confidence: float; box: tuple[int,int,int,int]
    velocity: tuple[float,float] = (0,0); timestamp_ms: int = 0

def distance(a,b): return math.hypot(a[0]-b[0], a[1]-b[1])

def derived_gesture(points: list[tuple[float,float,float]]) -> str | None:
    if len(points) < 21: return None
    wrist=points[0]; thumb=points[4]; index=points[8]
    palm=max(distance(points[5],points[17]), 1)
    if distance(thumb,index) < palm*.28: return "PINCH"
    extended=[]
    for tip,pip in ((8,6),(12,10),(16,14),(20,18)):
        extended.append(distance(points[tip],wrist) > distance(points[pip],wrist)*1.16)
    if extended[0] and not any(extended[1:]): return "POINTING"
    if sum(extended) >= 3 and distance(thumb,index) < palm*.45: return "OK"
    return None

def count_fingers(points):
    if len(points)<21:return 0
    wrist=points[0]
    count=sum(distance(points[t],wrist)>distance(points[p],wrist)*1.16 for t,p in ((8,6),(12,10),(16,14),(20,18)))
    palm=max(distance(points[5],points[17]),1)
    return count + int(distance(points[4],points[5])>palm*.55)

class Debouncer:
    def __init__(self, enter_frames=3, exit_frames=4):
        self.enter_frames, self.exit_frames=enter_frames,exit_frames
        self.active=None; self.candidate=None; self.count=0; self.misses=0
    def update(self, value):
        event=None
        if value:
            self.misses=0
            if value==self.active: return "ACTIVE", self.active
            if value==self.candidate: self.count+=1
            else: self.candidate,self.count=value,1
            if self.count>=self.enter_frames:
                if self.active: event=("EXIT",self.active)
                self.active=value; self.candidate=None; self.count=0
                return "ENTER",value
        elif self.active:
            self.misses+=1
            if self.misses>=self.exit_frames:
                old=self.active; self.active=None; self.misses=0; return "EXIT",old
        return event or (None,self.active)

class GestureTracker:
    def __init__(self, model_path, confidence=.65, hold=3, release=4, fps=15, width=384):
        if not Path(model_path).is_file(): raise FileNotFoundError(f"Gesture model missing: {model_path}")
        os.environ.setdefault("MPLCONFIGDIR", str(Path("logs/matplotlib").resolve()))
        import mediapipe as mp
        self.mp=mp; self.width=width; self.confidence=confidence; self.lock=threading.Lock()
        self.hands=[]; self.last_ts=-1; self.last_submit=-10000; self.interval=1000/fps; self.previous={}; self.debouncers={}
        classifier=mp.tasks.components.processors.ClassifierOptions(score_threshold=confidence)
        opts=mp.tasks.vision.GestureRecognizerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=model_path),
            running_mode=mp.tasks.vision.RunningMode.LIVE_STREAM,num_hands=2,
            canned_gesture_classifier_options=classifier,result_callback=self._callback)
        self.task=mp.tasks.vision.GestureRecognizer.create_from_options(opts)
        self.hold,self.release=hold,release
        LOG.info("Hand tracking and gesture recognition initialized")
    def _callback(self,result,image,ts):
        h,w=image.numpy_view().shape[:2]; sx,sy=self.source_size[0]/w,self.source_size[1]/h; out=[]
        for i,landmarks in enumerate(result.hand_landmarks):
            pts=[(p.x*w*sx,p.y*h*sy,p.z*w*sx) for p in landmarks]
            handed=(result.handedness[i][0].category_name if result.handedness[i] else "Unknown")
            key=handed; palm=tuple(np.mean([pts[j][:2] for j in (0,5,9,13,17)],axis=0)); prev=self.previous.get(key)
            dt=max((ts-prev.timestamp_ms)/1000, .001) if prev else 1
            vel=((palm[0]-prev.palm[0])/dt,(palm[1]-prev.palm[1])/dt) if prev else (0,0)
            canned=result.gestures[i][0] if i<len(result.gestures) and result.gestures[i] else None
            raw=(canned.category_name.upper() if canned and canned.score>=self.confidence else None)
            raw=derived_gesture(pts) or raw
            if raw=="OPEN_PALM" and abs(vel[0])>250 and abs(vel[0])>abs(vel[1])*1.3: raw="WAVE"
            deb=self.debouncers.setdefault(key,Debouncer(self.hold,self.release)); _,gesture=deb.update(raw)
            hand=HandState(key,handed,pts,palm,pts[0][:2],[pts[j][:2] for j in (4,8,12,16,20)],
                math.degrees(math.atan2(pts[9][1]-pts[0][1],pts[9][0]-pts[0][0])),vel,math.hypot(*vel),
                gesture or "NONE",canned.score if canned else (1 if raw else 0),count_fingers(pts),ts)
            self.previous[key]=hand; out.append(hand)
        for key,deb in self.debouncers.items():
            if key not in {x.handedness for x in out}: deb.update(None)
        with self.lock: self.hands=out
    def submit(self,frame,ts):
        if ts-self.last_submit<self.interval:return
        self.last_submit=ts
        self.source_size=(frame.shape[1],frame.shape[0]); scale=min(1,self.width/frame.shape[1]); small=cv2.resize(frame,None,fx=scale,fy=scale)
        rgb=cv2.cvtColor(small,cv2.COLOR_BGR2RGB); img=self.mp.Image(image_format=self.mp.ImageFormat.SRGB,data=np.ascontiguousarray(rgb))
        ts=next_timestamp_ms(ts,self.last_ts); self.last_ts=ts; self.task.recognize_async(img,ts)
    def latest(self):
        with self.lock: return [replace(h,landmarks=list(h.landmarks),fingertips=list(h.fingertips)) for h in self.hands]
    def close(self): self.task.close()

class ObjectTracker:
    ALLOWED={"cell phone","laptop","keyboard","mouse","cup","bottle","book","tv","remote"}
    def __init__(self,model_path,confidence=.38,fps=8,hold_ms=500,width=416,candidate_confidence=.25,confirmation_frames=2):
        if not Path(model_path).is_file(): raise FileNotFoundError(f"Object model missing: {model_path}")
        import mediapipe as mp
        self.mp=mp; self.confidence=confidence; self.candidate_confidence=candidate_confidence;self.confirmation_frames=confirmation_frames;self.interval=1000/fps; self.hold_ms=hold_ms; self.width=width
        self.lock=threading.Lock(); self.objects=[]; self.last_submit=-10000; self.last_ts=-1; self.next_id=1; self.tracks={};self.candidates={};self.hits={}
        opts=mp.tasks.vision.ObjectDetectorOptions(base_options=mp.tasks.BaseOptions(model_asset_path=model_path),
            running_mode=mp.tasks.vision.RunningMode.LIVE_STREAM,max_results=15,score_threshold=candidate_confidence,
            category_allowlist=sorted(self.ALLOWED),result_callback=self._callback)
        self.task=mp.tasks.vision.ObjectDetector.create_from_options(opts); LOG.info("Local object detector initialized")
    def _callback(self,result,image,ts):
        source_w,source_h=self.source_size;scale,pad_x,pad_y=self.letterbox;found=[];used=set();candidate_updates={}
        for det in result.detections:
            cat=det.categories[0];b=det.bounding_box
            box=(max(0,int((b.origin_x-pad_x)/scale)),max(0,int((b.origin_y-pad_y)/scale)),min(source_w,int((b.origin_x+b.width-pad_x)/scale)),min(source_h,int((b.origin_y+b.height-pad_y)/scale)))
            if box[2]<=box[0] or box[3]<=box[1]:continue
            cx,cy=(box[0]+box[2])/2,(box[1]+box[3])/2; best=None
            for tid,old in self.candidates.items():
                if tid in used or old.label!=cat.category_name: continue
                oc=((old.box[0]+old.box[2])/2,(old.box[1]+old.box[3])/2); d=distance((cx,cy),oc)
                if d < max(box[2]-box[0],box[3]-box[1])*.8 and (best is None or d<best[0]): best=(d,tid,old)
            if best: _,tid,old=best; dt=max((ts-old.timestamp_ms)/1000,.001); vel=((cx-(old.box[0]+old.box[2])/2)/dt,(cy-(old.box[1]+old.box[3])/2)/dt)
            else: tid=self.next_id; self.next_id+=1; vel=(0,0)
            candidate=ObjectState(tid,cat.category_name,float(cat.score),box,vel,ts);candidate_updates[tid]=candidate;self.hits[tid]=self.hits.get(tid,0)+1
            stable=self.hits[tid]>=self.confirmation_frames or float(cat.score)>=max(.55,self.confidence+.12)
            if stable and (float(cat.score)>=self.confidence or tid in self.tracks):
                found.append(candidate)
            used.add(tid)
        for tid,old in self.tracks.items():
            if tid not in used and ts-old.timestamp_ms<=self.hold_ms: found.append(old)
        self.tracks={o.id:o for o in found};self.candidates=candidate_updates;self.hits={tid:hits for tid,hits in self.hits.items() if tid in candidate_updates}
        with self.lock: self.objects=found
    def submit(self,frame,ts):
        if ts-self.last_submit<self.interval:return
        self.last_submit=ts;self.source_size=(frame.shape[1],frame.shape[0]);source_w,source_h=self.source_size;scale=min(self.width/source_w,self.width/source_h)
        resized=cv2.resize(frame,(max(1,int(source_w*scale)),max(1,int(source_h*scale))),interpolation=cv2.INTER_AREA)
        pad_x=(self.width-resized.shape[1])//2;pad_y=(self.width-resized.shape[0])//2;small=np.zeros((self.width,self.width,3),np.uint8);small[pad_y:pad_y+resized.shape[0],pad_x:pad_x+resized.shape[1]]=resized;self.letterbox=(scale,pad_x,pad_y)
        rgb=cv2.cvtColor(small,cv2.COLOR_BGR2RGB);img=self.mp.Image(image_format=self.mp.ImageFormat.SRGB,data=np.ascontiguousarray(rgb));ts=next_timestamp_ms(ts,self.last_ts);self.last_ts=ts;self.task.detect_async(img,ts)
    def latest(self):
        with self.lock:return [replace(o) for o in self.objects]
    def close(self):self.task.close()
