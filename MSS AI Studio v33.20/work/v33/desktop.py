import connections
import skill_mentions
import model_data
import reasoning_levels
import training_data_cleanup
import design
import window_layout
from language import tr, preferences
import json, os, queue, threading, traceback, subprocess, uuid, time, sys, tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, font
from pathlib import Path
import app
import catalog
import hub
import math
import profile_app as profiles
import core
from windows_ime import match_composition_font
from chat_transcript import ChatTranscript
import urllib.request, webbrowser

import studio_ui as ui
import personal as tools24
import workspace
import knowledge
from knowledge import t
import maintenance
import studio26, library, guidance
from language import caption
from inline import Panel, Dialog, Messages as messagebox, askstring
VERSION = "33.20"
from activity import Activity
import mcp_jobs
RELEASE_API = "https://api.github.com/repos/red-clock1234/MSS-AI-STUDIO/releases/latest"
RELEASE_PAGE = "https://github.com/red-clock1234/MSS-AI-STUDIO/releases"

ROOT=Path(__file__).resolve().parent

class SlideSwitch(tk.Canvas):
    def __init__(self, parent, command):
        super().__init__(parent, width=46, height=24, bg=ui.WHITE, highlightthickness=0,
                         cursor="hand2", takefocus=True)
        self.bind("<Button-1>", lambda event: command())
        self.bind("<space>", lambda event: command())
        self.bind("<FocusIn>", lambda event: self.itemconfigure("outline", outline="#3e557b"))
        self.bind("<FocusOut>", lambda event: self.itemconfigure("outline", outline=""))

    def display(self, enabled):
        self.delete("all")
        color = "#198754" if enabled else "#d5d9e0"
        self.create_oval(2, 2, 22, 22, fill=color, outline=color)
        self.create_oval(24, 2, 44, 22, fill=color, outline=color)
        self.create_rectangle(12, 2, 34, 22, fill=color, outline=color)
        x = 25 if enabled else 4
        self.create_oval(x, 4, x+16, 20, fill="white", outline="")
        self.create_rectangle(0, 0, 45, 23, outline="#3e557b" if self.focus_get() == self else "", tags="outline")


