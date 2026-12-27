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


SETTING_SECTIONS=(
    ("display","화면과 실행 환경","Display and performance","테마 라이트 다크 화면 밝기 GPU VRAM 메모리 숙련자 초보자 dark theme memory expert"),
    ("startup","시작할 때 사용할 모델","Startup model","기본 실행 모델 자동 실행 모델 default preload startup"),
    ("tools","채팅 ＋ 메뉴에 표시","Chat tools","파일 작업 권한 스킬 MCP 도구 file permissions skills"),
    ("chat","채팅 기본값","Chat defaults","추론 단계 웹 검색 Bing 토큰 답변 속도 reasoning web search token speed"),
    ("data","학습 데이터","Training data","통합 모델별 저장 삭제 학습 dataset unified per-model delete"),
    ("language","글자 크기와 언어","Text size and language","글꼴 크기 입력 한글 한국어 영어 English font size Korean display"),
)


def settings(s,*,focus=None):
    import personal
    import design
    import reasoning_levels
    import studio_ui as ui
    import workspace
    values = prefs()
    night,size = workspace.appearance()
    win = Panel(s.root,tr("설정"),"1000x760",full_window=True)
    body=ttk.Frame(win)
    body.pack(side="top",fill="both",expand=True)
    viewport,content=ui.scroll_area(body)
    compact=s.root.winfo_fpixels("10p")>17
    headings={}
    def section(key):
        import guidance
        _,ko,en,_=next(item for item in SETTING_SECTIONS if item[0]==key)
        heading=headings[key]=ttk.Label(content,text=t(ko,en),foreground=guidance.accent(),
                                     font=("맑은 고딕",-18 if compact else 11,"bold"))
        heading.pack(anchor="w",padx=14,pady=(24,8))
    section("display")
    def row(label):
        frame = ttk.Frame(content,padding=(16,12),style="Settings.TFrame")
        frame.pack(fill="x",padx=12,pady=2)
        ttk.Label(frame,text=label,font=design.typeface(),style="Settings.TLabel").pack(side="left")
        return frame
    def switch(label,initial):
        var=tk.BooleanVar(value=initial)
        Switch(row(label),"",var).pack(side="right")
        return var
    expert=switch(t("숙련자 모드","Expert mode"),values.get("expert",False))
    ttk.Label(content,text=t("초보자 모드에서는 설치 고급 옵션과 비교·학습 도구를 접어 둡니다.","Beginner mode collapses advanced setup, comparison and training tools."),wraplength=525).pack(anchor="w",padx=14)
    modes=("system","light","dark")
    theme=ttk.Combobox(row(t("화면 테마","Appearance")),state="readonly",width=19,
                       values=(t("Windows 설정 따르기","Follow Windows"),t("라이트","Light"),t("다크","Dark")))
    saved_theme=values.get("theme","dark" if night else "light")
    theme.current(modes.index(saved_theme) if saved_theme in modes else 1)
    theme.pack(side="right")
    vram = switch(t("그래픽 메모리(VRAM) 사용량 표시","Show VRAM usage"),values.get("vram",False))
    gpu = switch(t("채팅과 모델 비교에 그래픽 카드 사용","Use GPU for chat and comparisons"),values.get("gpu",True))
    section("startup")
    installed=core.models()
    previous=t("마지막으로 사용한 모델","Last used model")
    startup=ttk.Combobox(row(t("기본 실행 모델","Default model")),state="readonly",
                         values=[previous,*installed],width=27)
    current=values.get("startup_model")
    startup.set(current if current in installed else previous)
    startup.pack(side="right")
    preload=switch(t("앱을 열 때 자동 실행하기","Start the model automatically"),values.get("preload",True))
    section("tools")
    menu_files=switch(t("파일 추가 및 파일 작업","Attach files and file workspace"),values.get("menu_files",True))
    import file_access
    access=ttk.Button(row(t("파일 작업 권한","File permissions")),text=file_access.label()+" ▾")
    def refresh_access():
        values["chat_file_access"]=file_access.mode()
        access.configure(text=file_access.label()+" ▾")
    access.configure(command=lambda:file_access.choose(win,refresh_access))
    access.pack(side="right")
    menu_mcp=switch(t("＋에 MCP 표시","Show MCP in ＋"),values.get("menu_mcp",True))
    mcp_enabled=switch(t("MCP 연결과 도구 사용","Enable MCP connections and tools"),values.get("mcp_enabled",True))
    menu_skills=switch(t("스킬","Skills"),values.get("menu_skills",True))
    section("chat")
    speed = switch(t("답변 상세 정보 · 모델과 초당 토큰","Response details · model and tokens/s"),values.get("details",False))
    web=switch(t("항상 웹 검색","Always search the web"),values.get("always_web",False))
    ttk.Label(content,text=t("웹 검색을 사용하는 질문은 Bing으로 전송됩니다.","Questions using web search are sent to Bing."),
              foreground=ui.MUTED,wraplength=620).pack(anchor="w",padx=28,pady=(2,5))
    thinking=switch(t("추론 버튼을 기본으로 켜기","Start with the reasoning button on"),s.default_reasoning)
    def reasoning_picker(label,current):
        box=ttk.Combobox(row(label),state="readonly",width=19,values=reasoning_levels.labels())
        box.current(reasoning_levels.LEVELS.index(current))
        box.pack(side="right")
        return box
    base_level=reasoning_picker(t("기본 추론 단계","Default reasoning level"),s.reasoning_base)
    high_level=reasoning_picker(t("추론 모드 단계","Reasoning mode level"),s.reasoning_high)
    def seconds(label,key):
        spinner=ttk.Spinbox(row(label),from_=0,to=180,increment=1,width=7)
        spinner.set(reasoning_levels.time_limit(values.get(key)))
        spinner.pack(side="right")
        return spinner
    base_seconds=seconds(t("기본 모드 추론 상한 (초)","Default mode thinking limit (sec)"),"base_seconds")
    high_seconds=seconds(t("추론 모드 추론 상한 (초)","Reasoning mode thinking limit (sec)"),"reasoning_seconds")
    ttk.Label(content,text=t("0초를 선택하면 단계별 시간 상한을 적용합니다.","Use 0 for the time limit of the selected level."),
              foreground=ui.MUTED).pack(anchor="w",padx=28,pady=4)
    def font_size(label,initial):
        box=ttk.Combobox(row(label),state="readonly",width=7,values=list(range(9,19)))
        box.set(initial)
        box.pack(side="right")
        return box
    section("data")
    data_mode=ttk.Combobox(row(t("데이터 저장 방식","Dataset organization")),state="readonly",width=19,
                           values=(t("통합 데이터","Unified data"),t("모델별 데이터","Per-model data")))
    data_mode.current(1 if values.get("data_mode")=="model" else 0)
    data_mode.pack(side="right")
    remove_training=switch(t("학습 성공 후 사용한 저장 문답 자동 삭제","Automatically remove saved examples after training"),
                           values.get("auto_remove_training_data",False))
    section("language")
    chat = font_size(t("채팅 글자 크기","Message font size"),size)
    entry = font_size(t("입력 글자 크기","Input font size"),values.get("input",size+1))
    ttk.Button(row(t("화면 언어","Display language")),text="한국어 / English",
               command=lambda:personal.language_dialog(s)).pack(side="right")
    def apply():
        mode=modes[theme.current()]
        dark=design.windows_dark() if mode=="system" else mode=="dark"
        restart=gpu.get()!=values.get("gpu",True)
        new_data_mode="model" if data_mode.current()==1 else "unified"
        if (restart or dark!=night or new_data_mode!=values.get("data_mode","unified")) and (s.busy or s.chat_busy or s.ws.comparing):
            Messages.showinfo(tr("설정"),t("작업이 끝난 뒤 설정을 변경하세요.","Change settings after the current job finishes."))
            return
        if any(not value.get().strip().isdecimal() or len(value.get().strip())>3 or int(value.get())>180
               for value in (base_seconds,high_seconds)):
            Messages.showinfo(tr("설정"),t("추론 상한은 0~180초로 입력하세요.","Enter a thinking limit from 0 to 180 seconds."),parent=win,compact=True)
            return
        values["base_seconds"]=int(base_seconds.get())
        values["reasoning_seconds"]=int(high_seconds.get())
        values["auto_remove_training_data"]=remove_training.get()
        values["data_mode"]=new_data_mode
        s.reasoning_base=values["reasoning_base"]=reasoning_levels.LEVELS[base_level.current()]
        s.reasoning_high=values["reasoning_high"]=reasoning_levels.LEVELS[high_level.current()]
        values["mcp_enabled"]=mcp_enabled.get()
        values.update(menu_files=menu_files.get(),menu_mcp=menu_mcp.get(),menu_skills=menu_skills.get())
        values.update(expert=expert.get(),always_web=web.get(),always_reasoning=thinking.get(),gpu=gpu.get(),preload=preload.get(),
                      startup_model="" if startup.get()==previous else startup.get(),
                      theme=mode,dark=dark,size=int(chat.get()),input=int(entry.get()),vram=vram.get(),details=speed.get())
        save_prefs(values)
        if not mcp_enabled.get():s.stop_mcp(refresh=False,notify=False)
        __import__("connections").show_active(s)
        s.access.display(values.get("chat_file_access","auto")!="auto")
        s.default_web=web.get()
        s.default_reasoning=thinking.get()
        s.reset_chat_defaults()
        s.refresh_datasets()
        win.destroy()
        reload_model=restart and s.proc and s.proc.poll() is None
        if dark!=night:
            rebuild(s)
        else:
            ui.experience(s,expert.get())
            apply_display(s)
            if not s.chat_busy:
                s.messages.clear()
                s.messages.restore(s.history)
        if reload_model:
            s.running_model=None
            s.start()
    def restore():
        if not Messages.askyesno(tr("설정"),t("이 화면의 설정을 기본값으로 맞출까요? 적용을 누르면 저장됩니다.",
                                            "Reset this screen to defaults? Choose Apply to save."),
                                 parent=win,compact=True):return
        for variable in (expert,vram,speed,web,thinking,remove_training):variable.set(False)
        for variable in (gpu,preload,menu_files,menu_mcp,mcp_enabled,menu_skills):variable.set(True)
        theme.current(0)
        startup.set(previous)
        base_level.current(0)
        high_level.current(2)
        base_seconds.set(0)
        high_seconds.set(0)
        data_mode.current(0)
        chat.set(11)
        entry.set(12)
    actions=ttk.Frame(win)
    actions.pack(side="bottom",before=body,fill="x",padx=16,pady=8)
    ttk.Button(actions,text=t("기본값 복원","Restore defaults"),style="Quiet.TButton",command=restore).pack(side="left")
    ttk.Button(actions,text=t("적용","Apply"),style="Accent.TButton",command=apply).pack(side="right")
    ui.bind_scroll(viewport)
    if focus in headings:
        def reveal():
            if headings[focus].winfo_ismapped():
                viewport.yview_moveto(headings[focus].winfo_y()/max(1,content.winfo_height()))
        win.after_idle(reveal)


