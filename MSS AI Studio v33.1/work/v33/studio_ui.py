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

WHITE, SIDE, INK, MUTED = '#ffffff', '#f6f8f8', '#172928', '#607271'
MINT, ACTIVE, BORDER = '#087b65', '#def3ec', '#dce5e2'
FACE = '맑은 고딕'
SYMBOL = 'Segoe MDL2 Assets'


def theme(style):
    global WHITE, SIDE, INK, MUTED, ACTIVE, BORDER
    WHITE,SIDE,INK,MUTED,ACTIVE,BORDER='#ffffff','#f6f8f8','#172928','#607271','#def3ec','#dce5e2'
    ChatTranscript.COLORS={"assistant":"#f3f5f5","user":"#dbf4ea"}
    ChatTranscript.ink,ChatTranscript.paper=INK,WHITE
    style.master.tk_setPalette(background=WHITE,foreground=INK,selectBackground=ACTIVE,
                              selectForeground=INK,insertBackground=INK,activeBackground=ACTIVE)
    if workspace.appearance()[0]:
        WHITE, SIDE, INK, MUTED = '#171e22','#11171b','#e7f2f1','#acc1c2'
        ACTIVE, BORDER = '#214e48','#36474c'
        style.master.tk_setPalette(background=WHITE,foreground=INK,selectBackground=ACTIVE,
                                  selectForeground=INK,insertBackground=INK,activeBackground=ACTIVE)
        style.master.option_add("*TCombobox*Listbox.background",SIDE)
        ChatTranscript.COLORS = {"assistant":"#243136","user":"#154b41"}
        ChatTranscript.ink = INK
        ChatTranscript.paper = WHITE
    style.configure("Recent.TButton",anchor="w",padding=(14,9),background=SIDE,foreground=INK)
    style.configure("TNotebook",borderwidth=0,background=WHITE)
    style.configure("TNotebook.Tab",padding=(13,7),background=SIDE,foreground=MUTED)
    style.map("TNotebook.Tab",background=[("selected",ACTIVE)],foreground=[("selected",INK)])
    style.configure('.',  background=WHITE, foreground=INK, font=(FACE,10))
    style.configure('TButton', padding=(10,6), borderwidth=0, background='#f0f4f3',
                    focuscolor='#a2c7be', relief='flat', anchor='center')
    style.map('TButton',background=[('pressed','#d7e6e2'),('active','#e3ece9')])
    style.configure('Accent.TButton',background=MINT,foreground='white')
    style.map('Accent.TButton',background=[('pressed','#055c4c'),('active','#096d5c')])
    style.configure('Quiet.TButton', padding=(7,5), background=WHITE, foreground=MUTED)
    style.configure('Profile.TFrame', background=SIDE)
    style.configure('Profile.TLabel', background=SIDE, foreground=MUTED, font=(FACE,10,'bold'))
    style.configure('Header.TButton', padding=(11,7))
    style.configure('Profile.TButton', padding=(10,7))
    style.map('Header.TButton',background=[('pressed',ACTIVE),('active',SIDE)])
    style.map('Profile.TButton',background=[('pressed',ACTIVE),('active',ACTIVE)])
    style.configure('TEntry',padding=8,bordercolor=BORDER,lightcolor=WHITE,darkcolor=WHITE)
    style.configure('TCombobox', padding=(8,6),bordercolor=BORDER,arrowcolor=MUTED,arrowsize=13)
    style.map('TCombobox',fieldbackground=[('readonly',WHITE)], foreground=[('readonly',INK)],
              selectbackground=[('readonly',WHITE)],selectforeground=[('readonly',INK)])
    style.configure('Vertical.TScrollbar', width=9, background='#dce5e2', troughcolor=WHITE,
                    bordercolor=WHITE, lightcolor=WHITE, darkcolor=WHITE, arrowsize=10, arrowcolor=MUTED)
    style.configure('Treeview',rowheight=36,background=WHITE,fieldbackground=WHITE,borderwidth=0)
    style.map('Treeview', background=[('selected',ACTIVE)],foreground=[('selected','#075746')])
    style.configure('Treeview.Heading',background=SIDE,borderwidth=0,padding=5,foreground=MUTED,font=(FACE,9,'bold'))
    style.configure('Filter.Toolbutton',borderwidth=0,relief='flat',padding=(6,6),background=WHITE,foreground=MUTED)
    style.map('Filter.Toolbutton',background=[('selected',ACTIVE),('active',SIDE)],foreground=[('selected',MINT)])


    if WHITE != "#ffffff":
        style.configure(".",fieldbackground=SIDE,insertcolor=INK,selectforeground=INK,selectbackground=ACTIVE)
        style.configure("TButton",background="#28383d",foreground=INK)
        style.map("TButton",background=[("active",ACTIVE)])
        style.map("Treeview",foreground=[("selected",INK)])
        style.map("Filter.Toolbutton",foreground=[("selected","#8cf1d4")])
        style.configure("TNotebook.Tab",background=SIDE,foreground=MUTED,padding=(8,6))
        style.map("TNotebook.Tab",background=[("selected",ACTIVE)],foreground=[("selected",INK)])
        for kind in ("TCheckbutton","TRadiobutton"):
            style.map(kind,background=[("active",ACTIVE)])


    soft_buttons(style)


