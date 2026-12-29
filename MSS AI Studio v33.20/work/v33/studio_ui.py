import hub, connections, chat_files, polish, design, window_layout
from language import tr, preferences
"""Native Tk components shared by the Studio pages."""
import tkinter as tk
from tkinter import ttk, font
from pathlib import Path
import webbrowser
import app, catalog
import workspace, studio26, library
from inline import Switch as Toggle
from knowledge import t
from language import caption
from chat_transcript import ChatTranscript
from windows_ime import match_composition_font

WHITE, SIDE, INK, MUTED = '#ffffff', '#f7f8fa', '#21252d', '#707782'
MINT, ACTIVE, BORDER = '#376fdf', '#e8efff', '#e5e7eb'
FACE = '맑은 고딕'
SYMBOL = 'Segoe MDL2 Assets'


def theme(style):
    global WHITE, SIDE, INK, MUTED, ACTIVE, BORDER, MINT, FACE
    design.configure(style.master,workspace.appearance()[0])
    c=design.colors
    WHITE,SIDE,INK,MUTED,ACTIVE,BORDER,MINT,FACE=(
        c.surface,c.background,c.text,c.muted,c.selected,c.border,c.primary,design.face)
    ChatTranscript.COLORS={"assistant":c.surface_hover,"user":c.selected}
    ChatTranscript.ink,ChatTranscript.paper=INK,WHITE
    style.master.configure(bg=SIDE)
    style.master.tk_setPalette(background=WHITE,foreground=INK,selectBackground=ACTIVE,
                              selectForeground=INK,insertBackground=INK,activeBackground=ACTIVE)
    style.master.option_add("*TCombobox*Listbox.background",WHITE)
    style.master.option_add("*TCombobox*Listbox.foreground",INK)
    style.master.option_add("*TCombobox*Listbox.selectBackground",ACTIVE)
    style.master.option_add("*TCombobox*Listbox.selectForeground",INK)
    style.configure(".",background=WHITE,foreground=INK,font=design.typeface(),fieldbackground=WHITE,
                    bordercolor=BORDER,lightcolor=BORDER,darkcolor=BORDER,focuscolor=MINT)
    style.configure("Settings.TFrame",background=c.surface_hover)
    style.configure("Settings.TLabel",background=c.surface_hover)
    style.configure("Recent.TButton",anchor="w")
    style.configure("TNotebook",borderwidth=0,background=WHITE)
    style.configure("TNotebook.Tab",padding=(12,8),background=SIDE,foreground=MUTED)
    style.map("TNotebook.Tab",background=[("selected",ACTIVE),("active",c.surface_hover)],foreground=[("selected",INK)])
    style.configure("Profile.TFrame",background=SIDE)
    style.configure("Profile.TLabel",background=SIDE,foreground=MUTED,font=design.typeface(13,"bold"))
    style.map("TCombobox",fieldbackground=[("readonly",WHITE)],foreground=[("readonly",INK)],
              selectbackground=[("readonly",WHITE)],selectforeground=[("readonly",INK)])
    style.configure("Vertical.TScrollbar",width=8,background=BORDER,troughcolor=WHITE,
                    bordercolor=WHITE,lightcolor=WHITE,darkcolor=WHITE,arrowsize=7,arrowcolor=MUTED)
    style.configure("Treeview",rowheight=44,background=WHITE,fieldbackground=WHITE,borderwidth=0)
    style.map("Treeview",background=[("selected",ACTIVE)],foreground=[("selected",INK)])
    style.configure("Treeview.Heading",background=SIDE,borderwidth=0,padding=6,foreground=MUTED,font=design.typeface(13,"bold"))
    style.configure("Filter.Toolbutton",borderwidth=0,relief="flat",padding=(4,6),background=WHITE,foreground=MUTED)
    style.map("Filter.Toolbutton",background=[("selected",ACTIVE),("active",c.surface_hover)],foreground=[("selected",MINT)])
    for kind in ("TCheckbutton","TRadiobutton"):
        style.map(kind,background=[("active",c.surface_hover)],indicatorcolor=[("selected",MINT),("!selected",SIDE)],
                  foreground=[("disabled",MUTED)])
    style.configure("TProgressbar",background=MINT,troughcolor=SIDE)
    style.configure("Danger.TButton",foreground=c.error)
    style.configure("TScale",background=WHITE,troughcolor=BORDER)
    soft_buttons(style)


def soft_buttons(style):
    """Use stretchable corners so native ttk keyboard and disabled states still work."""
    c=design.colors
    mode="Day" if c==design.LIGHT else "Night"
    import sys
    polish.inputs(style,sys.modules[__name__],mode)
    def image(color):return polish.surface(style.master,color,"",design.CONTROL_RADIUS,stretch=True)
    for kind,base,hover,pressed in [
        ("TButton",c.surface_hover,ACTIVE,ACTIVE),
        ("Accent.TButton",MINT,c.hover,c.pressed),
        ("Quiet.TButton",WHITE,c.surface_hover,ACTIVE),
        ("Recent.TButton",SIDE,ACTIVE,ACTIVE),
         ("Feedback.TButton",ACTIVE,ACTIVE,ACTIVE)]:
        name=mode+kind+".surface"
        if name not in style.element_names():
            style.element_create(name,"image",image(base),("disabled",image(SIDE)),("pressed",image(pressed)),
                                 ("active",image(hover)),("focus",image(hover)),border=design.CONTROL_RADIUS,padding=0,sticky="nsew",width=28,height=28)
        style.layout(kind,[(name,{"sticky":"nsew","children":[("Button.padding",{"sticky":"nsew",
            "children":[("Button.label",{"sticky":"nsew"})]})]})])
        style.configure(kind,background=WHITE,foreground=c.button_text if kind=="Accent.TButton" else INK)
        style.map(kind,background=[("disabled",WHITE),("active",WHITE),("pressed",WHITE)],
                  foreground=[("disabled",MUTED)])
    style.configure("TButton",padding=(10,9))
    style.configure("Recent.TButton",padding=(14,7))
    style.configure("Accent.TButton",padding=(13,9))
    style.configure("Quiet.TButton",padding=(7,5))
    style.configure("TNotebook",bordercolor=BORDER,lightcolor=BORDER,darkcolor=BORDER)
    style.configure("TNotebook.Tab",bordercolor=BORDER,lightcolor=BORDER,darkcolor=BORDER)
    style.configure("Treeview",bordercolor=BORDER,lightcolor=BORDER,darkcolor=BORDER)
    style.configure("TCombobox",lightcolor=BORDER,darkcolor=BORDER)
    style.configure("Vertical.TScrollbar",background=BORDER)
    style.map("TCombobox",bordercolor=[("focus",MINT)])
    style.configure("TNotebook.Tab",padding=(14,8),borderwidth=0)
    style.map("TNotebook.Tab",foreground=[("selected",INK)])
    style.configure("Treeview.Heading",relief="flat")
    style.master.option_add("*TButton.cursor","hand2")
    # These toolbars have fixed pixel widths. Keep the user's message and input fonts independent.
    if style.master.winfo_fpixels("10p")>17:
        style.configure(".",font=(FACE,-16))
        style.configure("Treeview.Heading",font=(FACE,-15,"bold"))
        style.configure("TNotebook.Tab",padding=(10,6))
        style.configure("Filter.Toolbutton",padding=(4,5))