class Studio:
    version = VERSION

    def __init__(self,root,profile=None,server=None,model_name=None):
        self.root=root
        self.app_opening=profile is None
        root.title(f"MSS AI Studio · v{VERSION}")
        if profile is None:root.geometry("1180x800")
        root.minsize(960,660)
        self.guide_token=None
        self.page=None
        self.loading_name=None
        self.pending_chat_model=None
        self.send_after_start=None
        self.model_send_action=False
        self.chat_intro=None
        self.chat_slide_timer=None
        self.chat_slide_pixels=0
        self.activity=Activity(self,getattr(self,"activity",None))
        root.configure(bg=ui.WHITE)
        style=ttk.Style();style.theme_use("clam")
        ui.theme(style)
        self.events=queue.Queue();self.busy=False;self.proc=server
        self.mcp_job=None
        self.chat_busy = False
        self.notice_until=0
        self.chat_cancelled = False
        self.blocks_chat = False
        self.can_cancel_task = False
        self.exit_pending = False
        self.closing=False
        self.cancel_pending = False
        self.retry_action=None
        self.task_started = 0
        self.last_status = f"{tr("준비 완료")}"
        self.find_chat=tk.StringVar()
        self.reference=None
        self.history=[];self.rows=[];self.edit=-1
        self.data_undo = []
        self.edit_row=None
        self.training_engine = "unsloth"
        self.engine_selected = False
        self.profile=profile or profiles.profiles()[0]
        root.columnconfigure(1,weight=1);root.rowconfigure(0,weight=1)
        self.expert=studio26.prefs().get("expert",False)
        self.ws=workspace.Workspace(self)
        ui.sidebar(self,root)
        shell=tk.Frame(root,bg=ui.WHITE,highlightthickness=0)
        root.studio_body=shell
        shell.bind("<Destroy>",self.stop_chat_slide,add="+")
        shell.grid(row=0,column=1,sticky="nsew");shell.columnconfigure(0,weight=1);shell.rowconfigure(1,weight=1)
        header=ttk.Frame(shell,padding=(24,14));header.grid(row=0,column=0,sticky="ew")
        from polish import Action
        self.menu_button=Action(header,"panel-left",self.ws.sidebar,diameter=30,outline=False)
        self.page_title=tk.StringVar(value=tr("채팅"))
        self.title_label=ttk.Label(header,textvariable=self.page_title,font=design.typeface(26,"bold"))
        from studio_search import open_search
        self.global_search=ttk.Button(header,text=t("검색","Search"),image=ui.polish.icon(header,"search"),
                                      compound="left",style="Quiet.TButton",command=lambda:open_search(self))
        self.global_search.pack(side="right",padx=(8,0))
        def shortcut(command):
            def run(event):
                if not root.grab_current():command()
                return "break"
            return run
        root.bind("<Control-k>",shortcut(self.global_search.invoke))
        root.bind("<Control-n>",shortcut(lambda:studio26.new_room(self)))
        root.bind("<Control-comma>",shortcut(lambda:studio26.settings(self)))
        self.title_label.pack(side="left")
        self.help_button=ttk.Button(header,text=caption("사용 안내","Guide"),command=self.command_help,style="Quiet.TButton")
        # With the sidebar open, Help is already visible beside Settings.
        root.bind("<F1>",lambda e:self.command_help() if root.grab_current() is None else None)
        self.content=ttk.Frame(shell);self.content.grid(row=1,column=0,sticky="nsew")
        self.content.columnconfigure(0,weight=1);self.content.rowconfigure(0,weight=1)
        self.chat=ttk.Frame(self.content,padding=(24,0,24,12))
        self.data=ttk.Frame(self.content,padding=(24,0,24,12))
        self.models=ttk.Frame(self.content,padding=(24,4,24,12))
        self.downloads=ttk.Frame(self.content,padding=(24,4,24,6))
        self.training_info = ttk.Frame(self.content, padding=(24,4,24,12))
        self.pages={"home":ttk.Frame(self.content),"chat":self.chat,"data":self.data,"models":self.models,"downloads":self.downloads,"training_info":self.training_info}
        self.section_keys=("profile","presets","skills","mcp","help","folders")
        for key in self.section_keys:
            self.pages[key]=ttk.Frame(self.content,padding=(24,4,24,12))
        self.previous_section="home"
        for frame in self.pages.values():
            frame.grid(row=0,column=0,sticky="nsew")
            frame.grid_remove()
        studio26.home(self)
        import profile_view
        profile_view.build(self,root)
        ui.chat_area(self,shell,header,SlideSwitch)
        self.running_model=model_name
        self.tools=ui.Tools(self)
        ui.model_area(self)
        self.dataset_path=core.DATA
        self.dataset_model=""
        self.dataset_keys=[]
        self.dataset_bar=ttk.Frame(self.data)
        ttk.Label(self.dataset_bar,text=t("데이터 모델","Dataset model")).pack(side="left",padx=(0,10))
        self.dataset_choice=ttk.Combobox(self.dataset_bar,state="readonly")
        self.dataset_choice.pack(side="left",fill="x",expand=True)
        self.dataset_choice.bind("<<ComboboxSelected>>",self.change_dataset)
        self.search=tk.StringVar()
        search_row=ttk.Frame(self.data)
        search_row.pack(fill="x",pady=(0,6))
        ttk.Label(search_row,text=caption("질문·답변 검색","Find examples"),font=(ui.FACE,11,"bold")).pack(side="left",padx=(0,12))
        self.data_count=tk.StringVar()
        ttk.Label(search_row,textvariable=self.data_count,foreground=ui.MUTED).pack(side="right",padx=8)
        search_entry=ttk.Entry(search_row,textvariable=self.search,font=self.input_font)
        search_entry.pack(side="left",fill="x",expand=True)
        match_composition_font(search_entry, self.input_font)
        self.search.trace_add("write",lambda *a:self.render())
        split=ttk.Panedwindow(self.data,orient="horizontal");split.pack(fill="both",expand=True,pady=8)
        left=ttk.Frame(split);right=ttk.Frame(split)
        split.add(left,weight=1);split.add(right,weight=1)
        selection=ttk.Frame(left)
        selection.pack(side="bottom",fill="x",pady=(7,0))
        editor=ttk.Frame(right)
        editor.pack(side="bottom",fill="x",pady=(7,0))
        list_card,list_body=ui.polish.rounded_panel(left)
        list_card.pack(fill="both",expand=True,padx=(0,6))
        self.list=tk.Listbox(list_body,width=30,bd=0,highlightthickness=0,selectbackground=ui.ACTIVE,
                             selectforeground=ui.INK,font=(ui.FACE,10),selectmode="extended",exportselection=False)
        sb=ttk.Scrollbar(list_body,command=self.list.yview)
        def sync_list(first,last):
            sb.set(first,last)
            if float(first)<=0 and float(last)>=1:sb.pack_forget()
            elif not sb.winfo_manager():sb.pack(side="right",fill="y",before=self.list)
        self.list.configure(yscrollcommand=sync_list)
        self.list.pack(fill="both",expand=True)
        self.list.bind("<<ListboxSelect>>",self.select)
        self.list.bind("<Delete>", lambda event: (self.remove(), "break")[1])
        root.bind("<Control-z>", self.undo_data)
        self.visible=[]
        self.empty_data=tk.Label(self.list,bg=ui.WHITE,fg=ui.MUTED,font=(ui.FACE,-16 if root.winfo_fpixels("10p")>17 else 10),justify="left",wraplength=242)
        self.list.configure(bg=design.colors.surface_hover,fg=ui.INK)
        self.empty_data.configure(bg=design.colors.surface_hover)
        self.list.bind("<Configure>",lambda e:self.empty_data.configure(wraplength=max(80,e.width-36)))
        ttk.Button(selection,text=tr("선택 삭제"),command=self.remove).pack(side="left",padx=(0,5))
        ttk.Button(selection,text=caption("선택 JSON 내보내기","Export selected JSON"),command=lambda:self.export("selected")).pack(side="left")
        ttk.Label(right,text=tr("질문")).pack(anchor="w")
        self.q=ttk.Entry(right,font=self.input_font);self.q.pack(fill="x")
        ttk.Label(right,text=tr("답변")).pack(anchor="w")
        answer_card,answer_body=ui.polish.rounded_panel(right)
        answer_card.pack(fill="both",expand=True,pady=(3,0))
        self.a=tk.Text(answer_body,width=22,bd=0,highlightthickness=0,bg=design.colors.surface_hover,
                       padx=5,pady=4,height=7,wrap="word",font=self.input_font)
        self.a.pack(fill="both",expand=True)
        match_composition_font(self.q, self.input_font)
        match_composition_font(self.a, self.input_font)
        self.q.bind("<Return>",lambda e:self.a.focus_set())
        self.a.bind("<Return>",self.enteradd)
        self.save_label=tk.StringVar()
        ttk.Button(editor,textvariable=self.save_label,style="Accent.TButton",command=self.add).pack(side="left",padx=(0,5))
        ttk.Button(editor,text=tr("새 항목"),command=self.reset).pack(side="left")
        ttk.Label(self.data,text=caption("전체 학습에는 검색으로 가려진 문답도 포함됩니다.","Train all includes examples hidden by your search."),
                  foreground=ui.MUTED).pack(anchor="w",before=split)

        actions = ttk.Frame(self.data)
        actions.pack(side="bottom", fill="x", pady=(4, 0), before=split)
        resources=ttk.Frame(actions)
        resources.pack(side="left",pady=(0,4))
        training=ttk.Frame(actions)
        training.pack(side="right",pady=(0,4))
        ttk.Button(resources,text=caption("학습 모델 GGUF 내보내기","Export trained GGUF"),command=self.exportmodel).pack(side="left")
        ttk.Button(resources,text=caption("학습 캐시 및 VRAM 해제","Free cache & VRAM"),command=self.drop_cache).pack(side="left",padx=4)
        ttk.Button(training,text=caption("전체 학습","Train all"),style="Accent.TButton",command=self.train).pack(side="right")
        ttk.Button(training,text=caption("선택 항목 학습","Train selected"),command=self.train_data_selection).pack(side="right",padx=4)
        def layout_actions(event):
            side_by_side=event.width>=resources.winfo_reqwidth()+training.winfo_reqwidth()+12
            if (training.pack_info().get("side")=="right")==side_by_side:return
            resources.pack_configure(side="left" if side_by_side else "top",anchor="w")
            training.pack_configure(side="right" if side_by_side else "top",anchor="e")
        actions.bind("<Configure>",layout_actions)
        exports = ttk.Frame(self.data)
        exports.pack(side="bottom", fill="x", pady=5, before=actions)
        ttk.Button(exports,text=caption("가져오기 (JSON, JSONL, CSV)","Import (JSON, JSONL, CSV)"),command=self.importdata).pack(side="left")
        ttk.Button(exports,text=tr("전체 JSON 내보내기"),command=lambda:self.export("all")).pack(side="right")
        ui.setup_area(self)
        self.download_detail = tk.StringVar()
        self.install_progress=ttk.Progressbar(self.setup_content,mode="determinate",maximum=100)
        ttk.Label(self.setup_content, textvariable=self.download_detail, wraplength=610).pack(side="bottom",anchor="w")
        self.info_tip=tk.StringVar()
        ttk.Label(self.training_info,textvariable=self.info_tip,wraplength=655,foreground=ui.MUTED).pack(anchor="w",pady=(0,10))
        self.info_model = ttk.Combobox(self.training_info,state="disabled")
        self.info_model.pack(fill="x")
        self.info_model.bind("<<ComboboxSelected>>", lambda event: self.load_training_info())
        info_card,info_body=ui.polish.rounded_panel(self.training_info)
        self.info_list = tk.Listbox(info_body,bg=design.colors.surface_hover,fg=ui.INK,bd=0,highlightthickness=0,selectbackground=ui.ACTIVE,selectforeground=ui.INK,font=(ui.FACE,10), exportselection=False)
        info_card.pack(fill="both",expand=True,pady=8)
        self.info_list.pack(fill="both",expand=True)
        self.info_actions=ttk.Frame(self.training_info)
        self.info_actions.pack(side="bottom",fill="x",before=info_card)
        self.info_link=ttk.Button(self.training_info,style="Accent.TButton")
        self.info_edit=ttk.Button(self.info_actions,text=caption("선택 기록 수정 후 학습","Edit and train"),command=self.edit_training_info)
        self.info_edit.grid(row=0,column=0,sticky="ew",padx=(0,5),pady=3)
        self.info_actions.columnconfigure((0,1),weight=1,uniform="info")
        self.ws.install(header,self.footer)
        ui.experience(self,self.expert)
        ttk.Button(exports,text=tr("데이터 검사"),command=self.ws.audit).pack(side="left",padx=5)
        ttk.Button(exports,text=caption("문서 학습","Train from files"),command=self.ws.document_menu).pack(side="left")
        ttk.Button(self.info_actions,text=caption("학습 결과 그래프","Training metrics"),command=self.ws.metrics).grid(row=0,column=1,sticky="ew",pady=3)
        ttk.Button(self.info_actions,text=caption("학습 버전과 폴더","Versions and folders"),command=self.ws.versions).grid(row=1,column=0,sticky="ew",padx=(0,5),pady=3)
        ttk.Button(self.info_actions,text=caption("문서 학습 평가","Document evaluation"),command=self.ws.evaluation).grid(row=1,column=1,sticky="ew",pady=3)
        checkbar=ttk.Frame(self.setup_content)
        checkbar.pack(fill="x",pady=5)
        ttk.Button(checkbar,text=tr("설치 파일 검사"),command=self.ws.verify).pack(side="left")
        ttk.Button(checkbar,text=tr("업데이트 확인"),command=lambda:self.check_update(True)).pack(side="left",padx=6)
        self.verification=tk.StringVar()
        ttk.Label(self.setup_content,textvariable=self.verification,wraplength=650,foreground=ui.MUTED).pack(anchor="w")
        ui.bind_scroll(self.setup_scroll)
        guidance.hints(self)
        tools24.track(self)
        self.read_model_settings()
        self.initializing=True
        self.reload();self.loadchat();self.show_page("home")
        self.initializing=False
        self.refresh_status()
        self.ws.verify(automatic=True)
        root.protocol("WM_DELETE_WINDOW",self.close)
        self.poll_timer = root.after(100, self.poll)
        self.update_check_running=False
        self.pending_release=None
        self.update_timer = root.after_idle(lambda:self.check_update(startup=True)) if self.app_opening else None

    def show_page(self, key, *, refresh=False, query=None):
        self.tools.hide()
        if hasattr(self,"skill_picker"):self.skill_picker.hide()
        previous=self.page
        changed=previous!=key
        if changed:
            if previous in self.pages:
                self.pages[previous].grid_remove()
                if previous=="mcp":
                    # Ending the service form also cancels a pending browser sign-in.
                    for child in self.pages[previous].winfo_children():child.destroy()
            self.pages[key].grid()
        self.page=key
        self.pages[key].tkraise()
        label={"home":tr("홈"),"chat":tr("채팅"),"data":tr("데이터"),"models":tr("모델"),
               "downloads":tr("설치"),"training_info":tr("학습 정보"),"profile":t("프로필","Profile"),
               "presets":t("프리셋","Presets"),"skills":t("스킬","Skills"),"mcp":t("MCP 연결","MCP connections"),
               "help":tr("도움말"),"folders":t("채팅 폴더","Chat folders")}
        self.page_title.set(label[key])
        for k,button in self.navbuttons.items():
            if isinstance(button,ui.Nav):
                button.active=k==key
                button.draw()
            else:button.display(k==key)
        for k,button in self.rail_buttons.items():button.display(k==key)
        if key in self.section_keys:
            if changed:self.previous_section=previous or "home"
            if key=="profile":
                if getattr(self,"profile_form_id",None)!=self.profile["id"]:self.refresh_profile_form()
            else:
                parent=self.pages[key]
                state=(self.profile["id"],preferences["ui"])
                if refresh or getattr(parent,"state_key",None)!=state or not parent.winfo_children() or key in ("help","folders","mcp"):
                    for child in parent.winfo_children():child.destroy()
                    parent.state_key=state
                    win=ttk.Frame(parent)
                    win.pack(fill="both",expand=True)
                    if key=="presets":studio26.choose_ai(self,manage=True,win=win)
                    if key=="skills":connections.skills(self,win=win)
                    if key=="mcp":connections.catalog_view(self,manage=True,win=win,initial_query=query)
                    if key=="help":guidance.guide(self,self.previous_section,win=win)
                    if key=="folders":studio26.folder_panel(self,win=win)
        if key == "chat":
            if self.profile.get("agent"):self.page_title.set(self.profile["agent"][:14])
            self.more_tools.pack_forget()
            self.chat_actions.pack(side="right",padx=8)
            self.prompt.focus_set()
        else:
            self.chat_actions.pack_forget()
            if key=="home" or key in self.section_keys:
                self.more_tools.pack_forget()
                if key=="home":studio26.refresh_home(self)
            else:self.more_tools.pack(side="right",padx=6)
        if key!="home":guidance.refresh(self,scan=changed and key in ("downloads","models"))
        if self.ws.web.get() and key=="chat":self.web_banner.grid()
        else:self.web_banner.grid_remove()
        self.arrange_chat()
        if key == "chat" and getattr(self, "chat_render_pending", False):
            self.messages.restore(self.history)
            self.chat_render_pending = False
        if key=="data":self.refresh_datasets()
        if key=="downloads":self.update_setup()
        if key == "models":
            library.refresh(self)
            self.refresh_model_readiness()
        if key == "training_info":
            library.refresh(self)
        if not getattr(self,"initializing",False):self.refresh_status()

    def text_editor(self, parent, title, fields, actions):
        window = Panel(parent)
        window.title(title)
        window.geometry("650x420")
        panel = ttk.Frame(window, padding=16)
        panel.pack(fill="both", expand=True)
        editors = []
        for label, value in fields:
            ttk.Label(panel, text=label).pack(anchor="w")
            entry = tk.Text(panel, height=6, wrap="word", undo=True, font=self.input_font)
            entry.pack(fill="both", expand=True, pady=(3, 9))
            entry.insert("1.0", value)
            match_composition_font(entry, self.input_font)
            editors.append(entry)
        for label, handler in actions:
            ttk.Button(panel, text=label, command=lambda fn=handler: fn(window, [entry.get("1.0", "end-1c").strip() for entry in editors])).pack(side="left", padx=(0, 6))
        editors[0].focus_set()
        return window

    def load_training_info(self):
        model = self.info_model.get()
        self.info_records = app.training_records(model) if model else []
        self.info_list.delete(0, "end")
        self.info_link.place_forget()
        for btn in self.info_actions.winfo_children():btn.configure(state="normal" if model else "disabled")
        self.info_edit.configure(state="normal" if self.info_records else "disabled")
        self.info_tip.set(t("설치한 모델을 고르면 학습에 쓴 질문과 답변을 확인할 수 있습니다.","Choose an installed model to see the examples used for training."))
        if not model:
            self.info_tip.set(t("먼저 모델을 받으세요. 학습을 마치면 이곳에서 모델별 기록을 볼 수 있습니다.","Download a model first. After training, its history appears here."))
            self.info_link.configure(text=t("모델 고르기","Browse models"),command=lambda:guidance.catalog(self))
            self.info_link.place(relx=.5,rely=.4,anchor="center")
            return
        for pair in self.info_records:
            self.info_list.insert("end", f"{tr('질문 ')}{' '.join(pair['question'].split())[:42]}{tr('  |  답변 ')}{' '.join(pair['answer'].split())[:62]}")
        if not self.info_records:
            self.info_tip.set(t("이 모델로 학습한 문답이 없습니다. 데이터에서 문답를 추가하고 학습할 수 있습니다.","No trained Q&A for this model. Add examples and start training in Data."))
            self.info_link.configure(text=t("데이터 열기","Open data"),command=lambda:self.show_page("data"))
            self.info_link.place(relx=.5,rely=.4,anchor="center")

    def edit_training_info(self):
        selected = self.info_list.curselection()
        if not selected or not self.info_records:
            return
        model = self.info_model.get()
        pair = self.info_records[selected[0]]
        def retrain(window, values):
            if all(values) and self.train([{"question": values[0], "answer": values[1]}], parent=window, fixed_model=model):
                window.destroy()
        self.text_editor(self.root, f"{tr("학습 정보 변경")}", [(f"{tr("질문")}", pair["question"]), (f"{tr("답변")}", pair["answer"])], [(f"{tr("수정한 내용으로 추가 학습")}", retrain)])

    def show_profile(self):
        self.tools.hide()
        self.show_profile_settings()

    def show_profile_settings(self):
        self.show_page("profile")

    def toggle_options(self):
        if self.options.winfo_manager():
            self.options.pack_forget()
        else:
            self.options.pack(before=self.messages,fill="x")
        self.arrange_chat()

    def chat_room_key(self):
        return self.profile["id"],self.profile.get("room_id") or ""

    def start_chat_intro(self):
        if not self.profile.get("room_id"):self.profile["room_id"]=uuid.uuid4().hex
        self.chat_intro=self.chat_room_key()
        self.fox.set_room(self.chat_intro)
        self.fox.react("tail")
        distance=self.shell.grid_bbox(0,3)[3]
        if distance and not design.reduced_motion():
            self.chat_slide_pixels=distance
            started=time.monotonic()
            self.chat_slide_timer=self.shell.after(16,self.slide_chat_input,distance,started)

    def slide_chat_input(self,distance,started):
        self.chat_slide_timer=None
        progress=min(1,(time.monotonic()-started)/.24)
        self.chat_slide_pixels=round(distance*(1-progress)**2.5)
        self.shell.rowconfigure(3,minsize=self.chat_slide_pixels)
        if progress<1:
            self.chat_slide_timer=self.shell.after(16,self.slide_chat_input,distance,started)

    def stop_chat_slide(self,event=None):
        if self.chat_slide_timer is not None:
            self.shell.after_cancel(self.chat_slide_timer)
            self.chat_slide_timer=None
        self.chat_slide_pixels=0

    def end_chat_intro(self):
        if self.chat_intro==self.chat_room_key():
            self.chat_intro=None
            self.arrange_chat()

    def arrange_chat(self):
        chatting = getattr(self, "page", "chat") == "chat"
        room=self.chat_room_key()
        room_changed=self.fox.room!=room
        self.fox.set_room(room)
        center = chatting and not self.history
        if not chatting or center or room_changed:
            self.chat_intro=None
            self.stop_chat_slide()
        self.shell.rowconfigure(1,weight=7 if center else 1,uniform="center" if center else "")
        self.shell.rowconfigure(3,weight=3 if center else 0,uniform="center" if center else "",
                                minsize=self.chat_slide_pixels)
        if not chatting:
            self.composer.grid_remove()
            return
        self.composer.grid(padx=max(28,(self.shell.winfo_width()-design.CHAT_WIDTH)//2))
        if center:
            self.arrows.pack_forget()
            self.hero_details.pack()
        else:
            self.hero_details.pack_forget()
            if not self.arrows.winfo_manager():
                self.arrows.pack(side="bottom",anchor="e",before=self.messages,pady=(5,0))
        if (center or self.chat_intro) and not self.options.winfo_manager():
            self.hero.place(relx=.5,rely=1,anchor="s",y=-8)
            self.fox.schedule()
        else:self.hero.place_forget()

    def model_send_target(self):
        return (self.profile["id"],self.profile.get("room_id"),self.model.get(),self.prompt.get())

    def run_or_choose(self):
        state=self.guide_stage
        if state=="runtime":
            self.show_page("downloads")
        elif state in ("model","select"):
            guidance.catalog(self)
        elif state=="start":
            if self.model_send_action and self.prompt.get().strip():
                self.send_after_start=self.model_send_target()
            self.start()

    def open_activity_target(self,target):
        page,key,detail=target
        if page=="chat":
            if key!=self.profile["id"]:self.switch_profile(key)
            if self.profile["id"]!=key:return
            if self.profile.get("room_id")!=detail:
                index=next((i for i,room in enumerate(self.profile.get("chat_archive",[])) if room.get("room_id")==detail),None)
                if index is None:
                    self.notify(t("원래 채팅을 찾을 수 없습니다.","The original chat is unavailable."))
                    return
                self.change_chat(index)
            self.show_page("chat")
        elif page=="models" and key in catalog.PICKS:
            self.select_catalog(key)
        elif page=="training_info":
            self.show_page(page)
            if key in self.info_model["values"]:
                self.info_model.set(key)
                self.load_training_info()
        elif page in ("models","downloads","mcp","data"):
            self.show_page(page,query=key if page=="mcp" else None)

    def open_commands(self):
        self.skill_picker.hide()
        anchor=self.plus if self.page=="chat" else self.more_tools
        self.tools.toggle(anchor)

    def command_help(self):
        self.tools.hide()
        self.show_page("help")

    def train_file(self):
        if self.busy or self.chat_busy or self.exit_pending:
            self.notify(t("작업 중입니다. 완료 후 다시 시도하세요.","Busy. Try again after this task."))
            return
        self.importdata(train=True)

    def check_update(self,manual=False,*,startup=False):
        if startup:
            self.update_timer=None
        if self.update_check_running:
            if manual:
                self.notify(t("업데이트를 확인하는 중입니다.","Checking for updates."))
            return
        self.update_check_running=True
        events=self.events
        def check():
            try:
                release=maintenance.get_release(VERSION,timeout=4 if startup else 10)
                events.put(("update_check",(release,None,manual,startup)))
            except Exception as error:
                events.put(("update_check",(None,str(error),manual,startup)))
        threading.Thread(target=check,daemon=True).start()

    def update_checked(self, release, error, manual, startup):
        self.update_check_running=False
        if self.exit_pending:
            return
        skipped=studio26.prefs().get("skipped_release")
        if release and (manual or release[0]!=skipped):
            if startup and (self.busy or self.chat_busy):
                self.pending_release=release
            else:
                self.ws.update(release)
        elif manual:
            messagebox.showinfo("MSS AI Studio",error or t("최신 버전입니다.","Up to date."),parent=self.root)
        if startup and self.root.winfo_exists() and not self.busy and not self.chat_busy:
            self.auto_start_model()

    def task(self, fn, done=None, *, label=tr("작업 중"), blocks_chat=False, cancellable=False, retry=False, destination=None):
        if self.busy or self.exit_pending or (blocks_chat and self.chat_busy):
            self.notify(t("작업 중입니다. 완료 후 다시 시도하세요.","Busy. Try again after this task."))
            return False
        self.retry_action=None
        if retry:
            self.retry_action=retry if callable(retry) else lambda:self.task(fn,done,label=label,blocks_chat=blocks_chat,cancellable=cancellable,retry=True,destination=destination)
        self.busy = True
        self.blocks_chat = blocks_chat
        self.can_cancel_task = cancellable
        app.cancel_download.clear()
        self.task_started = time.monotonic()
        app.jobs.update(status=label, percent=None, detail="")
        target=destination or ((self.page,"","") if self.page in ("models","training_info","downloads","data") else None)
        self.activity.start("task",label,target)
        self.refresh_status()
        def run():
            try: self.events.put(("done",(done,fn())))
            except app.DownloadCancelled: self.events.put(("cancelled", None))
            except Exception as error: self.events.put(("error",(str(error), traceback.format_exc())))
        threading.Thread(target=run,daemon=True).start()
        return True

    def stop_mcp(self,*,refresh=True,notify=True):
        stopped=mcp_jobs.cancel(self)
        if self.ws.mcp_run is not None and self.chat_busy:
            self.ws.stop()
            stopped=True
        if not workspace.mcp_runtime.enabled():getattr(self,"mcp_sessions",{}).clear()
        if stopped and refresh and self.page=="mcp":self.show_page("mcp",refresh=True)
        if stopped and notify:self.notify(t("MCP 작업을 중지했습니다.","MCP stopped."))
        if stopped:self.refresh_status()

    def cancel_task(self):
        if self.mcp_job is not None or self.ws.mcp_run is not None:
            self.stop_mcp()
        elif self.busy and self.can_cancel_task:
            self.ws.on_cancel()
            app.cancel_download.set()
            self.refresh_status()
        elif self.chat_busy and not self.chat_cancelled and self.proc and self.proc.poll() is None:
            self.ws.stop()
            self.refresh_status()

    def drop_cache(self):
        def release():
            app.worker.release()
            return f"{tr("학습 모델과 토큰 캐시를 해제했습니다.")}"
        self.task(release, label=tr("학습 메모리 해제 중"))

    def toggle_thinking(self):
        enabled=not self.reasoning_mode.get()
        self.profile["thinking_enabled"]=enabled
        self.reasoning_mode.set(enabled)
        self.savehistory()
        self.sync_thinking()

    def set_reasoning_level(self,level):
        self.profile["reasoning_override"]={**self.profile.get("reasoning_override",{}),"direct":level}
        self.savehistory()
        self.sync_thinking()

    def reasoning_level(self):
        overrides=self.profile.get("reasoning_override",{})
        if self.reasoning_control=="level":
            return reasoning_levels.valid(overrides.get("direct"),self.reasoning_direct)
        on=self.reasoning_mode.get()
        return reasoning_levels.valid(overrides.get("high" if on else "base"),
                                      self.reasoning_high if on else self.reasoning_base)

    def reasoning_active(self):
        if self.reasoning_control=="level":
            return self.reasoning_budget()>0
        return self.reasoning_mode.get()

    def reasoning_budget(self):
        return reasoning_levels.BUDGETS[self.reasoning_level()]

    def reasoning_duration(self):
        duration=reasoning_levels.SECONDS[self.reasoning_level()]
        if self.reasoning_control=="level":
            return duration
        key="reasoning_seconds" if self.reasoning_mode.get() else "base_seconds"
        return reasoning_levels.time_limit(studio26.prefs().get(key)) or duration

    def sync_thinking(self):
        button=self.think_switch
        slider=self.thinking_slider
        active,hidden=(slider,button) if self.reasoning_control=="level" else (button,slider)
        if not active.winfo_manager():
            focused=hidden.focus_get() is hidden
            hidden.pack_forget()
            active.pack(side="left")
            if focused:active.focus_set()
        if active is slider:
            slider.set(self.reasoning_level())
        else:
            enabled=self.reasoning_mode.get()
            button.display(enabled)
            button.accessible_name=t("추론 켜짐","Reasoning on") if enabled else t("추론 꺼짐","Reasoning off")

    def notify(self,text):
        self.notice_until=time.monotonic()+3.5
        self.notice_text=text
        self.status.set(text)

    def refresh_status(self):
        labels = []
        percent = app.jobs.get("percent") if self.busy else None
        here=self.ws.foreground()
        self.messages.waiting(here and (self.ws.comparing or self.chat_busy and not self.chat_cancelled and not self.ws.live),
                              getattr(self.ws,"compare_pair",()) if self.ws.comparing else ())
        if here and self.ws.comparing and hasattr(self.ws,"compare_states"):
            self.messages.compare_progress(self.ws.compare_states)
        if self.chat_busy and not here:labels.append(t("다른 채팅에서 답변 생성 중","Replying in another chat"))
        mcp_running=self.mcp_job is not None or (self.ws.mcp_run is not None and not self.chat_cancelled)
        if mcp_running:labels.append(t("MCP 작업 중","MCP working"))
        self.cancel_button.configure(text=t("MCP 중지","Stop MCP") if mcp_running else tr("작업 취소"))
        if mcp_running or (self.busy and self.can_cancel_task) or self.chat_busy:
            if not self.cancel_button.winfo_manager():
                self.cancel_button.pack(side="right",before=self.exit_button,padx=(6,0))
        else:
            self.cancel_button.pack_forget()
        if self.busy:
            minutes, seconds = divmod(int(time.monotonic() - self.task_started), 60)
            progress = f" · {percent}% · {t('예상 대기 시간','Estimated time remaining')} {app.eta()}" if percent is not None else ""
            labels.append(f"{app.jobs['status']}{progress}{tr(' · 경과 ')}{minutes}:{seconds:02d}")
        if self.chat_cancelled:
            labels.append(tr("채팅 답변 취소 중"))
        if self.cancel_pending:
            labels.append(tr("작업 중단 및 종료 준비 중"))
        elif self.exit_pending:
            labels.append(tr("작업 종료 후 자동으로 닫기"))
        elif self.busy and app.cancel_download.is_set():
            labels.append(tr("작업 취소 요청 중"))
        can_stop_job = self.busy and self.can_cancel_task and not app.cancel_download.is_set()
        can_stop_reply = self.chat_busy and not self.chat_cancelled and not (self.busy and self.can_cancel_task)
        self.cancel_button.configure(state="normal" if mcp_running or can_stop_job or can_stop_reply else "disabled")
        if getattr(self,"page",None):
            guidance.refresh(self)
            guidance.model_controls(self)
        status="  |  ".join(labels) if labels else ("" if self.chat_busy else guidance.idle(self))
        if time.monotonic()<self.notice_until:status=self.notice_text
        if self.status.get()!=status:self.status.set(status)
        detail=app.jobs.get("detail","") if self.busy else ""
        if self.download_detail.get()!=detail:self.download_detail.set(detail)
        if self.page=="downloads" and percent is not None:
            self.install_progress.configure(value=percent)
            if not self.install_progress.winfo_manager():self.install_progress.pack(side="bottom",fill="x",pady=(4,8))
        else:self.install_progress.pack_forget()

        self.ws.status()

    def poll(self):
        now=time.monotonic()
        if now>=getattr(self,"next_appearance_check",0):
            self.next_appearance_check=now+3
            if not (self.busy or self.chat_busy or self.exit_pending or self.root.grab_current()):
                if studio26.prefs().get("theme")=="system" and design.windows_dark()!=(design.colors==design.DARK):
                    self.poll_timer=None
                    studio26.rebuild(self)
                    return
        self.poll_timer = None
        try:
            while True:
                kind,value=self.events.get_nowait()
                comparison_finished=kind in ("done","error","cancelled") and self.ws.comparing
                if kind in ("done", "error", "cancelled"):
                    self.activity.finish("task",kind)
                    if kind!="done":self.send_after_start=None
                    self.busy = self.blocks_chat = self.can_cancel_task = False
                    self.loading_name=None
                    if self.ws.comparing:self.messages.waiting(False)
                    self.ws.comparing=False
                    if self.page=="downloads":self.update_setup()
                    if kind=="done" and self.page=="downloads":self.ws.verify(automatic=True)
                    app.cancel_download.clear()
                    self.refresh_model_readiness()
                if (comparison_finished or kind in ("chat_done","chat_error")) and self.ws.foreground():
                    self.end_chat_intro()
                if kind in ("chat_done", "chat_error"):
                    state="cancelled" if self.chat_cancelled else "error" if kind=="chat_error" or isinstance(value,dict) and value.get("mcp_recovery") else "done"
                    self.activity.finish("chat",state)
                    self.ws.clear_live()
                    self.messages.waiting(False)
                if kind in ("chat_done", "chat_error") and self.chat_cancelled:
                    self.chat_busy = self.chat_cancelled = False
                    self.last_status = t("답변 생성을 중지했습니다.","Generation stopped.")
                    if self.ws.run and self.ws.run.partial.strip():
                        run=self.ws.run
                        entry=dict(role="assistant",content=run.partial,model=run.model,rate=run.rate,
                                   char_count=[len(run.partial),run.characters],stopped=True)
                        self.ws.deliver([entry])
                    self.ws.mcp_run=None
                    self.ws.pending=None
                    self.ws.streamed=""
                    continue
                if kind=="done":
                    self.retry_action=None
                    callback,result=value
                    self.last_status = result if isinstance(result, str) else f"{tr("작업 완료")}"
                    if callback: callback(result)
                    if getattr(self,"installer",None):return
                elif kind=="error":
                    summary, trace = value
                    (ROOT/"error.log").write_text(trace,encoding="utf-8")
                    self.last_status = f"{tr("작업 오류 · 설치에서 에러 로그 보기")}"
                    if not self.exit_pending:
                        reason=maintenance.diagnose(summary)+"\n\n"+summary[-2100:]+tr("\n\n설치에서 복사 가능한 에러 로그를 확인할 수 있습니다.")
                        retry,self.retry_action=self.retry_action,None
                        if retry:
                            from inline import prompt
                            if prompt(tr("작업 오류"),reason,parent=self.root,options=[(t("실패한 단계부터 다시 시도","Retry failed step"),True),(tr("취소"),False)]):
                                retry()
                        else:
                            messagebox.showerror(tr("작업 오류"),reason,parent=self.root)
                elif kind == "cancelled":
                    self.retry_action=None
                    self.last_status = f"{tr("작업을 취소했습니다.")}"
                elif kind=="reference":
                    if not self.ws.foreground():continue
                    self.reference=value[1]
                    self.last_status=tr("학습 기록 참고")+" · "+value[0]+"  ↗"
                elif kind == "chat_done":
                    self.chat_busy = False
                    entry=value if isinstance(value,dict) else {"role":"assistant","content":value}
                    if entry.get("rate") and entry.get("model"):
                        self.ws.speed.set(f"{entry['model']} · {entry['rate']:.1f} tokens/s")
                    try:
                        self.ws.deliver([entry],save_pair=True)
                    except OSError as error:
                        self.last_status = f"{tr("채팅 또는 데이터 저장 오류")}"
                        messagebox.showerror(tr("저장 오류"), str(error), parent=self.root)
                elif kind == "chat_error":
                    self.chat_busy = False
                    (ROOT/"error.log").write_text(value,encoding="utf-8")
                    if self.ws.foreground():self.messages.append("system",value if value.startswith("한국어 답변") else maintenance.diagnose(value)+"\n"+value[:400])
                    else:self.notify(t("다른 채팅의 답변 실패 · 설치에서 오류 로그 확인","Reply failed in another chat. See Setup → Error log."))
                elif kind=="update_check":
                    self.update_checked(*value)
                else:
                    self.ws.handle(kind,value)
                if self.closing:return
                if comparison_finished or kind in ("chat_done","chat_error"):
                    self.ws.mcp_run=None
                    self.ws.pending=None
                    self.ws.streamed=""
                if kind in ("done","error","cancelled"):
                    guidance.refresh(self,scan=True)
                    if self.page=="home":guidance.recent(self)
                if kind in ("done","error","cancelled") and getattr(self.ws,"resume_model",False):
                    restore=self.ws.resume_model==self.model.get()
                    self.ws.resume_model=None
                    if restore and not self.exit_pending:
                        self.start()
        except queue.Empty: pass
        if self.pending_release and not (self.exit_pending or self.busy or self.chat_busy):
            release,self.pending_release=self.pending_release,None
            self.ws.update(release)
        if self.exit_pending and not (self.busy or self.chat_busy):
            self.finish_close()
            return
        if not self.root.winfo_exists():return
        self.start_pending_chat_model()
        self.refresh_status()
        self.poll_timer = self.root.after(100, self.poll)
    def reload(self):
        self.reload_profile_names()
        model_names = core.models()
        current_model = self.model.get() or self.last_chat_model
        if self.app_opening and getattr(self,"initializing",False) and self.startup_model in model_names:
            current_model=self.startup_model
        self.model["values"] = model_names
        self.run_button.configure(text=tr("실행") if model_names else tr("모델 찾기"),width=6 if model_names else 11)
        if not model_names:
            self.model.set("")
            self.model.pack_forget()
        else:
            self.model.current(model_names.index(current_model) if current_model in model_names else 0)
        self.refresh_model_readiness()
        studio26.change_mode(self,loading=True)
        self.refresh_datasets(reload=True)
        library.refresh(self)
        if getattr(self,"page","")=="home":studio26.refresh_home(self)
        elif getattr(self,"page",""):guidance.refresh(self,scan=True)
    def refresh_datasets(self,reload=False):
        prefs=studio26.prefs()
        model=""
        if prefs.get("data_mode")=="model":
            if not self.dataset_bar.winfo_manager():
                self.dataset_bar.pack(fill="x",pady=(0,8),before=self.dataset_bar.master.pack_slaves()[0])
            installed=list(dict.fromkeys(library.family(n) for n in library.installed()))
            installed+=library.weights_only(library.installed())
            self.dataset_keys=list(dict.fromkeys([*installed,*prefs.get("data_models",[]),*catalog.PICKS]))
            selected=library.family(self.model.get()) if self.model.get() else ""
            wanted=prefs.get("data_model") or selected
            model=wanted if wanted in self.dataset_keys else next(iter(self.dataset_keys),"")
            self.dataset_choice.configure(values=[catalog.TITLES.get(key,key) for key in self.dataset_keys])
            if model:self.dataset_choice.current(self.dataset_keys.index(model))
        else:self.dataset_bar.pack_forget()
        path=model_data.path(core.DATA,model)
        changed=path!=self.dataset_path
        self.dataset_path,self.dataset_model=path,model
        if reload or changed:
            try:self.rows=core.rows(path)
            except (OSError,ValueError) as error:
                self.rows=[]
                self.dataset_error=str(error)
            else:self.dataset_error=""
            if changed:
                self.data_undo=[]
                self.reset()
            self.visible=[]
            self.render()

    def change_dataset(self,event=None):
        chosen=self.dataset_choice.current()
        if chosen<0:return
        if self.busy:
            self.refresh_datasets()
            self.notify(t("작업이 끝난 뒤 데이터 모델을 바꾸세요.","Wait for the current task before changing datasets."))
            return
        model=self.dataset_keys[chosen]
        prefs=studio26.prefs()
        prefs["data_model"]=model
        prefs["data_models"]=list(dict.fromkeys([*prefs.get("data_models",[]),model]))
        studio26.save_prefs(prefs)
        self.refresh_datasets()

    def reload_profile_names(self):
        self.profilelist=profiles.profiles()
        self.profilebox["values"]=[t("기본 사용자","Default user") if p["name"]=="기본 프로필" else p["name"] for p in self.profilelist]
        self.sync_profile_picker()

    def sync_profile_picker(self):
        self.profilebox.current(next((i for i,p in enumerate(self.profilelist) if p["id"]==self.profile["id"]),0))
        self.chat_profile_button.configure(text=t("적용 설정","Chat scope")+" ▾")

    def chat_profiles_menu(self):
        self.reload_profile_names()
        menu=ui.polish.context_menu(self.root)
        anchor=self.chat_profile_button
        for p,label in zip(self.profilelist,self.profilebox["values"]):
            prefix="✓  " if p["id"]==self.profile["id"] else "    "
            menu.add_command(label=prefix+label,command=lambda i=p["id"]:self.switch_profile(i))
        menu.add_separator()
        menu.add_command(label=t("프로필 관리","Manage profiles"),command=lambda:self.show_page("profile"))
        menu.bind("<Unmap>",lambda event:anchor.after_idle(menu.destroy) if event.widget==menu else None)
        menu.tk_popup(anchor.winfo_rootx(),anchor.winfo_rooty()+anchor.winfo_height())

    def can_switch_chat(self):
        if self.exit_pending:
            return False
        return True

    def switch(self,event=None):
        selected=self.profilebox.current()
        if selected>=0:self.switch_profile(self.profilelist[selected]["id"])

    def switch_profile(self,profile_id):
        if profile_id==self.profile["id"]:return
        if not self.can_switch_chat():
            self.sync_profile_picker()
            return
        self.savehistory()
        available=profiles.profiles()
        selected=next((p for p in available if p["id"]==profile_id),None)
        if selected is None:
            self.reload_profile_names()
            return
        self.pending_chat_model=None
        self.profilelist=available
        self.profile=selected
        self.find_chat.set("")
        self.ws.filter.set("")
        self.sync_profile_picker()
        self.reset_chat_defaults()
        self.loadchat()
        self.refresh_profile_form()

    def newprofile(self):
        if not self.can_switch_chat():
            return
        name=askstring(t("사용자","User"),t("이름","Name"))
        if name:
            self.savehistory()
            self.profile={"id":uuid.uuid4().hex,"name":name,"messages":[]}
            self.reset_chat_defaults()
            profiles.save_profile(self.profile);self.reload();self.loadchat();self.refresh_profile_form()

    def chat_title(self, chat):
        if chat.get("title"):return str(chat["title"])[:64]
        first = next((m["content"] for m in chat["messages"] if m["role"] == "user"), chat.get("draft", ""))
        return " ".join(first.split())[:44] or f"{tr("새 채팅")}"

    def refresh_chat_picker(self):
        tools24.recent(self)

    def change_chat(self, archive_index=None, *, folder=""):
        if not self.can_switch_chat():
            self.refresh_chat_picker()
            return
        archive = self.profile.setdefault("chat_archive", [])
        self.pending_chat_model=None
        next_chat=archive.pop(archive_index) if archive_index is not None else {"messages": [],"draft":"","folder":folder}
        if archive_index is None and folder:
            next_chat["room_id"]=uuid.uuid4().hex
            self.profile["expanded_folders"]=sorted(set(self.profile.get("expanded_folders",[]))|{folder})
        draft = self.prompt.get()
        if self.history or draft.strip() or self.profile.get("title") or workspace.metadata(self.profile)!=workspace.CHAT_FIELDS:
            archive.append(dict(workspace.metadata(self.profile),messages=self.history,draft=draft,title=self.profile.get("title",""),updated=self.profile.get("updated","")))
        self.profile.update(workspace.metadata(next_chat),messages=next_chat["messages"], title=next_chat.get("title",""), updated=next_chat.get("updated",""), draft=next_chat.get("draft", ""))
        profiles.save_profile(self.profile)
        self.reset_chat_defaults()
        self.loadchat()
        self.prompt.focus_set()

    def branch_chat(self,room=None,through=None):
        import copy
        if not self.can_switch_chat():return
        self.savehistory()
        source=self.profile if room is None else room
        messages=source["messages"][:None if through is None else through+1]
        branch=copy.deepcopy(workspace.metadata(source))
        branch.update(room_id=uuid.uuid4().hex,messages=copy.deepcopy(messages),draft="",
                      title=t("브랜치 · ","Branch · ")+self.chat_title(source)[:50],
                      updated=time.strftime("%m/%d %H:%M"),pinned=False,favorite=False,
                      memory="",active_mcp="")
        self.profile.setdefault("chat_archive",[]).append(branch)
        self.change_chat(-1)
        self.find_chat.set("")
        self.show_page("chat")

    def room_menu(self,event):
        if not self.recent_indices:return
        pos=self.recent.nearest(event.y)
        rect=self.recent.bbox(pos)
        if not rect or event.y>=rect[1]+rect[3]:return
        key=self.recent_indices[pos]
        if isinstance(key,str):
            menu=ui.polish.context_menu(self.root)
            menu.add_command(label=t("폴더에서 새 채팅","New chat in folder"),command=lambda:studio26.new_room(self,folder=key))
            menu.bind("<Unmap>",lambda event:self.root.after_idle(menu.destroy) if event.widget==menu else None)
            menu.tk_popup(event.x_root,event.y_root)
            return "break"
        if not isinstance(key,int):return
        self.savehistory()
        room=self.profile["chat_archive"][-key] if key else self.profile
        def refresh():
            self.savehistory()
            self.refresh_chat_picker()
            if self.page=="home":studio26.refresh_home(self)
        def rename():
            name=askstring(tr("이름 변경"),tr("채팅 이름"),initialvalue=self.chat_title(room),parent=self.root)
            if name and name.strip():
                room["title"]=" ".join(name.split())[:64]
                refresh()
        def delete():
            if not key:return self.delete_chat()
            if self.ws.pending and self.ws.pending==(self.profile["id"],room.get("room_id")):
                self.notify(t("답변이 끝난 후 삭제하세요.","Wait for the reply before deleting."))
                return
            if messagebox.askyesno(tr("채팅방 삭제"),self.removal_summary(room),parent=self.root):
                self.profile["chat_archive"].pop(-key)
                refresh()
        menu=ui.polish.context_menu(self.root)
        menu.add_command(label=t("브랜치","Branch"),command=lambda:self.branch_chat(room))
        menu.add_command(label=tr("이름 변경"),command=rename)
        menu.add_command(label=t("폴더로 이동","Move to folder"),command=lambda:studio26.folder_panel(self,room))
        menu.add_separator()
        menu.add_command(label=tr("삭제"),command=delete)
        menu.bind("<Unmap>",lambda event:self.root.after_idle(menu.destroy) if event.widget==menu else None)
        menu.tk_popup(event.x_root,event.y_root)
        return "break"

    def removal_summary(self,room):
        msgs=room["messages"]
        title=self.chat_title(room)
        sample="\n\n".join(m["content"][:180] for m in msgs[-2:]) or room.get("draft","")[:180]
        return t(f"‘{title}’ 채팅과 메시지 {len(msgs)}개, 초안 및 이 방의 기억을 삭제할까요?",
                 f"Delete ‘{title}’, its {len(msgs)} messages, draft and memory?")+"\n\n"+sample

    def new_chat(self,*,folder=""):
        self.change_chat(folder=folder)

    def open_chat(self, event=None):
        selection = self.chat_picker.current()
        if selection > 0:
            self.change_chat(-selection)

    def delete_chat(self):
        if (self.chat_busy or self.ws.comparing) and self.ws.foreground():
            self.notify(t("답변을 중지한 뒤 이 채팅을 삭제하세요.","Stop this reply before deleting the chat."))
            return
        if not self.can_switch_chat():
            return
        draft = self.prompt.get()
        if not self.history and not draft.strip() and not self.profile.get("title") and workspace.metadata(self.profile)==workspace.CHAT_FIELDS:
            messagebox.showinfo(tr("채팅방 삭제"), tr("현재 채팅방에 삭제할 대화가 없습니다."), parent=self.root)
            return
        if not messagebox.askyesno(tr("채팅방 삭제"),self.removal_summary(dict(self.profile,messages=self.history,draft=draft)),parent=self.root):
            return
        archive = list(self.profile.get("chat_archive", []))
        next_chat = archive.pop() if archive else {"messages": [], "draft": ""}
        new_profile = dict(self.profile, **workspace.metadata(next_chat), chat_archive=archive, messages=next_chat["messages"], title=next_chat.get("title",""), updated=next_chat.get("updated",""), draft=next_chat.get("draft", ""))
        try:
            profiles.save_profile(new_profile)
        except OSError as error:
            messagebox.showerror(tr("채팅방 삭제 오류"), str(error), parent=self.root)
            return
        self.profile = new_profile
        self.reset_chat_defaults()
        self.loadchat()

    def show_reference(self):
        if self.reference and self.last_status.startswith(tr("학습 기록 참고")):
            messagebox.showinfo(tr("학습 기록 참고"),self.reference["question"]+"\n\n"+self.reference["answer"][:1600],parent=self.root)

    def loadchat(self):
        self.send_after_start=None
        self.model_send_action=False
        if getattr(self,"page","")=="home":studio26.refresh_home(self)
        if self.reference:
            self.reference=None
            self.last_status=tr("준비 완료")
        self.ws.clear_live()
        self.history = list(self.profile["messages"])
        self.refresh_auto_save_label()
        self.draft_text.set(self.profile.get("draft",""))
        self.refresh_chat_picker()
        self.messages.clear()
        self.refresh_attachments()
        self.chat_render_pending = True
        self.arrange_chat()
        if self.page == "chat":
            self.messages.restore(self.history)
            self.chat_render_pending = False
        self.ws.loaded()
        if self.chat_busy and self.ws.foreground() and self.ws.streamed:
            self.ws.stream_text(self.ws.streamed)
        if self.page:self.refresh_status()

    def read_model_settings(self):
        try:
            settings = json.loads((ROOT / "model-settings.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            settings = {}
        self.last_chat_model = settings.get("chat_model", "")
        engine = settings.get("training_engine")
        if settings.get("engine_selected_v22") and engine in ("standard", "unsloth"):
            self.engine_selected = True
            self.training_engine = engine
        self.follow_output.set(settings.get("follow_output") is not False)
        self.refresh_output_follow()
        defaults=studio26.prefs()
        self.startup_model=defaults.get("startup_model","")
        self.default_web=defaults.get("always_web") is True
        self.default_reasoning=defaults.get("always_reasoning",settings.get("reasoning_mode")) is True
        self.reasoning_base=reasoning_levels.valid(defaults.get("reasoning_base"),"low")
        self.reasoning_high=reasoning_levels.valid(defaults.get("reasoning_high"),"high")
        self.reasoning_control="level" if defaults.get("reasoning_control")=="level" else "button"
        self.reasoning_direct=reasoning_levels.valid(defaults.get("reasoning_direct"),"low")
        self.reset_chat_defaults()

    def reset_chat_defaults(self):
        self.ws.web.set(self.default_web)
        enabled=self.profile.get("thinking_enabled")
        self.reasoning_mode.set(enabled if isinstance(enabled,bool) else self.default_reasoning)
        self.sync_thinking()

    def remember_chat_model(self, event=None):
        if event:
            self.profile["chat_model"]=self.model.get()
            studio26.change_mode(self)
        self.last_chat_model = self.model.get() or self.last_chat_model
        data = {"chat_model": self.last_chat_model, "reasoning_mode": self.default_reasoning,
                "follow_output": self.follow_output.get(), "training_engine": self.training_engine, "engine_selected_v22": self.engine_selected}
        path = ROOT / "model-settings.json"
        temp = path.with_suffix(".tmp")
        try:
            temp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            temp.replace(path)
        except OSError as error:
            messagebox.showerror(tr("모델 설정 저장 오류"), str(error), parent=self.root)
        if event:self.request_chat_model_start()

    def request_chat_model_start(self):
        model=self.model.get()
        if (getattr(self,"initializing",False) or not studio26.prefs().get("auto_run_chat_model",False)
                or not model or self.mode.current()>0 or self.compare_once or self.exit_pending):
            return
        self.pending_chat_model=(self.profile["id"],self.profile.get("room_id"),model)
        self.start_pending_chat_model()

    def start_pending_chat_model(self):
        desired=self.pending_chat_model
        if not desired:return
        current=(self.profile["id"],self.profile.get("room_id"),self.model.get())
        if desired!=current or self.exit_pending or self.mode.current()>0 or self.compare_once or not studio26.prefs().get("auto_run_chat_model",False):
            self.pending_chat_model=None
            return
        if self.busy or self.chat_busy or self.page!="chat":return
        self.pending_chat_model=None
        if app.runtime_ready():self.start()
        else:self.notify(t("채팅 실행 환경을 설치한 뒤 모델을 실행할 수 있습니다.","Install the chat runtime to start this model."))

    def auto_start_model(self):
        settings=studio26.prefs()
        if self.exit_pending or self.busy or self.chat_busy or not settings.get("preload",True):
            return
        model=settings.get("startup_model")
        if model in self.model["values"]:
            self.model.set(model)
            studio26.change_mode(self,loading=True)
        if self.model.get() and app.runtime_ready():
            self.start()

    def start(self,when_ready=None):
        name=self.model.get()
        if not name: return
        if self.running_model == name and self.proc and self.proc.poll() is None:
            self.last_status = f"{name}{tr(' 실행 중')}"
            self.refresh_status()
            if when_ready:when_ready()
            return
        if self.busy or self.chat_busy or self.exit_pending:
            self.notify(t("현재 작업이 끝나면 모델을 실행할 수 있습니다.","Run the model when this task finishes."))
            return
        if not app.runtime_ready():
            messagebox.showinfo(tr("설치"),t("채팅 실행 도구가 필요합니다. 설치에서 ‘GGUF 설치’를 누른 뒤 다시 실행하세요.","Choose Install GGUF in Setup and then run the model again."),parent=self.root)
            self.show_page("downloads")
            return
        self.remember_chat_model()
        def run():
            app.worker.release()
            exe=app.runtime_dir()/"llama-server.exe"
            if not app.runtime_ready():
                raise FileNotFoundError(tr("왼쪽 아래 설치에서 GGUF 실행 환경을 다운로드하세요."))
            if self.proc and self.proc.poll() is None:
                self.proc.terminate()
                self.proc.wait(timeout=15)
            log = ROOT / "model-server.log"
            with log.open("wb") as output:
                self.proc=subprocess.Popen([str(exe),"-m",str(ROOT/"models"/name),"--host","127.0.0.1","--port","8080","-ngl",app.gpu_layers(),"-c","4096"],
                    cwd=exe.parent,stdout=output,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                deadline = time.monotonic() + 180
                while time.monotonic() < deadline:
                    app.check_cancel()
                    if self.proc.poll() is not None:
                        raise RuntimeError(tr("모델 실행 실패.\n") + app.log_tail(log, 1800))
                    try:
                        urllib.request.urlopen("http://127.0.0.1:8080/health", timeout=1).close()
                    except OSError:
                        if app.cancel_download.wait(1):
                            app.check_cancel()
                    else:
                        app.check_cancel()
                        return f"{tr('채팅 모델 실행 중 · ')}{name}"
                raise TimeoutError(tr("모델 로딩 시간 초과. 설치에서 모델 실행 로그를 확인하세요."))
            except Exception:
                if self.proc.poll() is None:
                    self.proc.terminate()
                    self.proc.wait(timeout=15)
                raise
        def ready(_):
            self.running_model = name
            self.guide_token=None
            if self.page=="models":library.refresh(self)
            if not self.exit_pending:self.flash_model_ready()
            if self.page=="chat" and not self.history and self.model.get()==name and not self.exit_pending:
                self.fox.react("nod")
            if when_ready and not self.exit_pending:when_ready()
            pending,self.send_after_start=self.send_after_start,None
            if pending and self.page=="chat" and not self.exit_pending and self.mode.current()==0 and not self.compare_once and pending==self.model_send_target():
                self.send()
        self.loading_name=name
        self.task(run, ready,
                  label=tr("채팅 모델 실행 중"), blocks_chat=True, cancellable=True,retry=lambda:self.start(when_ready))

    def send(self):
        q=self.prompt.get().strip()
        if not q or self.exit_pending:return
        commands={"/json":lambda:self.export("all"),"/model":self.exportmodel,"/train-file":self.train_file,"/import":self.importdata,"/train":self.train,"/save":self.savepair,"/help":self.command_help}
        if q in commands:
            self.prompt.delete(0,"end");commands[q]();return
        self.show_page("chat")
        if q.lower().startswith(("https://","http://")) and len(q.split())==1:
            self.ws.settings(1,url=q)
            return
        q,skills=skill_mentions.resolve(q,self.profile.get("skills",{}))
        services=connections.mention_services(self.profile,aliases=True)
        q,tags=skill_mentions.resolve(q,services)
        choices=list(dict.fromkeys(services[tag] for tag in tags))
        selected_mcp=choices[0] if choices else ""
        if len(choices)>1:
            self.notify(t("메시지마다 MCP 하나를 선택하세요.","Select one MCP per message."))
            return
        if not q:
            self.notify(t("함께 보낼 메시지를 입력하세요.","Enter a message to use the selected tool."))
            return
        if not selected_mcp and workspace.mcp_chat.notion_request(q):selected_mcp=connections.NOTION_URL
        if not selected_mcp:
            selected_mcp=workspace.mcp_chat.addressed_service(self.profile,q)
        if selected_mcp:
            if not workspace.mcp_runtime.enabled():
                self.notify(t("MCP 메뉴에서 MCP 사용을 켜 주세요.","Turn on MCP in the MCP menu."))
                return
            if self.mode.current()>0 or self.compare_once:
                self.notify(t("MCP는 일반 채팅에서 사용할 수 있습니다.","MCP is available in regular chat."))
                return
            if selected_mcp not in self.profile.get("mcp_connected",[]):
                config=self.profile.get("mcp_servers",{}).get(selected_mcp)
                if config and (config["transport"]!="streamable-http" or config.get("credential")):
                    self.show_page("mcp")
                    return
                display=connections.service_name(selected_mcp,self.profile)
                connections.quick_connect(self,selected_mcp,display)
                return
        if self.chat_busy or self.blocks_chat:
            if self.loading_name and self.loading_name==self.model.get() and self.mode.current()==0 and not self.compare_once:
                self.send_after_start=self.model_send_target()
                self.notify(t("모델 준비가 끝나면 이 메시지를 보냅니다.","This draft will send when the model is ready."))
            else:self.notify(t("작성한 내용은 유지됩니다. 작업이 끝나면 Enter로 보내세요.","Your draft is safe. Press Enter when the current job finishes."))
            return
        if self.mode.current()>0 or self.compare_once:
            studio26.submit_comparison(self,q,skills=skills)
            return
        name=self.model.get()
        if not self.proc or self.proc.poll() is not None or self.running_model!=name:
            self.model_send_action=True
            guidance.model_controls(self)
            self.notify(t("초안을 그대로 두고 위의 모델 준비 버튼을 누르세요.",
                          "Your draft is saved here. Use the model setup button above."))
            self.run_button.focus_set()
            return
        self.model_send_action=False
        self.draft_text.set("")
        first=not self.history
        if first:
            self.start_chat_intro()
            self.messages.clear()
        studio26.remember(self.profile,q)
        entry={"role":"user","content":q}
        if skills:entry["skill_names"]=skills
        if selected_mcp:
            entry.update(mcp_key=selected_mcp,mcp_name=connections.service_name(selected_mcp,self.profile))
        ui.chat_files.record(entry,self.profile)
        self.refresh_attachments()
        self.messages.append("user", q,entry=entry)
        self.profile["updated"]=time.strftime("%m/%d %H:%M")
        self.history.append(entry);self.arrange_chat()
        if first:
            self.messages.jump_top()
            def show_first():
                if self.page=="chat" and self.history and self.history[0] is entry:
                    self.messages.on_height()
                    self.messages.jump_top()
            self.messages.after_idle(show_first)
        self.refresh_chat_picker()
        self.last_status=tr("준비 완료")
        self.ws.answer()

    def savehistory(self):
        self.profile.update(messages=self.history, draft=self.prompt.get())
        profiles.save_profile(self.profile)

    def refresh_auto_save_label(self):
        state = f"{tr("켜짐")}" if self.profile.get("auto_save_data") is True else f"{tr("꺼짐")}"
        self.auto_switch.display(state == tr("켜짐"))
        self.auto_save_label.set(f"{tr('대화 데이터 자동 저장 · ')}{state}")

    def toggle_auto_save_data(self):
        updated = dict(self.profile, messages=self.history, draft=self.prompt.get(),
                       auto_save_data=self.profile.get("auto_save_data") is not True)
        try:
            profiles.save_profile(updated)
        except OSError as error:
            messagebox.showerror(tr("저장 오류"), str(error), parent=self.root)
            return
        self.profile = updated
        self.refresh_auto_save_label()

    def refresh_output_follow(self):
        enabled = self.follow_output.get()
        self.follow_switch.display(enabled)
        self.messages.set_auto_follow(enabled)
        self.follow_label.set(f"{tr("새 답변으로 자동 이동 · ")}" + (f"{tr("켜짐")}" if enabled else f"{tr("꺼짐")}"))

    def toggle_output_follow(self):
        self.follow_output.set(not self.follow_output.get())
        self.refresh_output_follow()
        self.remember_chat_model()

    def update_setup(self):
        ready=t("준비됨","Ready")
        needed=t("설치 필요","Install")
        runtime=app.runtime_ready()
        files=library.installed()
        self.setup_state[0].set(ready if runtime else needed)
        self.setup_title.set(t("채팅에 필요한 두 가지","Two things you need for chat") if not (runtime and files)
                             else t("채팅 준비를 마쳤습니다","Chat setup complete"))
        if runtime and files:self.setup_chat.pack(side="right")
        else:self.setup_chat.pack_forget()
        for i,btn in enumerate(self.setup_buttons):
            highlight=(i==0 and not runtime) or (i==1 and runtime and not files)
            btn.configure(style="Accent.TButton" if highlight else "TButton")
        weights=set(library.weights_only(files))
        for filename in files:
            family=library.family(filename)
            if not app.missing_training_model_files(model=family):
                weights.add(family)
        self.setup_state[1].set(t("대화","Chat")+f" {len(files)}  ·  "+t("학습","Train")+f" {len(weights)}")
        exe=ROOT/app.TRAINING_PYTHON
        packages=exe.parents[1]/"Lib"/"site-packages"
        complete=exe.is_file() and all((packages/module).is_dir() for module in ("torch","peft","transformers","bitsandbytes","accelerate"))
        state=("Unsloth" if (packages/"unsloth").is_dir() else t("일반 4비트","Standard 4-bit")) if complete else t("선택 설치","Optional")
        self.setup_state[2].set(state)
        self.ws.verification_summary()

    def download_runtime(self):
        if app.runtime_ready():
            self.last_status = f"{tr("GGUF 실행 환경이 이미 설치되어 있습니다.")}"
            self.refresh_status()
            return
        running_model = self.proc
        if running_model and running_model.poll() is None:
            if not messagebox.askyesno(tr("다운로드"), tr("GGUF 실행 환경을 교체하려면 실행 중인 채팅 모델을 종료해야 합니다. 계속할까요?"), parent=self.root):
                return

        def install_runtime():
            if running_model and running_model.poll() is None:
                running_model.terminate()
                running_model.wait(timeout=15)
            return app.runtime()

        self.task(install_runtime, label=tr("GGUF 실행 환경 다운로드 중"), blocks_chat=True, cancellable=True,retry=True)
    def variants(self):
        name=self.family.get()
        if not name:
            return
        def done(v):
            if name != self.family.get():
                return
            self.variantkeys=list(v.values())
            if v:
                self.choices.pack(side="bottom",before=self.table_frame,fill="x",pady=3)
            else:
                self.choices.pack_forget()
            self.choices.delete(0,"end")
            for q,key in v.items():
                size=app.VARIANT_SIZES.get(key,0)
                self.choices.insert("end",q+(f" · {size/1e9:.2f} GB" if size else ""))
        def fetch():
            result = app.variants(name)
            app.check_cancel()
            return result
        self.task(fetch, done, label=tr("모델 파일 목록 확인 중"), cancellable=True)

    def from_table(self,event=None):
        selection=self.table.selection()
        if selection and self.family.get()!=selection[0]:
            self.family.set(selection[0])
            self.change_family()

    def filter_models(self,event=None,*,target=None):
        names=catalog.filtered(self.purpose.get(),self.category.get())
        if self.brand.current()>0:
            names=tuple(name for name in names if catalog.brand(name)==self.brand.get())
        query=self.model_query.get().casefold().strip()
        if query:
            names=[n for n in names if query in (n+" "+catalog.TITLES[n]+" "+catalog.brand(n)+" "+app.MODEL_SOURCES[n][0]).casefold()]
        current=target or self.family.get()
        self.filter_count.set(tr("모델")+f" {len(names)}{tr('개')}")
        self.family["values"]=names
        self.family.set(current if current in names else next(iter(names),""))
        self.table.delete(*self.table.get_children())
        for name in names:
            _,role,size,train,*_=catalog.PICKS[name]
            if self.purpose.get() in catalog.ROLES[name]:role=self.purpose.get()
            cells=(hub.icons[role]+"  "+catalog.TITLES[name],tr(role),f"{size/1e9:.2f} GB",f"{train:.2f} GB",f"{size/1e9+train:.2f} GB")
            self.table.insert("", "end",iid=name,values=cells,image=hub.logo(self,name))
        self.change_family()

    def change_family(self, event=None):
        self.detail_scroll.yview_moveto(0)
        name=self.family.get()
        if not name:
            self.variantkeys=[]
            self.choices.delete(0,"end")
            self.choices.pack_forget()
            self.refresh_model_readiness()
            return
        if self.table.selection()!=(name,):
            self.table.selection_set(name)
            self.table.focus(name)
            self.table.see(name)
        self.variantkeys=[]
        self.choices.delete(0,"end")
        self.choices.pack_forget()
        self.refresh_model_readiness()

    def refresh_model_readiness(self):
        hub.update(self)
        family = self.family.get()
        chat=bool(family and self.catalog_file(family))
        self.get_model.configure(style="TButton" if chat else "Accent.TButton",state="normal" if family else "disabled")
        self.pick_model.configure(style="Accent.TButton" if chat else "TButton",state="normal" if family else "disabled")
        self.catalog_tip.set(t("대화만 하려면 GGUF 용량을 보세요. 전체 크기는 대화용과 학습용을 합한 값입니다.",
                               "Check GGUF for chat. Total size includes both chat and training files."))
        if not family:
            self.catalog_tip.set(t("용도와 크기를 ‘전체’로, 계열을 ‘모든 계열’로 바꿔 보세요.","Try All for purpose and size, then All families."))
            self.spec.set(t("조건에 맞는 모델이 없습니다.","No matching models."))
            self.model_readiness.set("")
            return
        ready=[]
        if chat:
            ready.append(t("채팅","Chat"))
        if not app.missing_training_model_files(model=family):
            ready.append(t("학습","Training"))
        text=t("설치됨 · ","Installed · ")+" + ".join(ready) if ready else ""
        if family in catalog.PICKS:
            band, role, size, train, score, _ = catalog.PICKS[family]
            self.spec.set(f"GGUF {size/1e9:.2f} GB  ·  {tr('학습 가중치')} {train:.2f} GB\n{tr('전체 크기')} {size/1e9+train:.2f} GB")
        if chat:
            tip=t("‘모델 사용’을 눌러 채팅을 시작하세요.","Choose Use model to chat.") if app.runtime_ready() else t("설치에서 GGUF 실행 도구를 받으세요.","Install GGUF in Setup to run it.")
        elif ready:tip=t("대화하려면 ‘대화용만’을 받으세요.","Choose Chat only to add chat.")
        else:tip=t("목록에서 모델을 선택한 뒤 ‘모델 다운로드’를 누르세요.","Select a row and choose Download model.")
        self.model_readiness.set((text+"   ·   " if text else "")+tip)

    def download(self):
        family = self.family.get()
        if not family or self.busy:
            return
        keys=[self.variantkeys[i] for i in self.choices.curselection()]
        existing=self.catalog_file(family,keys)
        need_chat=not existing or bool(keys)
        need_training=bool(app.missing_training_model_files(model=family))
        if keys:
            chat_bytes=sum(app.VARIANT_SIZES.get(k,0) for k in keys if app.VARIANTS[k][1] not in core.models())
        else:
            chat_bytes=catalog.PICKS[family][2] if family in catalog.PICKS else 0
        weights=catalog.PICKS[family][3]*1e9 if family in catalog.PICKS else 0
        panel=Panel(self.root,tr("모델 다운로드"),"570x475")
        ttk.Label(panel,text=catalog.TITLES.get(family,family),font=(ui.FACE,14,"bold"),wraplength=550).pack(anchor="w",pady=(0,5))
        ttk.Label(panel,text=t("버튼을 누르면 다운로드를 시작합니다. 용량은 새로 받을 파일의 예상 크기입니다.",
                               "Choosing an option starts the download. Sizes estimate the new files only."),
                  foreground=ui.MUTED,wraplength=540).pack(anchor="w",pady=(0,12))
        def start(chat,training):
            panel.destroy()
            completed=set()
            def acquire():
                if chat and need_chat and "chat" not in completed:
                    app.fetch_batch(keys or [family])
                    completed.add("chat")
                if training and need_training:
                    app.check_cancel()
                    app.download_training_model(family)
                return self.catalog_file_result(family,keys,existing) if chat else None
            def ready(filename):
                self.reload()
                if filename and not self.chat_busy and not self.exit_pending:
                    self.model.set(filename)
                    self.remember_chat_model()
                self.last_status=family+tr(" 모델 준비 완료")
                self.refresh_model_readiness()
            self.task(acquire,ready,label=family+tr(" 모델 다운로드 중"),cancellable=True,retry=True,
                      destination=("models",family,""))
        for label,chat,training in [(t("대화용만 · GGUF","Chat only · GGUF"),True,False),
                                    (t("학습용만","Training only"),False,True),
                                    (t("대화용 + 학습용","Chat + training"),True,True)]:
            sizes=[]
            if chat and need_chat:sizes.append(chat_bytes)
            if training and need_training:sizes.append(weights)
            if not sizes:label+=t("   ·   설치됨","   ·   Installed")
            elif all(sizes):label+="   ≈ "+library.format_size(sum(sizes))
            ttk.Button(panel,text=label,command=lambda c=chat,w=training:start(c,w),
                       style="Accent.TButton" if chat and not training and sizes else "TButton",
                       state="normal" if sizes else "disabled").pack(fill="x",pady=4)
            if chat and not training:
                description=t("처음이라면 여기서 시작하세요. 대화와 문서 검색에 사용합니다.",
                              "Start here for chat, document lookup and Q&A generation.")
            elif training and not chat:
                description=t("이미 대화용 파일이 있거나 학습만 할 때 선택하세요.",
                              "Choose this to train only or if you already have the chat file.")
            else:
                description=t("같은 모델로 대화와 학습을 모두 할 때 선택하세요.",
                              "Use the same model for both chat and training.")
            ttk.Label(panel,text=description,foreground=ui.MUTED,wraplength=535).pack(anchor="w",padx=5,pady=(0,10))
        ttk.Button(panel,text=tr("취소"),command=panel.destroy).pack(anchor="e",pady=6)

    @staticmethod
    def catalog_file_result(family,keys,existing):
        if keys:return app.VARIANTS[keys[0]][1]
        return existing or app.MODEL_SOURCES[family][1]

    def catalog_file(self, family, keys=()):
        installed = core.models()
        selected = [app.VARIANTS[key][1] for key in keys if key in app.VARIANTS]
        if selected:
            return next((file for file in selected if file in installed), None)
        default_file = app.MODEL_SOURCES[family][1]
        if default_file in installed:
            return default_file
        current_file = self.model.get()
        if current_file in installed and app.model_family(current_file) == family:
            return current_file
        return next((file for file in installed if app.model_family(file) == family), None)

    def select_catalog(self, family):
        self.model_query.set("")
        self.library_tabs.select(1)
        self.brand.current(0)
        self.category.set("전체")
        self.purpose.set("전체")
        self.filter_models(target=family)
        self.show_page("models")

    def use_catalog_model(self):
        if self.chat_busy or self.blocks_chat or self.exit_pending:
            self.notify(t("작업이 끝나면 모델을 변경할 수 있습니다.","Switch models after the current task."))
            return
        keys = [self.variantkeys[i] for i in self.choices.curselection()]
        if not self.family.get():return
        filename = self.catalog_file(self.family.get(), keys)
        if not filename:
            messagebox.showinfo(tr("모델"), tr("모델 다운로드를 눌러 선택한 모델을 준비하세요."), parent=self.root)
            return
        self.model.set(filename)
        self.remember_chat_model()
        self.show_page("chat")
        if app.runtime_ready() and not self.busy:
            self.start()
        elif not app.runtime_ready():
            self.last_status = f"{tr("모델 선택 완료 · 설치에서 GGUF 실행 환경을 준비하세요.")}"
            self.refresh_status()

    def importmodel(self):
        f=filedialog.askopenfilename(filetypes=[("GGUF","*.gguf")])
        if not f:return
        for first in catalog.PARTS:
            if Path(f).name in catalog.local_parts(first):
                copy_parts=library.copy_model(first,source_dir=Path(f).parent)
                if copy_parts:self.task(copy_parts,lambda _:self.reload(),label=tr("GGUF 모델 가져오는 중"),cancellable=True)
                return
        dest=ROOT/"models"/Path(f).name
        if dest.exists():messagebox.showinfo(tr("모델"),tr("같은 이름의 파일이 있습니다."));return
        def copy():
            dest.parent.mkdir(exist_ok=True)
            tmp = dest.with_suffix(".gguf.part")
            try:
                total = Path(f).stat().st_size
                with Path(f).open("rb") as source, tmp.open("wb") as output:
                    if source.read(4) != b"GGUF":
                        raise ValueError(tr("선택한 파일이 GGUF 형식이 아닙니다."))
                    source.seek(0)
                    app.meter(tr("GGUF 가져오기"), 0, total, reset=True)
                    while chunk := source.read(1024 * 1024):
                        app.check_cancel()
                        output.write(chunk)
                        app.meter(tr("GGUF 가져오기"), source.tell(), total)
                app.check_cancel()
                tmp.replace(dest)
            finally:
                tmp.unlink(missing_ok=True)
        self.task(copy,lambda _:self.reload(),label=tr("GGUF 모델 가져오는 중"),cancellable=True)
    def render(self):
        if not hasattr(self,"list"):return
        self.list.delete(0,"end");self.visible=[]
        for i,r in enumerate(self.rows):
            if self.search.get().lower() in (r["question"]+r["answer"]).lower():
                self.visible.append(i);self.list.insert("end",r["question"]+" | "+r["answer"][:35])
        if self.edit>=0:
            if self.edit not in self.visible or self.rows[self.edit] is not self.edit_row:
                self.reset()
            else:
                pos=self.visible.index(self.edit)
                self.list.selection_set(pos)
                self.list.see(pos)
        self.data_count.set(t(f"총 {len(self.rows)}개",f"{len(self.rows)} total") if not self.search.get() else f"{len(self.visible)} / {len(self.rows)}")
        self.save_label.set(t("수정 저장","Save changes") if self.edit>=0 else t("데이터 저장","Save pair"))
        if self.visible:self.empty_data.place_forget()
        else:
            self.empty_data.configure(text=t("검색 결과가 없습니다. 검색어를 지우거나 바꿔 보세요.","No results. Clear the search or try another word.") if self.rows else
                t("저장한 질문과 답변이 없습니다.","No saved questions and answers."))
            self.empty_data.place(relx=.5,rely=.5,anchor="center")
    def select(self,event=None):
        s=self.list.curselection()
        if s:
            self.save_label.set(t("수정 저장","Save changes"))
            self.edit=self.visible[s[0]];r=self.edit_row=self.rows[self.edit]
            self.q.delete(0,"end");self.q.insert(0,r["question"])
            self.a.delete("1.0","end");self.a.insert("1.0",r["answer"])
    def reset(self):
        self.save_label.set(t("데이터 저장","Save pair"))
        self.list.selection_clear(0,"end")
        self.edit_row=None
        self.edit=-1;self.q.delete(0,"end");self.a.delete("1.0","end")
    def jump_data(self,index):
        self.show_page("data")
        self.search.set("")
        self.list.selection_clear(0,"end")
        self.list.selection_set(index)
        self.list.activate(index)
        self.list.see(index)
        self.select()
        self.q.focus_set()

    def persist(self, rows=None, *, undoable=True):
        before = list(self.rows)
        rows = self.rows if rows is None else rows
        path=self.dataset_path
        if getattr(self,"dataset_error",""):raise OSError(self.dataset_error)
        path.parent.mkdir(parents=True,exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
                temporary = Path(file.name)
                for row in rows:
                    file.write(json.dumps(row, ensure_ascii=False) + "\n")
            temporary.replace(path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        if undoable and before != rows:
            self.data_undo.append(before)
            self.data_undo = self.data_undo[-20:]
        self.rows = rows
        self.render()

    def undo_data(self, event=None):
        if self.page != "data" or not self.data_undo:
            return
        self.persist(self.data_undo[-1], undoable=False)
        self.data_undo.pop()
        self.reset()
        self.last_status = f"{tr("데이터 변경을 되돌렸습니다.")}"
        self.refresh_status()
        return "break"
    def enteradd(self,e):
        if e.state&1:return
        self.add();return "break"
    def add(self):
        q=self.q.get().strip();a=self.a.get("1.0","end").strip()
        if not q or not a:
            (self.q if not q else self.a).focus_set()
            self.last_status=t("질문과 답변을 모두 입력한 뒤 저장하세요.","Enter both a question and an answer before saving.")
            self.refresh_status()
            return
        r={"question":q,"answer":a}
        rows = list(self.rows)
        if self.edit<0:rows.append(r)
        else:rows[self.edit]=r
        self.persist(rows);self.reset()
        self.last_status=t("문답를 저장했습니다. Ctrl+Z로 되돌릴 수 있습니다.","Example saved. Ctrl+Z to undo.")
        self.refresh_status()
    def remove(self):
        ids=[self.visible[i] for i in self.list.curselection()]
        if not ids:
            self.notify(t("삭제할 항목을 먼저 선택하세요.","Select entries to delete."))
            return
        rows=self.rows
        count=len(ids)
        win=Panel(self.root,t(f"문답 {count}개 삭제 확인",f"Review {count} entries for deletion"),"760x515")
        ttk.Label(win,text=t("질문과 답변을 확인하세요. 삭제 후 Ctrl+Z로 되돌릴 수 있습니다.","Review the questions and answers. Ctrl+Z undoes deletion."),wraplength=700).pack(anchor="w",pady=8)
        bar=ttk.Frame(win)
        bar.pack(side="bottom",fill="x",pady=8)
        preview=tk.Text(win,wrap="word",bg=ui.SIDE,fg=ui.INK,relief="flat",padx=16,pady=10,font=(ui.FACE,11))
        scroll=ttk.Scrollbar(win,command=preview.yview)
        scroll.pack(side="right",fill="y")
        preview.configure(yscrollcommand=scroll.set)
        preview.pack(fill="both",expand=True)
        preview.tag_configure("q",font=(ui.FACE,11,"bold"),spacing3=5)
        for i in ids:
            preview.insert("end",f"#{i+1}   "+rows[i]["question"]+"\n","q")
            preview.insert("end",rows[i]["answer"]+"\n\n")
        preview.configure(state="disabled")
        def confirm():
            win.destroy()
            if self.rows is not rows:
                self.notify(t("목록이 바뀌었습니다. 다시 선택하세요.","Entries changed. Select again."))
                return
            selected=set(ids)
            self.persist([r for i,r in enumerate(rows) if i not in selected])
            self.reset()
            self.notify(t(f"{count}개 삭제 · Ctrl+Z로 되돌리기",f"Deleted {count} · Ctrl+Z to undo"))
        ttk.Button(bar,text=t(f"{count}개 삭제",f"Delete {count}"),command=confirm).pack(side="right")
        ttk.Button(bar,text=tr("취소"),command=win.destroy,style="Accent.TButton").pack(side="right",padx=8)
    def export(self,mode):
        ids=[self.visible[i] for i in self.list.curselection()]
        data=self.rows if mode=="all" else [self.rows[i] for i in ids]
        f=filedialog.asksaveasfilename(initialfile="MSS-AI-Studio-"+mode+".json",defaultextension=".json")
        if f:Path(f).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    def importdata(self,train=False):
        f=filedialog.askopenfilename(title=tr("질문·답변 학습 파일 선택"),filetypes=[(tr("학습 데이터"),"*.json *.jsonl *.csv"),("JSON","*.json"),("JSON Lines","*.jsonl"),("CSV","*.csv")])
        if not f:return False
        try:
            from training_data import read_training_file
            items=read_training_file(f)
            self.ws.review(items,train=train)
            return True
        except Exception as e:
            messagebox.showerror(tr("가져오기"),str(e));return False
    def savepair(self):
        self.save_chat_pairs(self.chat_pairs(self.history[-2:]))

    def save_current_chat_as_data(self):
        try:
            count = self.save_chat_pairs(self.chat_pairs(self.history))
        except OSError as error:
            messagebox.showerror(tr("데이터 저장 오류"), str(error), parent=self.root)
            return
        messagebox.showinfo(tr("데이터 저장"), f"{tr('새 질문·답변 ')}{count}{tr('개를 저장했습니다.')}", parent=self.root)

    @staticmethod
    def chat_pairs(messages):
        return [
            {"question": question["content"], "answer": answer["content"]}
            for question, answer in zip(messages, messages[1:])
            if question["role"] == "user" and answer["role"] == "assistant"
            and question["content"].strip() and answer["content"].strip()
        ]

    def save_chat_pairs(self, pairs):
        keys = {(row["question"], row["answer"]) for row in self.rows}
        new_rows = []
        for row in pairs:
            key = (row["question"], row["answer"])
            if key not in keys:
                keys.add(key)
                new_rows.append(row)
        if new_rows:
            self.persist(self.rows + new_rows)
            self.last_status = f"{tr('대화에서 질문·답변 ')}{len(new_rows)}{tr('개를 데이터에 저장했습니다.')}"
            self.refresh_status()
        return len(new_rows)

    def choose_chat_training(self):
        pairs = self.chat_pairs(self.history)
        if not pairs:
            messagebox.showinfo(tr("대화 선택 학습"), t("이 채팅에 학습할 문답이 없습니다.","No exchanges to train on."), parent=self.root)
            return

        dialog = Panel(self.root)
        dialog.title(tr("대화 선택 학습"))
        dialog.geometry("760x480")
        panel = ttk.Frame(dialog, padding=16)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text=tr("학습할 대화를 클릭하세요. 여러 대화를 선택할 수 있습니다.")).pack(anchor="w")
        chat_card,chat_body=ui.polish.rounded_panel(panel)
        chat_card.configure(height=152)
        chat_list=tk.Listbox(chat_body,selectmode="multiple",exportselection=False,height=7,
                            bd=0,highlightthickness=0,bg=design.colors.surface_hover,font=self.input_font)
        chat_card.pack(fill="x",pady=(8,10))
        chat_list.pack(fill="both",expand=True)
        for index, pair in enumerate(pairs, 1):
            summary = " ".join(pair["question"].split())
            answer = " ".join(pair["answer"].split())
            chat_list.insert("end", f"{index}{tr('. 질문 ')}{summary[:35]}{tr('  |  답변 ')}{answer[:60]}")

        preview = tk.Text(panel, height=6, wrap="word", state="disabled", font=self.input_font)
        preview.pack(fill="both", expand=True)
        controls = ttk.Frame(panel)
        controls.pack(fill="x", pady=(10, 0))

        def start_selected():
            selection = [pairs[i] for i in chat_list.curselection()]
            if self.train(selection, parent=dialog):
                dialog.destroy()

        start_button = ttk.Button(controls, text=tr("선택한 대화 학습"), state="disabled", command=start_selected)
        start_button.pack(side="right")
        ttk.Button(controls, text=tr("닫기"), command=dialog.destroy).pack(side="right", padx=6)

        def update_preview(event):
            indices = chat_list.curselection()
            start_button.configure(state="normal" if indices else "disabled", text=f"{tr('선택한 대화 ')}{len(indices)}{tr('개 학습')}" if indices else tr("선택한 대화 학습"))
            preview.configure(state="normal")
            preview.delete("1.0", "end")
            if indices:
                active = chat_list.index("active")
                pair = pairs[active if active in indices else indices[-1]]
                preview.insert("end", f"{tr('질문\n')}{pair['question']}{tr('\n\n답변\n')}{pair['answer']}")
            preview.configure(state="disabled")

        chat_list.bind("<<ListboxSelect>>", update_preview)
        dialog.bind("<Escape>", lambda event: dialog.destroy())
        dialog.grab_set()
        chat_list.focus_set()

    def train_data_selection(self):
        self.train([self.rows[self.visible[i]] for i in self.list.curselection()])

    def active_catalog_model(self, parent):
        family = library.family(self.model.get()) if self.model.get() in library.installed() else None
        if family is None:
            messagebox.showinfo(tr("모델 선택"), tr("모델 탭에서 모델을 다운로드한 뒤 모델 사용을 누르세요."), parent=parent)
            if parent is not self.root:
                parent.destroy()
            self.show_page("models")
        return family

    def choose_training_model(self, parent, row_count, *, running_chat, fixed_model=None):

        files=library.installed()
        installed={library.family(filename):filename for filename in files}
        if self.model.get() in files:
            installed[library.family(self.model.get())]=self.model.get()
        for family in library.weights_only(files):
            installed[family]=None
        preferred=library.family(self.model.get()) if self.model.get() else None
        ordered=sorted(installed,key=lambda family:family!=preferred)
        if fixed_model:
            ordered=[fixed_model] if fixed_model in installed else []
        if not ordered:
            messagebox.showinfo(tr("모델"),t("모델 → 다운로드에서 학습용 파일을 먼저 받으세요.","Download training weights under Models first."),parent=parent)
            self.show_page("models")
            self.library_tabs.select(1)
            return None
        missing={family:bool(app.missing_training_model_files(model=family)) for family in ordered}
        document_kind=getattr(self,"document_kind",None)
        if document_kind:
            recommended=["Qwen3.5-9B","K2-Horizon-7B","gemma-4-12b-it","Qwen3-1.7B","Qwen3-4B-Instruct-2507","Qwen3-0.6B","Qwen3-8B"]
            ordered.sort(key=lambda family:(missing[family],recommended.index(family) if family in recommended else len(recommended)))
        engines = {"standard": tr("일반 4비트 QLoRA"), "unsloth": tr("Unsloth 4비트 가속")}
        prior_engine = self.training_engine

        class ModelChoice(Dialog):
            def body(self, master):
                caption=t("문서 구간","Passages") if document_kind=="raw" else t("질문·답변","Examples")
                ttk.Label(master,text=caption+f"  {row_count}  ·  "+t("학습할 모델 선택","Choose training model")).pack(anchor="w",pady=(0,8))
                if document_kind:
                    ttk.Label(master,text=t("추천 · ","Suggested · ")+ordered[0]+"   "+t("준비된 가중치와 소형 모델 우선","Ready weights and smaller models first"),wraplength=540).pack(anchor="w",pady=4)
                self.picker = ttk.Combobox(master, state="readonly", width=59, values=[
                    f"{installed[family] or family} · {f"{t('학습 가중치 필요','Needs training weights')}" if missing[family] else f"{tr('모델 파일 준비됨')}"}" for family in ordered
                ])
                self.picker.pack(fill="x")
                self.picker.current(0)
                ttk.Label(master,text=t("학습 방식  ·  처음에는 선택된 값을 사용하세요.","Training method  ·  Start with the current selection.")).pack(anchor="w",pady=(14,0))
                self.engine_picker = ttk.Combobox(master, state="readonly", values=list(engines.values()))
                self.engine_picker.set(engines[prior_engine])
                self.engine_picker.pack(fill="x", pady=(9, 0))
                self.engine_picker.bind("<<ComboboxSelected>>", self.describe)
                self.detail = ttk.Label(master, wraplength=500)
                self.detail.pack(anchor="w", pady=(10, 2))
                self.picker.bind("<<ComboboxSelected>>", self.describe)
                self.describe()
                return self.picker

            def describe(self, event=None):
                family = ordered[self.picker.current()]
                engine=self.selected_engine()
                _, packages=app.training_environment_requirements(family,engine)
                external=bool(packages and app.TRAINING_PYTHON.is_absolute())
                local=missing[family] and family.startswith("local-")
                lines=[]
                if missing[family]:
                    if local:
                        lines.append(t("필요: 학습용 원본 폴더 연결","Required: link the original weights folder."))
                    else:
                        size=f" ≈ {catalog.PICKS[family][3]:.2f} GB" if family in catalog.PICKS else ""
                        lines.append(t("다운로드 필요: 학습 가중치","Download required: training weights")+size)
                else:
                    lines.append(t("학습 파일 준비 완료","Training files ready"))
                if packages:
                    lines.append(t("추가 설치 필요: ","Installation required: ")+", ".join(packages))
                    if external:
                        lines.append(t("설치 → 3번의 ‘기존 환경 찾기’에서 학습 환경을 확인하세요.",
                                       "Check the training folder in Setup → Find existing files on step 3."))
                else:
                    lines.append(t("학습 환경 파일 확인 완료","Training environment files found"))
                if running_chat:lines.append(t("학습 중에는 채팅이 중단됩니다.","Chat pauses during training."))
                self.detail.configure(text="\n".join(lines))
                action=(t("원본 폴더 연결","Link weights") if local else
                        t("다운로드 후 학습","Download and train") if packages or missing[family] else tr("학습 시작"))
                self.train_button.configure(text=action,state="disabled" if external else "normal")
                self.external=external

            def buttonbox(self):
                row = ttk.Frame(self, padding=(8, 4, 8, 8))
                row.pack(side="bottom",fill="x")
                self.train_button=ttk.Button(row, text=tr("학습 시작"), style="Accent.TButton",command=self.ok)
                self.train_button.pack(side="right")
                ttk.Button(row, text=tr("취소"), command=self.cancel).pack(side="right", padx=6)
                self.bind("<Return>", self.ok)
                self.bind("<Escape>", self.cancel)

            def selected_engine(self):
                return next(key for key, label in engines.items() if label == self.engine_picker.get())

            def ok(self,event=None):
                if not self.external:
                    super().ok(event)

            def apply(self):
                self.result = ordered[self.picker.current()], self.selected_engine()

        result=ModelChoice(parent, title=tr("추가 학습 모델 선택")).result
        if result and result[0].startswith("local-") and missing[result[0]]:
            if not library.link(installed[result[0]]):
                return None
        if result:
            self.training_filename=installed[result[0]]
        return result

    def train(self, selection=None, *, parent=None, fixed_model=None):
        parent = parent or self.root
        if self.busy or self.chat_busy or self.exit_pending:
            messagebox.showinfo(tr("작업 중"), tr("현재 작업이 끝난 뒤 다시 시도하세요."), parent=parent)
            return False
        rows = list(self.rows if selection is None else selection)
        training_dataset=self.dataset_path
        if not rows:
            message = f"{tr("저장된 학습 데이터가 없습니다.")}" if selection is None else f"{tr("학습할 항목을 선택하세요.")}"
            messagebox.showinfo(tr("학습"), message, parent=parent)
            return False
        issues=knowledge.audit([row for row in rows if "text" not in row])
        if issues and not messagebox.askyesno(tr("데이터 검사"),"\n".join(issues[:8])+t("\n계속 학습할까요?","\nContinue training?"),parent=parent):
            return False
        if not fixed_model and self.dataset_model and (selection is None or training_data_cleanup.selected_saved(self.rows,rows)):
            fixed_model=self.dataset_model
        running_model = self.proc
        document_kind="raw" if "text" in rows[0] else "qa" if rows[0].get("document_qa") else None
        self.document_kind=document_kind
        selection = self.choose_training_model(parent, len(rows),
                                           running_chat=bool(running_model and running_model.poll() is None),
                                           fixed_model=fixed_model)
        self.document_kind=None
        if not selection:
            return False
        model, engine = selection
        cleanup=()
        if not document_kind:
            candidates=training_data_cleanup.selected_saved(self.rows,rows)
            if candidates:
                if studio26.prefs().get("auto_remove_training_data",False):
                    cleanup=candidates
                else:
                    from inline import prompt
                    remove=prompt(t("학습 후 데이터","Data after training"),
                                  t(f"학습 성공 후 저장된 문답 {len(candidates)}개를 어떻게 할까요?",
                                    f"What should happen to the {len(candidates)} saved examples after successful training?"),
                                  parent=parent,options=[(t("보관하고 학습","Keep and train"),False),
                                                        (t("삭제하고 학습","Remove after training"),True)])
                    if remove is None:return False
                    if remove:cleanup=candidates
        self.engine_selected = True
        self.training_engine = engine
        self.remember_chat_model()

        def release_gpu():
            if running_model and running_model.poll() is None:
                running_model.terminate()
                running_model.wait(timeout=15)

        def train_model():
            accelerated = engine == "unsloth"
            vision, packages = app.training_environment_requirements(model,engine)
            if packages:
                app.trainenv(vision=vision, accelerated=accelerated)
            app.check_cancel()
            if app.missing_training_model_files(model=model):
                jobs_label = f"{model}{tr('의 필요한 파일 준비 중')}"
                app.jobs.update(status=jobs_label, detail="", percent=None)
                app.download_training_model(model)
            app.check_cancel()
            try:
                return app.train(rows, before_training=release_gpu, model=model, engine=engine)
            except RuntimeError as error:
                reason=str(error).lower()
                if not accelerated or not any(token in reason for token in
                    ("not supported","unsupported","not implemented","notimplementederror","unrecognized","architecture","unsloth does not")):
                    raise
                app.check_cancel()
                app.jobs.update(status=tr("일반 4비트 QLoRA"),percent=None)
                return app.train(rows,model=model,engine="standard")

        def trained_model(_):
            self.reload()
            if cleanup:
                remaining,removed=training_data_cleanup.remove_saved(core.rows(training_dataset),cleanup)
                if removed:
                    try:
                        # Dataset switching is disabled during training; verify before applying deletion.
                        if training_dataset==self.dataset_path:self.persist(remaining)
                        else:raise OSError(t("데이터 세트가 바뀌었습니다.","Dataset changed."))
                    except OSError:
                        self.notify(t("학습은 완료됐으나 데이터를 삭제하지 못했습니다.","Training finished, but the data could not be removed."))
                    else:self.notify(t(f"학습 완료 · 문답 {removed}개 삭제 (Ctrl+Z로 복원)",
                                       f"Training complete · {removed} removed (Ctrl+Z to undo)"))
            if self.page == "training_info": self.load_training_info()
            if document_kind and not self.exit_pending:
                self.show_page("training_info")
                if model in self.info_model["values"]:self.info_model.set(model)
                self.load_training_info()
                self.ws.evaluation()
            filename = getattr(self,"training_filename",None) or self.catalog_file(model)
            if filename and filename in core.models() and not self.exit_pending:
                self.model.set(filename)
                self.remember_chat_model()

        return self.task(train_model, trained_model, label=f"{model}{tr(' 추가 학습 준비 중')}",
                         blocks_chat=True, cancellable=True,destination=("training_info",model,""))

    def exportmodel(self):
        model = self.active_catalog_model(self.root)
        if not model:
            return
        adapter = app.training_adapter(model)
        if not (adapter / "adapter_config.json").is_file():
            messagebox.showinfo(tr("내보내기"), f"{model}{tr('의 추가 학습을 먼저 완료하세요.')}", parent=self.root)
            return
        if app.missing_training_model_files(model=model):
            messagebox.showinfo(tr("내보내기"), tr("모델 탭에서 현재 모델의 다운로드를 완료하세요."), parent=self.root)
            if model in app.MODELS:self.select_catalog(model)
            else:self.show_page("models")
            return
        if not (ROOT / app.TRAINING_PYTHON).is_file():
            messagebox.showinfo(tr("내보내기"), tr("설치에서 4비트 학습 환경을 준비하세요."), parent=self.root)
            self.show_page("downloads")
            return
        quant=askstring(tr("GGUF 크기"),tr("q4_k_m (추천), q8_0, f16 중 선택"),initialvalue="q4_k_m")
        if quant is None:return
        quant=quant.strip().lower()
        if quant not in ("q4_k_m","q8_0","f16"):
            messagebox.showerror(tr("크기"),tr("지원하는 크기를 선택하세요."));return
        folder=filedialog.askdirectory(title=tr("GGUF 저장 위치 선택"))
        if not folder:return
        dest=Path(folder)/(f"MSS-AI-Studio-{model}-{quant}-"+uuid.uuid4().hex[:8])
        if not messagebox.askyesno(tr("내보내기"),tr("모델 변환에 인터넷과 추가 디스크 공간이 필요할 수 있습니다. 진행할까요?")):return
        def convert():
            app.worker.release()
            log = ROOT / "gguf-export.log"
            log.write_text("", encoding="utf-8")
            with tempfile.TemporaryDirectory(dir=dest.parent, prefix="mss-export-") as directory:
                stage = Path(directory) / "model"
                app.run_logged([str(ROOT / app.TRAINING_PYTHON), str(ROOT / "export_gguf.py"), str(stage), quant,
                                "--adapter", str(adapter), "--base", str(app.training_base(model))], log, cancellable=True)
                app.check_cancel()
                stage.replace(dest)
            return dest
        self.task(convert,lambda path: None if self.exit_pending else messagebox.showinfo(tr("내보내기 완료"),tr("저장 위치\n")+str(path)),
                  label=tr("GGUF 모델 변환 중"), blocks_chat=True, cancellable=True)
    def exportprofile(self):
        f=filedialog.asksaveasfilename(initialfile="MSS-AI-Studio-profile.json",defaultextension=".json")
        if f:
            self.savehistory()
            Path(f).write_text(json.dumps(self.profile,ensure_ascii=False,indent=2),encoding="utf-8")
    def importprofile(self):
        if not self.can_switch_chat():
            return
        f=filedialog.askopenfilename(filetypes=[("JSON","*.json")])
        if not f:return
        try:
            p=json.loads(Path(f).read_text(encoding="utf-8-sig"))
            def valid_chat(chat):
                messages = chat.get("messages")
                return (isinstance(chat.get("draft", ""), str) and isinstance(messages, list)
                        and all(isinstance(m, dict) and m.get("role") in ("user", "assistant")
                                and isinstance(m.get("content"), str) for m in messages))

            archive = p.get("chat_archive", [])
            if (not isinstance(p.get("name"), str) or not valid_chat(p) or not isinstance(archive, list)
                    or not all(isinstance(chat, dict) and valid_chat(chat) for chat in archive)):
                raise ValueError(t("사용자 데이터 형식 오류","Invalid user data"))
            self.savehistory()
            for item in archive:
                fields = workspace.import_settings(item)
                for key in workspace.CHAT_FIELDS:
                    item.pop(key,None)
                item.update(workspace.metadata(fields))
            p = {**workspace.import_settings(p),"id": uuid.uuid4().hex, "name": p["name"], "messages": p["messages"],
                 "draft": p.get("draft", ""), "chat_archive": archive,"title":str(p.get("title",""))[:64],"updated":str(p.get("updated",""))[:11],
                 "auto_save_data": p.get("auto_save_data") is True,
                 "personal_settings": p.get("personal_settings", "") if isinstance(p.get("personal_settings", ""), str) else ""}
            profiles.merge_memory(p)
            profiles.save_profile(p);self.profile=p;self.reload();self.loadchat();self.refresh_profile_form()
        except Exception as e:messagebox.showerror(t("프로필","Profile"),str(e))
    def logs(self, name="error.log"):
        labels = {"error.log": f"{tr("에러 로그")}", "training-install.log": f"{tr("설치 로그")}", "training.log": f"{tr("학습 로그")}",
                  "model-server.log": tr("모델 실행 로그"), "gguf-export.log": tr("GGUF 내보내기 로그")}
        window = Panel(self.root)
        window.title(tr("MSS AI Studio · 로그 보기"))
        window.geometry("850x520")
        panel = ttk.Frame(window, padding=14)
        panel.pack(fill="both", expand=True)
        toolbar = ttk.Frame(panel)
        toolbar.pack(fill="x", pady=(0, 8))
        picker = ttk.Combobox(toolbar, values=list(labels.values()), state="readonly")
        picker.current(list(labels).index(name))
        picker.pack(side="left")
        scroll = ttk.Scrollbar(panel)
        scroll.pack(side="right", fill="y")
        view = tk.Text(panel, wrap="word", yscrollcommand=scroll.set, exportselection=False, font=(design.code,10), relief="flat", padx=12,pady=12)
        view.pack(fill="both", expand=True)
        scroll.configure(command=view.yview)
        copied = ttk.Label(toolbar)
        copied.pack(side="right", padx=6)

        def reload_log(event=None):
            path = ROOT / list(labels)[picker.current()]
            try:
                content = app.log_tail(path, 250_000) or f"{tr("저장된 로그가 없습니다.")}"
                if path.is_file() and path.stat().st_size > 250_000:
                    content = tr("최근 로그 250 KB를 표시합니다.\n\n") + content
            except OSError as error:
                content = str(error)
            view.configure(state="normal")
            view.delete("1.0", "end")
            view.insert("1.0", content)
            view.configure(state="disabled")
            view.see("end")
            copied.configure(text="")

        def copy_log():
            window.clipboard_clear()
            window.clipboard_append(view.get("1.0", "end-1c"))
            copied.configure(text=tr("복사됨"))

        picker.bind("<<ComboboxSelected>>", reload_log)
        ttk.Button(toolbar, text=tr("새로고침"), command=reload_log).pack(side="left", padx=6)
        ttk.Button(toolbar, text=tr("전체 복사"), command=copy_log).pack(side="left")
        reload_log()

    def close(self):
        if self.closing:return
        mcp_reply=self.ws.mcp_run is not None
        self.stop_mcp(refresh=False,notify=False)
        if mcp_reply and not self.busy:
            self.finish_close()
            return
        if self.cancel_pending:
            return
        if self.exit_pending:
            self.exit_pending = False
            self.exit_button.configure(text=tr("저장 후 종료"))
            self.refresh_status()
            return
        try:
            self.savehistory()
        except OSError as error:
            messagebox.showerror(tr("저장 오류"), str(error), parent=self.root)
            return
        if self.busy or self.chat_busy:
            if self.busy and self.can_cancel_task:
                choice = messagebox.askyesnocancel(
                    f"{tr("저장 후 종료")}",
                    f"{tr("채팅과 작성 중인 글을 저장했습니다. 진행 중인 작업을 취소할까요?\n\n")}"
                    f"{tr("예: 작업을 중단한 뒤 종료\n아니요: 작업이 끝나면 종료\n취소: 앱 계속 사용")}",
                    parent=self.root,
                )
                if choice is None:
                    return
                if choice and self.busy and self.can_cancel_task:
                    self.cancel_pending = True
                    self.ws.on_cancel()
                    app.cancel_download.set()
            if not (self.busy or self.chat_busy):
                self.finish_close()
                return
            self.exit_pending = True
            self.exit_button.configure(text=tr("작업 정리 중") if self.cancel_pending else tr("종료 예약 취소"),
                                       state="disabled" if self.cancel_pending else "normal")
            self.refresh_status()
            return
        self.finish_close()

    def finish_close(self, installer=None):
        self.stop_mcp(refresh=False,notify=False)
        try:
            self.savehistory()
        except OSError as error:
            self.exit_pending = self.cancel_pending = False
            self.exit_button.configure(text=tr("저장 후 종료"), state="normal")
            messagebox.showerror(tr("저장 오류"), str(error), parent=self.root)
            return
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
        app.worker.release()
        if self.poll_timer is not None:
            self.root.after_cancel(self.poll_timer)
        if self.update_timer is not None:
            self.root.after_cancel(self.update_timer)
        self.installer = installer
        self.closing=True
        self.root.destroy()


def main():
    window_layout.prepare_dpi()
    root = tk.Tk()
    if sys.platform != "win32":
        Studio(root)
        root.mainloop()
        return
    import msvcrt
    with (ROOT / ".desktop.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            from tkinter import messagebox as startup_message
            root.withdraw()
            startup_message.showinfo("MSS AI Studio", tr("이미 실행 중입니다. 열린 MSS AI Studio 창에서 작업 상태를 확인하세요."), parent=root)
            root.destroy()
            return
        studio=Studio(root)
        root.mainloop()
    if getattr(studio,"restart",False):
        subprocess.Popen([sys.executable,str(ROOT/"desktop.py")],cwd=ROOT)
    elif getattr(studio, "installer", None):
        try:
            subprocess.Popen([str(studio.installer)], cwd=ROOT,
                             env=dict(os.environ, MSSAI_UPDATE_DIR=str(ROOT)))
        except OSError as error:
            from tkinter import messagebox as startup_message
            startup_message.showerror("MSS AI Studio", t("설치기를 열 수 없습니다.", "Unable to open Setup.")
                                      + f"\n{studio.installer}\n\n{error}")


if __name__=="__main__":
    main()
