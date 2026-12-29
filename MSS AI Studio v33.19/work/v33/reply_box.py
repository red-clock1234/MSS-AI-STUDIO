"""In-window source and formatted reply copying."""
import html
import chat_files
import re
import textwrap
import tkinter as tk
import design
from tkinter import ttk
from inline import Panel
from knowledge import t


def copy(widget, text):
    widget.clipboard_clear()
    widget.clipboard_append(text)


def code_header(view, kind, content):
    title={"jsx":"JSX","xml":"XML","html":"HTML","svg":"SVG","md":"Markdown","markdown":"Markdown","text":t("일반 텍스트","Plain text"),"txt":t("일반 텍스트","Plain text")}
    label=title.get(kind.lower(),kind[:14] or t("일반 텍스트","Plain text"))
    def clicked():
        copy(view,content)
        button.configure(text=t("✓ 복사됨","✓ Copied"))
        button.after(1250,lambda:button.configure(text=caption))
    import polish
    card,bar=polish.rounded_panel(view,padding=5,fill=design.colors.surface)
    card.configure(bg=view.cget("bg"))
    ttk.Label(bar,text=label,font=design.typeface(12,"bold"),foreground=design.colors.primary).pack(side="left",padx=(6,8))
    caption="⧉ "+t("복사","Copy")
    button=ttk.Button(bar,text=caption,command=clicked,style="Quiet.TButton")
    button.pack(side="left")
    view.window_create("end",window=card,pady=4)
    def export():
        path=chat_files.save(view,graphics_kind(kind,content) or kind,content)
        if path:save_button.configure(text=t("✓ 저장됨","✓ Saved"))
    save_button=ttk.Button(bar,text=t("↓ 저장","↓ Save"),command=export,style="Quiet.TButton")
    save_button.pack(side="left",padx=(4,0))
    ttk.Button(bar,text=t("상세 보기","Open"),command=lambda:show_formats(view,content,block=kind),
               style="Quiet.TButton").pack(side="left",padx=(4,0))
    def fit():
        card.configure(width=bar.winfo_reqwidth()+12,height=bar.winfo_reqheight()+12)
        if callable(getattr(view,"refit",None)):view.refit()
    card.after_idle(fit)
    if not graphics_kind(kind,content):view.insert("end","\n")


def graphics_kind(kind,source):
    kind=kind.lower().strip().split(":")[0]
    if kind.endswith((".html",".htm")):kind="html"
    if re.search(r'<svg\b',source,re.I) and re.match(r'^\s*(?:<\?xml[^>]+>\s*)?<svg\b',source,re.I):return 'svg'
    if kind in ('html','htm','html5','svg','jsx','react','tsx','md','markdown'):
        return {'html5':'html','htm':'html','react':'jsx','md':'markdown'}.get(kind,kind)
    if re.match(r'\s*(?:<!--[\s\S]*?-->\s*)*<(?:!doctype\s+html|html|body|head|div|style|section|main|article|header|footer|nav|p|span|button|canvas|form|ul|ol|table|figure|details|h[1-6])\b',source,re.I):return 'html'
    if re.search(r'(?:export default|function [A-Z]|=>)',source) and re.search(r'<[A-Za-z][^>]*>',source):return 'jsx'

