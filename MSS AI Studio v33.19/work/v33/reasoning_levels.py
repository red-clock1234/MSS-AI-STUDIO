"""Per-message thinking budgets, independent of the visible reply limit."""
import tkinter as tk
from tkinter import font

from knowledge import t
import design

LEVELS=("low","medium","high","very_high","max")
BUDGETS=dict(zip(LEVELS,(0,192,576,1152,1792)))
SECONDS=dict(zip(LEVELS,(0,5,14,30,60)))
EFFORTS=dict(zip(LEVELS,("none","low","medium","high","xhigh")))

def instruction(level):
    return {
        "low":"Respond directly. For straightforward tasks, avoid an extended analysis.",
        "medium":"Check the most important assumption before answering.",
        "high":"For complex tasks, check the main constraints, evaluate plausible approaches, and verify the conclusion.",
        "very_high":"For complex tasks, compare plausible approaches, check edge cases and independently verify important steps.",
        "max":"For complex tasks, thoroughly check all stated constraints, compare alternatives, validate important claims and reassess the result before replying.",
    }.get(level,"")


def time_limit(value,default=0):
    try:return max(0,min(180,int(value)))
    except (TypeError,ValueError,OverflowError):return default

def labels():
    return tuple(t(ko,en) for ko,en in zip(("낮음","중간","높음","매우 높음","최대"),("Low","Medium","High","Very high","Maximum")))

def valid(value,default):
    return value if value in LEVELS else default


class LevelSlider(tk.Canvas):
    """Choose one of five levels by clicking, dragging or using arrow keys."""

    def __init__(self,parent,value,command=None,*,prefix=False,background=None):
        self.names=labels()
        self.prefix=t("추론 단계","Reasoning level")+" · " if prefix else ""
        self.index=LEVELS.index(value)
        self.command=command
        self.drag_start=None
        self.label_font=font.Font(root=parent,font=design.typeface(size=14))
        self.track_start=22+max(self.label_font.measure(self.prefix+name) for name in self.names)
        self.step=15
        super().__init__(parent,width=self.track_start+self.step*4+13,height=34,
                         bg=background or design.colors.surface,highlightthickness=0,takefocus=True,
                         borderwidth=0,cursor="hand2")
        self.bind("<Button-1>",self.press)
        self.bind("<B1-Motion>",self.slide)
        self.bind("<ButtonRelease-1>",self.release)
        for key,change in (("Left",-1),("Right",1),("Down",-1),("Up",1),("Home",-4),("End",4)):
            self.bind(f"<{key}>",lambda _,delta=change:self.move(delta))
        for event in ("<FocusIn>","<FocusOut>"):
            self.bind(event,self.paint)
        self.paint()

    def get(self):
        return LEVELS[self.index]

    def set(self,value):
        self.index=LEVELS.index(value)
        self.paint()

    def press(self,event):
        self.focus_set()
        if event.x<self.track_start-9:return "break"
        self.drag_start=self.index
        self.slide(event)
        return "break"

    def slide(self,event):
        if self.drag_start is None:return "break"
        self.index=max(0,min(4,round((event.x-self.track_start)/self.step)))
        self.paint()
        return "break"

    def release(self,event):
        if self.drag_start is None:return "break"
        self.slide(event)
        before=self.drag_start
        self.drag_start=None
        if self.command and before!=self.index:self.command(self.get())
        return "break"

    def move(self,delta):
        self.index=max(0,min(4,self.index+delta))
        self.paint()
        if self.command:self.command(self.get())
        return "break"

    def paint(self,event=None):
        import studio_ui as ui
        first=self.track_start
        last=first+4*self.step
        selected=first+self.index*self.step
        self.delete("all")
        focused=self.focus_get() is self
        ui.rounded(self,1,1,int(self["width"])-1,33,15,self["bg"],ui.MINT if focused else ui.BORDER)
        self.create_text(11,17,anchor="w",text=self.prefix+self.names[self.index],font=self.label_font,fill=ui.INK)
        self.create_line(first,17,last,17,fill=ui.BORDER,width=3)
        self.create_line(first,17,selected,17,fill=ui.MINT,width=3)
        for index in range(5):
            x=first+index*self.step
            self.create_oval(x-2,15,x+2,19,fill=ui.MINT if index<=self.index else ui.MUTED,outline="")
        self.create_oval(selected-5,12,selected+5,22,fill=ui.MINT,outline="")
