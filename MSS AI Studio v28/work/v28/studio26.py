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
    win = Panel(s.root,tr("설정"),"650x610")
    def row(label):
        frame = ttk.Frame(win,padding=(14,3))
        frame.pack(fill="x")
        ttk.Label(frame,text=label,font=("맑은 고딕",11)).pack(side="left")
        return frame
    def switch(label,initial):
        var=tk.BooleanVar(value=initial)
        Switch(row(label),"",var).pack(side="right")
        return var
    dark = switch(t("다크 모드","Dark mode"),night)
    vram = switch(t("VRAM 사용량 표시","Show VRAM usage"),values.get("vram",False))
    preload = switch(t("시작 시 모델 미리 불러오기","Preload model on startup"),values.get("preload",True))
    gpu = switch(t("채팅 · 비교에 VRAM 사용","Use GPU for chat and comparisons"),values.get("gpu",True))
    memory=switch(t("장기 기억 자동 생성","Automatic long-term memory"),s.profile.get("auto_memory",True))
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
        restart=gpu.get()!=values.get("gpu",True)
        if (restart or dark.get()!=night) and (s.busy or s.chat_busy or s.ws.comparing):
            Messages.showinfo(tr("설정"),t("작업이 끝난 뒤 설정을 변경하세요.","Change settings after the current job finishes."))
            return
        if memory.get()!=s.profile.get("auto_memory",True):
            s.profile["auto_memory"]=memory.get()
            if memory.get():s.profile["use_memory"]=True
            s.savehistory()
        values.update(gpu=gpu.get(),preload=preload.get(),dark=dark.get(),size=int(chat.get()),input=int(entry.get()),vram=vram.get(),details=speed.get())
        path=app.ROOT/"appearance.json"
        tmp=path.with_suffix(".tmp")
        tmp.write_text(json.dumps(values))
        tmp.replace(path)
        win.destroy()
        reload_model=restart and s.proc and s.proc.poll() is None
        if dark.get()!=night:
            rebuild(s)
        else:
            apply_display(s)
            if not s.chat_busy:
                s.messages.clear()
                s.messages.restore(s.history)
        if reload_model:
            s.running_model=None
            s.start()
    ttk.Button(win,text=t("적용","Apply"),style="Accent.TButton",command=apply).pack(fill="x",padx=14,pady=14)


def apply_display(s):
    import workspace
    data = prefs()
    size = workspace.appearance()[1]
    s.messages.details=bool(data.get("details"))
    s.messages.base_font.configure(size=size)
    s.input_font.configure(size=-round(s.root.winfo_fpixels(str(data.get("input",size+1))+"p")))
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
             t("질문마다 두 모델의 답변을 비교합니다.","Compare both models for every message.")])):
            ttk.Button(win,text=label,style="Accent.TButton" if not i else "TButton",
                       command=lambda i=i:(win.destroy(),new_room(s,i))).pack(fill="x",pady=(12,3))
            ttk.Label(win,text=detail).pack(anchor="w",pady=(0,12))
        return
    s.new_chat()
    s.show_page("chat")
    s.mode.current(mode)
    change_mode(s)


def modes():
    return [t("일반 채팅","Chat"),t("모델 비교","Compare")]


def once(s):
    if not s.can_switch_chat():
        return
    s.show_page("chat")
    s.compare_once=not s.compare_once
    change_mode(s)
    s.prompt.focus_set()

def mode_bar(s):
    s.compare_once=False
    s.mode_frame=bar=ttk.Frame(s.chat)
    bar.pack(fill="x",pady=(0,6))
    s.mode=ttk.Combobox(bar,state="readonly",width=14,values=modes())
    s.mode.pack(side="left")
    s.mode.current(0)
    s.mode.bind("<<ComboboxSelected>>",lambda e:change_mode(s,reset=True))
    s.first=ttk.Combobox(bar,state="readonly",width=18)
    def update_first(event):
        s.model.set(s.first.get())
        s.remember_chat_model(event)
    s.first.bind("<<ComboboxSelected>>",update_first)
    s.second=ttk.Combobox(bar,state="readonly",width=18)
    s.second.bind("<<ComboboxSelected>>",lambda e:change_mode(s))
    s.mode_hint=ttk.Label(bar)
    ttk.Button(bar,text=tr("검색"),style="Quiet.TButton",command=s.ws.find).pack(side="right")


