"""Multiline composer that preserves the draft API used by chat actions."""
import tkinter as tk

class ChatInput(tk.Text):
    def __init__(self, parent, draft, resize, **options):
        super().__init__(parent, height=1, width=1, wrap="word", undo=True,
                         borderwidth=0, highlightthickness=0, **options)
        self.draft=draft
        self.resize=resize
        self.updating=False
        self.resize_job=None
        self.trace=draft.trace_add("write",self.from_draft)
        self.bind("<<Modified>>",self.changed)
        self.bind("<Configure>",lambda _:self.debounce())
        self.bind("<Destroy>",self.cleanup)
        self.bind("<Control-a>",self.select_all)
        for event in ("<Tab>","<Shift-Tab>","<ISO_Left_Tab>"):
            self.bind(event,self.navigate)

    def get(self,start="1.0",end="end-1c"):
        return super().get(start,end)

    def insert(self,index,text,*tags):
        super().insert("1.0" if index==0 else index,text,*tags)
        self.changed()

    def delete(self,start,end=None):
        super().delete("1.0" if start==0 else start,end)
        self.changed()

    def icursor(self,index):
        self.mark_set("insert","end-1c" if index=="end" else index)

    def changed(self,event=None):
        if self.edit_modified():
            self.edit_modified(False)
        if self.updating:
            return
        value=self.get()
        if value!=self.draft.get():
            self.updating=True
            try:self.draft.set(value)
            finally:self.updating=False
        self.debounce()

    def from_draft(self,*_):
        if self.updating:
            return
        self.updating=True
        try:
            super().delete("1.0","end")
            super().insert("1.0",self.draft.get())
            self.edit_reset()
            self.edit_modified(False)
        finally:
            self.updating=False
        self.debounce()

    def debounce(self):
        if self.resize_job is None:
            self.resize_job=self.after_idle(self.fit)

    def fit(self):
        self.resize_job=None
        max_rows=5 if self.winfo_toplevel().winfo_height()>=740 else 3
        measured=self.count("1.0","end-1c","update","displaylines")
        line_count=measured[0] if isinstance(measured,tuple) else measured or 0
        rows=max(1,min(max_rows,line_count+1))
        if rows!=int(self["height"]):
            self.configure(height=rows)
        self.resize(rows)

    def cleanup(self,_):
        self.draft.trace_remove("write",self.trace)
        if self.resize_job is not None:
            self.after_cancel(self.resize_job)

    def select_all(self,_):
        self.tag_add("sel","1.0","end-1c")
        return "break"

    def navigate(self,event):
        destination=self.tk_focusPrev() if event.state & 1 else self.tk_focusNext()
        if destination:
            destination.focus_set()
        return "break"

