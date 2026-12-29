"""Local, theme-aware icon resources and compact controls for Studio."""
from pathlib import Path
import tkinter as tk
from tkinter import ttk,font
from knowledge import t
import design

ASSETS=Path(__file__).with_name("icons")
SERVICES={"Notion":"notion-icon","Linear":"linear-icon","Atlassian Rovo":"atlassian","Figma":"figma",
          "ClickUp":"clickup-icon","monday.com":"monday-icon","Todoist":"todoist-icon","Stripe":"stripe",
          "GitHub":"github-icon","Vercel":"vercel-icon","Supabase":"supabase-icon","Neon":"neon-icon",
          "Prisma":"prisma","Netlify":"netlify-icon","Svelte":"svelte-icon","Nuxt":"nuxt-icon",
          "Microsoft Learn":"microsoft-icon","Hugging Face":"hugging-face-icon","DeepWiki":"deepwiki","Context7":"context7"}

def asset(widget,key):
    root=widget.winfo_toplevel()
    cache=root.__dict__.setdefault("icon_cache",{})
    if key not in cache:
        cache[key]=tk.PhotoImage(master=root,file=ASSETS/(key+".png"))
    return cache[key]

def icon(widget,key,tone=None):
    import studio_ui as ui
    tone=tone or ("day" if design.colors==design.LIGHT else "night")
    return asset(widget,tone+"-"+key)

def logo(widget,service,size=28):
    if service in SERVICES:return asset(widget,SERVICES[service]+str(size))
    from hashlib import sha256
    name=f"mcp-service-{sha256(service.encode('utf-8')).hexdigest()[:16]}-{size}"
    if (ASSETS/(name+".png")).is_file():return asset(widget,name)
    return icon(widget,"mcp")

def context_menu(parent):
    palette=design.colors
    return tk.Menu(parent,tearoff=False,background=palette.surface,foreground=palette.text,
                   activebackground=palette.selected,activeforeground=palette.text,
                   disabledforeground=palette.muted,borderwidth=1,font=design.typeface())

def badge(parent,name):
    import studio_ui as ui
    cell=tk.Canvas(parent,width=42,height=42,bg=ui.WHITE,bd=0,highlightthickness=0)
    cell.pack(side="left",padx=(1,14))
    def change(name):
        cell.delete("all")
        ui.rounded(cell,1,1,41,41,11,"#ffffff",ui.BORDER)
        cell.create_image(21,21,image=logo(cell,name))
    cell.change=change
    change(name)
    return cell