def soft_buttons(style):
    """Use stretchable corners so native ttk keyboard and disabled states still work."""
    import math
    mode="Day" if WHITE=="#ffffff" else "Night"
    cache=getattr(style.master,"studio_images",{})
    style.master.studio_images=cache
    def image(color):
        if color in cache:return cache[color]
        pic=tk.PhotoImage(master=style.master,width=52,height=32)
        for y in range(32):
            d=max(0,8-y,y-23)
            x=8-round(math.sqrt(max(0,64-d*d)))
            pic.put(color,to=(x,y,52-x,y+1))
        cache[color]=pic
        return pic
    for kind,base,hover,pressed in [
        ("TButton","#edf4f2" if mode=="Day" else "#28383d",ACTIVE,"#bfe4d9" if mode=="Day" else "#365e59"),
        ("Accent.TButton",MINT,"#076d5b","#075447"),
        ("Quiet.TButton",WHITE,SIDE,ACTIVE),
        ("Recent.TButton",SIDE,ACTIVE,ACTIVE),
         ("Feedback.TButton",ACTIVE,ACTIVE,ACTIVE)]:
        name=mode+kind+".surface"
        if name not in style.element_names():
            style.element_create(name,"image",image(base),("disabled",image(SIDE)),("pressed",image(pressed)),
                                 ("active",image(hover)),("focus",image(hover)),border=9,padding=0,sticky="nsew")
        style.layout(kind,[(name,{"sticky":"nsew","children":[("Button.padding",{"sticky":"nsew",
            "children":[("Button.label",{"sticky":"nsew"})]})]})])
        style.configure(kind,background=WHITE,foreground="white" if kind=="Accent.TButton" else INK)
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
    # A short press highlight acknowledges clicks without delaying commands.
    def press_feedback(event):
        button=event.widget
        if not button.winfo_exists() or button.instate(("disabled",)):
            return
        original=button.cget("style")
        button.configure(style="Feedback.TButton")
        button.after(115, lambda:button.winfo_exists() and button.configure(style=original))
    style.configure("Feedback.TButton",background=ACTIVE,foreground=INK,padding=(10,7))
    style.master.bind_class("TButton","<ButtonPress-1>",press_feedback,add="+")
    # These toolbars have fixed pixel widths. Keep the user's message and input fonts independent.
    if style.master.winfo_fpixels("10p")>17:
        style.configure(".",font=(FACE,-16))
        style.configure("Treeview.Heading",font=(FACE,-15,"bold"))
        style.configure("TNotebook.Tab",padding=(10,6))
        style.configure("Filter.Toolbutton",padding=(4,5))


