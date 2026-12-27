"""Inline completion for explicit @skill mentions."""
import re
import tkinter as tk
from tkinter import ttk
import connections
import design
from knowledge import t
import polish
from skill_mentions import marker

MENTION=re.compile(r'(?<![\w@])@(?:"([^"\r\n]*)"|"?([^@\r\n"]*))$')

def candidates(prefix,skills):
    match=MENTION.search(prefix)
    if not match or match.group(1) is not None:return None,[]
    query=(match.group(2) or "").casefold()
    matches=[name for name in skills if name.casefold().startswith(query)]
    return match.start(),matches[:7]

class Picker:
    def __init__(self,s):
        self.s=s
        self.index=0
        self.matches=[]
        self.start=0
        self.rows=[]
        self.suspend=False
        self.job=None
        self.anchor=None
        c=design.colors
        self.panel=tk.Canvas(s.shell,bg=c.surface,bd=0,highlightthickness=0)
        self.body=ttk.Frame(self.panel)
        self.body.place(x=8,y=8,relwidth=1,width=-16,relheight=1,height=-16)
        self.panel.bind("<Configure>",self.paint)
        self.trace=s.draft_text.trace_add("write",self.changed)
        for seq,command in (("<Down>",lambda e:self.move(1)),("<Up>",lambda e:self.move(-1)),
                            ("<Escape>",lambda e:self.dismiss()),("<Tab>",self.tab)):
            s.prompt.bind(seq,command)
        s.prompt.bind("<FocusOut>",lambda _:s.root.after_idle(self.blur),add="+")
        s.composer.bind("<Configure>",lambda _:self.reposition(),add="+")
        s.prompt.bind("<Destroy>",self.close,add="+")

    def paint(self,event):
        c=design.colors
        self.panel.delete("edge")
        polish.shape(self.panel,0,0,event.width,event.height,design.CARD_RADIUS,c.surface,c.border,tags="edge")

    def blur(self):
        if not self.panel.winfo_exists():return
        focus=self.s.root.focus_get()
        if focus!=self.s.prompt and not str(focus).startswith(str(self.panel)):
            self.hide()

    def close(self,event):
        if self.job is not None:self.s.root.after_cancel(self.job)
        self.job=None
        self.s.draft_text.trace_remove("write",self.trace)

    def changed(self,*_):
        if self.suspend:return
        if self.job is None:self.job=self.s.root.after_idle(self.refresh)

    def refresh(self):
        self.job=None
        s=self.s
        if s.page!="chat" or not s.composer.winfo_ismapped() or s.root.grab_current():
            self.hide()
            return
        prefix=s.prompt.get("1.0","insert")
        if "@" not in prefix:
            self.hide()
            return
        data,_=connections.ensure_skills(s)
        start,matches=candidates(prefix,data)
        if not matches:
            self.hide()
            return
        for row in self.rows:row.destroy()
        self.rows=[]
        self.start,self.matches,self.index=start,matches,0
        for i,name in enumerate(matches):
            description=" ".join(data[name]["text"].split())[:72]
            row=ttk.Button(self.body,text=f"{name}   ·   {description}",takefocus=False,
                          style="Quiet.TButton",command=lambda i=i:self.choose(i))
            row.pack(fill="x")
            row.bind("<Enter>",lambda e,i=i:self.highlight(i))
            self.rows.append(row)
        self.highlight(0)
        self.reposition()

    def reposition(self):
        if not self.matches:return
        s=self.s
        height=16+len(self.rows)*max(32,self.rows[0].winfo_reqheight())
        x=s.composer.winfo_x()
        y=max(5,s.composer.winfo_y()-height-5)
        self.panel.place(x=x,y=y,width=min(s.composer.winfo_width(),730),height=height)
        tk.Misc.tkraise(self.panel)

    def highlight(self,index):
        self.index=index
        for i,row in enumerate(self.rows):row.configure(style="Recent.TButton" if i==index else "Quiet.TButton")

    def move(self,delta):
        if not self.matches:return
        self.highlight((self.index+delta)%len(self.matches))
        return "break"

    def hide(self):
        self.matches=[]
        self.panel.place_forget()

    def dismiss(self):
        if not self.matches:return
        self.hide()
        return "break"

    def tab(self,event):
        if self.matches:return self.choose(self.index)
        return self.s.prompt.navigate(event)

    def enter(self):
        if self.matches:return self.choose(self.index)

    def choose(self,index):
        prompt=self.s.prompt
        name=self.matches[index]
        selection=marker(name)+" "
        self.suspend=True
        try:
            prompt.delete(f"1.0+{self.start}c","insert")
            prompt.insert("insert",selection)
            prompt.focus_set()
            self.hide()
        finally:
            self.suspend=False
        return "break"

