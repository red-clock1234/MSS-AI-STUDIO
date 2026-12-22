"""Home, preferences and chat modes."""
import json
import re
import threading
import tkinter as tk
from tkinter import ttk
from pathlib import Path
import app
import core
from language import tr
from knowledge import t
from inline import Panel, Switch, Messages

def prefs():
    try:
        data = json.loads((app.ROOT/"appearance.json").read_text())
        return data if isinstance(data,dict) else {}
    except (OSError,ValueError):
        return {}


def settings(s):
    import personal
    import workspace
    values = prefs()
    night,size = workspace.appearance()
    win = Panel(s.root,tr("설정"),"650x510")
    def row(label):
        frame = ttk.Frame(win,padding=(14,9))
        frame.pack(fill="x")
        ttk.Label(frame,text=label,font=("맑은 고딕",11)).pack(side="left")
        return frame
    def switch(label,initial):
        var=tk.BooleanVar(value=initial)
        Switch(row(label),"",var).pack(side="right")
        return var
    dark = switch(t("다크 모드","Dark mode"),night)
    vram = switch(t("VRAM 사용량 표시","Show VRAM usage"),values.get("vram",False))
    speed = switch(t("답변 상세 정보 · 모델과 초당 토큰","Response details · model and tokens/s"),values.get("details",False))
    def font_size(label,initial):
        box=ttk.Combobox(row(label),state="readonly",width=7,values=list(range(9,19)))
        box.set(initial)
        box.pack(side="right")
        return box
    chat = font_size(t("채팅 글자 크기","Message font size"),size)
    entry = font_size(t("입력 글자 크기","Input font size"),values.get("input",size+1))
    ttk.Button(row(t("화면 및 답변 언어","Display and reply languages")),text="한국어 / English",
               command=lambda:personal.language_dialog(s)).pack(side="right")
    def apply():
        if dark.get()!=night and (s.busy or s.chat_busy):
            Messages.showinfo(tr("설정"),t("작업이 끝난 뒤 색상을 변경하세요.","Change colors after the current job finishes."))
            return
        values.update(dark=dark.get(),size=int(chat.get()),input=int(entry.get()),vram=vram.get(),details=speed.get())
        path=app.ROOT/"appearance.json"
        tmp=path.with_suffix(".tmp")
        tmp.write_text(json.dumps(values))
        tmp.replace(path)
        win.destroy()
        if dark.get()!=night:
            rebuild(s)
        else:
            apply_display(s)
            if not s.chat_busy:
                s.messages.clear()
                s.messages.restore(s.history)
    ttk.Button(win,text=t("적용","Apply"),style="Accent.TButton",command=apply).pack(fill="x",padx=14,pady=14)


def apply_display(s):
    import workspace
    data = prefs()
    size = workspace.appearance()[1]
    s.messages.details=bool(data.get("details"))
    s.messages.base_font.configure(size=size)
    s.input_font.configure(size=data.get("input",size+1))
    if data.get("vram"):
        s.ws.monitor_enabled.set()
        s.ws.vram_label.pack(side="right",padx=5)
    else:
        s.ws.monitor_enabled.clear()
        s.ws.vram_label.pack_forget()


def rebuild(s):
    """Repaint the existing window while keeping the active server and profile."""
    root=s.root
    s.savehistory()
    page,profile,proc,model=s.page,s.profile,s.proc,s.running_model
    for ident in (s.update_timer,s.poll_timer,s.startup_timer):
        if ident:
            root.after_cancel(ident)
    s.ws.stop_gpu.set()
    s.messages.clear()
    for binding in ("<ButtonPress-1>","<Escape>","<Destroy>"):
        root.unbind(binding)
    for child in list(root.winfo_children()):
        child.destroy()
    s.__init__(root,profile=profile,server=proc,model_name=model)
    s.show_page(page)


def remember(profile,question):
    if not profile.get("use_memory",True) or not profile.get("auto_memory",True):
        return
    text=" ".join(question.split())
    if len(text)>220 or re.search(r"(?i)비밀|비번|인증|토큰|주민|카드|계좌|기억하지|저장하지|password|secret|token|api.key|do not|don't|@|[0-9]{6,}",text):
        return
    if not re.search(r"(?i)기억해|기억해줘|^remember\b",text):
        if "?" in text or not re.search(r"(?i)^(내 이름[은는]|제 이름[은는]|나[는ㄴ] |저는 |난 |제가 좋아하는 |내가 좋아하는 |my name is |i (?:am|like|prefer|live|work) |i'm )",text):
            return
        if re.search(r"(알려|뭐|어떻|궁금|해줘|해 줘|일까|할까|인가|나요|인지|싶어)",text):
            return
    text = re.sub(r"(?i)^remember(?: that)?\s+|[,. ]*기억해(?:줘| 줘| 주세요)?[.!]*$","",text).strip()
    old=profile.get("memory","").splitlines()
    if not text or text in old:
        return
    pattern=r"(?i)^(?:내 이름[은는]|제 이름[은는]|my name is )"
    if re.match(pattern,text):
        old=[line for line in old if not re.match(pattern,line)]
    updated="\n".join([*old,text])
    if len(updated)<=900:
        profile["memory"]=updated