def setup_area(s):
    panel=s.downloads
    s.setup_state=[]
    s.setup_buttons=[]
    large=s.root.winfo_fpixels("10p")>17
    def open_models():
        s.show_page("models")
        s.library_tabs.select(1)
    def install(accelerated):
        s.task(lambda:app.trainenv(accelerated=accelerated),label=t("학습 환경 설치 중","Installing training packages"),cancellable=True)
    def section(title,subtitle,action,command):
        box=tk.Frame(panel,bg=SIDE,padx=15,pady=7 if large else 10)
        box.pack(fill="x",pady=4)
        btn=ttk.Button(box,text=action,command=command)
        btn.pack(side="right",padx=(10,0))
        s.setup_buttons.append(btn)
        heading=tk.Frame(box,bg=SIDE)
        heading.pack(fill="x")
        tk.Label(heading,text=title,font=(FACE,-18 if large else 11,"bold"),bg=SIDE,fg=INK).pack(side="left")
        state=tk.StringVar()
        s.setup_state.append(state)
        tk.Label(heading,textvariable=state,bg=SIDE,fg=MINT if WHITE=="#ffffff" else "#86e9ca",font=(FACE,-16 if large else 10,"bold")).pack(side="left",padx=10)
        tip=tk.Label(box,text=subtitle,justify="left",wraplength=460,bg=SIDE,fg=MUTED,font=(FACE,-16 if large else 10))
        tip.pack(anchor="w")
        box.bind("<Configure>",lambda e:tip.configure(wraplength=max(200,e.width-btn.winfo_reqwidth()-54)))
    head=ttk.Frame(panel)
    head.pack(fill="x",pady=(0,6))
    s.setup_title=tk.StringVar()
    ttk.Label(head,textvariable=s.setup_title,font=(FACE,14,"bold")).pack(side="left")
    s.setup_chat=ttk.Button(head,text=caption("채팅 열기","Open chat"),command=lambda:s.show_page("chat"),style="Accent.TButton")
    section(caption("1   채팅 실행 도구","1   Chat runtime"),
            caption("내 컴퓨터에서 AI 모델을 실행합니다. 한 번만 설치하면 됩니다.","Runs models on this PC. Install this once."),
            caption("GGUF 설치","Install GGUF"),s.download_runtime)
    section(caption("2   대화용 모델","2   Chat model"),
            caption("답변을 만드는 AI입니다. 모델을 고르고 ‘모델 다운로드’에서 ‘대화용만’을 선택하세요.","Choose a model, then Download model → Chat only."),
            caption("모델 받기","Get models"),open_models)
    section(caption("추가 학습 환경","Training tools"),
            caption("내 예시로 AI를 더 학습할 때만 설치하세요. NVIDIA 그래픽 카드가 필요합니다. Unsloth에 PyTorch가 포함됩니다.",
                    "Only for training with your examples. Requires an NVIDIA GPU. Unsloth includes PyTorch."),
            caption("Unsloth 설치","Install Unsloth"),lambda:install(True))
    ttk.Label(panel,text=caption("기존 파일과 설치 관리","Existing files and maintenance"),font=(FACE,11,"bold")).pack(anchor="w",pady=(10,3))
    row=ttk.Frame(panel)
    row.pack(fill="x",pady=3)
    ttk.Button(row,text=caption("기존 환경 연결","Link existing folders"),command=lambda:studio26.locations(s)).pack(side="left")
    ttk.Button(row,text=caption("일반 4비트 설치","Standard 4-bit"),command=lambda:install(False)).pack(side="left",padx=5)
    ttk.Button(row,text=caption("설치 로그","Install log"),command=lambda:s.logs("training-install.log")).pack(side="left")
    ttk.Button(row,text=caption("오류 로그","Error log"),command=s.logs).pack(side="left",padx=5)


def rounded(canvas,x,y,w,h,r,fill,outline=''):
    canvas.create_polygon(x+r,y,w-r,y,w,y,w,y+r,w,h-r,w,h,w-r,h,x+r,h,x,h,x,h-r,x,y+r,x,y,
                          smooth=True,splinesteps=30,fill=fill,outline=outline)