def save_prefs(values):
    path=app.ROOT/"appearance.json"
    temporary=path.with_suffix(".tmp")
    temporary.write_text(json.dumps(values),encoding="utf-8")
    temporary.replace(path)


def apply_display(s):
    import workspace
    data = prefs()
    size = workspace.appearance()[1]
    s.messages.details=bool(data.get("details"))
    s.messages.base_font.configure(size=size)
    s.input_font.configure(size=int(data.get("input",size+1)))
    s.prompt.debounce()
    if data.get("vram"):
        s.ws.monitor_enabled.set()
        s.ws.vram_label.pack(side="right",padx=5)
    else:
        s.ws.monitor_enabled.clear()
        s.ws.vram_label.pack_forget()


def rebuild(s):
    """Repaint the existing window while keeping the active server and profile."""
    root=s.root
    s.stop_mcp(refresh=False,notify=False)
    s.savehistory()
    page,profile,proc,model=s.page,s.profile,s.proc,s.running_model
    sidebar_visible=s.ws.sidebar_visible
    for ident in (s.update_timer,s.poll_timer):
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
    if not sidebar_visible:s.ws.sidebar()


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
    profile["memory"]=updated


def home(s):
    import guidance
    guidance.home(s)


def refresh_home(s):
    import guidance
    guidance.refresh(s,scan=True)
    guidance.paint_home(s)
    guidance.recent(s)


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
    names=s.model["values"] or ()
    others=[n for n in names if n!=s.model.get()]
    other=s.profile.get("compare_with","") if loading else s.second.get()
    s.second.configure(values=others)
    s.second.set(other if other in others else next(iter(others),""))
    s.first.pack_forget()
    s.second.pack_forget()
    s.mode_hint.pack_forget()
    if mode or s.compare_once:
        s.model_pill.pack_forget()
        s.run_button.pack_forget()
        s.mode_hint.configure(text=(t("한 번만 비교","Compare once") if s.compare_once else t("비교 대상","Compare with")) if others else t("모델 2개를 설치하세요.","Install two models."))
        if others:
            s.first.configure(values=names)
            s.first.set(s.model.get())
            s.first.pack(side="left",fill="x",expand=True,padx=5)
            if mode and not s.compare_once:s.mode_hint.configure(text="↔")
        s.mode_hint.pack(side="left",padx=5)
        if others:
            s.second.pack(side="left",fill="x",expand=True,padx=5)
    else:
        s.run_button.pack(side="right",padx=4)
        s.model_pill.pack(side="right")
    if getattr(s,"page",None)=="chat":
        import guidance
        guidance.refresh(s)
    if not loading:
        s.profile.update(compare_mode=mode,compare_with=s.second.get() if mode else "")
        s.savehistory()