def home(s):
    import studio_ui as ui
    panel=s.pages["home"]
    container=ttk.Frame(panel)
    container.place(relx=.5,rely=.46,anchor="center",relwidth=.88)
    ttk.Label(container,text="MSS AI Studio",font=(ui.FACE,25,"bold")).pack(anchor="w")
    s.home_status=tk.StringVar()
    ttk.Label(container,textvariable=s.home_status,foreground=ui.MUTED).pack(anchor="w",pady=(6,24))
    tiles=ttk.Frame(container)
    tiles.pack(fill="x")
    for i,(icon,title,fn) in enumerate([
        ("\ue710","새 채팅",lambda:new_room(s)),("\ue8fd","모델 비교",lambda:new_room(s,1)),
        ("\ue8a5","문서",lambda:s.ws.settings(1))]):
        tiles.columnconfigure(i,weight=1,uniform="tile")
        tile=tk.Frame(tiles,bg=ui.SIDE,highlightthickness=1,highlightbackground=ui.BORDER,cursor="hand2")
        tile.grid(row=0,column=i,sticky="nsew",padx=(0,10))
        tk.Label(tile,text=icon,font=(ui.SYMBOL,17),bg=ui.SIDE,fg=ui.MINT).pack(anchor="w",padx=18,pady=(18,9))
        tk.Label(tile,text=tr(title),font=(ui.FACE,12,"bold"),bg=ui.SIDE,fg=ui.INK).pack(anchor="w",padx=18,pady=(0,18))
        for child in (tile,*tile.winfo_children()):
            child.bind("<Button-1>",lambda e,fn=fn:fn())
    ttk.Label(container,text=tr("최근 채팅"),font=(ui.FACE,11,"bold")).pack(anchor="w",pady=(25,7))
    s.home_recent=ttk.Frame(container)
    s.home_recent.pack(fill="x")


def refresh_home(s):
    s.home_status.set(s.profile["name"]+"   ·   "+t(f"설치된 모델 {len(core.models())}개",f"{len(core.models())} installed models"))
    for child in s.home_recent.winfo_children():
        child.destroy()
    def visit(index):
        if index:
            s.change_chat(-index)
        s.show_page("chat")
    chats=[s.profile,*reversed(s.profile.get("chat_archive",[]))]
    for i,item in [(i,m) for i,m in enumerate(chats) if m["messages"] or m.get("draft") or m.get("title")][:3]:
        row=ttk.Frame(s.home_recent)
        row.pack(fill="x",pady=2)
        ttk.Button(row,text=s.chat_title(item)[:38],style="Recent.TButton",command=lambda i=i:visit(i)).pack(side="left",fill="x",expand=True)


def new_room(s,mode=None):
    if not s.can_switch_chat():
        return
    if mode is None:
        win=Panel(s.root,tr("새 채팅"),"580x390")
        for i,(label,detail) in enumerate(zip(modes(),[
             t("한 모델과 대화합니다.","Chat with one model."),
             t("질문마다 두 모델의 답변을 비교합니다.","Compare both models for every message."),
             t("첫 질문만 비교하고 일반 채팅으로 돌아갑니다.","Compare the first question only.")])):
            ttk.Button(win,text=label,style="Accent.TButton" if not i else "TButton",
                       command=lambda i=i:(win.destroy(),new_room(s,i))).pack(fill="x",pady=(12,3))
            ttk.Label(win,text=detail).pack(anchor="w",pady=(0,12))
        return
    s.new_chat()
    s.show_page("chat")
    s.mode.current(mode)
    change_mode(s)


def modes():
    return [t("일반 채팅","Chat"),t("모델 비교","Compare"),t("한 번만 비교","Compare once")]


def mode_bar(s):
    s.mode_frame=bar=ttk.Frame(s.chat)
    bar.pack(fill="x",pady=(0,6))
    s.mode=ttk.Combobox(bar,state="readonly",width=14,values=modes())
    s.mode.pack(side="left")
    s.mode.current(0)
    s.mode.bind("<<ComboboxSelected>>",lambda e:change_mode(s))
    s.second=ttk.Combobox(bar,state="readonly",width=32)
    s.second.bind("<<ComboboxSelected>>",lambda e:change_mode(s))
    s.mode_hint=ttk.Label(bar)
    ttk.Button(bar,text=tr("검색"),style="Quiet.TButton",command=s.ws.find).pack(side="right")


def change_mode(s,loading=False):
    mode=s.profile.get("compare_mode",0) if loading else s.mode.current()
    if mode not in (0,1,2):
        mode=0
    s.mode.configure(values=modes())
    s.mode.current(mode)
    others=[n for n in core.models() if n!=s.model.get()]
    other=s.profile.get("compare_with","") if loading else s.second.get()
    s.second.configure(values=others)
    s.second.set(other if other in others else next(iter(others),""))
    s.second.pack_forget()
    s.mode_hint.pack_forget()
    if mode:
        s.mode_hint.configure(text=t("비교 대상","Compare with") if others else t("모델 2개를 설치하세요.","Install two models."))
        s.mode_hint.pack(side="left",padx=9)
        if others:
            s.second.pack(side="left",fill="x",expand=True,padx=5)
    if not loading:
        s.profile.update(compare_mode=mode,compare_with=s.second.get() if mode else "")
        s.savehistory()


def submit_comparison(s,q):
    if s.busy or s.chat_busy:
        return
    change_mode(s)
    if not s.second.get() or not app.runtime_ready():
        Messages.showinfo(tr("모델 비교"),t("모델 2개와 GGUF 실행 환경이 필요합니다.","Install two models and the GGUF runtime."))
        return
    pair=[s.model.get(),s.second.get()]
    s.prompt.delete(0,"end")
    if s.mode.current()==2:
        s.mode.current(0)
        change_mode(s)
    s.history.append(dict(role="user",content=q))
    remember(s.profile,q)
    import time
    s.profile["updated"]=time.strftime("%m/%d %H:%M")
    s.savehistory()
    s.loadchat()
    s.ws.comparing=True
    s.ws.compare(pair,q)
