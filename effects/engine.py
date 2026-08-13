"""Privacy-safe cyberpunk AR renderer and smart HUD coordinator."""
from __future__ import annotations
import math,time
import cv2
from .particles import ParticleSystem
from .hud import DARK,WHITE,corners,label,ring
from .placement import boundary_point,place_callout
from .presets import PRESETS
from .runtime import EventFeed,ObjectScanManager,QualityController,QualityLevel,context_label,smooth_point
from .energy_blade import EnergyBladeController,BladeState

class AREffectEngine:
    def __init__(self,config,event_sink=None,blade_config=None,blade_event_sink=None):
        self.cfg=config;self.particles=ParticleSystem(config.max_particles);self.phase=0;self.face=None;self.hands=[];self.objects=[];self.dt=0
        self.render_fps=30;self.quality=QualityController();self.feed=EventFeed();self.scans=ObjectScanManager(config.object_hold_ms/1000)
        self.now=time.monotonic();self.context="ENVIRONMENT MONITORING";self.callouts={};self.manual_callouts={};self.selected_id=None;self.target_label="";self.target_lost_until=0;self.target_lost_label="";self._hand_ids=set();self._object_ids=set();self.profile={};self.event_sink=event_sink;self.jarvis_state=None;self.jarvis_until=0;self.protocol_started=None;self.audio_enabled=True;self.voice_enabled=False;self.listening=False;self.mic_active=False;self.blade=EnergyBladeController(blade_config,blade_event_sink) if blade_config and blade_config.enabled else None;self._blade_particle_swing=self.blade.last_swing if self.blade else -1
    @property
    def colors(self):
        p=PRESETS.get(self.cfg.visual_preset,PRESETS["cyberpunk"]);return p["cyan"],p["accent"]
    def notify(self,text,audio=None):
        self.feed.add(text,self.now)
        if audio and self.event_sink:self.event_sink(audio,text)
    def update(self,face,hands,objects,dt,render_fps=30,now=None,profile=None):
        self.now=time.monotonic() if now is None else now;self.face,self.hands,self.objects,self.dt=face,hands,objects,min(max(dt,0),.1)
        self.render_fps=render_fps;self.profile=profile or {};preset=PRESETS.get(self.cfg.visual_preset,PRESETS["cyberpunk"])
        self.phase=(self.phase+dt*90*preset["speed"])%360
        level=self.quality.update(render_fps,self.dt) if self.cfg.dynamic_quality and render_fps>0 else QualityLevel.HIGH
        current_hands={h.id for h in hands};current_objects={o.id for o in objects}
        for h in hands:
            if h.id not in self._hand_ids:
                text=f"{h.handedness.upper()} HAND DETECTED";self.feed.add(text,self.now)
            if h.gesture!="NONE":self.feed.add(f"GESTURE: {h.gesture.replace('_',' ')}",self.now)
        for o in objects:
            if o.id not in self._object_ids:
                text=f"OBJECT: {o.label.upper()}";self.feed.add(text,self.now)
        self._hand_ids,self._object_ids=current_hands,current_objects;self.scans.update(objects,self.now)
        self.callouts={key:value for key,value in self.callouts.items() if key in current_objects};self.manual_callouts={key:value for key,value in self.manual_callouts.items() if key in current_objects}
        if self.selected_id not in current_objects and self.selected_id is not None:
            self.target_lost_label=self.target_label or "TARGET";self.target_lost_until=self.now+1.5;self.selected_id=None;self.notify("TARGET LOST","target_lost")
        pointing=next((h for h in hands if h.gesture in {"POINTING","POINTING_UP"}),None)
        if pointing and objects:self.select_nearest_object(pointing.fingertips[1],pointing.landmarks[6][:2],automatic=True)
        self.context=context_label(hands,objects) if self.cfg.context_engine else "DISABLED"
        if self.blade:self.blade.update(hands,objects,self.now,self.dt,level)
        if self.blade and self.blade.last_swing!=self._blade_particle_swing and self.blade.transform and self.blade.cfg.particles:
            self._blade_particle_swing=self.blade.last_swing;self.particles.emit(*self.blade.transform.tip,8,180,self.colors[1])
        self.particles.update(self.dt)
        caps={QualityLevel.HIGH:1,QualityLevel.MEDIUM:.55,QualityLevel.LOW:.25,QualityLevel.MINIMAL:0}
        budget=caps[level]*preset["density"]
        if self.cfg.particles_enabled and budget:
            for h in hands:
                count=min(8,max(0,int(h.speed/180*budget)))
                if count:self.particles.emit(*h.palm,count,min(240,h.speed*.3),self.colors[0],h.velocity)
        self.particles.trim(int(self.cfg.max_particles*max(.1,budget)))
    def select_nearest_object(self,point,origin=None,automatic=False):
        if not self.objects:self.selected_id=None;return None
        def score(o):
            cx,cy=(o.box[0]+o.box[2])/2,(o.box[1]+o.box[3])/2
            if origin is None:return (cx-point[0])**2+(cy-point[1])**2
            dx,dy=point[0]-origin[0],point[1]-origin[1];length=max(math.hypot(dx,dy),1);ux,uy=dx/length,dy/length;rx,ry=cx-point[0],cy-point[1];projection=rx*ux+ry*uy;perpendicular=abs(rx*uy-ry*ux)
            return perpendicular*4+max(0,-projection)*20+math.hypot(rx,ry)*.12
        chosen=min(self.objects,key=score)
        if chosen.id!=self.selected_id:self.selected_id=chosen.id;self.target_label=chosen.label.upper();self.target_lost_until=0;self.notify(f"TARGET ACQUIRED: {chosen.label.upper()}","target_acquired")
        return self.selected_id
    def drag_selected(self,point):
        if self.selected_id is not None:self.manual_callouts[self.selected_id]=(point[0]+28,point[1]-41)
    def set_jarvis(self,state,duration=1.5):self.jarvis_state=state;self.jarvis_until=self.now+duration
    def start_protocol(self):self.protocol_started=self.now;self.set_jarvis("VOICE COMMAND ACCEPTED",3)
    def toggle_blade(self):return self.blade.toggle(self.hands,self.now) if self.blade else False
    def blade_activate(self,hands=None):
        choices=self.hands if hands is None else hands
        return self.blade.activate(choices[-1] if choices else None,self.now) if self.blade else False
    def blade_deactivate(self):return self.blade.deactivate(self.now) if self.blade else False
    def _face(self,frame,f,detailed=True):
        cyan,accent=self.colors;x1=f.x-f.width*.85;y1=f.y-f.height*.85;x2=f.x+f.width*.85;y2=f.y+f.height*.85
        corners(frame,(x1,y1,x2,y2),accent,24)
        if detailed:ring(frame,(f.x,f.y),max(f.width,f.height)*.82,self.phase,cyan);cv2.line(frame,(int(x1),int(f.y)),(int(x2),int(f.y)),cyan,1,cv2.LINE_AA)
        scan=int(y1+(y2-y1)*((math.sin(math.radians(self.phase))+1)/2));cv2.line(frame,(int(x1),scan),(int(x2),scan),accent,1)
        label(frame,"TRACKING: LOCKED",(x1,y1-12),cyan)
        if detailed:label(frame,"IDENTITY: ENCRYPTED // BIOMETRIC: MASKED",(x1,y2+22),accent);label(frame,f"YAW {f.yaw:+.0f}  PITCH {f.pitch:+.0f}  ROLL {f.roll:+.0f}",(x1,y2+43),WHITE,.38)
        return (x1,y1,x2,y2)
    def _hand(self,frame,h,detailed=True):
        cyan,accent=self.colors;palm=h.palm;radius=max(28,int(max(abs(h.landmarks[5][0]-h.landmarks[17][0]),30)*.7));ring(frame,palm,radius,self.phase,cyan)
        if detailed and self.quality.level>=QualityLevel.LOW:
            for tip in h.fingertips:cv2.circle(frame,tuple(map(int,tip)),4,accent,-1,cv2.LINE_AA)
        gesture=h.gesture.replace("_"," ");label(frame,f"{h.handedness.upper()} // {gesture}"+(f" // FINGERS {h.finger_count}" if detailed else ""),(palm[0]+radius,palm[1]-radius),WHITE)
        if gesture in {"POINTING","POINTING UP"}:
            tip=h.fingertips[1];base=h.landmarks[6][:2];dx,dy=tip[0]-base[0],tip[1]-base[1];end=(int(tip[0]+dx*4),int(tip[1]+dy*4));cv2.line(frame,tuple(map(int,tip)),end,cyan,2,cv2.LINE_AA);cv2.drawMarker(frame,end,accent,cv2.MARKER_CROSS,24,2)
        elif gesture=="PINCH":
            a,b=h.fingertips[0],h.fingertips[1];ring(frame,((a[0]+b[0])/2,(a[1]+b[1])/2),20,self.phase*2,accent)
    def _object(self,frame,o,obstacles,detailed=True):
        cyan,accent=self.colors;x1,y1,x2,y2=o.box;corners(frame,o.box,cyan,24)
        if not detailed:
            label(frame,o.label.upper(),(x1,y1-10),cyan,.38);return o.box
        state=self.scans.states.get(o.id);phase=state.phase(self.now) if state and self.cfg.object_scanning else "TRACKING LOCKED"
        if self.quality.level>=QualityLevel.LOW:
            beam=int(y1+(y2-y1)*((math.sin(math.radians(self.phase))+1)/2));cv2.line(frame,(x1,beam),(x2,beam),accent,2)
        vx,vy=o.velocity;speed=math.hypot(vx,vy);motion="STABLE" if speed<80 else ("VELOCITY HIGH" if speed>500 else "MOTION DETECTED")
        arrows=(("RIGHT" if vx>0 else "LEFT") if abs(vx)>=abs(vy) else ("DOWN" if vy>0 else "UP")) if speed>=80 else ""
        targeted=o.id==self.selected_id
        hud_h=126 if targeted else 82
        if o.id in self.manual_callouts:
            mx,my=self.manual_callouts[o.id];box=(mx,my,mx+250,my+hud_h)
        else:box=place_callout(o.box,(250,hud_h),(frame.shape[1],frame.shape[0]),obstacles,self.callouts.get(o.id)) if self.cfg.hud_collision_avoidance else (x2+18,y1,x2+268,y1+hud_h)
        self.callouts[o.id]=smooth_point(self.callouts.get(o.id),(box[0],box[1]),self.dt);cx,cy=self.callouts[o.id];box=(cx,cy,cx+250,cy+hud_h)
        target=((x1+x2)/2,(y1+y2)/2);start=boundary_point(box,target);end=boundary_point(o.box,start)
        cv2.line(frame,tuple(map(int,start)),tuple(map(int,end)),cyan,1,cv2.LINE_AA);cv2.circle(frame,tuple(map(int,end)),3,accent,-1)
        cv2.rectangle(frame,(int(box[0]),int(box[1])),(int(box[2]),int(box[3])),DARK,-1);corners(frame,box,accent,14)
        if o.id==self.selected_id:cv2.rectangle(frame,(int(box[0]-3),int(box[1]-3)),(int(box[2]+3),int(box[3]+3)),accent,1)
        lines=(("TARGET ACQUIRED",o.label.upper(),phase,f"TARGET {'STABLE' if motion=='STABLE' else motion} {arrows}",f"CONF {o.confidence:.0%}") if targeted else (o.label.upper(),phase,f"{motion} {arrows}"))
        for i,text in enumerate(lines):cv2.putText(frame,text,(int(box[0]+10),int(box[1]+22+i*22)),cv2.FONT_HERSHEY_SIMPLEX,.42,cyan if i==0 else WHITE,1,cv2.LINE_AA)
        return box
    def _console(self,frame):
        blade=self.blade.state.value if self.blade else "OFF";cyan,accent=self.colors;x,y,w=12,12,410;lines=("CYBERCAM // SYNTHETIC OPERATIONS",f"MODE       AR VISION   QUALITY {self.quality.level.name}","AI         LOCAL       PRIVACY ACTIVE",f"AUDIO      {'ON' if self.audio_enabled else 'OFF'}         TTS {'ON' if self.voice_enabled else 'OFF'}",f"LISTEN     {'ON' if self.listening else 'OFF'}         MIC {'ACTIVE' if self.mic_active else 'MUTED'}",f"BLADE      {blade}",f"WAKE       JARVIS",f"FACE       {'LOCKED' if self.face else 'SEARCHING'}    HANDS {len(self.hands)}",f"GESTURE    {self.hands[0].gesture if self.hands else 'NONE'}",f"OBJECT     {self.objects[0].label.upper() if self.objects else 'NONE'}",f"CONTEXT    {self.context}",f"FPS        {self.render_fps:4.1f}      UPLINK LOCALHOST")
        cv2.rectangle(frame,(x,y),(x+w,y+24*len(lines)+10),DARK,-1);corners(frame,(x,y,x+w,y+24*len(lines)+10),accent,16)
        for i,text in enumerate(lines):cv2.putText(frame,text,(x+12,y+24+i*23),cv2.FONT_HERSHEY_SIMPLEX,.46,cyan if i in (0,6) else WHITE,1,cv2.LINE_AA)
    def _events(self,frame):
        cyan,_=self.colors;items=self.feed.active(self.now);items=items[-3:] if self.selected_id is not None else items;x=frame.shape[1]-365;y=frame.shape[0]-18-20*len(items)
        for i,item in enumerate(items):
            color=tuple(int(c*item.alpha(self.now)) for c in cyan);stamp=time.strftime("%H:%M:%S",time.localtime())
            cv2.putText(frame,f"[{stamp}] {item.text}",(x,y+i*20),cv2.FONT_HERSHEY_SIMPLEX,.4,color,1,cv2.LINE_AA)
    def _jarvis(self,frame):
        if self.jarvis_until<=self.now and self.protocol_started is None:return
        cyan,accent=self.colors;w,h=420,190;x=(frame.shape[1]-w)//2;y=36
        cv2.rectangle(frame,(x,y),(x+w,y+h),DARK,-1);corners(frame,(x,y,x+w,y+h),accent,20)
        cv2.putText(frame,"JARVIS",(x+18,y+30),cv2.FONT_HERSHEY_SIMPLEX,.75,cyan,1,cv2.LINE_AA)
        if self.protocol_started is not None:
            age=self.now-self.protocol_started;count=min(6,max(1,int(age/.28)+1));lines=("VOICE COMMAND ACCEPTED","AI VISION ........ ONLINE","HAND TRACKING .... ONLINE","OBJECT SCANNER ... ONLINE","HUD ENGINE ....... ONLINE","AUDIO ENGINE ..... ONLINE","PRIVACY .......... ACTIVE")
            for i,text in enumerate(lines[:count+1]):cv2.putText(frame,text,(x+18,y+60+i*18),cv2.FONT_HERSHEY_SIMPLEX,.42,WHITE,1,cv2.LINE_AA)
            if age>=1.8:self.protocol_started=None;self.set_jarvis("STATUS: NOMINAL // UPLINK: LOCALHOST",1.2)
        else:cv2.putText(frame,self.jarvis_state or "VOICE CHANNEL ACTIVE",(x+18,y+66),cv2.FONT_HERSHEY_SIMPLEX,.52,WHITE,1,cv2.LINE_AA)
    def render(self,frame):
        if not self.cfg.enabled or not self.cfg.effects_enabled:return frame
        obstacles=[]
        if self.blade:
            blade_box=self.blade.render(frame,self.cfg.visual_preset,self.quality.level,obstacles)
            if blade_box:obstacles.append(blade_box)
        blade_focus=bool(self.blade and self.blade.state!=BladeState.OFF);focus=bool(self.objects) or blade_focus
        if self.cfg.face_effects_enabled and self.face:obstacles.append(self._face(frame,self.face,not focus))
        if self.cfg.hands_enabled:
            for hand in self.hands:self._hand(frame,hand,not focus)
        if self.cfg.objects_enabled:
            for obj in self.objects:obstacles.append(self._object(frame,obj,obstacles+[o.box for o in self.objects if o.id!=obj.id],not blade_focus))
        if self.cfg.particles_enabled and self.quality.level>QualityLevel.MINIMAL:self.particles.render(frame)
        if self.cfg.hud_enabled and self.cfg.smart_hud:self._console(frame)
        if self.cfg.event_console:self._events(frame)
        if self.target_lost_until>self.now:label(frame,f"{self.target_lost_label} // TARGET LOST // SEARCHING",(frame.shape[1]*.5-140,frame.shape[0]*.78),self.colors[1],.5)
        self._jarvis(frame)
        return frame