def submit_comparison(s,q,*,skills=()):
    if s.busy or s.chat_busy:
        return
    change_mode(s)
    if not s.second.get() or not app.runtime_ready():
        Messages.showinfo(tr("모델 비교"),t("모델 2개와 GGUF 실행 환경이 필요합니다.","Install two models and the GGUF runtime."))
        return
    pair=[s.model.get(),s.second.get()]
    s.draft_text.set("")
    if s.compare_once:
        s.compare_once=False
        change_mode(s)
    entry=dict(role="user",content=q)
    if skills:entry["skill_names"]=list(skills)
    from chat_files import record
    record(entry,s.profile)
    s.history.append(entry)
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

def folder_panel(s,target=None,*,win=None):
    if not s.can_switch_chat():
        return
    p=s.profile
    folders=set(p.get("folders",[]))|{item["folder"] for item in [p,*p.get("chat_archive",[])] if item.get("folder")}
    embedded=win is not None
    if not embedded:win=Panel(s.root,t("채팅 폴더","Chat folders"),"490x330")
    ttk.Label(win,text=t("폴더를 선택하거나 새 이름을 입력하세요.","Select a folder or enter a new name.")).pack(anchor="w",pady=12)
    field=ttk.Combobox(win,values=sorted(folders))
    field.pack(fill="x",pady=6)
    room=target if target is not None else p
    field.set(room.get("folder",""))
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
        if not embedded:win.destroy()
        if action=="new":
            s.new_chat()
            s.show_page("chat")
        if action!="create":
            room["folder"]=name
        s.savehistory()
        s.find_chat.set("")
        s.folders.current(0)
        s.refresh_chat_picker()
        if name in s.recent_indices:s.recent.see(s.recent_indices.index(name))
        if embedded and action!="new":
            s.show_page("folders",refresh=True)
            s.notify(t("폴더를 저장했습니다.","Folder saved."))
    for action,label in [("create",t("폴더 만들기","Create folder")),("new",t("폴더에서 새 채팅","New chat in folder")),("move",t("현재 채팅 이동","Move current chat")),("remove",t("현재 채팅을 폴더에서 꺼내기","Move current chat out"))]:
        if target is not None:
            if action in ("create","new"):continue
            label=t("이동","Move") if action=="move" else t("폴더에서 꺼내기","Remove from folder")
        ttk.Button(win,text=label,command=lambda a=action:apply(a)).pack(fill="x",pady=3)
    field.bind("<Return>",lambda e:apply("move" if target is not None else "create"))