def change_mode(s,loading=False,reset=False):
    if loading or reset:
        s.compare_once=False
    mode=s.profile.get("compare_mode",0) if loading else s.mode.current()
    if mode not in (0,1):
        mode=0
    s.mode.configure(values=modes())
    s.mode.current(mode)
    others=[n for n in core.models() if n!=s.model.get()]
    other=s.profile.get("compare_with","") if loading else s.second.get()
    s.second.configure(values=others)
    s.second.set(other if other in others else next(iter(others),""))
    s.first.pack_forget()
    s.second.pack_forget()
    s.mode_hint.pack_forget()
    if mode or s.compare_once:
        s.mode_hint.configure(text=(t("한 번만 비교","Compare once") if s.compare_once else t("비교 대상","Compare with")) if others else t("모델 2개를 설치하세요.","Install two models."))
        if others:
            s.first.configure(values=core.models())
            s.first.set(s.model.get())
            s.first.pack(side="left",fill="x",expand=True,padx=5)
            if mode and not s.compare_once:s.mode_hint.configure(text="↔")
        s.mode_hint.pack(side="left",padx=5)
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
    if s.compare_once:
        s.compare_once=False
        change_mode(s)
    s.history.append(dict(role="user",content=q))
    remember(s.profile,q)
    import time
    s.profile["updated"]=time.strftime("%m/%d %H:%M")
    s.savehistory()
    s.loadchat()
    s.ws.comparing=True
    s.messages.waiting(True,pair)
    s.ws.compare(pair,q)

def toggle_folder(s,name):
    opened=set(s.profile.get("expanded_folders",[]))
    offset=s.recent.yview()[0]
    s.profile["expanded_folders"]=sorted(opened^{name})
    s.savehistory()
    s.refresh_chat_picker()
    s.recent.yview_moveto(offset)

def folder_panel(s):
    if not s.can_switch_chat():
        return
    p=s.profile
    folders=set(p.get("folders",[]))|{item["folder"] for item in [p,*p.get("chat_archive",[])] if item.get("folder")}
    win=Panel(s.root,t("채팅 폴더","Chat folders"),"490x330")
    ttk.Label(win,text=t("폴더를 선택하거나 새 이름을 입력하세요.","Select a folder or enter a new name.")).pack(anchor="w",pady=12)
    field=ttk.Combobox(win,values=sorted(folders))
    field.pack(fill="x",pady=6)
    field.set(p.get("folder",""))
    field.focus_set()
    field.selection_range(0,"end")
    def apply(action):
        name=field.get().strip()[:48] if action!="remove" else ""
        if not name and action!="remove":
            field.focus_set()
            return
        if name:
            folders.add(name)
            p["expanded_folders"]=sorted(set(p.get("expanded_folders",[]))|{name})
        p["folders"]=sorted(folders)
        win.destroy()
        if action=="new":
            s.new_chat()
            s.show_page("chat")
        if action!="create":
            p["folder"]=name
        s.savehistory()
        s.find_chat.set("")
        s.folders.current(0)
        s.refresh_chat_picker()
        if name in s.recent_indices:s.recent.see(s.recent_indices.index(name))
    for action,label in [("create",t("폴더 만들기","Create folder")),("new",t("폴더에서 새 채팅","New chat in folder")),("move",t("현재 채팅 이동","Move current chat")),("remove",t("현재 채팅을 폴더에서 꺼내기","Move current chat out"))]:
        ttk.Button(win,text=label,command=lambda a=action:apply(a)).pack(fill="x",pady=3)
    field.bind("<Return>",lambda e:apply("create"))

