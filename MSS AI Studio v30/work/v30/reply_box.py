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
    title={"html":"HTML","svg":"SVG","md":"Markdown","markdown":"Markdown","text":t("일반 텍스트","Plain text"),"txt":t("일반 텍스트","Plain text")}
    label=title.get(kind.lower(),kind[:14] or t("일반 텍스트","Plain text"))
    def clicked():
        copy(view,content)
        button.configure(text=t("✓ 복사됨","✓ Copied"))
        button.after(1250,lambda:button.configure(text=caption))
    caption=label+"   ⧉ "+t("복사","Copy")
    button=ttk.Button(view,text=caption,command=clicked,style="Quiet.TButton")
    view.window_create("end",window=button,pady=4)
    view.insert("end","\n")


def svg_text(text):
    lines=[]
    for line in text.expandtabs(4).splitlines():
        lines.extend(textwrap.wrap(line,width=48,replace_whitespace=False,drop_whitespace=False) or [""])
    body="".join(f'<text x="24" y="{38+26*i}">{html.escape(line)}</text>' for i,line in enumerate(lines))
    height=max(76,54+26*len(lines))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="920" height="{height}" viewBox="0 0 920 {height}">'
            f'<rect width="100%" height="100%" fill="white"/><g fill="#163632" font-size="17" '
            f'font-family="sans-serif" xml:space="preserve">{body}</g></svg>')


def show_formats(parent,source):
    from chat_transcript import PARSER, render_markdown
    panel=Panel(parent,t("출력 형식","Output format"),"740x510")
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
    selector=ttk.Combobox(toolbar,state="readonly",values=list(choices),width=24)
    selector.pack(side="left")
    selector.current(0)
    preview=tk.Text(panel,wrap="word",padx=14,pady=14,font=("Consolas",11),relief="flat",undo=False)
    scroll=ttk.Scrollbar(panel,command=preview.yview)
    scroll.pack(side="right",fill="y")
    preview.configure(yscrollcommand=scroll.set)
    preview.pack(fill="both",expand=True)
    def update(event=None):
        preview.configure(state="normal")
        preview.delete("1.0","end")
        preview.insert("1.0",choices[selector.get()])
        preview.configure(state="disabled")
        action.configure(text=t("복사","Copy"))
    def save():
        copy(panel,choices[selector.get()])
        action.configure(text=t("✓ 복사됨","✓ Copied"))
    action=ttk.Button(toolbar,style="Accent.TButton",command=save)
    action.pack(side="right")
    selector.bind("<<ComboboxSelected>>",update)
    update()
