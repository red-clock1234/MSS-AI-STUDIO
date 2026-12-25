"""In-window source and formatted reply copying."""
import html
import re
import textwrap
import tkinter as tk
from tkinter import ttk
from inline import Panel
from knowledge import t


def copy(widget, text):
    widget.clipboard_clear()
    widget.clipboard_append(text)


def code_header(view, kind, content):
    title={"jsx":"JSX","html":"HTML","svg":"SVG","md":"Markdown","markdown":"Markdown","text":t("일반 텍스트","Plain text"),"txt":t("일반 텍스트","Plain text")}
    label=title.get(kind.lower(),kind[:14] or t("일반 텍스트","Plain text"))
    def clicked():
        copy(view,content)
        button.configure(text=t("✓ 복사됨","✓ Copied"))
        button.after(1250,lambda:button.configure(text=caption))
    caption=label+"   ⧉ "+t("복사","Copy")
    button=ttk.Button(view,text=caption,command=clicked,style="Quiet.TButton")
    view.window_create("end",window=button,pady=4)
    if kind.lower() in ("svg","html","jsx","react","md","markdown","htm"):
        open_button=ttk.Button(view,text=t("미리보기","Preview"),style="Quiet.TButton",
            command=lambda:show_formats(view,content,kind.lower()))
        view.window_create("end",window=open_button,pady=4)
    view.insert("end","\n")


def inline_preview(view, kind, source):
    """Render a code block inside its reply when the reader asks to see it."""
    kind = "html" if kind == "htm" else kind.lower()
    if kind not in ("html", "svg", "jsx", "react"):
        return
    import queue
    import threading

    wrapper = ttk.Frame(view)
    button = ttk.Button(wrapper, text=t("결과 보기", "Show result"),
                        style="Quiet.TButton")
    button.pack(side="left")
    image = ttk.Label(wrapper)
    status = ttk.Label(wrapper)
    image.pack(fill="x", pady=(5, 0))
    status.pack(anchor="w")
    view.window_create("end", window=wrapper, pady=5)
    view.insert("end", "\n")
    results = queue.Queue()
    busy = False

    def poll():
        nonlocal busy
        if not wrapper.winfo_exists():
            return
        try:
            result = results.get_nowait()
        except queue.Empty:
            wrapper.after(80, poll)
            return
        busy = False
        button.configure(state="normal")
        if isinstance(result, Exception):
            status.configure(text=str(result)[:180])
            return
        picture = tk.PhotoImage(data=result)
        image.picture = picture
        image.configure(image=picture)
        status.configure(text="")
        button.configure(text=t("다시 보기", "Refresh result"))

    def show():
        nonlocal busy
        if busy:
            return
        busy = True
        button.configure(state="disabled")
        status.configure(text=t("화면을 그리는 중…", "Rendering…"))
        def render():
            import preview
            try:
                results.put(preview.screenshot("jsx" if kind == "react" else kind, source, 540, 360))
            except Exception as error:
                results.put(error)
        threading.Thread(target=render, daemon=True).start()
        wrapper.after(80, poll)

    button.configure(command=show)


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
    panel=Panel(parent,t("출력 형식","Output format"),"880x640")
    toolbar=ttk.Frame(panel)
    toolbar.pack(fill="x",pady=8)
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
    if block:
        choices={block.upper():source}
    elif re.search(r"(?m)^\s*(?:export default |import .*? from ['\"]react|function [A-Z])",source) and "<" in source and "```" not in source:
        choices["JSX"]=source
    selector=ttk.Combobox(toolbar,state="readonly",values=list(choices),width=24)
    selector.pack(side="left")
    selector.current(0)
    for key in ("JSX","HTML","SVG"):
        if choices.get(key)==source:
            selector.set(key)
            break
    status=tk.StringVar()
    note=ttk.Label(panel,textvariable=status,wraplength=800)
    note.pack(anchor="w",pady=(0,7))
    box=ttk.Frame(panel)
    box.pack(fill="both",expand=True)
    preview=tk.Text(box,wrap="word",padx=14,pady=14,font=("Consolas",11),relief="solid",bd=1,undo=False)
    canvas=tk.Canvas(box,bg="white",highlightthickness=1,highlightbackground="#acbcb8")
    scroll=ttk.Scrollbar(box)
    scroll.pack(side="right",fill="y")
    horizontal=ttk.Scrollbar(box,orient="horizontal",command=canvas.xview)
    canvas.configure(yscrollcommand=scroll.set,xscrollcommand=horizontal.set)
    canvas.bind("<MouseWheel>",lambda e:canvas.yview_scroll(-int(e.delta/120),"units"))
    preview.configure(yscrollcommand=scroll.set)
    serial=0
    def update(event=None):
        nonlocal serial
        serial+=1
        canvas.pack_forget()
        horizontal.pack_forget()
        scroll.configure(command=preview.yview)
        preview.pack(fill="both",expand=True)
        status.set(t("선택한 원문을 복사합니다. 미리보기는 외부 리소스 없이 첫 화면을 표시합니다.",
                     "Copy uses the selected source. Preview renders a snapshot without external resources."))
        view_button.configure(state="normal")
        preview.configure(state="normal")
        preview.delete("1.0","end")
        preview.insert("1.0",choices[selector.get()])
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
        elif kind not in ("html","svg"):kind,value="text","<pre>"+html.escape(value)+"</pre>"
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
    ttk.Button(toolbar,text=t("원문","Source"),command=update).pack(side="left",padx=6)
    view_button=ttk.Button(toolbar,text=t("미리보기","Preview"),command=render)
    view_button.pack(side="left")
    action=ttk.Button(toolbar,style="Accent.TButton",command=save)
    action.pack(side="right")
    selector.bind("<<ComboboxSelected>>",update)
    update()
    if block:render()