def choose_ai(s):
    if not s.can_switch_chat():return
    win=Panel(s.root,t("나만의 AI","My AI"),"480x340")
    choices=[""]+list(s.profile.get("agents",{}))
    ttk.Label(win,text=t("이 채팅에서 사용할 AI","AI for this chat")).pack(anchor="w",pady=8)
    box=ttk.Combobox(win,state="readonly",values=[t("기본 AI","Default AI")]+choices[1:])
    box.pack(fill="x")
    current=s.profile.get("agent","")
    box.current(choices.index(current) if current in choices else 0)
    info=ttk.Label(win,wraplength=400)
    def preview(*_):
        agent=s.profile.get("agents",{}).get(choices[box.current()],{})
        info.configure(text=agent.get("model","")+"\n"+agent.get("role","")[:70])
    def select():
        key=choices[box.current()]
        if key and s.profile["agents"][key]["model"] not in core.models():
            Messages.showinfo("AI",t("AI의 기본 모델을 먼저 설치하세요.","Install this AI’s base model first."))
            return
        win.destroy()
        s.profile["agent"]=key
        s.savehistory()
        s.loadchat()
    box.bind("<<ComboboxSelected>>",preview)
    preview()
    ttk.Button(win,text=t("적용","Apply"),style="Accent.TButton",command=select).pack(fill="x",pady=8)
    ttk.Button(win,text=t("＋ 새 AI","＋ New AI"),command=lambda:(win.destroy(),s.ws.settings(0,create=True))).pack(fill="x")
    info.pack(anchor="w",pady=6)

def locations(s):
    import os
    from tkinter import filedialog
    win=Panel(s.root,t("내 컴퓨터에서 찾기","Locate on PC"),"640x460")
    def current(key):
        return {"runtime":app.runtime_dir(),"training":(app.ROOT/app.TRAINING_PYTHON).parents[1],"models":app.ROOT/"models"}[key]
    def open_dir(key):
        path=current(key)
        os.startfile(str(path if path.is_dir() else app.ROOT))
    def connect(key,reset=False):
        if s.busy or s.chat_busy:
            Messages.showinfo("MSS",tr("작업 중"))
            return
        data=app.local_paths()
        if reset:
            data.pop(key,None)
        else:
            selected=filedialog.askdirectory(parent=win,title=t("신뢰하는 실행 환경 폴더 선택","Choose a trusted runtime folder"))
            if not selected:return
            folder=Path(selected)
            required=app.RUNTIME_REQUIRED if key=="runtime" else ["Scripts/python.exe","pyvenv.cfg","Lib/site-packages/torch/__init__.py"]
            if not (folder/required[0]).is_file():
                folder=folder/("runtime" if key=="runtime" else ".venv")
            missing=[f for f in required if not app.model_file_present(folder/f)]
            if missing:
                Messages.showinfo("MSS",t("필요한 파일이 없습니다. ","Missing files. ")+", ".join(missing))
                return
            data[key]=str(folder)
        app.worker.release()
        path=app.ROOT/"local-paths.json"
        tmp=path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data),encoding="utf8")
        tmp.replace(path)
        app.TRAINING_PYTHON=Path(data.get("training",".venv"))/"Scripts"/"python.exe"
        labels[key].configure(text=str(current(key)))
    labels={}
    for key,title in [("runtime","GGUF · llama.cpp"),("training","PyTorch · Unsloth"),("models",tr("모델"))]:
        row=ttk.Frame(win)
        row.pack(fill="x",pady=(10,0))
        ttk.Label(row,text=title).pack(side="left")
        ttk.Button(row,text=t("폴더 열기","Open"),command=lambda k=key:open_dir(k)).pack(side="right")
        if key!="models":
            ttk.Button(row,text=t("찾기","Locate"),command=lambda k=key:connect(k)).pack(side="right")
            ttk.Button(row,text=t("기본 경로","Default"),command=lambda k=key:connect(k,True)).pack(side="right")
        labels[key]=ttk.Label(win,text=str(current(key)),wraplength=540)
        labels[key].pack(anchor="w")
    ttk.Label(win,text=t("신뢰하는 환경만 연결하세요. 다음 실행부터 선택한 폴더의 프로그램을 사용합니다.","Only link trusted environments. Programs will run from those folders on next launch."),wraplength=530).pack(pady=12)
