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
    web=switch(t("항상 웹 검색","Always search the web"),values.get("always_web",False))
    thinking=switch(t("항상 추론","Always use reasoning"),s.default_reasoning)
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
        if web.get() and not values.get("always_web",False):
            if not Messages.askyesno(t("항상 웹 검색","Always search the web"),
                t("웹 검색이 켜진 모든 채팅에서 질문이 Bing으로 전송됩니다. 기본으로 켤까요?",
                  "Questions from chats with web search enabled will be sent to Bing. Enable by default?"),parent=win):
                web.set(False)
                return
        if memory.get()!=s.profile.get("auto_memory",True):
            s.profile["auto_memory"]=memory.get()
            if memory.get():s.profile["use_memory"]=True
            s.savehistory()
        values.update(always_web=web.get(),always_reasoning=thinking.get(),gpu=gpu.get(),preload=preload.get(),dark=dark.get(),size=int(chat.get()),input=int(entry.get()),vram=vram.get(),details=speed.get())
        path=app.ROOT/"appearance.json"
        tmp=path.with_suffix(".tmp")
        tmp.write_text(json.dumps(values))
        tmp.replace(path)
        s.default_web=web.get()
        s.default_reasoning=thinking.get()
        s.reset_chat_defaults()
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
        ("\ue8a5","문서",s.ws.document_menu)]):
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
        mode=0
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
        s.model.pack_forget()
        s.run_button.pack_forget()
        s.mode_hint.configure(text=(t("한 번만 비교","Compare once") if s.compare_once else t("비교 대상","Compare with")) if others else t("모델 2개를 설치하세요.","Install two models."))
        if others:
            s.first.configure(values=core.models())
            s.first.set(s.model.get())
            s.first.pack(side="left",fill="x",expand=True,padx=5)
            if mode and not s.compare_once:s.mode_hint.configure(text="↔")
        s.mode_hint.pack(side="left",padx=5)
        if others:
            s.second.pack(side="left",fill="x",expand=True,padx=5)
    else:
        s.run_button.pack(side="right",padx=4)
        if s.model.get():s.model.pack(side="left",fill="x",expand=True,padx=8)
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

