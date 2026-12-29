from language import tr, preferences
from knowledge import t
"""Render Markdown from chat messages in selectable, scrolling Tk bubbles."""
import math, time, re
import disclosures
import tkinter as tk
import design
from tkinter import font, ttk
import webbrowser
from markdown_it import MarkdownIt
import reply_box

PARSER = MarkdownIt('commonmark', {'html': False}).enable(['table', 'strikethrough'])


def style_message(widget):
    family = design.face
    palette=design.colors
    for style, tags in {
        'strong': {'font': (family, 11, 'bold')},
        'em': {'font': (family, 11, 'italic')},
        's': {'overstrike': True},
        'h1': {'font': (family, 18, 'bold'), 'spacing1': 4, 'spacing3': 4},
        'h2': {'font': (family, 15, 'bold'), 'spacing1': 4, 'spacing3': 3},
        'heading': {'font': (family, 12, 'bold'), 'spacing1': 3, 'spacing3': 2},
        'code': {'font': (design.code, 11), 'foreground': palette.text, 'background': palette.surface_hover},
        'code_block': {'font': (design.code, 10), 'foreground': palette.text, 'background': palette.surface,
                       'lmargin1': 11, 'lmargin2': 11, 'spacing1': 2, 'spacing3': 2},
        'quote': {'foreground': palette.muted, 'lmargin1': 14, 'lmargin2': 14},
        'table': {'font': (family, 10)},
        'link': {'foreground': palette.primary, 'underline': True},
    }.items():
        if "font" in tags:
            face,size,*weight = tags["font"]
            tags["font"] = (face,size+font.nametofont(str(widget.cget("font")),root=widget).actual("size")-11,*weight)
        widget.tag_configure(style, **tags)


