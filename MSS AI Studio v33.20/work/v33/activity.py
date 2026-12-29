
"""In-session work status and navigation to completed results."""
from collections import deque
import time
from tkinter import ttk
from inline import Panel
from knowledge import t


class Activity:
    def __init__(self,studio,previous=None):
        self.studio=studio
        self.live={}
        self.finished=previous.finished if previous else deque(maxlen=18)
        self.unread=previous.unread if previous else 0
        self.refresh_view=None

    def start(self,channel,label,target):
        self.live[channel]=(label,target,time.monotonic())
        self.update()

    def finish(self,channel,state):
        current=self.live.pop(channel,None)
        if current:
            label,target,_=current
            self.finished.appendleft((label,state,target))
            self.unread+=1
        self.update()

    def update(self):
        button=getattr(self.studio,"activity_button",None)
        if button is not None:
            suffix=f" · {len(self.live)}" if self.live else f" · {self.unread}" if self.unread else ""
            label=t("작업","Activity")+suffix
            if button.cget("text")!=label:button.configure(text=label)
        result=getattr(self.studio,"activity_result",None)
        if result is not None:
            if self.unread and self.latest():
                if not result.winfo_manager():result.pack(side="right",padx=(2,5))
            else:result.pack_forget()
        if self.refresh_view:self.refresh_view()

    def latest(self):
        return next((target for _,_,target in self.finished if target),None)

    def open_latest(self):
        target=self.latest()
        if target is not None:
            self.unread=0
            self.update()
            self.studio.open_activity_target(target)

    def open(self):
        import app
        import studio_ui as ui
        s=self.studio
        win=Panel(s.root,t("작업","Activity"),"720x560")
        view,body=ui.scroll_area(win)
        active=ttk.Label(body,justify="left",wraplength=600)
        active.pack(fill="x",pady=(5,12))
        history=ttk.Frame(body)
        history.pack(fill="both",expand=True)
        def navigate(target):
            win.destroy()
            s.open_activity_target(target)
        def rebuild():
            for child in history.winfo_children():child.destroy()
            states={"done":t("완료","Done"),"error":t("확인 필요","Needs attention"),"cancelled":t("취소됨","Cancelled")}
            if not self.finished:
                ttk.Label(history,text=t("완료된 작업이 없습니다.","No completed work yet.")).pack(anchor="w",pady=4)
            for label,state,target in self.finished:
                row=ttk.Frame(history,padding=(4,5))
                row.pack(fill="x")
                if target:
                    ttk.Button(row,text=t("열기","Open"),style="Quiet.TButton",command=lambda target=target:navigate(target)).pack(side="right")
                ttk.Label(row,text=states[state]+"  ·  "+label,wraplength=500).pack(side="left",fill="x")
            ui.bind_scroll(view,history)
        def tick():
            if not win.winfo_exists():return
            lines=[]
            for channel,(label,_,started) in self.live.items():
                elapsed=int(time.monotonic()-started)
                stage=app.jobs.get("status") if channel=="task" and s.busy else ""
                progress=app.jobs.get("percent") if channel=="task" and s.busy else None
                summary=(stage or label)+f"  ·  {elapsed//60}:{elapsed%60:02}"
                if progress is not None:
                    summary+=f"  ·  {progress}%  ·  "+t("예상 대기 시간 ","ETA ")+app.eta()
                lines.append(summary)
            active.configure(text="\n".join(lines) or t("진행 중인 작업이 없습니다.","No work in progress."))
            win.after(400,tick)
        self.refresh_view=rebuild
        win.bind("<Destroy>",lambda e:setattr(self,"refresh_view",None) if e.widget is win else None,add="+")
        self.unread=0
        self.update()
        ui.bind_scroll(view,active)
        ui.bind_scroll(view,body)
        tick()