def choose_ai(s,create=False):
    if not s.can_switch_chat():
        return
    import studio_ui as ui
    import library
    profile=s.profile
    agents=dict(profile.get("agents",{}))
    win=Panel(s.root,t("나만의 AI","My AI"),"610x500")

    def reset():
        for child in win.winfo_children():
            child.destroy()

    def apply(name,previous=None):
        if s.busy or s.chat_busy:
            Messages.showinfo("AI",tr("작업 중"),parent=win)
            return
        if name and agents[name]["model"] not in library.installed():
            Messages.showinfo("AI",t("편집에서 설치된 모델을 선택하세요.","Edit this AI to choose an installed model."),parent=win)
            return
        if previous and previous!=name:
            agents.pop(previous,None)
            for chat in profile.get("chat_archive",[]):
                if chat.get("agent")==previous:chat["agent"]=name
        profile.update(agents=agents,agent=name)
        s.savehistory()
        win.destroy()
        s.loadchat()
        s.show_page("chat")
        if name and not s.busy and app.runtime_ready() and (not s.proc or s.proc.poll() is not None or s.running_model!=s.model.get()):
            s.start()

    def editor(previous=""):
        reset()
        models=library.installed()
        if not models:
            ttk.Label(win,text=t("먼저 대화용 모델을 한 개 받으세요.","Download a chat model first."),font=(ui.FACE,13)).pack(pady=20)
            ttk.Button(win,text=t("모델 받기","Get models"),command=lambda:(win.destroy(),s.show_page("models"),s.library_tabs.select(1)),style="Accent.TButton").pack()
            ttk.Button(win,text=tr("취소"),command=listing).pack(pady=8)
            return
        agent=agents.get(previous,{})
        def label(text):
            ttk.Label(win,text=text,font=(ui.FACE,10,"bold")).pack(anchor="w",pady=(10,4))
        label(t("이름","Name"))
        name=ttk.Entry(win)
        name.pack(fill="x")
        name.insert(0,previous)
        label(tr("모델"))
        base=ttk.Combobox(win,state="readonly",values=models)
        selected=agent.get("model",s.model.get())
        base.set(selected if selected in models else models[0])
        base.pack(fill="x")
        label(t("어떻게 답할까요?","How should it respond?"))
        role=tk.Text(win,wrap="word",height=6,font=(ui.FACE,11),bg=ui.SIDE,fg=ui.INK,relief="flat",padx=12,pady=10,undo=True)
        role.pack(fill="x")
        role.insert("1.0",agent.get("role",""))
        ttk.Label(win,text=t("예) 수학 선생님처럼 쉬운 예시부터 설명해 줘.","Example: Teach me maths using simple examples first."),foreground=ui.MUTED).pack(anchor="w",pady=6)
        status=tk.StringVar()
        ttk.Label(win,textvariable=status,foreground="#c05245").pack(anchor="w")
        def save():
            key=name.get().strip()
            instructions=role.get("1.0","end-1c").strip()
            if not key:
                status.set(t("이름을 입력하세요.","Enter a name."))
                return
            if key!=previous and key in agents:
                status.set(t("이미 사용 중인 이름입니다.","That name is in use."))
                return
            if len(instructions)>600:
                status.set(t("역할은 600자까지 입력할 수 있습니다.","Use up to 600 characters."))
                return
            agents[key]=dict(model=base.get(),role=instructions)
            apply(key,previous)
        row=ttk.Frame(win)
        row.pack(fill="x",pady=6)
        ttk.Button(row,text=tr("취소"),command=listing).pack(side="left")
        ttk.Button(row,text=t("저장하고 채팅하기","Save and chat"),style="Accent.TButton",command=save).pack(side="right")
        name.focus_set()

    def listing():
        reset()
        bar=ttk.Frame(win)
        bar.pack(fill="x",pady=(6,12))
        ttk.Label(bar,text=t("이 채팅에서 사용할 AI","Choose an AI for this chat"),font=(ui.FACE,13,"bold")).pack(side="left")
        ttk.Button(bar,text=t("＋ 새 AI","＋ New AI"),command=editor,style="Accent.TButton").pack(side="right")
        def remove(key):
            if not Messages.askyesno("AI",t("이 AI를 삭제하고 연결된 채팅을 기본 AI로 전환할까요?","Delete this AI and switch its chats to default?"),parent=win):return
            agents.pop(key)
            profile["agents"]=agents
            for chat in [profile,*profile.get("chat_archive",[])]:
                if chat.get("agent")==key:chat["agent"]=""
            s.savehistory()
            s.loadchat()
            listing()
        canvas=tk.Canvas(win,highlightthickness=0,bg=ui.WHITE)
        scroll=ttk.Scrollbar(win,command=canvas.yview)
        scroll.pack(side="right",fill="y")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(fill="both",expand=True)
        content=ttk.Frame(canvas)
        item=canvas.create_window(0,0,anchor="nw",window=content)
        canvas.bind("<Configure>",lambda e:canvas.itemconfigure(item,width=e.width))
        content.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
        for key in ["",*agents]:
            row=ttk.Frame(content,padding=(2,6))
            row.pack(fill="x")
            if key:
                ttk.Button(row,text=tr("삭제"),style="Quiet.TButton",command=lambda k=key:remove(k)).pack(side="right")
                ttk.Button(row,text=t("편집","Edit"),command=lambda k=key:editor(k)).pack(side="right",padx=5)
            selected=key==profile.get("agent","")
            text=("✓  " if selected else "")+(key or t("기본 AI","Default AI"))
            if key:text+="\n"+agents[key]["model"].removesuffix(".gguf")[:37]
            ttk.Button(row,text=text,style="Recent.TButton",command=lambda k=key:apply(k)).pack(side="left",fill="x",expand=True)
            for widget in [row,*row.winfo_children()]:
                widget.bind("<MouseWheel>",lambda e:canvas.yview_scroll(-1 if e.delta>0 else 1,"units"))
    if create or not agents:editor()
    else:listing()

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
        s.update_setup()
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