class Nav(tk.Canvas):
    def __init__(self,parent,icon,label,command,primary=False):
        super().__init__(parent,bg=SIDE,bd=0,highlightthickness=0,width=180,height=30,
                         cursor='hand2',takefocus=True)
        self.icon,self.text,self.primary=icon,label,primary
        self.active=self.hover=False
        self.bind('<Configure>',self.draw)
        for event in ('<Enter>','<Leave>','<FocusIn>','<FocusOut>'):
            self.bind(event,lambda e, flag=event in ('<Enter>','<FocusIn>'): self.highlight(flag))
        for event in ('<Button-1>','<Return>','<space>'):
            self.bind(event,lambda e:command())
        self.pack(fill='x',padx=13,pady=1)

    def highlight(self,flag):
        self.hover=flag
        self.draw()

    def draw(self,event=None):
        self.delete('all')
        color='white' if self.primary else INK
        bg=('#056351' if self.hover else MINT) if self.primary else ACTIVE if self.active else BORDER if self.hover else SIDE
        rounded(self,0,0,self.winfo_width(),30,10,bg)
        self.create_text(23,15,text=self.icon,font=(SYMBOL,12),fill=color)
        self.create_text(45,15,anchor='w',text=self.text,font=(FACE,10,'bold' if self.active or self.primary else 'normal'),fill=color)


def sidebar(s,root):
    s.sidebar=panel=tk.Frame(root,bg=SIDE,width=222)
    panel.grid(row=0,column=0,sticky='nsew')
    panel.pack_propagate(False)
    s.logo=tk.PhotoImage(file=Path(__file__).with_name('logo.png')).subsample(4)
    s.logo_icon=tk.PhotoImage(file=Path(__file__).with_name('logo-icon.png'))
    root.iconphoto(True,s.logo_icon)
    top=tk.Frame(panel,bg=SIDE)
    compact=root.winfo_fpixels("10p")>17
    top.pack(fill='x',padx=23,pady=(6,5) if compact else (13,9))
    tk.Label(top,image=s.logo,bg=SIDE,bd=0).pack(side='left')
    tk.Label(top,text=f'v{s.version}',font=('Segoe UI',9),fg=MUTED,bg=SIDE).pack(side='right')
    Nav(panel,'\ue710',tr('새 채팅'),lambda:studio26.new_room(s),True)
    s.navbuttons={"home":Nav(panel,"\ue80f",tr("홈"),lambda:s.show_page("home"))}
    Nav(panel,"\ue77b",caption("나만의 AI","My AI"),lambda:s.ws.settings(0))
    for key,icon,label in [('chat','\ue8bd',f"{tr('채팅')}"),('models','\ue80a',f"{tr('모델')}"),('data','\ue8a5',f"{tr('데이터')}"),('training_info','\ue9d2',f"{tr('학습 정보')}")]:
        s.navbuttons[key]=Nav(panel,icon,label,lambda key=key:s.show_page(key))
    import personal
    bottom=tk.Frame(panel,bg=SIDE)
    bottom.pack(side='bottom',fill='x',pady=(3,6) if compact else (8,14))
    tk.Frame(bottom,bg=BORDER,height=1).pack(fill='x',padx=20,pady=7)
    Nav(bottom,'\ue713',tr('설정'),lambda:studio26.settings(s))
    Nav(bottom,'\ue897',tr('도움말'),s.command_help)
    s.navbuttons['downloads']=Nav(bottom,'\ue896',tr('설치'),lambda:s.show_page('downloads'))
    folderbar=tk.Frame(panel,bg=SIDE)
    folderbar.pack(fill="x",padx=16)
    tk.Button(folderbar,text=caption("＋ 폴더 만들기","＋ New folder"),font=(FACE,-16 if compact else 10,"bold"),command=lambda:studio26.folder_panel(s),bg=ACTIVE,fg=INK,relief="flat",cursor="hand2").pack(side="left")

    search=ttk.Entry(panel,textvariable=s.find_chat,width=16)
    search.pack(fill='x',padx=19,pady=(0,4))
    prompt=tk.Label(search,text=caption("채팅 검색   Ctrl+F","Find chats   Ctrl+F"),bg=SIDE if WHITE!="#ffffff" else WHITE,fg=MUTED,font=(FACE,9),cursor="xterm")
    def search_hint(event=None):
        if s.find_chat.get() or search.focus_get()==search:prompt.place_forget()
        else:prompt.place(x=6,rely=.5,anchor="w")
    for ev in ("<FocusIn>","<FocusOut>"):search.bind(ev,search_hint)
    prompt.bind("<Button-1>",lambda e:search.focus_set())
    s.find_chat.trace_add("write",lambda *_:(search_hint(),s.refresh_chat_picker()))
    search_hint()
    s.root.bind("<Control-f>",lambda e:search.focus_set())
    s.folders=ttk.Combobox(panel,state="readonly",width=14,textvariable=s.ws.filter)
    s.folders.pack(fill="x",padx=19)
    s.folders.bind("<<ComboboxSelected>>",lambda e:s.refresh_chat_picker())
    recent_frame=tk.Frame(panel,bg=SIDE)
    recent_frame.pack(fill="both",expand=True,padx=12,pady=4)
    s.recent=tk.Listbox(recent_frame,bg=SIDE,fg=INK,selectbackground=ACTIVE,selectforeground=INK,
                        font=(FACE,-16 if compact else 10),relief='flat',bd=0,highlightthickness=0,activestyle='none',
                        exportselection=False,cursor='hand2',height=3)
    scroll=ttk.Scrollbar(recent_frame,command=s.recent.yview)
    scroll.pack(side="right",fill="y")
    s.recent.configure(yscrollcommand=scroll.set)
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


