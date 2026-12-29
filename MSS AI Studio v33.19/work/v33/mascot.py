"""Event-driven fox for the empty chat."""
from collections import deque
import random
import tkinter as tk

from design import reduced_motion
from polish import asset

POSES={
    "blink":((0,36),(1,40),(2,95),(1,42),(0,36)),
    "ear":((0,26),(1,28),(2,31),(3,48),(2,36),(1,33),(0,29),(4,29),(5,41),(4,34)),
    "nod":((0,42),(1,49),(2,80),(1,55),(0,48)),
    "tilt":((0,65),(1,75),(2,300),(1,70),(0,60)),
    "tail":((0,33),(1,70),(0,37),(2,40),(3,65),(2,45)),
    "perk":((0,32),(1,38),(2,94),(1,40),(0,35)),
}


class Fox(tk.Label):
    dwell_ms=30_000

    def __init__(self,parent,color,motion="system",*,on_departure=None):
        super().__init__(parent,bg=color,bd=0,highlightthickness=0,takefocus=True,cursor="hand2")
        self.size=0
        self.motion_enabled=motion=="on" or motion=="system" and not reduced_motion()
        self.blink_timer=self.motion_timer=self.map_timer=self.dwell_timer=None
        self.pending=deque()
        self.gesture=None
        self.room=None
        self.tilted=False
        self.gaze="idle"
        self.gaze_timer=None
        self.gaze_position=self.gaze_target=(1,1)
        self.pose="idle"
        self.on_departure=on_departure
        self.resize()
        self.bind("<Map>",lambda _:self.schedule())
        self.bind("<Unmap>",self.stop)
        self.bind("<Destroy>",self.stop)
        self.bind("<Motion>",self.look)
        self.bind("<Leave>",self.look_away)
        for event in ("<Button-1>","<Return>","<space>"):
            self.bind(event,self.twitch)

    @property
    def departing(self):
        return self.gesture=="tail" or "tail" in self.pending

    def set_room(self,room):
        if room!=self.room:
            self.stop()
            self.room=room

    def resize(self,event=None):
        height=self.winfo_toplevel().winfo_height()
        size=144 if height>=740 else 92
        if size!=self.size:
            self.size=size
            self.draw(self.pose)

    def draw(self,pose):
        image=asset(self,f"fox-{self.size}-{pose}")
        if self.cget("image")!=str(image):self.configure(image=image)
        self.pose=pose

    def look(self,event):
        if not self.motion_enabled or self.departing:return
        x=event.x/max(1,self.winfo_width())
        y=event.y/max(1,self.winfo_height())
        col=0 if x<.43 else 2 if x>.57 else 1
        row=0 if y<.36 else 2 if y>.5 else 1
        self.aim((col,row))

    def look_away(self,event=None):
        self.aim((1,1))

    def aim(self,target):
        self.gaze_target=target
        if self.motion_enabled and self.gaze_timer is None and self.gaze_position!=target:
            self.gaze_timer=self.after(125,self.advance_gaze)

    def advance_gaze(self):
        self.gaze_timer=None
        if not self.winfo_ismapped() or self.departing:return
        col,row=self.gaze_position=tuple(current+max(-1,min(1,target-current))
                                         for current,target in zip(self.gaze_position,self.gaze_target))
        self.gaze="idle" if col==row==1 else f"gaze-{col}{row}"
        if not self.gesture:self.draw(self.gaze)
        self.aim(self.gaze_target)

    def set_motion(self,mode):
        enabled=mode=="on" or mode=="system" and not reduced_motion()
        if enabled==self.motion_enabled:return
        self.motion_enabled=enabled
        if enabled:self.schedule()
        else:
            departing=self.departing
            self.stop()
            if departing and self.on_departure:self.on_departure()

    def schedule(self):
        if self.motion_enabled and self.map_timer is None and not self.blink_timer:
            self.map_timer=self.after_idle(self.mapped)

    def mapped(self):
        self.map_timer=None
        self.start()

    def start(self,event=None):
        self.resize()
        if not self.motion_enabled or not self.winfo_ismapped() or self.departing:return
        if self.blink_timer is None:
            self.blink_timer=self.after(random.randint(5000,6000),self.blink)
        if self.dwell_timer is None and not self.tilted:
            self.dwell_timer=self.after(self.dwell_ms,self.dwell)

    def stop(self,event=None):
        for token in (self.blink_timer,self.motion_timer,self.map_timer,self.dwell_timer,self.gaze_timer):
            if token:self.after_cancel(token)
        self.blink_timer=self.motion_timer=self.map_timer=self.dwell_timer=None
        self.gaze_timer=None
        self.gaze_position=self.gaze_target=(1,1)
        self.pending.clear()
        self.gesture=None
        self.tilted=False
        self.gaze="idle"
        if self.winfo_exists() and self.pose!="idle":self.draw("idle")

    def play(self,frames):
        self.motion_timer=None
        if not self.winfo_ismapped():return
        if frames:
            pose,delay=frames[0]
            self.draw(f"{self.gesture}{pose}")
            self.motion_timer=self.after(delay,self.play,frames[1:])
            return
        finished=self.gesture
        self.gesture=None
        if finished=="tail":
            self.stop()
            if self.on_departure:self.on_departure()
        elif self.pending:
            self.begin(self.pending.popleft())
        else:
            self.draw(self.gaze)
            self.start()

    def react(self,gesture):
        if not self.motion_enabled or not self.winfo_ismapped():return
        if self.departing and gesture!="tail":return
        if gesture==self.gesture or gesture in self.pending:return
        if gesture=="tail":
            # Preserve an event response already underway, skip ambient motion.
            visible_events=("nod","perk")
            self.pending=deque(item for item in self.pending if item in visible_events)
            if self.gesture not in visible_events and self.motion_timer:
                self.after_cancel(self.motion_timer)
                self.motion_timer=None
                self.gesture=None
        if self.gesture or self.pending:
            self.pending.append(gesture)
            if not self.gesture:self.begin(self.pending.popleft())
        else:
            self.begin(gesture)

    def begin(self,gesture):
        self.gesture=gesture
        self.play(POSES[gesture])

    def blink(self):
        self.blink_timer=None
        self.react("blink")

    def dwell(self):
        self.dwell_timer=None
        self.tilted=True
        self.react("tilt")

    def twitch(self,event=None):
        if not self.gesture:self.react("ear")
        return "break"
