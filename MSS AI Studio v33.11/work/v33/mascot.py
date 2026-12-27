"""Small event-driven fox on the empty chat. No timers while off screen."""
import random
import tkinter as tk
from polish import asset
from design import reduced_motion

class Fox(tk.Label):
    def __init__(self,parent,color):
        super().__init__(parent,bg=color,bd=0,highlightthickness=0,takefocus=True,cursor="hand2")
        self.size=0
        self.motion_enabled=not reduced_motion()
        self.blink_timer=self.motion_timer=None
        self.blink_pending=False
        self.pose="idle"
        self.resize()
        self.bind("<Map>",self.start)
        self.bind("<Unmap>",self.stop)
        self.bind("<Destroy>",self.stop)
        for event in ("<Button-1>","<Return>","<space>"):
            self.bind(event,self.twitch)
    def resize(self,event=None):
        height=self.winfo_toplevel().winfo_height()
        size=144 if height>=740 else 92
        if size!=self.size:
            self.size=size
            self.draw(self.pose)
    def draw(self,pose):
        self.pose=pose
        self.configure(image=asset(self,f"fox-{self.size}-{pose}"))
    def start(self,event=None):
        self.resize()
        if self.motion_enabled and not self.blink_timer:
            self.blink_timer=self.after(random.randint(5000,6000),self.blink)
    def stop(self,event=None):
        for token in (self.blink_timer,self.motion_timer):
            if token:self.after_cancel(token)
        self.blink_timer=self.motion_timer=None
        self.blink_pending=False
        if self.winfo_exists() and self.pose!="idle":self.draw("idle")
    def play(self,frames):
        self.motion_timer=None
        if not self.winfo_ismapped():return
        if not frames:
            self.draw("idle")
            if self.blink_pending:self.blink()
            return
        pose,delay=frames[0]
        self.draw(pose)
        self.motion_timer=self.after(delay,self.play,frames[1:])
    def blink(self):
        self.blink_timer=None
        if not self.winfo_ismapped():return
        self.blink_pending=bool(self.motion_timer)
        if self.blink_pending:return
        self.start()
        self.play([("blink0",28),("blink1",30),("blink2",72),("blink1",30),("blink0",30)])
    def twitch(self,event=None):
        if not self.motion_enabled or self.motion_timer or not self.winfo_ismapped():return
        self.play([("ear"+str(i),dt) for i,dt in ((0,22),(1,22),(2,26),(3,46),(2,26),(1,22),(0,22),(4,28),(5,34),(4,30),(0,36))])

