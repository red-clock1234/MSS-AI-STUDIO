"""In-window forms and confirmations sharing a single Tk root."""
import tkinter as tk
from tkinter import ttk
from knowledge import t
import design


class Layer(ttk.Frame):
    closing=False
    def destroy(self):
        self.closing=True
        super().destroy()


class Panel(ttk.Frame):
    def __init__(self,parent,title="",size="650x440",*,persistent=False,full_window=False):
        self.root = parent.winfo_toplevel()
        if getattr(self.root,'dismiss_tip',None):self.root.dismiss_tip()
        host=self.root if full_window else getattr(self.root,"studio_body",self.root)
        self.layer = Layer(host,padding=16)
        self.layer.place(relwidth=1,relheight=1)
        self.layer.lift()
        self.previous = self.root.grab_current()
        self.persistent = persistent
        self.on_close = self.withdraw if persistent else self.destroy
        header = ttk.Frame(self.layer)
        header.pack(fill="x",padx=12,pady=(0,10))
        ttk.Button(header,text="←  "+t("뒤로","Back"),command=lambda:self.on_close(),style="Quiet.TButton").pack(side="left")
        self.heading = ttk.Label(header,text=title,font=design.typeface(24,"bold"))
        self.heading.pack(side="left",padx=16)
        super().__init__(self.layer)
        self.place(relx=.5,y=62,anchor="n")
        self.geometry(size)
        self.layer.grab_set()

    def geometry(self,size):
        width,height = map(int,size.split("x"))
        def resize(event=None):
            self.place_configure(width=min(width,max(100,self.layer.winfo_width()-42)),
                                 height=min(height,max(100,self.layer.winfo_height()-80)))
        self.layer.bind("<Configure>",resize)
        resize()

    def title(self,text):
        self.heading.configure(text=text)

    def grab_set(self):
        self.layer.grab_set()

    def withdraw(self):
        self.layer.grab_release()
        self.layer.place_forget()
        if self.previous and self.previous.winfo_exists() and self.previous.winfo_ismapped():
            self.previous.grab_set()

    def deiconify(self):
        self.previous = self.root.grab_current()
        self.layer.place(relwidth=1,relheight=1)
        self.layer.lift()
        self.grab_set()

    def destroy(self):
        if getattr(self,"closing",False):
            return
        self.closing = True
        self.withdraw()
        super().destroy()
        if not self.layer.closing and self.layer.winfo_exists():
            self.layer.destroy()


def prompt(title,message,parent=None,options=None,initialvalue=None,*,compact=False,secret=False,**kw):
    parent = parent or tk._default_root
    box = Panel(parent,title,"480x190" if compact else "630x460")
    bar = ttk.Frame(box)
    bar.pack(side="bottom",fill="x",pady=10)
    result = [None]
    def finish(value):
        result[0] = value
        box.destroy()
    if initialvalue is not None:
        ttk.Label(box,text=message,wraplength=430 if compact else 590).pack(anchor="w",pady=12)
        field = ttk.Entry(box,show="•" if secret else "")
        field.pack(fill="x")
        field.insert(0,initialvalue)
        field.focus_set()
        field.bind("<Return>",lambda _:finish(field.get()))
    elif compact:
        ttk.Label(box,text=message,wraplength=430,justify="left").pack(anchor="w",pady=12)
    else:
        text = tk.Text(box,wrap="word",relief="flat",font=design.typeface(15),padx=12,pady=12)
        text.insert("1.0",message)
        text.configure(state="disabled")
        text.pack(fill="both",expand=True)
    for i,(name,value) in enumerate(options or [(t("확인","OK"),True)]):
        button=ttk.Button(bar,text=name,style="TButton" if i else "Accent.TButton",
                          command=lambda v=value:finish(field.get() if initialvalue is not None and v else v))
        button.pack(side="right",padx=4)
        if compact:
            button.bind("<Return>",lambda event:event.widget.invoke())
            button.bind("<Escape>",lambda _:finish(None))
            if initialvalue is None and i==0:button.focus_set()
    if compact and initialvalue is not None:field.bind("<Escape>",lambda _:finish(None))
    box.wait_window()
    return result[0]


def askstring(title,message,initialvalue="",**kw):
    return prompt(title,message,initialvalue=initialvalue,**kw)


class Messages:
    showinfo = showwarning = showerror = staticmethod(prompt)

    @staticmethod
    def askyesno(title,message,**kw):
        return prompt(title,message,options=[(t("예","Yes"),True),(t("아니요","No"),False)],**kw)

    @staticmethod
    def askyesnocancel(title,message,**kw):
        return prompt(title,message,options=[(t("예","Yes"),True),(t("아니요","No"),False),(t("취소","Cancel"),None)],**kw)


class Dialog(Panel):
    def __init__(self,parent,title):
        super().__init__(parent,title,"650x470")
        self.result = None
        self.buttonbox()
        body = ttk.Frame(self,padding=10)
        body.pack(fill="both",expand=True)
        self.body(body).focus_set()
        self.wait_window()

    def ok(self,event=None):
        self.apply()
        self.destroy()

    def cancel(self,event=None):
        self.destroy()


class Switch(ttk.Frame):
    def __init__(self,parent,text,variable,command=None):
        super().__init__(parent)
        self.variable = variable
        self.command = command
        self.knob = tk.Canvas(self,width=44,height=24,highlightthickness=0,
                              background=ttk.Style().lookup(".","background"),takefocus=True,cursor="hand2")
        self.knob.pack(side="left")
        label = ttk.Label(self,text=text,cursor="hand2")
        label.pack(side="left",padx=(7,0))
        for widget in (self.knob,label):
            widget.bind("<Button-1>",self.toggle)
        self.knob.bind("<space>",self.toggle)
        self.knob.bind("<Return>",self.toggle)
        for event in ("<FocusIn>","<FocusOut>"):self.knob.bind(event,self.draw)
        self.trace_id = variable.trace_add("write",self.draw)
        self.bind("<Destroy>",lambda e:variable.trace_remove("write",self.trace_id))
        self.draw()

    def draw(self,*_):
        from polish import shape
        c = self.knob
        c.delete("all")
        palette=design.colors
        on=self.variable.get()
        color=palette.primary if on else palette.surface_hover
        edge=palette.primary if c.focus_get()==c else color if on else palette.muted
        shape(c,1,1,43,23,11,color,edge)
        x=31 if on else 12
        c.create_oval(x-7,5,x+7,19,fill=palette.button_text if on else palette.muted,outline="")

    def toggle(self,event=None):
        self.variable.set(not self.variable.get())
        if self.command:
            self.command()