def chat_area(s,shell,header,bar,Switch):
    s.shell=shell
    s.chat_actions=actions=ttk.Frame(header)
    actions.pack(side='right',padx=8)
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
    s.messages=ChatTranscript(s.chat)
    s.messages.pack(fill='both',expand=True)
    s.hero=hero=tk.Frame(s.messages.canvas,bg=WHITE)
    s.chat_head=tk.StringVar()
    big=s.root.winfo_fpixels("10p")>17
    tk.Label(hero,textvariable=s.chat_head,bg=WHITE,fg=INK,font=(FACE,-25 if big else 16,'bold')).pack(pady=(0,6))
    s.welcome=tk.StringVar()
    tk.Label(hero,textvariable=s.welcome,bg=WHITE,fg=MUTED,wraplength=565,font=(FACE,-16 if big else 10)).pack()
    s.chat_link=ttk.Button(hero,style="Accent.TButton")
    s.web_notice=tk.StringVar()
    s.web_banner=ttk.Label(shell,textvariable=s.web_notice,foreground=MUTED,font=(FACE,10))
    s.web_banner.grid(row=2,column=0,sticky="s",pady=(0,1))
    s.web_banner.grid_remove()
    s.arrows=ttk.Frame(s.chat)
    for sym,fn in [('↑',s.messages.jump_top),('↓',s.messages.jump_bottom)]:
        ttk.Button(s.arrows,text=sym,width=3,command=fn).pack(side='left',padx=2)
    footer=ttk.Frame(shell,padding=(25,6,25,10))
    footer.grid(row=4,column=0,sticky='ew')
    s.footer=footer
    s.status=tk.StringVar(value=tr('준비 완료'))
    ttk.Label(bar,textvariable=s.status,wraplength=460).pack(anchor='w',pady=(8,0))
    status=ttk.Label(footer,textvariable=s.status,foreground=MUTED,font=(FACE,9))
    footer.bind('<Configure>',lambda e:status.configure(wraplength=max(140,e.width-292)))
    s.exit_button=ttk.Button(footer,text=tr('저장 후 종료'),command=s.close,style='Quiet.TButton')
    s.exit_button.pack(side='right',padx=(8,0))
    s.cancel_button=ttk.Button(footer,text=tr('작업 취소'),command=s.cancel_task)
    status.bind("<Button-1>",lambda e:s.show_reference())
    status.pack(side='left',fill='x',expand=True)
    s.composer=card=tk.Canvas(shell,highlightthickness=0,height=124,bg=WHITE)
    card.grid(row=2,column=0,sticky='ew',padx=30,pady=(8,24))
    s.web_banner.lift()
    inner=tk.Frame(card,bg=WHITE)
    inner.place(x=19,y=12,relwidth=1,width=-38,height=98)
    def paint(event=None):
        card.delete('all')
        w=card.winfo_width()
        rounded(card,2,4,w-2,123,24,SIDE)
        rounded(card,1,1,w-1,120,24,WHITE,'#9dcbbf' if s.root.focus_get()==s.prompt else BORDER)
    card.bind('<Configure>',paint)
    s.input_font=font.Font(root=s.root,family=FACE,size=12)
    s.draft_text=tk.StringVar()
    s.prompt=tk.Entry(inner,textvariable=s.draft_text,font=s.input_font,bg=WHITE,fg=INK,bd=0,
                      insertbackground=MINT,highlightthickness=0,selectbackground=ACTIVE,selectforeground=INK)
    s.prompt.pack(fill='x',padx=7,ipady=8)
    hint=tk.Label(inner,bg=WHITE,fg=MUTED,text=tr('메시지를 입력하세요'),font=s.input_font,cursor='xterm')
    hint.bind('<Button-1>',lambda e:s.prompt.focus_set())
    s.prompt_hint=hint
    def placeholder(*_):
        if len(s.draft_text.get())>0:
            hint.place_forget()
        else:
            hint.place(x=11,y=6)
    def typing(event):
        # Windows IME draws the first syllable before committing it to the entry.
        if event.keycode==229 or (event.char and event.char.isprintable()):
            hint.place_forget()
    import examples
    examples.suggestions(s)
    s.draft_text.trace_add("write",placeholder)
    s.prompt.bind("<KeyPress>",typing,add="+")
    s.prompt.bind("<KeyRelease>",lambda e:placeholder() if e.keycode!=229 else None,add="+")
    placeholder()
    s.prompt.bind('<FocusIn>',paint)
    s.prompt.bind('<FocusOut>',paint)
    s.prompt.bind("<FocusOut>",lambda e:placeholder(),add="+")
    match_composition_font(s.prompt,s.input_font)
    s.prompt.bind('<Return>',lambda e:s.send())
    line=ttk.Frame(inner)
    line.pack(fill='x',side='bottom',pady=2)
    s.plus=ttk.Button(line,text=tr('＋ 도구'),command=s.open_commands)
    s.plus.pack(side='left')
    s.reasoning_mode=tk.BooleanVar(value=False)
    s.think_switch=Switch(line,s.toggle_thinking)
    s.think_switch.pack(side='left',padx=(6,2))
    s.think_label=tk.StringVar()
    ttk.Label(line,textvariable=s.think_label,foreground=MUTED).pack(side='left')
    s.send_button=tk.Canvas(line,width=40,height=40,highlightthickness=0,bg=WHITE,takefocus=True,cursor='hand2')
    s.send_button.pack(side='right',padx=(10,0))
    circle=s.send_button.create_oval(1,1,39,39,fill=MINT,outline='')
    s.send_button.create_line(20,29,20,11,fill='white',width=2,tags='arrow')
    s.send_button.create_line(12,19,20,11,28,19,fill='white',width=2,tags='arrow')
    for event in ('<Button-1>','<space>','<Return>'):s.send_button.bind(event,lambda e:s.ws.stop() if s.chat_busy and s.ws.foreground() else s.send())
    for event in ('<Enter>','<Leave>','<FocusIn>','<FocusOut>'):
        s.send_button.bind(event,lambda e,c='#055543' if event in ('<Enter>','<FocusIn>') else MINT:s.send_button.itemconfigure(circle,fill=c))
    s.run_button=ttk.Button(s.mode_frame,text=tr('실행'),style='Quiet.TButton',width=6,command=s.run_or_choose)
    s.run_button.pack(side='right',padx=(5,0))
    s.ws.doc_label=tk.StringVar()
    Toggle(line,text=tr("웹 검색"),variable=s.ws.web,command=s.ws.confirm_web).pack(side="left",padx=(8,0))
    ttk.Button(line,textvariable=s.ws.doc_label,command=s.ws.document_menu,style="Quiet.TButton").pack(side="left",padx=2)
    s.model=ttk.Combobox(s.mode_frame,state='readonly',width=26)
    s.model.pack(side='right',padx=(12,0))
    s.model.bind('<<ComboboxSelected>>',s.remember_chat_model)
    s.running_model=None
    s.more_tools=ttk.Button(header,text=tr('＋ 도구'),command=s.open_commands,style='Quiet.TButton')