class Action(tk.Canvas):
    """Keyboard accessible icon button, also usable as a state indicator."""
    def __init__(self,parent,key,command,*,bg=None,diameter=34,outline=True):
        import studio_ui as ui
        super().__init__(parent,width=diameter,height=diameter,bg=bg or ui.WHITE,bd=0,highlightthickness=0,takefocus=True,cursor="hand2")
        self.key,self.command,self.hover,self.active,self.outline=key,command,False,False,outline
        self.caption=""
        self.accessible_name=key
        self.font=font.Font(root=self,family=ui.FACE,size=-13)
        for event in ("<Button-1>","<Return>","<space>"):
            self.bind(event,self.invoke)
        self.bind("<Enter>",lambda e:self.highlight(True))
        self.bind("<Leave>",lambda e:self.highlight(False))
        for ev in ("<Configure>","<FocusIn>","<FocusOut>"):self.bind(ev,self.paint)
        self.paint()
    def invoke(self,event=None):
        self.command()
        return "break"
    def display(self,value):
        self.active=value
        self.paint()
    def highlight(self,value):
        self.hover=value
        self.paint()
    def label(self,text):
        self.caption=text
        self.accessible_name=text
        self.configure(width=min(240,63+self.font.measure(text)))
        self.paint()
    def paint(self,event=None):
        import studio_ui as ui
        w,h=int(self["width"]),int(self["height"])
        self.delete("all")
        focused=self.focus_get()==self
        fg=ui.MINT if self.active else ui.INK
        fill=ui.ACTIVE if self.active else ui.SIDE if self.hover or focused else self["bg"]
        border=ui.MINT if focused else ui.BORDER if self.outline or self.hover else fill
        ui.rounded(self,1,1,w-1,h-1,h//2-1,fill,border)
        tone="blue" if self.active and ui.WHITE=="#ffffff" else None
        if self.key in ("jump-up","jump-down"):
            x,y=w/2,h/2
            direction=-1 if self.key=="jump-up" else 1
            tip=y+direction*7
            shoulder=y+direction
            self.create_line(x,y-direction*7,x,tip,fill=fg,width=2.8,capstyle="round")
            self.create_line(x-5,shoulder,x,tip,x+5,shoulder,fill=fg,width=2.8,
                             capstyle="round",joinstyle="round")
        else:
            self.create_image(h/2 if not self.caption else 18,h/2,image=icon(self,self.key,tone))
        if self.caption:
            text=self.caption
            while text and self.font.measure(text)>w-58:text=text[:-1]
            if text!=self.caption:text=text[:-1]+"…"
            self.create_text(33,h/2,anchor="w",text=text,fill=fg,font=self.font)
            self.create_image(w-16,h/2,image=icon(self,"chevron-down"))
        elif self.active:
            self.create_oval(w-10,h-10,w-4,h-4,fill=ui.MINT,outline=ui.WHITE)

def composer(s,line):
    import app,catalog,studio_ui as ui,studio26,guidance,file_access
    s.plus=Action(line,"plus",s.open_commands)
    s.plus.pack(side="left")
    s.access=Action(line,"shield-check",lambda:file_access.choose(s.root,update_access))
    s.access.pack(side="left",padx=(6,0))
    def update_access():
        s.access.display(file_access.mode()!="auto")
    update_access()
    s.reasoning_mode=tk.BooleanVar(value=False)
    from reasoning_levels import LevelSlider
    reasoning_slot=tk.Frame(line,bg=ui.WHITE)
    reasoning_slot.pack(side="left",padx=(6,0))
    s.think_switch=Action(reasoning_slot,"brain",s.toggle_thinking)
    s.thinking_slider=LevelSlider(reasoning_slot,"low",s.set_reasoning_level,prefix=True)
    def web():
        s.ws.toggle_web()
        guidance.refresh(s)
    s.web_button=Action(line,"globe",web)
    s.web_button.pack(side="left",padx=(6,0))
    s.ws.web.trace_add("write",lambda *_:s.web_button.display(s.ws.web.get()))
    s.ws.doc_label=tk.StringVar()
    s.model_var=tk.StringVar()
    # Model file names remain the internal identity even when the pill uses the short title.
    s.model=ttk.Combobox(s.mode_frame,textvariable=s.model_var,state="readonly")
    s.model.bind("<<ComboboxSelected>>",s.remember_chat_model)
    def choose(filename):
        s.model.set(filename)
        s.remember_chat_model(True)
    def popup():
        names=s.model["values"]
        m=context_menu(s.root)
        auto=tk.BooleanVar(value=studio26.prefs().get("auto_run_chat_model",False))
        def change_auto():
            studio26.save_prefs(dict(studio26.prefs(),auto_run_chat_model=auto.get()))
            if not auto.get():s.pending_chat_model=None
        m.add_checkbutton(label=t("모델 변경 시 자동 실행","Run when switching models"),variable=auto,command=change_auto)
        m.auto_run=auto
        m.add_separator()
        for name in names:
            m.add_command(label=("✓   " if name==s.model.get() else "     ")+name.removesuffix(".gguf"),
                          command=lambda filename=name:choose(filename))
        if names:
            m.add_separator()
            m.add_command(label=t("모델 관리","Manage models"),command=lambda:s.show_page("models"))
        else:
            m.add_command(label=t("모델 다운로드","Download models"),command=lambda:guidance.catalog(s))
        m.update_idletasks()
        def release(event):
            if event.widget==m:s.root.after_idle(lambda:m.winfo_exists() and m.destroy())
        m.bind("<Unmap>",release,add="+")
        m.tk_popup(s.model_pill.winfo_rootx(),max(0,s.model_pill.winfo_rooty()-m.winfo_reqheight()-5))
    s.model_pill=Action(line,"box",popup)
    def sync(*_):
        key=s.model_var.get()
        title=catalog.TITLES.get(app.model_family(key),key.removesuffix(".gguf")) if key else t("모델 선택","Select model")
        s.model_pill.label(title)
    s.model_var.trace_add("write",sync)
    s.sync_model_pill=sync
    sync()
    s.send_button=b=tk.Canvas(line,width=36,height=36,highlightthickness=0,bg=ui.WHITE,takefocus=True,cursor="hand2")
    b.pack(side="right",padx=(8,0))
    b.create_image(18,18,image=surface(s.root,ui.MINT,"",17),tags="disk")
    b.create_image(18,18,image=icon(b,"arrow-up","white" if design.colors==design.LIGHT else "day"),tags="arrow")
    b.hover=False
    def tint(*_):
        color=(design.colors.hover if b.hover else ui.MINT) if s.draft_text.get().strip() or b.find_withtag("stop") else (design.colors.hover if b.hover else design.colors.surface_hover if design.colors==design.DARK else "#5b83d8")
        b.itemconfigure("disk",image=surface(s.root,color,"",17))
    def hover(value):
        b.hover=value
        tint()
    b.tint=tint
    s.draft_text.trace_add("write",tint)
    tint()
    for event in ("<Enter>","<Leave>","<FocusIn>","<FocusOut>"):
        b.bind(event,lambda e,v=event in ("<Enter>","<FocusIn>"):hover(v))
    for event in ("<Button-1>","<space>","<Return>"):
        b.bind(event,lambda e:s.ws.stop() if s.chat_busy and s.ws.foreground() else s.send())
    s.run_button=ttk.Button(s.mode_frame,text=t("실행","Run"),style="Quiet.TButton",width=6,command=s.run_or_choose)
    s.run_button.pack(side="right",padx=(5,0))
    s.model_state=ttk.Label(s.mode_frame,foreground=ui.MUTED)
    s.model_state.pack(side="right",padx=(6,0))
    s.model_pill.pack(side="right")
    guidance.explain(s.model_pill,"대화에 사용할 모델 선택","Choose the chat model")
    guidance.explain(s.access,"파일 작업 권한 변경","Change file permissions")
    guidance.explain(s.web_button,"웹 검색 켜기 또는 끄기","Toggle web search")



def surface(root,fill,edge="",radius=12,*,stretch=False):
    """Small cached anti-aliased tile, stretched only through its flat center."""
    from math import hypot
    import struct,zlib
    cache=root.__dict__.setdefault("surface_images",{})
    key=fill,edge,radius,stretch
    if key in cache:return cache[key]
    def rgb(color):return tuple(v//257 for v in root.winfo_rgb(color))
    inside=rgb(fill)
    outside=rgb(edge) if edge else inside
    size=2*radius+2
    half=(size-1)/2
    rows=[]
    for y in range(size):
        buf=bytearray([0])
        for x in range(size):
            gap=radius-hypot(max(0,abs(x-half)-1),max(0,abs(y-half)-1))
            alpha=max(0,min(1,gap+.5))
            mix=max(0,min(1,gap-.5)) if edge else 1
            buf.extend(round(i*mix+o*(1-mix)) for i,o in zip(inside,outside))
            buf.append(round(alpha*255))
        center=1+4*radius
        if stretch:buf[center:center]=buf[center:center+4]*94
        rows.append(buf)
    if stretch:rows[radius:radius]=[rows[radius]]*14
    buf=b"".join(rows)
    def block(tag,data):
        return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data))
    png=b"\x89PNG\r\n\x1a\n"+block(b"IHDR",struct.pack(">2I5B",(len(rows[0])-1)//4,len(rows),8,6,0,0,0))+block(b"IDAT",zlib.compress(buf))+block(b"IEND",b"")
    cache[key]=tk.PhotoImage(master=root,data=png)
    return cache[key]

def shape(canvas,x1,y1,x2,y2,radius,fill,edge="",*,tags=()):
    x1,y1,x2,y2=map(round,(x1,y1,x2,y2))
    r=min(int(radius),(x2-x1)//2,(y2-y1)//2)
    if r<1:return
    root=canvas.winfo_toplevel()
    cache=root.__dict__.setdefault("shape_corners",{})
    key=(r,fill,edge)
    if key not in cache:
        tile=surface(root,fill,edge,r)
        pieces=[]
        for u,v in [(0,0),(r+2,0),(0,r+2),(r+2,r+2)]:
            pic=tk.PhotoImage(master=root,width=r,height=r)
            pic.tk.call(pic,"copy",tile,"-from",u,v,u+r,v+r)
            pieces.append(pic)
        cache[key]=pieces
    for pic,(x,y) in zip(cache[key],[(x1,y1),(x2-r,y1),(x1,y2-r),(x2-r,y2-r)]):
        canvas.create_image(x,y,anchor="nw",image=pic,tags=tags)
    if y2-y1>2*r:canvas.create_rectangle(x1,y1+r,x2,y2-r,fill=fill,outline="",tags=tags)
    if x2-x1>2*r:canvas.create_rectangle(x1+r,y1,x2-r,y2,fill=fill,outline="",tags=tags)
    if edge:
        for x in (x1,x2-1):
            if y2-y1>2*r:canvas.create_rectangle(x,y1+r,x+1,y2-r,fill=edge,outline="",tags=tags)
        for y in (y1,y2-1):
            if x2-x1>2*r:canvas.create_rectangle(x1+r,y,x2-r,y+1,fill=edge,outline="",tags=tags)

def rounded_panel(parent,*,padding=9,fill=None):
    import window_layout
    palette=design.colors
    box=tk.Canvas(parent,width=1,height=1,bg=palette.surface,bd=0,highlightthickness=0)
    color=fill or palette.surface_hover
    content=ttk.Frame(box,style="Settings.TFrame" if not fill else "TFrame")
    content.place(x=padding,y=padding,relwidth=1,width=-2*padding,relheight=1,height=-2*padding)
    def paint():
        box.delete("edge")
        shape(box,0,0,box.winfo_width(),box.winfo_height(),design.CARD_RADIUS,color,palette.border,tags="edge")
    box.bind("<Configure>",window_layout.coalesce(box,paint))
    return box,content

def inputs(style,ui,mode):
    root=style.master
    name=mode+"Soft.field"
    arrow=mode+"Soft.downarrow"
    if name not in style.element_names():
        style.element_create(name,"image",surface(root,ui.WHITE,ui.BORDER,design.CONTROL_RADIUS,stretch=True),("focus",surface(root,ui.WHITE,ui.MINT,design.CONTROL_RADIUS,stretch=True)),border=design.CONTROL_RADIUS,padding=1,sticky="nsew",width=24,height=24)
        style.element_create(arrow,"image",icon(root,"chevron-down"),sticky="e")
    for widget,kind in (("TCombobox","Combobox"),("TEntry","Entry")):
        items=[(kind+".textarea",{"sticky":"nswe"})]
        if kind=="Combobox":items.insert(0,(arrow,{"side":"right","sticky":"e"}))
        style.layout(widget,[(name,{"sticky":"nswe","children":[(kind+".padding",{"sticky":"nswe","children":items})]})])
        style.configure(widget,padding=(11,7,9,7),fieldbackground=ui.WHITE,foreground=ui.INK)
    style.configure("TLabelframe",relief="flat",borderwidth=0)
    style.configure("TLabelframe.Label",font=(ui.FACE,-16,"bold"),foreground=ui.INK)