def render_markdown(widget, source):
    """Insert visible Markdown tokens. Raw HTML and image URLs cannot execute or load."""
    styles, lists = [], []
    link_index = 0
    table_column = 0

    def emit(content, *extra):
        widget.insert('end', content, tuple(styles) + extra)

    def trailing_break(blank=False):
        ending = widget.get('end -3c', 'end -1c')
        count = 2 if blank else 1
        if ending and not ending.isspace():
            emit('\n' * count)
        elif ending and ending.endswith('\n') and blank and not ending.endswith('\n\n'):
            emit('\n')
        elif ending and not ending.endswith('\n'):
            emit('\n' * count)

    def link_tag(url):
        nonlocal link_index
        tag=f"url_{link_index}"
        link_index+=1
        if url.lower().startswith(("https://","http://")):
            widget.tag_configure(tag,foreground=design.colors.primary,underline=True)
            widget.tag_bind(tag,"<Button-1>",lambda event:webbrowser.open(url))
            widget.tag_bind(tag,"<Enter>",lambda event:widget.configure(cursor="hand2"))
            widget.tag_bind(tag,"<Leave>",lambda event:widget.configure(cursor="xterm"))
        return tag

    def inline(tokens):
        for token in tokens:
            kind = token.type
            if kind in {'strong_open', 'em_open', 's_open'}:
                styles.append(kind.split('_')[0])
            elif kind in {'strong_close', 'em_close', 's_close', 'link_close'}:
                styles.pop()
            elif kind == 'link_open':
                styles.append(link_tag(token.attrGet("href") or ""))
            elif kind == 'code_inline':
                emit(token.content, 'code')
            elif kind in {'softbreak', 'hardbreak'}:
                emit('\n')
            elif kind == 'image':
                emit(token.content or tr('이미지'), 'em')
            elif kind in {'text', 'html_inline'}:
                if any(style.startswith("url_") for style in styles):
                    emit(token.content)
                    continue
                cursor=0
                for match in re.finditer(r"https?://[^\s<>]+",token.content,re.I):
                    url=match.group().rstrip(".,!?:;)]}。")
                    emit(token.content[cursor:match.start()])
                    emit(url,link_tag(url))
                    cursor=match.start()+len(url)
                emit(token.content[cursor:])

    if chr(96)*3 not in source:
        block=re.search(r"(?is)(?:<!doctype\s+html[^>]*>\s*)?<html\b[^>]*>.*?</html\s*>",source)
        if block and (source[:block.start()].strip() or source[block.end():].strip()):
            if source[:block.start()].strip():render_markdown(widget,source[:block.start()])
            reply_box.code_header(widget,"html",block[0])
            reply_box.inline_preview(widget,"html",block[0])
            if source[block.end():].strip():render_markdown(widget,source[block.end():])
            return
    raw_kind=reply_box.graphics_kind("",source) if "```" not in source else None
    if raw_kind:
        reply_box.code_header(widget,raw_kind,source)
        reply_box.inline_preview(widget,raw_kind,source)
        return
    for token in PARSER.parse(source):
        kind = token.type
        if kind == 'inline':
            inline(token.children or [])
        elif kind == 'heading_open':
            trailing_break()
            styles.append(token.tag if token.tag in ('h1', 'h2') else 'heading')
        elif kind == 'heading_close':
            styles.pop()
            trailing_break(True)
        elif kind == 'paragraph_close':
            trailing_break(not lists)
        elif kind in {'fence', 'code_block'}:
            trailing_break()
            language=token.info.split()[0] if token.info.strip() else "text"
            reply_box.code_header(widget,language,token.content)
            if not reply_box.inline_preview(widget,language,token.content):
                emit(token.content.rstrip('\n') + '\n','code_block')
            trailing_break(True)
        elif kind in {'bullet_list_open', 'ordered_list_open'}:
            lists.append(int(token.attrGet('start') or 1) if kind == 'ordered_list_open' else None)
        elif kind in {'bullet_list_close', 'ordered_list_close'}:
            lists.pop()
            if not lists:
                trailing_break(True)
        elif kind == 'list_item_open':
            trailing_break()
            number = lists[-1]
            mark = '•' if number is None else f'{number}.'
            emit('   ' * (len(lists) - 1) + mark + ' ')
            if number is not None:
                lists[-1] += 1
        elif kind == 'blockquote_open':
            trailing_break()
            styles.append('quote')
        elif kind == 'blockquote_close':
            styles.pop()
            trailing_break(True)
        elif kind == 'table_open':
            styles.append('table')
        elif kind == 'table_close':
            styles.pop()
            trailing_break(True)
        elif kind == 'tr_open':
            table_column = 0
        elif kind == 'tr_close':
            trailing_break()
        elif kind in {'th_open', 'td_open'}:
            if table_column:
                emit('  │  ')
            table_column += 1
            if kind == 'th_open':
                styles.append('strong')
        elif kind == 'th_close':
            styles.pop()
        elif kind == 'hr':
            trailing_break()
            emit('──────────\n')
        elif kind == 'html_block':
            emit(token.content)

    while widget.get('end-2c', 'end-1c') == '\n':
        widget.delete('end-2c', 'end-1c')