def model_area(s):
    panel=library.build(s)
    s.catalog_tip=tk.StringVar()
    ttk.Label(panel,textvariable=s.catalog_tip,foreground=MUTED,wraplength=625).pack(anchor="w",pady=(0,7))
    s.category=tk.StringVar(value='전체')
    s.purpose=tk.StringVar(value='전체')
    s.filter_count=tk.StringVar()
    s.size_buttons=[]
    def size_scope(event=None):
        bands=catalog.TOTAL_BANDS if scope.current()==0 else catalog.BANDS
        for option,value in zip(s.size_buttons,bands):
            option.configure(text=value,value=value)
        s.category.set("전체")
        s.filter_models()
    for label,var,items in [(tr('용도'),s.purpose,('전체',*catalog.PURPOSES)),(tr('크기'),s.category,('전체',*catalog.TOTAL_BANDS))]:
        line=ttk.Frame(panel)
        line.pack(fill='x',pady=(0,5))
        if var==s.category:
            s.scope=scope=ttk.Combobox(line,values=[tr("전체 크기"),"GGUF"],width=8,state="readonly")
            scope.current(0)
            scope.pack(side="left")
            scope.bind("<<ComboboxSelected>>",size_scope)
        else:
            ttk.Label(line,text=label,width=8,foreground=MUTED).pack(side="left")
        for item in items:
            option=ttk.Radiobutton(line,text=tr(item),value=item,variable=var,style='Filter.Toolbutton',
                            command=s.filter_models)
            option.pack(side='left',padx=(0,2))
            if var==s.category and item!='전체':s.size_buttons.append(option)
        if var==s.purpose:
            ttk.Button(line,text=caption('이전 모델','Legacy'),width=7,style='Quiet.TButton',command=lambda:s.select_catalog(app.LEGACY[0])).pack(side='right')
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
    s.family.pack(side='left',padx=(12,0))
    s.family.bind('<<ComboboxSelected>>',s.change_family)
    bottom=ttk.Frame(panel)
    bottom.pack(side='bottom',fill='x',pady=(9,0))
    s.pick_model=ttk.Button(bottom,text=tr("모델 사용"),command=s.use_catalog_model)
    s.pick_model.pack(side="right")
    s.get_model=ttk.Button(bottom,text=tr("모델 다운로드"),command=s.download)
    s.get_model.pack(side="right",padx=7)
    ttk.Button(bottom,text=tr('GGUF 가져오기'),command=s.importmodel).pack(side='left')
    ttk.Button(bottom,text=tr('다른 양자화 선택'),command=s.variants).pack(side='left',padx=6)
    s.model_readiness=tk.StringVar()
    s.spec=tk.StringVar()
    ttk.Label(panel,textvariable=s.model_readiness,foreground=MINT if WHITE=='#ffffff' else '#8ce6c8').pack(side='bottom',anchor='w')
    ttk.Label(panel,textvariable=s.spec,foreground=MUTED,wraplength=636).pack(side='bottom',anchor='w',pady=(8,3))
    s.variantkeys=[]
    s.choices=tk.Listbox(panel,selectmode='multiple',height=4,exportselection=False,relief='flat',bg=SIDE,
                         font=(FACE,10),selectbackground=ACTIVE,selectforeground=MINT,highlightthickness=0)
    s.table_frame=table=ttk.Frame(panel)
    table.pack(fill='both',expand=True)
    s.table=t=ttk.Treeview(table,columns=('name','role','gb','train','total'),show='headings',selectmode='browse',height=5)
    for key,label,width in [('name',f"{tr('모델')}",245),('role',f"{tr('용도')}",110),('gb',caption('대화용 GGUF','Chat GGUF'),106),('train',tr('학습 가중치'),102),('total',tr('전체 크기'),100)]:
        align='w' if key=='name' else 'center'
        t.heading(key,text=label,anchor=align)
        t.column(key,width=width,minwidth=50,stretch=key=='name',anchor=align)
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
        self.panel=tk.Frame(s.shell,bg=WHITE,highlightthickness=1,highlightbackground=BORDER,padx=6,pady=6)
        self.buttons=[]
        actions=[
            (caption("기억과 자료","Memory and sources"),[
                (caption("장기 기억","Long-term memory"),lambda:s.ws.settings(2)),
                (caption("문서 검색 기반 답변","Document retrieval"),lambda:s.ws.settings(1,doc_mode="rag"))]),
            (tr('파일'), [(tr('학습데이터 가져오기  (JSON, JSONL, CSV)'),s.importdata),
                       (tr('파일로 학습시키기'),s.train_file)]),
            (tr('대화와 학습'), [(caption("한 번만 비교","Compare once"),lambda:studio26.once(s)),
                         (caption("나만의 AI","My AI"),lambda:studio26.choose_ai(s)),
                         (tr('마지막 대화 저장'),s.savepair),
                         (tr('현재 채팅 전체를 데이터로 저장'),s.save_current_chat_as_data),
                         (tr('대화 선택 학습'),s.choose_chat_training),
                         (tr('저장된 데이터로 학습'),s.train)]),
            (tr('내보내기'), [(tr('전체 데이터  (JSON)'),lambda:s.export('all')),
                         (tr('학습한 모델  (GGUF)'),s.exportmodel)])]
        for title,group in actions:
            tk.Label(self.panel,text=title,bg=WHITE,fg=MINT if WHITE=="#ffffff" else "#8ce6c8",font=(FACE,9,'bold')).pack(anchor='w',padx=8,pady=(3,0))
            for label,fn in group:
                b=tk.Button(self.panel,text=label,anchor='w',padx=9,pady=1,bd=0,relief='flat',
                            font=(FACE,-16 if s.root.winfo_fpixels("10p")>17 else 10),fg=INK,bg=WHITE,activebackground=ACTIVE,cursor='hand2',
                            command=lambda fn=fn:self.invoke(fn))
                b.pack(fill='x')
                self.buttons.append(b)
                for event in ('<Enter>','<FocusIn>'):
                    b.bind(event,lambda e:e.widget.configure(bg=SIDE))
                for event in ('<Leave>','<FocusOut>'):
                    b.bind(event,lambda e:e.widget.configure(bg=WHITE))
                b.bind('<Return>',lambda e:e.widget.invoke())
                b.bind('<Down>',lambda e:self.move(e,1))
                b.bind('<Up>',lambda e:self.move(e,-1))
        s.root.bind('<ButtonPress-1>',self.outside,add='+')
        s.root.bind('<Escape>',lambda e:self.hide(),add='+')

    def move(self,event,delta):
        self.buttons[(self.buttons.index(event.widget)+delta)%len(self.buttons)].focus_set()
        return 'break'

    def invoke(self,fn):
        self.hide()
        fn()

    def outside(self,event):
        if event.widget not in (self.s.plus,self.s.more_tools) and not str(event.widget).startswith(str(self.panel)):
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
        self.panel.update_idletasks()
        parent=self.s.shell
        x=anchor.winfo_rootx()-parent.winfo_rootx()
        y=anchor.winfo_rooty()-parent.winfo_rooty()
        w,h=self.panel.winfo_reqwidth(),self.panel.winfo_reqheight()
        y=y-h-6 if y>h+10 else y+anchor.winfo_height()+6
        self.panel.place(x=min(x,parent.winfo_width()-w-18),y=max(4,min(y,parent.winfo_height()-h-8)))
        self.panel.lift()
        self.buttons[0].focus_set()