def scroll_area(parent,*,maximum=None):
    viewport=tk.Canvas(parent,bg=WHITE,highlightthickness=0)
    scrollbar=ttk.Scrollbar(parent,command=viewport.yview)
    viewport.configure(yscrollcommand=scrollbar.set)
    def sync(first,last):
        scrollbar.set(first,last)
        if float(first)<=0 and float(last)>=1:
            scrollbar.pack_forget()
        elif not scrollbar.winfo_manager():
            scrollbar.pack(side="right",fill="y",before=viewport)
    viewport.configure(yscrollcommand=sync)
    viewport.pack(side="left",fill="both",expand=True)
    panel=ttk.Frame(viewport)
    item=viewport.create_window(0,0,window=panel,anchor="nw")
    def resize(event):
        width=min(event.width,maximum) if maximum else event.width
        viewport.coords(item,max(0,(event.width-width)//2),0)
        viewport.itemconfigure(item,width=width)
    viewport.bind("<Configure>",resize)
    panel.bind("<Configure>",lambda event:viewport.configure(scrollregion=(0,0,viewport.winfo_width(),panel.winfo_height())))
    return viewport,panel


def setup_area(s):
    s.setup_scroll,panel=scroll_area(s.downloads,maximum=design.SETUP_WIDTH)
    s.setup_content=panel
    s.setup_state=[]
    s.setup_buttons=[]
    large=s.root.winfo_fpixels("10p")>17
    def open_models():
        s.show_page("models")
        s.library_tabs.select(1)
    def install(accelerated):
        s.task(lambda:app.trainenv(accelerated=accelerated),label=t("학습 환경 설치 중","Installing training packages"),cancellable=True,retry=True)
    def section(title,subtitle,action,command,key):
        box=tk.Frame(panel,bg=SIDE,padx=15,pady=7 if large else 10)
        box.pack(fill="x",pady=4)
        box.columnconfigure(0,weight=1)
        btn=ttk.Button(box,text=action,command=command,width=15)
        btn.grid(row=0,column=1,rowspan=2,sticky="e",padx=(12,0))
        find=ttk.Button(box,text=caption("기존 환경 찾기","Find existing files"),width=18,
                        command=lambda:studio26.locations(s,key))
        find.grid(row=0,column=2,rowspan=2,sticky="e",padx=(7,0))
        s.setup_buttons.append(btn)
        heading=tk.Frame(box,bg=SIDE)
        heading.grid(row=0,column=0,sticky="ew")
        tk.Label(heading,text=title,font=(FACE,-15,"bold"),bg=SIDE,fg=INK).pack(side="left")
        state=tk.StringVar()
        s.setup_state.append(state)
        tk.Label(heading,textvariable=state,bg=SIDE,fg=MINT if WHITE=="#ffffff" else "#a5c6ff",font=(FACE,-13,"bold")).pack(side="left",padx=8)
        tip=tk.Label(box,text=subtitle,justify="left",wraplength=460,bg=SIDE,fg=MUTED,font=(FACE,-14))
        tip.grid(row=1,column=0,sticky="w")
        def wrap(event):
            width=max(120,event.width-btn.winfo_reqwidth()-find.winfo_reqwidth()-58)
            if int(tip.cget("wraplength"))!=width:
                tip.configure(wraplength=width)
        box.bind("<Configure>",wrap)
    head=ttk.Frame(panel)
    head.pack(fill="x",pady=(0,6))
    s.setup_title=tk.StringVar()
    ttk.Label(head,textvariable=s.setup_title,font=(FACE,-17,"bold")).pack(side="left")
    s.setup_chat=ttk.Button(head,text=caption("채팅 열기","Open chat"),command=lambda:s.show_page("chat"),style="Accent.TButton")
    section(caption("1   채팅 실행 도구","1   Chat runtime"),
            caption("내 컴퓨터에서 AI 모델을 실행합니다. 한 번만 설치하면 됩니다.","Runs models on this PC. Install this once."),
            caption("GGUF 설치","Install GGUF"),s.download_runtime,"runtime")
    section(caption("2   대화용 모델","2   Chat model"),
            caption("답변을 만드는 AI입니다. 모델을 고르고 ‘모델 다운로드’에서 ‘대화용만’을 선택하세요.","Choose a model, then Download model → Chat only."),
            caption("모델 받기","Get models"),open_models,"models")
    ttk.Label(panel,text=caption("GPU 학습 · 선택 사항","GPU training · Optional"),font=(FACE,-17,"bold")).pack(anchor="w",pady=(13,6))
    s.cuda_card=gpu=tk.Frame(panel,bg=SIDE,padx=15,pady=10)
    gpu.pack(fill="x",pady=4)
    s.cuda_button=ttk.Button(gpu,text=caption("CUDA 설치","Install CUDA"),width=18,command=lambda:s.task(
        lambda:app.trainenv(cuda_only=True),label=caption("GPU 확인 및 CUDA 설치","Detecting GPU and installing CUDA"),
        cancellable=True,retry=True))
    s.cuda_button.pack(side="right",padx=(8,0))
    tk.Label(gpu,text=caption("CUDA · GPU 자동 감지","Training CUDA · GPU detection"),
        font=(FACE,-15,"bold"),bg=SIDE,fg=INK).pack(anchor="w")
    gpu_tip=tk.Label(gpu,text=caption("NVIDIA 그래픽 카드에 맞는 PyTorch CUDA를 설치합니다. Unsloth를 설치하면 따로 받을 필요가 없습니다.",
        "Installs the PyTorch CUDA runtime for your NVIDIA GPU and driver. Also included with Unsloth."),
        bg=SIDE,fg=MUTED,justify="left",wraplength=430,font=(FACE,-14))
    gpu_tip.pack(anchor="w")
    gpu.bind("<Configure>",lambda event:gpu_tip.configure(wraplength=max(150,event.width-210)))
    section(caption("추가 학습 환경","Training tools"),
            caption("내 데이터로 모델을 학습할 때 사용합니다. NVIDIA 그래픽 카드가 필요합니다.",
                    "Only for training with your examples. Requires an NVIDIA GPU. Unsloth includes PyTorch."),
            caption("Unsloth 설치","Install Unsloth"),lambda:install(True),"training")
    ttk.Label(panel,text=caption("기존 파일과 설치 관리","Existing files and maintenance"),font=(FACE,11,"bold")).pack(anchor="w",pady=(10,3))
    row=ttk.Frame(panel)
    row.pack(fill="x",pady=3)
    s.standard_install=ttk.Button(row,text=caption("일반 4비트 설치","Standard 4-bit"),command=lambda:install(False))
    s.install_extras=ttk.Button(row,style="Quiet.TButton",command=lambda:install_details(s,not s.install_expanded))
    s.install_extras.pack(side="left")
    ttk.Button(row,text=caption("설치 로그","Install log"),command=lambda:s.logs("training-install.log")).pack(side="left")
    ttk.Button(row,text=caption("오류 로그","Error log"),command=s.logs).pack(side="left",padx=5)


def bind_scroll(viewport,root=None):
    def wheel(event):
        if event.delta:
            viewport.yview_scroll(-1 if event.delta>0 else 1,"units")
            return "break"

    def bind(widget):
        widget.bind("<MouseWheel>",wheel,add="+")
        for child in widget.winfo_children():
            bind(child)

    bind(viewport if root is None else root)


def rounded(canvas,x,y,w,h,r,fill,outline=''):
    polish.shape(canvas,x,y,w,h,r,fill,outline)


class Nav(tk.Canvas):
    def __init__(self,parent,icon,label,command,primary=False):
        super().__init__(parent,bg=SIDE,bd=0,highlightthickness=0,width=180,height=30,
                         cursor='hand2',takefocus=True)
        self.icon,self.text,self.primary=icon,label,primary
        self.command=command
        self.active=self.hover=False
        self.bind('<Configure>',self.draw)
        for event in ('<Enter>','<Leave>','<FocusIn>','<FocusOut>'):
            self.bind(event,lambda e, flag=event in ('<Enter>','<FocusIn>'): self.highlight(flag))
        for event in ('<Button-1>','<Return>','<space>'):
            self.bind(event,lambda e:command())
        self.pack(fill='x',padx=10,pady=1)

    def highlight(self,flag):
        self.hover=flag
        self.draw()

    def draw(self,event=None):
        self.delete('all')
        selected=self.active or self.primary
        bg=ACTIVE if self.active or self.primary else design.colors.surface_hover if self.hover else SIDE
        h=int(self.cget("height"))
        if bg!=SIDE:rounded(self,0,0,self.winfo_width(),h,design.CONTROL_RADIUS,bg)
        self.create_image(21,h/2,image=polish.icon(self,self.icon,"blue" if selected and WHITE=="#ffffff" else None))
        self.create_text(42,h/2,anchor="w",text=self.text,font=design.typeface(14,"bold" if selected else "normal"),fill=MINT if selected else INK)

    def invoke(self):
        self.command()


def sidebar(s,root):
    s.sidebar=panel=tk.Frame(root,bg=SIDE,width=244)
    panel.grid(row=0,column=0,sticky='nsew')
    panel.pack_propagate(False)
    s.logo_icon=tk.PhotoImage(file=Path(__file__).with_name('logo-icon.png'))
    root.iconphoto(True,s.logo_icon)
    top=tk.Frame(panel,bg=SIDE)
    compact=root.winfo_fpixels("10p")>17
    top.pack(fill="x",padx=14,pady=(12,11))
    tk.Label(top,image=polish.asset(top,"studio"),bg=SIDE,bd=0).pack(side="left")
    brand=tk.Frame(top,bg=SIDE)
    brand.pack(side="left",padx=(8,0))
    tk.Label(brand,text="MSS AI Studio",font=design.typeface(15,"bold"),fg=INK,bg=SIDE).pack(anchor="w")
    tk.Label(brand,text="v"+s.version,font=design.typeface(12),fg=MUTED,bg=SIDE).pack(anchor="w")
    s.side_toggle=polish.Action(top,"panel-left",s.ws.sidebar,bg=SIDE,diameter=30,outline=False)
    s.side_toggle.pack(side="right")
    s.new_button=Nav(panel,"square-pen",tr("새 채팅"),lambda:studio26.new_room(s),True)
    s.navbuttons={}
    group=tk.Frame(panel,bg=SIDE)
    for key,icon,label in [
        ("home","house",tr("홈")),("chat","message-circle",tr("채팅")),
        ("models","box",tr("모델")),("data","database",tr("데이터")),
        ("training_info","graduation-cap",tr("학습 정보")),("profile","user-round",caption("프로필","Profile")),
        ("presets","sliders-horizontal",caption("프리셋","Presets")),("skills","sparkles",caption("스킬","Skills")),
        ("mcp","mcp",caption("MCP 연결","MCP connections"))]:
        if key=="profile":
            import guidance
            separator=tk.Frame(panel,bg=SIDE)
            separator.pack(fill="x",padx=12,pady=(3,0))
            group.pack(fill="x")
            def toggle_group():
                if group.winfo_manager():group.pack_forget()
                else:group.pack(fill="x",after=separator)
            control=polish.Action(separator,"chevron-down",toggle_group,bg=SIDE,diameter=22,outline=False)
            control.pack(side="right",padx=(0,2))
            tk.Frame(separator,bg=BORDER,height=1).pack(side="left",fill="x",expand=True,padx=8)
            guidance.explain(control,"프로필과 도구 메뉴 접기 · 펼치기","Toggle profile and tool menus")
        parent=group if key in ("profile","presets","skills","mcp") else panel
        s.navbuttons[key]=Nav(parent,icon,label,lambda k=key:s.show_page(k))
    s.profile_button,s.preset_menu,s.skill_menu,s.mcp_menu=[s.navbuttons[k] for k in ("profile","presets","skills","mcp")]
    bottom=tk.Frame(panel,bg=SIDE)
    bottom.pack(side="bottom",fill="x",pady=(2,7))
    tk.Frame(bottom,bg=BORDER,height=1).pack(fill="x",padx=20,pady=5)
    s.settings_button=Nav(bottom,"settings",tr("설정"),lambda:studio26.settings(s))
    s.navbuttons["help"]=Nav(bottom,"circle-question-mark",tr("도움말"),s.command_help)
    s.navbuttons["downloads"]=Nav(bottom,"download",tr("설치"),lambda:s.show_page("downloads"))
    folderbar=tk.Frame(panel,bg=SIDE)
    folderbar.pack(fill="x",padx=16,pady=(5,2))
    tk.Label(folderbar,text=tr("최근 채팅"),font=(FACE,-12,"bold"),bg=SIDE,fg=MUTED).pack(side="left",padx=3)
    s.folder_button=polish.Action(folderbar,"folder-plus",lambda:s.show_page("folders"),bg=SIDE,diameter=27,outline=False)
    s.folder_button.pack(side="right")
    s.navbuttons["folders"]=s.folder_button
    import guidance
    guidance.explain(s.folder_button,"채팅 폴더 만들기 및 이동","Create folders and move conversations")
    guidance.explain(s.side_toggle,"사이드바 접기  ·  Ctrl+B","Collapse sidebar  ·  Ctrl+B")
    search=ttk.Entry(panel,textvariable=s.find_chat,width=16)
    search.pack(fill='x',padx=19,pady=(0,4))
    prompt=tk.Label(search,text=caption("채팅 검색   Ctrl+F","Find chats   Ctrl+F"),bg=SIDE if WHITE!="#ffffff" else WHITE,fg=MUTED,font=(FACE,9),cursor="xterm")
    def search_hint(event=None):
        if s.find_chat.get() or search.focus_get()==search:prompt.place_forget()
        else:prompt.place(x=6,rely=.5,anchor="w")
    for ev in ("<FocusIn>","<FocusOut>"):search.bind(ev,search_hint)
    prompt.bind("<Button-1>",lambda e:search.focus_set())
    def update_matches(*_):
        search_hint()
        s.refresh_chat_picker()
        if getattr(s,"page",None)=="home" and hasattr(s,"home_recent"):
            import guidance
            guidance.recent(s)
    s.find_chat.trace_add("write",update_matches)
    search_hint()
    def focus_search(event):
        if s.root.grab_current():return
        if not s.ws.sidebar_visible:s.ws.sidebar()
        search.focus_set()
        return "break"
    s.root.bind("<Control-f>",focus_search)
    s.folders=ttk.Combobox(panel,state="readonly",width=14,textvariable=s.ws.filter)
    s.folders.pack(fill="x",padx=19,pady=2)
    s.folders.bind("<<ComboboxSelected>>",lambda e:s.refresh_chat_picker())
    recent_frame=tk.Frame(panel,bg=SIDE)
    recent_frame.pack(fill="both",expand=True,padx=12,pady=4)
    s.recent=tk.Listbox(recent_frame,bg=SIDE,fg=INK,selectbackground=ACTIVE,selectforeground=INK,
                        font=(FACE,-16 if compact else 10),relief='flat',bd=0,highlightthickness=0,activestyle='none',
                        exportselection=False,cursor='hand2',height=3)
    scroll=ttk.Scrollbar(recent_frame,command=s.recent.yview)
    def scroll_recent(first,last):
        scroll.set(first,last)
        if float(first)<=0 and float(last)>=1:scroll.pack_forget()
        elif not scroll.winfo_manager():scroll.pack(side="right",fill="y",before=s.recent)
    s.recent.configure(yscrollcommand=scroll_recent)
    s.recent_row_font=font.Font(font=s.recent["font"])
    s.recent.pack(fill="both",expand=True,padx=(8,0))
    def open_recent(event):
        sel=s.recent.curselection()
        if sel:
            index=s.recent_indices[sel[0]]
            if isinstance(index,str):
                studio26.toggle_folder(s,index)
                return
            if index is None:
                s.recent.selection_clear(0,"end")
                return
            s.show_page("chat")
            if index:s.change_chat(-index)
            s.recent.selection_clear(0,'end')
    s.recent.bind('<<ListboxSelect>>',open_recent)
    s.recent.bind('<Button-3>',s.room_menu)
    def clear_preview(event=None):
        row=s.recent.hover_row
        if row is not None and row<s.recent.size():
            active=s.recent_indices[row]==0
            s.recent.itemconfigure(row,background=ACTIVE if active else SIDE)
        timer=getattr(s.recent,"preview_timer",None)
        if timer:
            s.recent.after_cancel(timer)
            s.recent.preview_timer=None
        preview=getattr(s.recent,"preview",None)
        if preview and preview.winfo_exists():preview.destroy()
        s.recent.preview=None
        s.recent.hover_row=None
    def preview_title(event):
        row=s.recent.nearest(event.y)
        if row==s.recent.hover_row:return
        clear_preview()
        if row>=s.recent.size():return
        s.recent.hover_row=row
        if s.recent_indices[row] is not None and s.recent_indices[row]!=0:
            s.recent.itemconfigure(row,background=design.colors.surface_hover)
        if row not in s.recent_truncated:return
        def show():
            s.recent.preview_timer=None
            if root.grab_current() or not s.recent.winfo_ismapped():return
            bubble=ttk.Label(root,text=s.recent_truncated.get(row,""),padding=8,wraplength=300,style="Settings.TLabel")
            s.recent.preview=bubble
            bubble.place(x=panel.winfo_width()-4,y=event.y_root-root.winfo_rooty())
            bubble.lift()
        s.recent.preview_timer=s.recent.after(450,show)
    s.recent.hover_row=None
    s.recent.bind("<Motion>",preview_title)
    for event in ("<Leave>","<ButtonPress>","<Unmap>"):s.recent.bind(event,clear_preview,add="+")

    def compact_nav(event):
        h=26 if event.height<735 else 34 if event.height<860 else 38
        for button in [*panel.winfo_children(),*bottom.winfo_children(),*group.winfo_children()]:
            if isinstance(button,Nav) and int(button.cget("height"))!=h:
                button.configure(height=h)
    panel.bind("<Configure>",compact_nav)
    rail=s.sidebar_rail=tk.Frame(root,width=64,bg=SIDE)
    rail.grid(row=0,column=0,sticky="nsew")
    rail.grid_remove()
    rail.pack_propagate(False)
    def shortcut(key,command,label,parent=rail):
        button=polish.Action(parent,key,command,bg=SIDE,diameter=36,outline=False)
        button.pack(pady=4)
        guidance.explain(button,label,label)
        return button
    s.rail_toggle=shortcut("panel-left",s.ws.sidebar,caption("사이드바 펼치기","Expand sidebar"))
    shortcut("square-pen",s.new_button.invoke,s.new_button.text)
    s.rail_buttons={}
    lower=tk.Frame(rail,bg=SIDE)
    lower.pack(side="bottom",fill="x",pady=8)
    for key in ("home","chat","models","data","training_info","profile","presets","skills","mcp","help","downloads"):
        nav=s.navbuttons[key]
        s.rail_buttons[key]=shortcut(nav.icon,nav.invoke,nav.text,lower if key in ("help","downloads") else rail)
    shortcut("settings",s.settings_button.invoke,s.settings_button.text,lower)



def chat_area(s,shell,header,Switch):
    s.shell=shell
    s.chat_actions=actions=ttk.Frame(header)
    actions.pack(side='right',padx=8)
    s.active_mcp=ttk.Button(actions,style="Quiet.TButton",command=lambda:connections.use_selected(s))
    s.chat_picker=ttk.Combobox(actions,state='readonly',width=15)
    s.chat_picker.pack(side='left',padx=6)
    s.chat_picker.bind('<<ComboboxSelected>>',s.open_chat)
    s.chat_settings_button=ttk.Button(actions,text=caption('대화 설정 ▾','Chat settings ▾'),
                                      style='Header.TButton',command=s.toggle_options)
    s.chat_settings_button.pack(side='left',padx=(4,0))
    import personal
    s.options=opts=ttk.Frame(s.chat,padding=(8,4,8,12))
    s.auto_save_label=tk.StringVar()
    s.follow_label=tk.StringVar()
    s.follow_output=tk.BooleanVar(value=True)
    s.auto_switch=Switch(opts,s.toggle_auto_save_data)
    s.follow_switch=Switch(opts,s.toggle_output_follow)
    for i,(switch,text) in enumerate(((s.auto_switch,s.auto_save_label),(s.follow_switch,s.follow_label))):
        switch.grid(row=i,column=0,pady=3)
        ttk.Label(opts,textvariable=text).grid(row=i,column=1,sticky='w',padx=8)
    opts.columnconfigure(2,weight=1)
    ttk.Button(opts,text=tr("이름 변경"),command=lambda:personal.rename(s)).grid(row=0,column=2,padx=4,sticky="e")
    ttk.Button(opts,text=caption("채팅 폴더","Chat folder"),command=lambda:studio26.folder_panel(s)).grid(row=1,column=2,padx=4,sticky="e")
    ttk.Button(opts,text=tr('대화 선택 학습'),command=s.choose_chat_training).grid(row=0,column=3,sticky='ew')
    ttk.Button(opts,text=tr('채팅방 삭제'),style='Quiet.TButton',command=s.delete_chat).grid(row=1,column=3,sticky='ew')
    studio26.mode_bar(s)
    s.chat_profile_button=ttk.Button(s.mode_frame,style="Quiet.TButton",command=lambda:studio26.chat_scope(s))
    s.chat_profile_button.pack(side="right",padx=(0,4))
    s.messages=ChatTranscript(s.chat)
    s.messages.pack(fill='both',expand=True)
    s.hero=hero=tk.Frame(s.messages.canvas,bg=WHITE)
    from mascot import Fox
    s.fox=Fox(hero,WHITE,studio26.prefs().get("fox_motion","on"),on_departure=s.arrange_chat)
    s.fox.pack(padx=(24,0),pady=(0,9))
    ready=tk.Label(header,text=t("✓  모델 준비됨","✓  Model ready"),bg=ACTIVE,fg=INK,
                   font=design.typeface(13,"bold"),padx=10,pady=4)
    ready_timer=None
    def clear_ready(event=None):
        nonlocal ready_timer
        if ready_timer is not None:
            ready.after_cancel(ready_timer)
            ready_timer=None
        if event is None:ready.pack_forget()
    def flash_ready():
        nonlocal ready_timer
        clear_ready()
        ready.pack(side="left",after=s.title_label,padx=(10,0))
        ready_timer=ready.after(2500,clear_ready)
    ready.bind("<Destroy>",clear_ready)
    s.model_ready_notice=ready
    s.flash_model_ready=flash_ready
    s.messages.canvas.bind("<Configure>",s.fox.resize,add="+")
    s.chat_head=tk.StringVar()
    big=s.root.winfo_fpixels("10p")>17
    s.hero_details=tk.Frame(hero,bg=WHITE)
    s.hero_details.pack()
    tk.Label(s.hero_details,textvariable=s.chat_head,bg=WHITE,fg=INK,font=(FACE,-25 if big else 16,'bold')).pack(pady=(0,6))
    s.welcome=tk.StringVar()
    tk.Label(s.hero_details,textvariable=s.welcome,bg=WHITE,fg=MUTED,wraplength=565,font=(FACE,-16 if big else 10)).pack()
    s.chat_link=ttk.Button(s.hero_details,style="Accent.TButton")
    s.web_notice=tk.StringVar()
    s.web_banner=ttk.Label(shell,textvariable=s.web_notice,foreground=MUTED,font=design.typeface(13))
    s.web_banner.grid(row=2,column=0,sticky="s",pady=(0,1))
    s.web_banner.grid_remove()
    s.arrows=ttk.Frame(s.chat)
    for icon,label,action in (("jump-up",t("맨 위로","Jump to top"),s.messages.jump_top),
                              ("jump-down",t("맨 아래로","Jump to bottom"),s.messages.jump_bottom)):
        button=polish.Action(s.arrows,icon,action)
        button.accessible_name=label
        button.pack(side="left",padx=2)
    footer=ttk.Frame(shell,padding=(25,6,25,10))
    footer.grid(row=4,column=0,sticky='ew')
    s.footer=footer
    s.status=tk.StringVar(value=tr('준비 완료'))
    status=ttk.Label(footer,textvariable=s.status,foreground=MUTED,font=(FACE,9))
    footer.bind('<Configure>',lambda e:status.configure(wraplength=max(140,e.width-292)))
    s.exit_button=ttk.Button(footer,text=tr('저장 후 종료'),command=s.close,style='Quiet.TButton')
    s.exit_button.pack(side='right',padx=(8,0))
    s.cancel_button=ttk.Button(footer,text=tr('작업 취소'),command=s.cancel_task)
    s.activity_button=ttk.Button(footer,style="Quiet.TButton",command=s.activity.open)
    s.activity_button.pack(side="right",padx=(6,0))
    s.activity_result=ttk.Button(footer,text=t("결과 열기","Open result"),style="Feedback.TButton",
                                  command=s.activity.open_latest)
    s.activity.update()
    status.bind("<Button-1>",lambda e:s.show_reference())
    status.pack(side='left',fill='x',expand=True)
    s.composer=card=tk.Canvas(shell,highlightthickness=0,height=112,bg=WHITE)
    card.grid(row=2,column=0,sticky='ew',padx=28,pady=(6,23))
    s.web_banner.lift()
    inner=tk.Frame(card,bg=WHITE)
    inner.place(x=12,y=8,relwidth=1,width=-24,relheight=1,height=-20)
    def paint(event=None):
        card.delete('all')
        w=card.winfo_width()
        h=card.winfo_height()
        rounded(card,1,1,w-1,h-3,design.COMPOSER_RADIUS,WHITE,MINT if s.root.focus_get()==s.prompt else BORDER)
    card.bind('<Configure>',window_layout.coalesce(card,paint))
    s.input_font=font.Font(root=s.root,family=FACE,size=12)
    s.draft_text=tk.StringVar()
    from chat_input import ChatInput
    attachments=tk.Frame(inner,bg=WHITE)
    file_names=tk.StringVar()
    file_summary=ttk.Button(attachments,textvariable=file_names,style="Quiet.TButton",
                            command=lambda:s.ws.settings(reference_manager=True))
    file_summary.pack(side="left",fill="x",expand=True)
    file_font=font.nametofont("TkDefaultFont",root=s.root)
    attachment_names=[]
    rows_visible=1
    def grow(rows):
        nonlocal rows_visible
        rows_visible=rows
        height=69+s.input_font.metrics("linespace")*rows
        if attachment_names:height+=file_summary.winfo_reqheight()+4
        if int(card["height"])!=height:card.configure(height=height)
    def attachment_caption(event=None):
        if not attachment_names:return
        count=len(attachment_names)
        prefix=t(f"첨부 {count}개",f"{count} attached")+"  ·  "
        remaining=max(45,inner.winfo_width()-file_font.measure(prefix)-42)
        names=[]
        for name in attachment_names:
            if file_font.measure("  ·  ".join([*names,name]))>remaining:break
            names.append(name)
        if not names:
            name=attachment_names[0]
            while len(name)>1 and file_font.measure(name+"…")>remaining:name=name[:-1]
            names.append(name+"…")
        extra=count-len(names)
        file_names.set(prefix+"  ·  ".join(names)+(f"  +{extra}" if extra else ""))
    def refresh_attachments():
        attachment_names[:]=chat_files.pending(s.profile)
        if attachment_names:
            attachment_caption()
            if not attachments.winfo_manager():attachments.pack(fill="x",after=s.prompt,pady=(2,2))
        else:attachments.pack_forget()
        grow(rows_visible)
    s.refresh_attachments=refresh_attachments
    inner.bind("<Configure>",attachment_caption,add="+")
    s.prompt=ChatInput(inner,s.draft_text,grow,font=s.input_font,bg=WHITE,fg=INK,pady=3,padx=4,
                       insertbackground=MINT,selectbackground=ACTIVE,selectforeground=INK)
    s.prompt.pack(fill="x",padx=4)
    hint=tk.Label(inner,bg=WHITE,fg=MUTED,text=tr('메시지를 입력하세요'),font=s.input_font,cursor='xterm')
    hint.bind('<Button-1>',lambda e:s.prompt.focus_set())
    s.prompt_hint=hint
    def placeholder(*_):
        if len(s.draft_text.get())>0:
            hint.place_forget()
        else:
            hint.place(x=8,y=3)
    def typing(event):
        # Windows IME draws the first syllable before committing it to the entry.
        if event.keycode==229 or (event.char and event.char.isprintable()):
            hint.place_forget()
    s.draft_text.trace_add("write",placeholder)
    s.prompt.bind("<KeyPress>",typing,add="+")
    s.prompt.bind("<KeyRelease>",lambda e:placeholder() if e.keycode!=229 else None,add="+")
    placeholder()
    s.prompt.bind('<FocusIn>',paint)
    s.prompt.bind('<FocusOut>',paint)
    s.prompt.bind("<FocusOut>",lambda e:placeholder(),add="+")
    match_composition_font(s.prompt,s.input_font)
    def send_message(event):
        if event.keycode!=229 and not s.skill_picker.enter():s.send()
        return "break"
    s.prompt.bind("<Return>",send_message)
    s.prompt.bind("<Shift-Return>",lambda event:(s.prompt.insert("insert","\n"),"break")[1])
    line=ttk.Frame(inner)
    line.pack(fill='x',side='bottom',pady=2)
    polish.composer(s,line)
    from skill_picker import Picker
    s.skill_picker=Picker(s)
    s.running_model=None
    s.more_tools=polish.Action(header,"plus",s.open_commands)
    def align_chat():
        gutter=max(28,(shell.winfo_width()-design.CHAT_WIDTH)//2)
        if gutter==getattr(s,"chat_gutter",None):return
        s.chat_gutter=gutter
        if card.winfo_manager():card.grid_configure(padx=gutter)
        s.chat.configure(padding=(gutter,0,gutter,12))
    shell.bind("<Configure>",window_layout.coalesce(shell,align_chat),add="+")




def model_area(s):
    panel=library.build(s)
    s.catalog_tip=tk.StringVar()

    s.category=tk.StringVar(value='전체')
    s.purpose=tk.StringVar(value='전체')
    s.filter_count=tk.StringVar()
    s.size_buttons=[]
    s.role_buttons={}
    def size_scope(event=None):
        bands=catalog.TOTAL_BANDS if scope.current()==0 else catalog.BANDS
        s.table.configure(displaycolumns=("name","total" if scope.current()==0 else "gb"))
        for option,value in zip(s.size_buttons,bands):
            option.configure(text=value,value=value)
        s.category.set("전체")
        s.filter_models()
    for label,var,items in [(tr('용도'),s.purpose,('전체',*catalog.PURPOSES)),(tr('크기'),s.category,('전체',*catalog.BANDS))]:
        line=ttk.Frame(panel)
        line.pack(fill='x',pady=(0,5))
        if var==s.category:
            s.scope=scope=ttk.Combobox(line,values=[tr("전체 크기"),"GGUF"],width=8,state="readonly")
            scope.current(1)
            scope.pack(side="left")
            scope.bind("<<ComboboxSelected>>",size_scope)
        else:
            ttk.Label(line,text=label,width=8,foreground=MUTED).pack(side="left")
        for item in items:
            role_icons=dict(zip(catalog.PURPOSES,["message-circle","code-xml","brain","layers-3","pen-line"]))
            option=ttk.Radiobutton(line,text=tr(item),image=polish.icon(line,role_icons[item]) if item in role_icons else "",compound="left",value=item,variable=var,style='Filter.Toolbutton',
                            command=s.filter_models)
            option.pack(side='left',padx=(0,2))
            if var==s.purpose:s.role_buttons[item]=option
            if var==s.category and item!='전체':s.size_buttons.append(option)
    top=ttk.Frame(panel)
    top.pack(fill='x',pady=(3,7))
    ttk.Label(top,textvariable=s.filter_count,font=(FACE,10,'bold')).pack(side='left')
    ttk.Button(top,text=tr('전체 비교표'),style='Quiet.TButton',command=lambda:library.guide(s)).pack(side='right')
    brands=sorted({catalog.brand(name) for name in catalog.PICKS})
    s.brand=ttk.Combobox(top,state="readonly",width=12,values=[("All families" if preferences["ui"]=="en" else "모든 계열"),*brands])
    s.brand.current(0)
    s.brand.pack(side="left",padx=(8,0))
    s.brand.bind("<<ComboboxSelected>>",s.filter_models)
    s.family=ttk.Combobox(top,state='readonly',values=catalog.GROUPS['전체'],width=22)
    s.family.current(0)
    s.model_query=tk.StringVar()
    ttk.Label(top,text=caption("  검색","  Search")).pack(side="left",padx=4)
    ttk.Entry(top,textvariable=s.model_query,width=12).pack(side="left",fill="x",expand=True,padx=5)
    s.model_query.trace_add("write",lambda *_:s.filter_models())
    s.family.bind('<<ComboboxSelected>>',s.change_family)
    bottom=ttk.Frame(panel)
    bottom.pack(side='bottom',fill='x',pady=(9,0))
    s.pick_model=ttk.Button(bottom,text=tr("모델 사용"),command=s.use_catalog_model)
    s.pick_model.pack(side="right")
    ttk.Button(bottom,text=tr('GGUF 가져오기'),command=s.importmodel).pack(side='left')
    ttk.Button(bottom,text=tr('다른 양자화 선택'),command=s.variants).pack(side='left',padx=6)
    s.model_readiness=tk.StringVar()
    s.spec=tk.StringVar()
    s.variantkeys=[]
    s.choices=tk.Listbox(panel,selectmode='multiple',height=4,exportselection=False,relief='flat',bg=SIDE,
                         font=(FACE,10),selectbackground=ACTIVE,selectforeground=MINT,highlightthickness=0)
    s.table_frame=container=ttk.Frame(panel)
    container.pack(fill="both",expand=True)
    hub.detail(s,container)
    table_card,table=polish.rounded_panel(container,fill=WHITE,padding=7)
    table_card.place(x=0,y=0,relwidth=.48,relheight=1)
    s.choices.bind("<<ListboxSelect>>",lambda e:hub.update(s))
    style=ttk.Style()
    style.configure("Hub.Treeview",rowheight=46,font=design.typeface())
    style.map("Hub.Treeview",background=[("selected",ACTIVE)],foreground=[("selected",INK)])
    s.table=t=ttk.Treeview(table,columns=('name','role','gb','train','total'),show='tree headings',displaycolumns=('name','gb'),selectmode='browse',height=5,style='Hub.Treeview')
    for key,label,width in [('name',f"{tr('모델')}",245),('role',f"{tr('용도')}",110),('gb',caption('대화용 GGUF','Chat GGUF'),106),('train',tr('학습 가중치'),102),('total',tr('전체 크기'),100)]:
        align='w' if key=='name' else 'center'
        t.heading(key,text=label,anchor=align)
        t.column(key,width=width,minwidth=50,stretch=key=='name',anchor=align)
    t.column("#0",width=38,minwidth=30,stretch=False)
    t.column("gb",width=85,minwidth=60,stretch=False)
    t.column("name",width=173,minwidth=65,stretch=True)
    t.heading("gb",text="GGUF")
    t.bind("<Double-1>",lambda e:s.download())
    scroll=ttk.Scrollbar(table,command=t.yview)
    def scroll_table(first,last):
        scroll.set(first,last)
        if float(first)<=0 and float(last)>=1:
            scroll.pack_forget()
        elif not scroll.winfo_manager():
            scroll.pack(side='right',fill='y',before=t)
    t.configure(yscrollcommand=scroll_table)
    t.pack(fill='both',expand=True)
    t.bind('<<TreeviewSelect>>',s.from_table)
    s.filter_models()


class Tools:
    def __init__(self,s):
        self.s=s
        self.panel=tk.Frame(s.shell,bg=WHITE,highlightthickness=1,highlightcolor=BORDER,highlightbackground=BORDER,padx=9,pady=8)
        self.buttons=[]
        self.expanded=False
        actions=[
            (caption("채팅 도구","Chat tools"),[
                (caption("프리셋","Presets"),lambda:studio26.choose_ai(s)),
                (caption("스킬","Skills"),lambda:connections.apply_skills(s)),
                (caption("MCP 연결","MCP connections"),lambda:connections.catalog_view(s)),
                (caption("장기 기억","Memory"),lambda:connections.memory(s)),
                (caption("파일","Files"),lambda:chat_files.attach(s)),
                (caption("파일 작업","File workspace"),lambda:chat_files.create(s)),
                (caption("참고 데이터","Reference data"),lambda:s.ws.settings(1,reference_manager=True))]),
            (tr('파일'), [(tr('학습데이터 가져오기  (JSON, JSONL, CSV)'),s.importdata),
                       (tr('파일로 학습시키기'),s.train_file)]),
            (tr('대화와 학습'), [(caption("한 번만 비교","Compare once"),lambda:studio26.once(s)),
                         (tr('마지막 대화 저장'),s.savepair),
                         (tr('현재 채팅 전체를 데이터로 저장'),s.save_current_chat_as_data),
                         (tr('대화 선택 학습'),s.choose_chat_training),
                         (tr('저장된 데이터로 학습'),s.train)]),
            (tr('내보내기'), [(tr('전체 데이터  (JSON)'),lambda:s.export('all')),
                         (tr('학습한 모델  (GGUF)'),s.exportmodel)])]
        self.quick=[]
        self.extra=[]
        self.sections=[]
        for index,(title,group) in enumerate(actions):
            section=tk.Frame(self.panel,bg=WHITE)
            section.pack(fill="x")
            self.sections.append(section)
            if index:self.extra.append(section)
            tk.Label(section,text=title,bg=WHITE,fg=MINT if WHITE=="#ffffff" else "#a5c6ff",font=(FACE,9,'bold')).pack(anchor='w',padx=8,pady=(3,0))
            for row_index,(label,fn) in enumerate(group):
                parent=section
                if not index:
                    parent=tk.Frame(section,bg=WHITE)
                    icon=tk.Label(parent,image=polish.icon(parent,("sliders-horizontal","sparkles","mcp","bookmark","paperclip","file-pen-line","database")[row_index]),bg=WHITE,cursor="hand2")
                    icon.pack(side="left",padx=(7,0))
                    hint=tk.Label(parent,bg=WHITE,fg=MUTED,font=(FACE,-13),cursor="hand2",padx=8)
                    hint.pack(side="right")
                    for item in (icon,hint):item.bind("<Button-1>",lambda e,fn=fn:self.invoke(fn))
                    self.quick.append((parent,hint))
                b=tk.Button(parent,text=label,anchor='w',padx=10,pady=3 if not index else 1,bd=0,highlightthickness=0,relief='flat',
                            font=(FACE,-16 if s.root.winfo_fpixels("10p")>17 else 10),fg=INK,bg=WHITE,activebackground=ACTIVE,cursor='hand2',
                            command=lambda fn=fn:self.invoke(fn))
                b.pack(fill='x',expand=True)
                self.buttons.append(b)
                for event in ('<Enter>','<FocusIn>'):
                    b.bind(event,lambda e:e.widget.configure(bg=SIDE))
                for event in ('<Leave>','<FocusOut>'):
                    b.bind(event,lambda e:e.widget.configure(bg=WHITE))
                b.bind('<Return>',lambda e:e.widget.invoke())
                b.bind('<Down>',lambda e:self.move(e,1))
                b.bind('<Up>',lambda e:self.move(e,-1))
        self.shortcuts()
        s.root.bind("<Control-u>",lambda e:chat_files.attach(s))
        self.expand=tk.Button(self.panel,anchor="w",padx=9,bd=0,bg=SIDE,fg=INK,cursor="hand2",command=lambda:self.details(not self.expanded))
        self.buttons.append(self.expand)
        s.root.bind('<ButtonPress-1>',self.outside,add='+')
        s.root.bind('<Escape>',lambda e:self.hide(),add='+')

    def shortcuts(self):
        from mcp_catalog import BY_URL
        p=self.s.profile
        config=studio26.prefs()
        active=p.get("active_mcp")
        from skill_mentions import resolve
        count=len(resolve(self.s.draft_text.get(),p.get("skills",{}))[1])
        notes=[p.get("agent","")[:16] or "›",str(count) if count else "›",
               BY_URL[active].name if active in BY_URL else "✓" if active else "›",
               "›","Ctrl+U","›",str(len(workspace.reference_documents(p))) if workspace.reference_documents(p) else "›"]
        if active in BY_URL:
            self.quick[2][0].winfo_children()[0].configure(image=polish.logo(self.panel,BY_URL[active].name,18))
        else:self.quick[2][0].winfo_children()[0].configure(image=polish.icon(self.panel,"mcp"))
        for i,(parent,hint) in enumerate(self.quick):
            parent.pack_forget()
            key={1:"menu_skills",2:"menu_mcp",4:"menu_files",5:"menu_files",6:"menu_files"}.get(i)
            if (not key or config.get(key,True)) and (i!=2 or config.get("mcp_enabled",True)):
                if i>=4: parent.pack(fill="x",before=self.quick[0][0])
                else:parent.pack(fill="x")
                hint.configure(text=notes[i])

    def details(self,show):
        self.expanded=show
        self.expand.pack_forget()
        for frame in self.extra:
            if show:frame.pack(fill="x")
            else:frame.pack_forget()
        self.expand.configure(text=caption("추가 기능 접기  ▴","Hide extra actions  ▴") if show else caption("추가 기능  ▾","More actions  ▾"))
        self.expand.pack(fill="x",pady=4,before=self.extra[0] if show else None)
        if self.panel.winfo_manager():self.position(self.anchor)

    def move(self,event,delta):
        visible=sorted((b for b in self.buttons if b.winfo_ismapped()),key=lambda b:b.winfo_rooty())
        if event.widget in visible:visible[(visible.index(event.widget)+delta)%len(visible)].focus_set()
        return 'break'

    def invoke(self,fn):
        self.hide()
        fn()

    def outside(self,event):
        anchors=(self.s.plus,self.s.more_tools)
        if event.widget not in anchors and not str(event.widget).startswith(str(self.panel)):
            self.hide()

    def hide(self):
        if self.panel.winfo_manager():
            self.panel.place_forget()
            self.anchor.focus_set()

    def toggle(self,anchor):
        if self.panel.winfo_manager():
            self.hide()
            return
        self.anchor=anchor
        self.shortcuts()
        # Only offer room-specific choices from the chat composer.
        if self.s.page=="chat":
            if not self.sections[0].winfo_manager():
                first=next(iter(self.panel.pack_slaves()),None)
                self.sections[0].pack(fill="x",before=first)
            self.details(False)
        else:
            self.sections[0].pack_forget()
            self.details(True)
            self.expand.pack_forget()
        self.position(anchor)
        self.panel.focus_set()
        self.panel.bind("<Down>",lambda e:next((b for b in self.buttons if b.winfo_ismapped()),self.buttons[0]).focus_set())

    def position(self,anchor):
        self.panel.update_idletasks()
        parent=self.s.shell
        x=anchor.winfo_rootx()-parent.winfo_rootx()
        y=anchor.winfo_rooty()-parent.winfo_rooty()
        w,h=self.panel.winfo_reqwidth(),self.panel.winfo_reqheight()
        y=y-h-6 if y>h+10 else y+anchor.winfo_height()+6
        self.panel.place(x=min(x,parent.winfo_width()-w-18),y=max(4,min(y,parent.winfo_height()-h-8)))
        self.panel.lift()


def install_details(s,expanded):
    s.install_expanded=expanded
    s.install_extras.configure(text=caption("고급 옵션 닫기","Less") if expanded else caption("고급 옵션 ▾","Advanced ▾"))
    if expanded:
        s.standard_install.pack(side="left",after=s.install_extras,padx=4)
    else:
        s.standard_install.pack_forget()

def experience(s,expert):
    s.expert=expert
    install_details(s,expert)
    s.tools.details(expert)