class ChatTranscript(ttk.Frame):
    ink = '#172928'
    paper = 'white'
    menu = None
    details = False
    COLORS = {'user': '#dbf4ea', 'assistant': '#f3f5f5'}

    def __init__(self, master):
        super().__init__(master)
        self.canvas = tk.Canvas(self, bg=self.paper, highlightthickness=0, yscrollincrement=20)
        scrollbar = ttk.Scrollbar(self, command=self.scroll_by_widget)

        self.canvas.pack(side='left', fill='both', expand=True)
        def sync_scrollbar(first,last):
            scrollbar.set(first,last)
            if float(first)<=0 and float(last)>=1:
                scrollbar.pack_forget()
            elif not scrollbar.winfo_manager():
                scrollbar.pack(side='right',fill='y',before=self.canvas)
        self.canvas.configure(yscrollcommand=sync_scrollbar)
        self.lanes = tk.Frame(self.canvas, bg=self.paper)
        self.content = self.canvas.create_window(0, 0, anchor='nw', window=self.lanes)
        self.lanes.bind('<Configure>', self.on_height)
        self.canvas.bind('<Configure>', self.on_width)
        self.canvas.bind('<MouseWheel>', self.on_wheel)
        self.lanes.bind('<MouseWheel>', self.on_wheel)
        self.wait_row = self.wait_timer = None
        self.bubbles = []
        self.older=[]
        self.more=self.resize_timer=self.top_timer=None
        self.layout_width=0
        self.auto_follow = True
        self.scroll_target = None
        self.base_font = font.Font(root=self, family=design.face, size=11)

    def on_wheel(self, event):
        delta = 1 if event.delta < 0 else -1
        self.scroll_target = None
        self.canvas.yview_scroll(delta * max(1, abs(event.delta) // 120) * 3, 'units')
        return 'break'

    def scroll_by_widget(self, *args):
        self.scroll_target = None
        self.canvas.yview(*args)

    def jump_top(self):
        self.scroll_target = None
        if self.older and self.top_timer is None:
            self.scroll_target="top"
            self.top_timer=self.after(1,self._load_to_top)
        self.canvas.yview_moveto(0)

    def _load_to_top(self):
        self.top_timer=None
        if self.scroll_target!="top":return
        if self.older:
            self.previous()
            self.scroll_target="top"
            self.top_timer=self.after(15,self._load_to_top)
        else:self.scroll_target=None
        self.canvas.yview_moveto(0)

    def jump_bottom(self):
        self.scroll_target = None
        self.canvas.yview_moveto(1)

    def set_auto_follow(self, enabled):
        self.auto_follow = enabled
        if not enabled:
            self.scroll_target = None

    def show_latest_on_open(self):
        if self.auto_follow:
            self.scroll_target = 'bottom'
            self.on_height()
        else:
            self.scroll_target = None
            self.canvas.yview_moveto(0)

    def on_height(self, event=None):
        region = self.canvas.bbox('all')
        self.canvas.configure(scrollregion=region)
        if self.scroll_target == 'bottom':
            self.canvas.yview_moveto(1)
        elif self.scroll_target=="top":
            self.canvas.yview_moveto(0)
        elif self.scroll_target is not None and region:
            row = self.scroll_target
            height = max(1, region[3] - region[1])
            self.canvas.yview_moveto(max(0, (row.winfo_y() - 5) / height))

    def on_width(self, event):
        if event.width==self.layout_width:
            self.on_height()
            return
        self.layout_width=event.width
        self.canvas.itemconfigure(self.content,width=event.width)
        if self.resize_timer is not None:self.after_cancel(self.resize_timer)
        self.resize_timer=self.after(55,self.reflow)

    def reflow(self):
        self.resize_timer=None
        for bubble in self.bubbles:self.fit(bubble)
        for row in self.lanes.pack_slaves():
            for caption,comparison in getattr(row,"captions",()):
                caption.configure(wraplength=self.caption_width(comparison))
            for field in ("file_label","skill_label"):
                label=getattr(row,field,None)
                if label is not None:label.configure(wraplength=self.attachment_width())
        self.on_height()

    def attachment_width(self):
        return max(96,min(420,self.canvas.winfo_width()-120))

    def caption_width(self,comparison=False):
        available=max(170,self.canvas.winfo_width()-48)
        return min(690,int(available*(.47 if comparison else .88)))

    def restore(self,messages):
        # Open long histories with the most recent exchange. Earlier turns stay available.
        count=2 if sum(len(m["content"]) for m in messages[-6:])>3500 else 6
        start=max(0,len(messages)-count)
        if start and messages[start].get("comparison") and messages[start-1].get("comparison"):
            start-=1
        if start and messages[start].get("comparison") and messages[start-1]["role"]=="user":start-=1
        self.older=messages[:start]
        if self.older:
            self.more=ttk.Button(self.lanes,text=tr("이전 메시지 더 보기"),command=self.previous)
            self.more.pack(pady=6)
        for m in messages[start:]:
            self.append(m["role"],m["content"],entry=m,follow=False)
        self.show_latest_on_open()

    def reveal(self,index):
        if self.older and index<len(self.older):
            self.previous()
            self.top_timer=self.after(25,lambda:self.reveal(index))
            return
        self.top_timer=None
        rows=[row for row in self.lanes.pack_slaves() if hasattr(row,"entry")]
        rows=[r for r in rows for _ in range(2 if hasattr(r,"second_entry") else 1)]
        pos=index-len(self.older)
        if 0<=pos<len(rows):
            self.scroll_target=rows[pos]
            self.on_height()

    def previous(self):
        if not self.older:return
        anchor=self.lanes.pack_slaves()[1]
        self.scroll_target=None
        count=min(12,len(self.older))
        if len(self.older)>count and self.older[-count].get("comparison") and self.older[-count-1].get("comparison"):
            count+=1
        for m in self.older[-count:]:
            self.append(m["role"],m["content"],entry=m,follow=False,before=anchor)
        del self.older[-count:]
        if not self.older:
            self.more.destroy()
            self.more=None
        self.canvas.yview_moveto(0)

    def compare_progress(self,states):
        if not self.wait_row or len(self.compare_widgets)!=len(states):return
        width=max(200,self.canvas.winfo_width()//2-58)
        labels={"waiting":t("대기 중","Waiting"),"loading":t("모델 준비 중","Loading"),
                "writing":t("답변 작성 중","Writing"),"done":t("✓ 완료","✓ Done"),
                "stopped":t("중지됨","Stopped"),"error":t("실행 실패","Failed")}
        for (status,reply,spinner,label),(phase,value) in zip(self.compare_widgets,states):
            token=(phase,value,width)
            if getattr(status,"snapshot",None)==token:continue
            status.snapshot=token
            status.configure(text=labels[phase])
            if phase in ("done","error","stopped") or value:spinner.pack_forget()
            if value:
                reply.configure(text=value,wraplength=width)
                if phase!="error" and not label.winfo_manager():
                    label.pack(anchor="w",padx=8,pady=(5,0),before=reply if reply.winfo_manager() else None)
                elif phase=="error":label.pack_forget()
                if not reply.winfo_manager():reply.pack(fill="x",padx=8,pady=4)
            if self.auto_follow:self.scroll_target="bottom"

    def waiting(self, enabled, models=()):
        if not enabled:
            if self.wait_timer is not None:
                self.after_cancel(self.wait_timer)
                self.wait_timer=None
            if self.wait_row is not None:
                if self.scroll_target == self.wait_row:
                    self.scroll_target=None
                self.wait_row.destroy()
                self.wait_row=None
            return
        if self.wait_row is not None:
            return
        self.wait_row=tk.Frame(self.lanes,bg=self.paper)
        self.wait_row.pack(fill='x',padx=10,pady=(5,8))
        indicators=[]
        self.compare_widgets=[]
        for col,model in enumerate(models or [""]):
            self.wait_row.columnconfigure(col,weight=1,uniform="pending")
            area=tk.Frame(self.wait_row,bg=self.paper)
            area.grid(row=0,column=col,sticky="new")
            if model:
                tk.Label(area,text=model.removesuffix(".gguf"),bg=self.paper,fg=self.ink,wraplength=230,font=("맑은 고딕",9,"bold")).pack()
            indicator=tk.Canvas(area,bg=self.paper,width=28,height=28,highlightthickness=0)
            indicator.pack(side="top" if model else "left",padx=20,pady=9)
            indicator.bind("<MouseWheel>",self.on_wheel)
            indicators.append(indicator)
            if model:
                status=tk.Label(area,bg=self.paper,fg=self.ink,text=t("대기 중","Waiting"))
                status.pack(before=indicator)
                reply=tk.Label(area,bg=self.COLORS["assistant"],fg=self.ink,anchor="nw",justify="left",font=self.base_font,padx=10,pady=8)
                reply.bind("<MouseWheel>",self.on_wheel)
                label=tk.Label(area,text=disclosures.reply_label(),bg=self.paper,fg=self.ink,font=design.typeface(12,"bold"))
                self.compare_widgets.append((status,reply,indicator,label))
        if self.auto_follow:
            self.scroll_target='bottom'
            self.on_height()

        def tick():
            if not any(c.winfo_manager() for c in indicators):
                self.wait_timer=None
                return
            for indicator in indicators:indicator.delete('all')
            for i,color in enumerate((design.colors.border, design.colors.selected, design.colors.hover, design.colors.primary, design.colors.primary, design.colors.pressed)):
                t=(time.monotonic()*0.78-i*.057)%1
                angle=math.tau*t-.63*math.sin(t*math.tau)
                x,y=14+10*math.sin(angle),14-10*math.cos(angle)
                for indicator in indicators:indicator.create_oval(x-1.8,y-1.8,x+1.8,y+1.8,fill=color,outline='')
            self.wait_timer=self.after(30,tick)
        tick()

    def clear(self):
        self.waiting(False)
        self.older=[]
        self.more=None
        if self.top_timer is not None:
            self.after_cancel(self.top_timer)
            self.top_timer=None
        for child in self.lanes.winfo_children():
            child.destroy()
        self.bubbles.clear()
        self.canvas.configure(scrollregion=(0,0,max(1,self.canvas.winfo_width()),1))
        self.jump_top()

    def append(self, role, text, *, follow=True,before=None,entry=None):
        if before is None:self.waiting(False)
        split=bool(entry and entry.get("comparison"))
        previous=getattr(self,"pair_row",None)
        group=entry.get("group") if split else None
        if split and previous and previous.winfo_exists() and previous.group==group and previous.anchor==before:
            row=previous
            self.pair_row=None
            row.second_entry=entry
        else:
            row=tk.Frame(self.lanes,bg=self.paper)
            row.pack(fill="x",padx=10,pady=(5,8),before=before)
            self.pair_row=row if split else None
            row.group=group
            row.anchor=before
            row.entry=entry
        row.bind('<MouseWheel>', self.on_wheel)
        if role not in self.COLORS:
            message = tk.Label(row, text=text, bg=self.paper, fg=design.colors.muted, font=self.base_font, wraplength=500, justify='center')
            message.pack(pady=13)
            message.bind('<MouseWheel>', self.on_wheel)
            return
        side = 'right'  if role == 'user' else 'left'
        stack = tk.Frame(row, bg=self.paper)
        if split:
            row.columnconfigure((0,1),weight=1,uniform="models")
            stack.grid(row=0,column=int(hasattr(row,"second_entry")),sticky="nw")
        else:stack.pack(side=side)
        color = self.COLORS[role]
        label=tr("나") if role=="user" else disclosures.reply_label()
        if role=="assistant" and entry:
            if entry.get("mcp_recovery") or entry.get("notice") or entry.get("compare_state")=="error":
                label=t("앱 안내","App notice")
            model=entry.get("model")
            if isinstance(model,str) and model:label+="  ·  "+model.removesuffix(".gguf")
            if self.details:
                fields=[]
                rate=entry.get("rate")
                if isinstance(rate,(float,int)) and rate>0:fields.append(f"{rate:.1f} tokens/s")
                counts=entry.get("char_count")
                if isinstance(counts,list) and len(counts)==2 and all(isinstance(i,int) for i in counts):
                    actual,cap=counts
                    fields.append((f"{actual:,}/{cap:,}" if cap else f"{actual:,}")+t("자"," chars"))
                if fields:label+="\n"+"  ·  ".join(fields)
        if entry and entry.get("compare_state")=="done":label+=t(" · 완료"," · Done")
        if entry and entry.get("compare_state")=="error":label+=t(" · 실패"," · Failed")
        if entry and entry.get('stopped'):
            label += '  ·  '+tr("중지됨")
        caption=tk.Label(stack,text=label+"  ⋯",bg=self.paper,fg=self.ink,font=design.typeface(13,"bold"),
                         wraplength=self.caption_width(split),justify="right" if side=="right" else "left")
        if not hasattr(row,"captions"):row.captions=[]
        row.captions.append((caption,split))
        caption.pack(anchor='e' if side == 'right' else 'w', padx=12, pady=(0, 3))
        attached=entry.get("attachments") if entry and role=="user" else None
        if isinstance(attached,list) and any(isinstance(name,str) for name in attached):
            files=tk.Label(stack,bg=self.paper,fg=self.ink,font=self.base_font,padx=8,pady=3,justify="left",
                           text="\n".join("📎  "+name for name in attached if isinstance(name,str)),
                           wraplength=self.attachment_width())
            files.pack(anchor="e",pady=(0,4))
            row.file_label=files
            files.bind('<MouseWheel>',self.on_wheel)
        if entry and role=="user":
            names=entry.get("skill_names",[])
            active=["@"+name for name in names if isinstance(name,str) and name] if isinstance(names,list) else []
            key=entry.get("mcp_key")
            if isinstance(key,str) and key:
                from connections import service_name
                name=entry.get("mcp_name") or service_name(key)
                active.append("@"+name)
            if active:
                tags=tk.Label(stack,text="  ·  ".join(active),bg=self.paper,fg=design.colors.primary,
                              font=design.typeface(13,"bold"),wraplength=self.attachment_width(),justify="right")
                tags.pack(anchor="e",padx=9,pady=(0,3))
                row.skill_label=tags
                tags.bind("<MouseWheel>",self.on_wheel)
        shape = tk.Canvas(stack, width=120, height=42, bg=self.paper, highlightthickness=0)
        shape.split=split
        shape.pack(anchor="w" if split else "center")
        view = tk.Text(shape, bg=color, fg=self.ink, font=self.base_font, wrap='word', width=1, height=1,
                       highlightthickness=0, relief='flat', padx=0, pady=0, exportselection=False, spacing1=1, spacing3=2)
        style_message(view)
        view.auto_html=role=="assistant"
        render_markdown(view, text)
        view.configure(state='disabled')
        box = shape.create_window(21, 11, window=view, anchor='nw', width=80, height=22)
        for widget in (caption, stack, shape, view):
            widget.bind('<MouseWheel>', self.on_wheel)
        if entry and getattr(self,"actions",None):self.actions(stack,entry)
        if self.menu and entry:
            caption.configure(cursor="hand2")
            caption.bind("<Button-1>",lambda event:self.menu(event,entry))
            for widget in (view,caption,shape):
                widget.bind("<Button-3>",lambda event:self.menu(event,entry))
        viewport = view.get('1.0', 'end-1c')
        lines=viewport.splitlines()
        desired=700 if len(viewport)>350 or len(lines)>24 else min(700,max((self.base_font.measure(part[:145]) for part in lines),default=100)+51)
        if view.window_names():desired=max(desired,680 if any(isinstance(c,tk.Canvas) for c in view.winfo_children()) else 360)
        bubble = (shape, view, box, side, color, desired)
        self.bubbles.append(bubble)
        def refit():
            shape.measured=None
            self.fit_height(bubble)
            self.on_height()
        view.refit=refit
        view.bind('<Configure>', lambda event, bubble=bubble: self.fit_height(bubble),add='+')
        if follow:
            self.scroll_target = (row if role == 'assistant' else 'bottom') if self.auto_follow else None
        self.fit(bubble)

    def fit(self, bubble):
        shape, view, item, _, _, desired = bubble
        width = max(118, min(desired, int(max(160, self.canvas.winfo_width() - 20) * (.48 if shape.split else .78))))
        if getattr(shape,"target_width",None)==width:return
        shape.target_width=width
        shape.configure(width=width)
        shape.itemconfigure(item, width=width - 42)
        self.fit_height(bubble)

    def fit_height(self, bubble):
        shape, view, item, side, color, _ = bubble
        width = int(shape.cget('width'))
        if view.winfo_width() != width - 42:
            return
        if getattr(shape,"measured",None)==width:return
        shape.measured=width
        counted = view.count('1.0', 'end', 'update', 'ypixels')
        height = max(23, counted if isinstance(counted, int) else counted[0] if counted else 23)
        if int(shape.itemcget(item, 'height')) != height:
            shape.itemconfigure(item, height=height)
        height += 22
        if int(shape.cget('height')) != height:
            shape.configure(height=height)
        shape.delete('bubble')
        from polish import shape as rounded_shape
        rounded_shape(shape,1,1,width-1,height-1,design.BUBBLE_RADIUS,color,design.colors.border,tags="bubble")
        shape.tag_lower('bubble')