def choose_ai(s,create=False,*,manage=False,win=None):
    if not s.can_switch_chat():
        return
    import studio_ui as ui
    import library
    profile=s.profile
    agents=profile.setdefault("agents",{})
    if manage and win is None:return s.show_page("presets")
    if win is None:win=Panel(s.root,t("프리셋","Presets"),"640x555")

    def reset():
        for child in win.winfo_children():
            child.destroy()

    def apply(name,previous=None):
        if s.busy or s.chat_busy:
            Messages.showinfo("AI",tr("작업 중"),parent=win)
            return
        if name and agents[name]["model"] not in library.installed():
            Messages.showinfo("MSS AI Studio",t("프리셋 편집에서 설치된 모델을 선택하세요.","Edit the preset to select an installed model."),parent=win)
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
        role=tk.Text(win,wrap="word",height=5,font=(ui.FACE,11),bg=ui.SIDE,fg=ui.INK,relief="flat",padx=12,pady=10,undo=True)
        role.pack(fill="x")
        role.insert("1.0",agent.get("role",""))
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
            if previous and previous!=key:
                agents.pop(previous,None)
                for chat in [profile,*profile.get("chat_archive",[])]:
                    if chat.get("agent")==previous:
                        chat["agent"]=key
            profile["agents"]=agents
            s.savehistory()
            if s.page=="chat" and profile.get("agent"):
                s.page_title.set(profile["agent"][:14])
            listing()
        row=ttk.Frame(win)
        row.pack(fill="x",pady=6)
        ttk.Button(row,text=tr("취소"),command=listing).pack(side="left")
        ttk.Button(row,text=t("저장","Save"),style="Accent.TButton",command=save).pack(side="right")
        name.focus_set()

    def listing():
        reset()
        bar=ttk.Frame(win)
        bar.pack(fill="x",pady=(6,12))
        heading=t("저장한 프리셋","Saved presets") if manage else t("이 채팅에 적용할 프리셋","Choose a preset to use in this chat")
        ttk.Label(bar,text=heading,font=(ui.FACE,13,"bold")).pack(side="left")
        if manage:ttk.Button(bar,text=t("＋ 새 프리셋","＋ New preset"),command=editor,style="Accent.TButton").pack(side="right")
        if not agents:
            hint=t("새 프리셋을 눌러 모델과 답변 방식을 저장하세요.","Choose New preset to save a model and response instructions.")
            if not manage:hint=t("왼쪽 프리셋 메뉴에서 먼저 만들어 주세요.","Create a preset in the sidebar first.")
            ttk.Label(win,text=hint,
                      wraplength=560,foreground=ui.MUTED).pack(anchor="w",pady=(2,14))
        def remove(key):
            if not Messages.askyesno("MSS AI Studio",t("이 프리셋을 삭제하고 연결된 채팅에서 해제할까요?","Delete this preset and remove it from its chats?"),parent=win):return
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
        for key in (list(agents) if manage else ["",*agents]):
            row=ttk.Frame(content,padding=(2,6))
            row.pack(fill="x")
            if manage:
                ttk.Button(row,text=tr("삭제"),style="Quiet.TButton",command=lambda k=key:remove(k)).pack(side="right")
                ttk.Button(row,text=t("편집","Edit"),command=lambda k=key:editor(k)).pack(side="right",padx=5)
            selected=key==profile.get("agent","")
            text=("✓  " if selected else "")+(key or t("프리셋 없이 채팅","Chat without a preset"))
            if key:text+="\n"+agents[key]["model"].removesuffix(".gguf")[:37]
            ttk.Button(row,text=text,style="Recent.TButton",command=lambda k=key:editor(k) if manage else apply(k)).pack(side="left",fill="x",expand=True)
            for widget in [row,*row.winfo_children()]:
                widget.bind("<MouseWheel>",lambda e:canvas.yview_scroll(-1 if e.delta>0 else 1,"units"))
    if create:editor()
    else:listing()