def inline_preview(view, kind, source):
    """Keep selectable source in the transcript, switching visibility via Text tags."""
    import queue,threading
    kind=graphics_kind(kind,source)
    if not kind:return False
    switch=tk.Canvas(view,width=154,height=32,bg=view.cget('bg'),highlightthickness=0,bd=0,takefocus=True,cursor='hand2')
    view.window_create('end',window=switch,padx=3,pady=3)
    view.insert('end','\n')
    tag='src'+str(id(switch))
    view.insert('end',source.rstrip('\n')+'\n',('code_block',tag))
    panel=tk.Label(view,bg='#fff',fg='#24303b',justify='left',bd=0,wraplength=260)
    start=view.index('end-1c')
    view.window_create('end',window=panel,pady=4)
    view.insert('end','\n')
    view.tag_add(tag+'img',start,'end-1c')
    view.tag_configure(tag+'img',elide=True)
    state=dict(graph=False,x=0,busy=False,picture=None,timer=None)
    def layout():
        view.after_idle(lambda:getattr(view,'refit',lambda:None)())
    def paint(x):
        from studio_ui import rounded
        state['x']=x
        switch.delete('all')
        c=design.colors
        rounded(switch,0,0,154,32,16,c.surface,c.border)
        rounded(switch,x+3,3,x+77,29,13,c.selected)
        for i,text in enumerate([t('텍스트','Text'),t('그래픽','Graphic')]):
            switch.create_text(40+i*74,16,text=text,fill=c.primary if i==int(state["graph"]) else c.muted,
                               font=design.typeface(12,"bold"))
    def animate():
        delta=74*int(state['graph'])-state['x']
        state['timer']=None
        if abs(delta)<1:paint(74*int(state['graph']))
        else:
            paint(state['x']+delta*.42)
            state['timer']=switch.after(14,animate)
    mailbox=queue.Queue()
    def resize(event=None):
        img=state['picture']
        if img:
            scale=max(1,(img.width()-1)//max(100,view.winfo_width()-6)+1)
            if getattr(panel,'scale',None)!=scale:
                panel.scale=scale
                panel.image=img if scale==1 else img.subsample(scale)
                panel.configure(image=panel.image,text='')
                layout()
    def poll():
        try:value=mailbox.get_nowait()
        except queue.Empty:
            switch.after(75,poll)
            return
        state['busy']=False
        if isinstance(value,Exception):panel.configure(text=str(value)[:180])
        else:
            state['picture']=tk.PhotoImage(data=value)
            resize()
        layout()
    def change(on):
        state["touched"]=True
        state['graph']=bool(on)
        if state['timer']:switch.after_cancel(state['timer'])
        animate()
        view.tag_configure(tag,elide=on)
        view.tag_configure(tag+'img',elide=not on)
        if on and not state['picture'] and not state['busy']:
            state['busy']=True
            panel.configure(text=t('그리는 중…','Rendering…'))
            width=max(180,min(650,view.winfo_width()-8))
            def render():
                try:
                    import preview
                    content=source
                    if kind=='markdown':
                        from chat_transcript import PARSER
                        content=PARSER.render(source)
                    mailbox.put(preview.screenshot(kind,content,width,460))
                except Exception as exc:mailbox.put(exc)
            threading.Thread(target=render,daemon=True).start()
            switch.after(75,poll)
        layout()
    switch.bind('<B1-Motion>',lambda e:paint(min(74,max(0,e.x-40))))
    switch.bind('<ButtonRelease-1>',lambda e:change(e.x>=77))
    switch.bind('<space>',lambda e:change(not state['graph']))
    switch.bind('<Return>',lambda e:change(not state['graph']))
    view.bind('<Configure>',resize,add='+')
    paint(0)
    if kind=="html" and getattr(view,"auto_html",False):
        def auto():
            if state.get("touched"):return
            if view.winfo_width()<=80:
                switch.after(90,auto)
                return
            change(True)
        switch.after(100,auto)
    return True


def svg_text(text):
    lines=[]
    for line in text.expandtabs(4).splitlines():
        lines.extend(textwrap.wrap(line,width=48,replace_whitespace=False,drop_whitespace=False) or [""])
    body="".join(f'<text x="24" y="{38+26*i}">{html.escape(line)}</text>' for i,line in enumerate(lines))
    height=max(76,54+26*len(lines))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="920" height="{height}" viewBox="0 0 920 {height}">'
            f'<rect width="100%" height="100%" fill="white"/><g fill="#163632" font-size="17" '
            f'font-family="sans-serif" xml:space="preserve">{body}</g></svg>')