def locations(s,selection):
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
            title=(t("채팅 실행 도구 폴더","Chat runtime folder") if key=="runtime"
                   else t("추가 학습 환경 폴더","Training environment folder"))
            selected=filedialog.askdirectory(parent=win,title=title)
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
        s.ws.verify(automatic=True)
    labels={}
    titles={"runtime":"GGUF · llama.cpp","training":"PyTorch · Unsloth","models":tr("모델")}
    for key in [selection]:
        title=titles[key]
        row=ttk.Frame(win)
        row.pack(fill="x",pady=(10,0))
        ttk.Label(row,text=title).pack(side="left")
        ttk.Button(row,text=t("폴더 열기","Open"),command=lambda k=key:open_dir(k)).pack(side="right")
        if key!="models":
            ttk.Button(row,text=t("찾기","Locate"),command=lambda k=key:connect(k)).pack(side="right")
            ttk.Button(row,text=t("기본 경로","Default"),command=lambda k=key:connect(k,True)).pack(side="right")
        else:
            ttk.Button(row,text=t("GGUF 파일 찾기","Find GGUF file"),
                       command=lambda:(win.destroy(),s.importmodel())).pack(side="right")
        labels[key]=ttk.Label(win,text=str(current(key)),wraplength=540)
        labels[key].pack(anchor="w")
    hint=(t("기존 GGUF 파일을 선택하면 앱의 모델 폴더로 복사합니다.","Select an existing GGUF file to copy it into the app’s model folder.")
          if selection=="models" else
          t("신뢰하는 환경만 연결하세요. 다음 모델 실행이나 학습부터 해당 폴더를 사용합니다.",
            "Link a trusted folder to use it the next time you start a model or train."))
    ttk.Label(win,text=hint,wraplength=530).pack(pady=12)