def show_formats(parent,source,block=None):
    from chat_transcript import PARSER, render_markdown
    import polish
    palette=design.colors
    panel=Panel(parent,t("출력 형식","Output format"),"880x640")
    toolbar=ttk.Frame(panel)
    toolbar.pack(fill="x",pady=(4,12))
    footer=ttk.Frame(panel)
    footer.pack(side="bottom",fill="x",pady=(10,3))
    ttk.Label(toolbar,text=t("형식","Format"),foreground=palette.muted,font=design.typeface(13,"bold")).pack(side="left",padx=(0,8))
    parser=PARSER
    plain=tk.Text(panel)
    render_markdown(plain,source)
    text=plain.get("1.0","end-1c").strip()
    plain.destroy()
    choices={t("일반 텍스트","Plain text"):text,"Markdown":source,
             "HTML":parser.render(source),"SVG":svg_text(text)}
    for i,token in enumerate((x for x in parser.parse(source) if x.type in ("code_block","fence")),1):
        kind=token.info.split()[0] if token.info else "text"
        choices[f"{i} · {kind}"]=token.content
    for kind in ("html","svg"):
        if re.match(r"^\s*(?:<!doctype html|<html\b)" if kind=="html" else r"^\s*<svg\b",source,re.I):
            choices[kind.upper()]=source
    if re.match(r"^\s*<(?:div|section|article|p|style|main|h[1-6]|body|table|button|canvas)\b",source,re.I):
        choices["HTML"]=source
    if re.match(r"^\s*<\?xml\b",source,re.I) and not graphics_kind("",source):
        choices["XML"]=source
    if block:
        choices={block.upper():source}
    elif re.search(r"(?m)^\s*(?:export default |import .*? from ['\"]react|function [A-Z])",source) and "<" in source and "```" not in source:
        choices["JSX"]=source
    selector=ttk.Combobox(toolbar,state="readonly",values=list(choices),width=20)
    selector.pack(side="left")
    selector.current(0)
    for key in ("JSX","HTML","SVG","XML"):
        if choices.get(key)==source:
            selector.set(key)
            break
    status=tk.StringVar()
    note=ttk.Label(footer,textvariable=status,wraplength=410,foreground=palette.muted)
    note.pack(side="left",fill="x",expand=True)
    surface,box=polish.rounded_panel(panel,padding=9)
    surface.pack(fill="both",expand=True)
    preview=tk.Text(box,wrap="word",padx=14,pady=14,font=design.typeface(14),relief="flat",bd=0,undo=False,
                    bg=palette.surface_hover,fg=palette.text,selectbackground=palette.selected,highlightthickness=0)
    canvas=tk.Canvas(box,bg=palette.surface_hover,highlightthickness=0,bd=0)
    scroll=ttk.Scrollbar(box)
    scroll.pack(side="right",fill="y")
    horizontal=ttk.Scrollbar(box,orient="horizontal",command=canvas.xview)
    canvas.configure(yscrollcommand=scroll.set,xscrollcommand=horizontal.set)
    canvas.bind("<MouseWheel>",lambda e:canvas.yview_scroll(-int(e.delta/120),"units"))
    preview.configure(yscrollcommand=scroll.set,spacing1=2,spacing3=2)
    preview.tag_configure("element",foreground=palette.primary)
    preview.tag_configure("attribute",foreground=palette.muted)
    serial=0
    def update(event=None):
        nonlocal serial
        serial+=1
        canvas.pack_forget()
        horizontal.pack_forget()
        scroll.configure(command=preview.yview)
        preview.pack(fill="both",expand=True)
        status.set(t("원문","Source"))
        source_button.configure(style="Accent.TButton")
        view_button.configure(state="normal",style="Quiet.TButton")
        plain_kind=selector.get() in (t("일반 텍스트","Plain text"),"TXT","TEXT")
        preview.configure(font=design.typeface(14) if plain_kind else (design.code,11))
        preview.configure(state="normal")
        preview.delete("1.0","end")
        value=choices[selector.get()]
        preview.insert("1.0",value)
        markup=selector.get().split(" · ")[-1].lower()
        if markup in ("xml","html","svg","jsx","tsx"):
            for match in re.finditer(r"</?[\w:.-]+|\b[\w:.-]+(?=\s*=)",value[:90000]):
                preview.tag_add("element" if match[0].startswith("<") else "attribute",
                                f"1.0+{match.start()}c",f"1.0+{match.end()}c")
        preview.yview_moveto(0)
        preview.configure(state="disabled")
        action.configure(text=t("복사","Copy"))
    def save():
        copy(panel,choices[selector.get()])
        action.configure(text=t("✓ 복사됨","✓ Copied"))
    def render():
        import preview as engine,queue,threading
        update()
        version=serial
        value=choices[selector.get()]
        kind=selector.get().split(" · ")[-1].lower()
        if kind in ("md","markdown"):kind,value="markdown",parser.render(value)
        elif kind in ("jsx","react"):kind="jsx"
        elif kind=="htm":kind="html"
        elif kind not in ("html","svg","tsx"):kind,value="text","<pre>"+html.escape(value)+"</pre>"
        view_button.configure(state="disabled")
        status.set(t("미리보기를 그리는 중…","Rendering preview…"))
        mailbox=queue.Queue()
        def worker():
            try:mailbox.put(engine.screenshot(kind,value,800,1050))
            except Exception as exc:mailbox.put(str(exc))
        def check():
            if version!=serial:return
            if mailbox.empty():
                panel.after(80,check)
                return
            result=mailbox.get()
            view_button.configure(state="normal")
            if isinstance(result,str):
                status.set(result[:240])
                return
            preview.pack_forget()
            source_button.configure(style="Quiet.TButton")
            view_button.configure(style="Accent.TButton")
            canvas.delete("all")
            canvas.pic=tk.PhotoImage(data=result)
            canvas.create_image(0,0,image=canvas.pic,anchor="nw")
            canvas.configure(scrollregion=canvas.bbox("all"))
            scroll.configure(command=canvas.yview)
            horizontal.pack(side="bottom",fill="x")
            canvas.pack(fill="both",expand=True)
            canvas.yview_moveto(0)
            canvas.xview_moveto(0)
            status.set(t("정적 미리보기  ·  HTML 스크립트와 외부 파일은 제외됩니다. 복사하면 원문이 복사됩니다.",
                         "Snapshot only. No HTML scripts or external files. Copy keeps the source."))
        threading.Thread(target=worker,daemon=True).start()
        panel.after(80,check)
    source_button=ttk.Button(toolbar,text=t("원문","Source"),command=update,style="Quiet.TButton")
    source_button.pack(side="right",padx=(2,4))
    view_button=ttk.Button(toolbar,text=t("미리보기","Preview"),command=render,style="Quiet.TButton")
    view_button.pack(side="right")
    def export_choice():
        label=selector.get()
        ext=label.split(" · ")[-1] if " · " in label else "txt" if selector.current()==0 and not block else label
        path=chat_files.save(panel,ext,choices[label])
        if path:status.set(t("저장됨 · ","Saved · ")+str(path))
    action=ttk.Button(footer,style="Accent.TButton",command=save)
    action.pack(side="right")
    ttk.Button(footer,text=t("파일 저장","Save file"),command=export_choice,style="Quiet.TButton").pack(side="right",padx=7)
    selector.bind("<<ComboboxSelected>>",update)
    update()
    if block and graphics_kind(block,source):render()
