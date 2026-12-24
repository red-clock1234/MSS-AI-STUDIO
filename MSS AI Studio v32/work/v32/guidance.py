"""Presentation only. All links delegate to existing Studio commands."""
import tkinter as tk
from tkinter import ttk
from language import tr, preferences
from knowledge import t
import app, library, studio26, studio_ui as ui
from inline import Panel

def accent():
    return "#086853" if ui.WHITE=="#ffffff" else "#8ce6c8"

def catalog(s):
    s.show_page("models")
    s.library_tabs.select(1)

def heading(s):
    return {
        "runtime": t("먼저 채팅을 준비해 볼까요?","Set up your first chat"),
        "model": t("답변을 만들 AI를 고르세요","Choose a model for your replies"),
        "select": t("설치한 모델을 선택하세요","Choose an installed model"),
        "start": t("모델을 실행하면 대화할 수 있어요","Start your model to chat"),
        "ready": t("무엇을 도와드릴까요?","How can I help?"),
        "loading": t("모델을 불러오고 있어요","Loading your model")
    }[s.guide_stage]

def description(s):
    return {
        "runtime": t("설치에서 ‘GGUF 설치’를 누르세요. 이 도구가 내 컴퓨터에서 AI를 실행합니다.",
                     "In Setup, choose Install GGUF to run AI on your PC."),
        "model": t("처음이라면 작은 모델부터 써 보세요. 예를 들어 Qwen3-1.7B에서 ‘대화용만’을 선택하세요.",
                   "Try a small model such as Qwen3-1.7B. Choose Chat only for your first download."),
        "select": t("설치된 모델에서 대화용 파일을 선택하고 ‘모델 사용’을 누르세요.",
                    "Select a chat file under Installed and choose Use model."),
        "start": t("채팅 상단에서 모델을 확인하고 ‘실행’을 누르세요. 처음에는 조금 걸릴 수 있어요.",
                   "Check the model at the top of Chat and choose Run. The first start can take a little time."),
        "ready": t("아래에서 주제를 고르고 예시를 눌러 보세요. 보내기 전에 고칠 수 있어요.",
                   "Choose a topic and try an example below. Edit it before sending."),
        "loading": t("아래에 진행 상황이 표시됩니다. 기다리는 동안 질문을 입력해 두세요.",
                     "See progress below. You can draft your message while you wait.")
    }[s.guide_stage]

def next_step(s):
    state=s.guide_stage
    if state=="runtime":return tr("설치"),lambda:s.show_page("downloads")
    if state=="model":return t("모델 고르기","Browse models"),lambda:catalog(s)
    if state=="select":return tr("설치된 모델"),lambda:(s.show_page("models"),s.library_tabs.select(0))
    return t("채팅 열기","Open chat"),lambda:s.show_page("chat")

def refresh(s,scan=False):
    """Do not rescan disks in the 100 ms status loop."""
    if scan:
        s.chat_files=library.installed()
        s.has_runtime=bool(app.runtime_ready())
    selected=s.model.get()
    running=bool(s.proc and s.proc.poll() is None and s.running_model==selected and selected)
    if running:stage="ready"
    elif not s.has_runtime:stage="runtime"
    elif not s.chat_files:stage="model"
    elif selected not in s.chat_files:stage="select"
    elif s.busy and getattr(s,"loading_name",None)==selected:stage="loading"
    else:stage="start"
    token=(stage,selected,preferences["ui"],s.mode.current(),s.compare_once,len(s.chat_files),s.ws.web.get())
    if getattr(s,"guide_token",None)==token:return
    s.guide_stage,s.guide_token=stage,token
    comparison=s.mode.current()==1 or s.compare_once
    title,body=heading(s),description(s)
    s.chat_link.pack_forget()
    if comparison and s.has_runtime:
        title=t("한 질문에 두 답변을 비교해 보세요","Compare two answers")
        if len(s.chat_files)<2:
            body=t("대화용 모델이 두 개 필요합니다. 일반 채팅은 하나로 시작할 수 있어요.",
                   "Comparison needs two chat models. A regular chat only needs one.")
            s.chat_link.configure(text=t("모델 고르기","Browse models"),command=lambda:catalog(s))
            s.chat_link.pack(pady=(6,0))
        else:
            body=t("위에서 두 모델을 고르고 질문을 한 번 보내세요. 차례로 답변을 만듭니다.",
                   "Choose two models above and ask once. They reply one after the other.")
    elif stage in ("runtime","model","select"):
        label,go=next_step(s)
        s.chat_link.configure(text=label+"  →",command=go)
        s.chat_link.pack(pady=(7,0))
    s.chat_head.set(title)
    s.welcome.set(body)
    s.run_button.configure(style="Accent.TButton" if stage in ("model","start") else "Quiet.TButton")
    s.web_notice.set(t("웹 검색 켜짐 · 질문이 Bing으로 전송됩니다.","Web search is on · Questions go to Bing.") if s.ws.web.get() else "")
    if s.ws.web.get() and s.page=="chat":s.web_banner.grid()
    else:s.web_banner.grid_remove()
    if s.page=="home":paint_home(s)

def idle(s):
    if s.last_status!=tr("준비 완료"):return s.last_status
    if s.page in ("models","downloads","home","chat"):
        return {"runtime":t("채팅 준비  ·  설치에서 GGUF 설치","Chat setup  ·  Install GGUF under Setup"),
                "model":t("채팅 준비  ·  대화용 모델 받기","Chat setup  ·  Download a chat model"),
                "select":t("채팅 준비  ·  모델 선택","Chat setup  ·  Select a model"),
                "start":t("채팅 준비  ·  모델 실행","Chat setup  ·  Run your model"),
                "ready":t("채팅 가능","Ready to chat")}.get(s.guide_stage,s.last_status)
    return s.last_status

def home(s):
    container=ttk.Frame(s.pages["home"])
    container.place(relx=.5,rely=.48,anchor="center",relwidth=.91,relheight=.96)
    container.rowconfigure(3,weight=1)
    container.columnconfigure(0,weight=1)
    s.home_status=tk.StringVar()
    s.banner=tk.Canvas(container,highlightthickness=0,bg=ui.WHITE,height=191)
    s.banner.grid(row=0,column=0,sticky="ew")
    s.banner.bind("<Configure>",lambda e:paint_home(s) if hasattr(s,"guide_stage") else None)
    style=ttk.Style(s.root)
    style.configure("Home.Accent.TButton",background="#193933" if ui.WHITE!="#ffffff" else "#e3f6ee")
    s.home_link=ttk.Button(s.banner,style="Home.Accent.TButton")
    s.home_link.place(x=23,y=132)
    s.home_example=ttk.Button(s.banner,command=lambda:s.select_catalog("Qwen3-1.7B"))
    s.tiles=ttk.Frame(container)
    s.tiles.grid(row=1,column=0,sticky="ew",pady=(14,17))
    shortcuts=[
        ("\ue710","새 채팅",("빈 대화 열기","Start fresh"),lambda:studio26.new_room(s)),
        ("\ue8fd","모델 비교",("두 AI의 답변 비교","Compare replies"),lambda:studio26.new_room(s,1)),
        ("\ue8a5","문서",("원문 또는 문답 학습","Train from text or Q&A"),s.ws.document_menu)]
    for i,(icon,title,subtitle,fn) in enumerate(shortcuts):
        s.tiles.columnconfigure(i,weight=1,uniform="tile")
        tile=tk.Canvas(s.tiles,height=88,width=1,highlightthickness=0,cursor="hand2",bg=ui.WHITE,takefocus=True)
        tile.grid(row=0,column=i,sticky="ew",padx=(0 if i==0 else 5,0 if i==2 else 5))
        tile.data=(icon,title,subtitle)
        tile.over=False
        tile.bind("<Configure>",lambda e:paint_tile(e.widget))
        tile.bind("<Enter>",lambda e:paint_tile(e.widget,True))
        tile.bind("<Leave>",lambda e:paint_tile(e.widget,False))
        for ev in ("<FocusIn>","<FocusOut>"):tile.bind(ev,lambda e:paint_tile(e.widget))
        for ev in ("<Button-1>","<space>","<Return>"):tile.bind(ev,lambda e,go=fn:go())
    line=ttk.Frame(container)
    line.grid(row=2,column=0,sticky="ew",pady=(0,6))
    ttk.Label(line,text=tr("최근 채팅"),font=(ui.FACE,12,"bold")).pack(side="left")
    ttk.Label(line,textvariable=s.home_status,foreground=ui.MUTED).pack(side="right")
    s.home_recent=ttk.Frame(container)
    s.home_recent.grid(row=3,column=0,sticky="nsew")

def paint_tile(tile,over=None):
    if over is not None:tile.over=over
    icon,title,subtitle=tile.data
    lit=tile.over or tile.focus_get()==tile
    w=tile.winfo_width()
    tile.delete("all")
    ui.rounded(tile,1,1,w-1,87,16,ui.ACTIVE if lit else ui.SIDE,accent() if lit else ui.BORDER)
    tile.create_text(25,28,text=icon,font=(ui.SYMBOL,14),fill=accent())
    tile.create_text(45,28,text=tr(title),font=(ui.FACE,11,"bold"),fill=ui.INK,anchor="w")
    tile.create_text(16,59,text=t(*subtitle),font=(ui.FACE,-16 if tile.winfo_fpixels("10p")>17 else 10),fill=ui.MUTED,anchor="w")

def paint_home(s):
    if not hasattr(s,"guide_stage"):return
    c=s.banner
    w=c.winfo_width()
    if w<100:return
    c.delete("all")
    night=ui.WHITE!="#ffffff"
    fill="#193933" if night else "#e3f6ee"
    quiet="#bfdbd0" if night else "#395d53"
    ui.rounded(c,1,1,w-1,190,23,fill)
    # Two overlapping speech bubbles drawn at the current panel width.
    x=w-96
    if w>615:
        c.create_oval(x-62,26,x+62,150,fill="#265348" if night else "#cdf0e1",outline="")
        ui.rounded(c,x-17,80,x+48,126,15,ui.MINT)
        c.create_polygon(x+21,120,x+39,138,x+39,120,fill=ui.MINT)
        ui.rounded(c,x-50,52,x+24,104,16,"white")
        c.create_polygon(x-41,98,x-41,117,x-23,98,fill="white")
        for k in (-29,-13,3):c.create_oval(x+k-4,74,x+k+4,82,fill=ui.MINT,outline="")
        for a,b,r in [(37,42,9),(-56,128,6)]:
            c.create_polygon(x+a,b-r,x+a+3,b-3,x+a+r,b,x+a+3,b+3,x+a,b+r,x+a-3,b+3,x+a-r,b,x+a-3,b-3,fill=accent())
    ready=s.guide_stage=="ready"
    small=t("내 컴퓨터에서 실행 중","RUNNING ON THIS PC")
    if not ready:
        flags=(s.has_runtime,bool(s.chat_files),False)
        small="   →   ".join(("✓ " if ok else str(i+1)+"  ")+name for i,(ok,name) in enumerate(zip(flags,
            (t("실행 도구","Runtime"),t("대화용 모델","Chat model"),tr("실행")))))
    c.create_text(24,24,text=small,font=(ui.FACE,10,"bold"),fill=accent(),anchor="w")
    c.create_text(23,57,text=heading(s),font=(ui.FACE,16 if w<770 else 18,"bold"),fill=ui.INK,anchor="w")
    text=(s.model.get() if ready else description(s))
    if ready and len(text)>46:text=text[:42]+"…"
    c.create_text(24,80,text=text,font=(ui.FACE,-16 if c.winfo_fpixels("10p")>17 else 10),fill=quiet,width=w-(191 if w>615 else 50),anchor="nw")
    label,go=next_step(s)
    s.home_link.configure(text=label+"  →",command=go)
    if s.guide_stage=="model" and "Qwen3-1.7B" in app.catalog.PICKS:
        s.home_example.configure(text=t("Qwen3-1.7B 보기","View Qwen3-1.7B"))
        s.home_example.place(x=36+s.home_link.winfo_reqwidth(),y=132)
    else:s.home_example.place_forget()
    for tile in s.tiles.winfo_children():paint_tile(tile)

def recent(s):
    for child in s.home_recent.winfo_children():child.destroy()
    profile_name=s.profile["name"]
    if profile_name=="기본 프로필":profile_name=tr(profile_name)
    s.home_status.set(profile_name[:16]+"   ·   "+t(f"대화용 모델 {len(s.chat_files)}개",f"Chat models  {len(s.chat_files)}"))
    def visit(index):
        if index:s.change_chat(-index)
        s.show_page("chat")
    chats=[s.profile,*reversed(s.profile.get("chat_archive",[]))]
    items=[(i,m) for i,m in enumerate(chats) if m["messages"] or m.get("draft") or m.get("title")][:3]
    if not items:
        ttk.Label(s.home_recent,text=t("첫 메시지를 보내면 여기에서 대화를 이어갈 수 있어요.",
                                      "Send a message to see your conversations here."),foreground=ui.MUTED).pack(anchor="w",pady=(6,9))
        ttk.Button(s.home_recent,text=t("처음 사용자 안내   →","Getting started   →"),command=lambda:guide(s,"home")).pack(anchor="w")
    for index,item in items:
        ttk.Button(s.home_recent,text=s.chat_title(item)[:38],style="Recent.TButton",command=lambda i=index:visit(i)).pack(fill="x",pady=2)


def guide(s,topic):
    """Task-based help in the existing window. Reading a guide never changes settings."""
    win=Panel(s.root,t("사용 안내","Guide"),"886x558")
    menu=ttk.Frame(win,padding=(0,0,15,0))
    menu.pack(side="left",fill="y")
    page=ttk.Frame(win)
    page.pack(side="left",fill="both",expand=True)
    title=ttk.Label(page,font=(ui.FACE,16,"bold"))
    title.pack(anchor="w",pady=(0,12))
    bottom=ttk.Frame(page,padding=(0,10))
    bottom.pack(fill="x",side="bottom")
    link=ttk.Button(bottom,style="Accent.TButton")
    link.pack(side="left")
    ttk.Button(bottom,text=t("닫기","Close"),command=win.destroy).pack(side="right")
    body=tk.Text(page,relief="flat",bg=ui.SIDE,fg=ui.INK,wrap="word",font=(ui.FACE,11),
                 padx=20,pady=12,width=10,height=6,spacing2=4,spacing3=9,highlightthickness=0)
    scroll=ttk.Scrollbar(page,command=body.yview)
    scroll.pack(side="right",fill="y")
    body.configure(yscrollcommand=scroll.set)
    body.pack(fill="both",expand=True)
    body.tag_configure("h",font=(ui.FACE,11,"bold"),foreground=accent(),spacing1=7,spacing3=4)
    topics={}
    buttons={}
    def add(key,name,heading,action,lines):
        topics[key]=(heading,action,lines)
        button=ttk.Button(menu,text=name,width=17,command=lambda:show(key))
        button.pack(fill="x",pady=3)
        buttons[key]=button
    def visit(key):
        return lambda:s.show_page(key)
    def show(key):
        for k,b in buttons.items():b.configure(style="Accent.TButton" if key==k else "TButton")
        heading,(label,go),lines=topics[key]
        title.configure(text=heading)
        body.configure(state="normal")
        body.delete("1.0","end")
        for sub,copy in lines:
            body.insert("end",sub+"\n","h")
            body.insert("end",copy+"\n")
        body.configure(state="disabled")
        body.yview_moveto(0)
        link.configure(text=label+"   →",command=lambda:(win.destroy(),go()))
    chat=(t("채팅 열기","Open chat"),visit("chat"))
    data=(t("데이터 열기","Open data"),visit("data"))
    add("home",t("처음 시작","First steps"),t("첫 질문까지 세 단계","Three steps to your first reply"),next_step(s),[
        (t("1   채팅 도구 설치","1   Install the chat tool"),
         t("설치에서 ‘GGUF 설치’를 누르세요. 이 도구가 모델을 실행합니다. 대화만 하려면 학습 환경은 건너뛰세요.",
           "Choose Install GGUF in Setup. This tool runs the model on your PC. You can skip training packages for chat.")),
        (t("2   AI 모델 받기","2   Get an AI model"),
         t("모델 → 다운로드에서 한 줄을 고르고 ‘모델 다운로드’ → ‘대화용만’을 누르세요. 처음에는 Qwen3-1.7B(약 1.11 GB)처럼 작은 파일로 실행을 확인해 보세요.",
           "Open Models → Downloads. Select a row, then Download model → Chat only. Try a small file such as Qwen3-1.7B (about 1.11 GB) first.")),
        (t("3   첫 질문 보내기","3   Ask a question"),
         t("‘모델 사용’을 누르고 실행이 끝나면 질문을 입력한 뒤 Enter를 누르세요. 이미 채팅 화면에 있다면 상단의 ‘실행’을 쓰세요.",
           "Choose Use model and wait until it is ready. Type your question and press Enter. In Chat, you can also choose Run at the top.")),
        (t("어떻게 물어보면 좋을까요?","What should I ask?"),
         t("상황과 원하는 답변 형식을 함께 적어 보세요. “비 오는 날 초등학생 두 명과 집에서 할 수 있는 놀이 세 가지를 준비물과 함께 알려 줘.”",
           'Give context and ask for a specific format. “Suggest three indoor games for two children on a rainy day. List supplies for each.”'))])
    add("models",tr("모델"),t("어떤 파일을 받아야 하나요?","Which files should I choose?"),
        (t("다운로드 목록","Browse models"),lambda:catalog(s)),[
        (t("대화용만 · GGUF","Chat only · GGUF"),t("대화, 모델 비교, 문서 검색, 문답 생성에 씁니다. ‘크기’ 옆에서 GGUF를 고르면 대화용 용량으로만 비교합니다.",
            "For chat, comparison, document lookup and Q&A generation. Select GGUF in the size filter to compare just the chat files.")),
        (t("학습용만 · 가중치","Training only · weights"),t("내 예시로 모델을 더 학습할 때 씁니다. 이 파일만으로는 채팅할 수 없습니다. 둘 다 하려면 ‘대화용 + 학습용’을 고르세요.",
            "For training on your examples. Weights alone do not run in Chat. Choose Chat + training to do both.")),
        (t("크기와 메모리","Size and memory"),t("전체 크기는 두 파일의 예상 디스크 용량입니다. 실행 중 메모리는 별도로 필요합니다. 여유가 적으면 작은 GGUF부터 사용하세요.",
            "Total size estimates disk space for both downloads. Running the model also needs memory. Start with a small GGUF if space is limited.")),
        (t("이미 가진 파일","Existing files"),t("‘GGUF 가져오기’로 내 파일을 복사합니다. 추가 학습에 원본이 필요하면 설치된 모델에서 ‘원본 연결’을 누르세요.",
            "Import GGUF copies your file. To train an imported model, use Link weights under Installed if the original files are required."))])
    add("chat",tr("채팅"),t("원하는 답변을 얻는 방법","Getting useful replies"),chat,[
        (t("일반 채팅과 비교","Chat and comparison"),t("대화 중 상단에서 모델 비교를 선택하면 같은 질문에 두 모델이 차례로 답합니다. 이번 질문만 비교하려면 ＋ 도구 → 한 번만 비교를 쓰세요.",
            "Choose Compare at the top to ask two models in turn. For one question, use Tools → Compare once.")),
        (t("추론과 웹 검색","Reasoning and web search"),t("추론은 지원 모델이 답을 더 오래 검토하도록 합니다. 웹 검색을 켜면 질문이 Bing으로 전송됩니다. 설정에서 두 기능의 기본값을 바꿀 수 있어요.",
            "Reasoning lets compatible models spend more time on a question. Web search sends questions to Bing. Set defaults for both in Settings.")),
        (t("답변 아래 버튼","Under a reply"),t("버튼 위에 마우스를 올리면 이름이 보입니다. ↻는 다시 생성, ＋는 답변 수정 후 학습, ☆는 장기 기억에 추가입니다. ‘형식’에서 복사할 형식을 고르세요.",
            "Hover for each label. ↻ regenerates, ＋ opens correction and training, and ☆ saves a memory. Format offers several copy formats.")),
        (tr("대화 설정"),t("채팅 폴더를 만들고 현재 대화를 옮기거나 이름을 바꿀 수 있습니다. 대화 데이터 자동 저장을 켜면 질문과 답변을 데이터에 추가합니다. 학습은 따로 시작합니다. 새 답변으로 자동 이동을 끄면 읽던 위치를 유지합니다.",
            "Create folders, move or rename the current chat. Auto-save adds Q&A to Data. Training is a separate step. Turn off automatic scrolling to keep your reading position."))])
    add("documents",t("문서 활용","Documents"),t("문서를 찾을까요, 학습할까요?","Look up a document or train?"),
        (t("문서 검색 설정","Document lookup"),lambda:s.ws.settings(1,doc_mode="rag")),[
        (t("자료에서 답만 찾기","Ask about a file"),t("＋ 도구 → 문서 검색 기반 답변에서 파일이나 URL을 추가하고 ‘저장 및 적용’을 누르세요. 같은 채팅에서 “문서에 나온 신청 마감일과 준비물을 알려 줘”라고 물어보세요. 학습 없이 쓸 수 있습니다.",
            'Use Tools → Document retrieval, add a file or URL and select Save & apply. In that chat, ask “What is the deadline and what do I need?” No training is needed.')),
        (t("문서 직접 학습","Train on original text"),t("원문에서 다음에 올 말을 예측하며 문체와 표현을 연습합니다. 내용을 정확히 외운다고 보장할 수 없습니다. 학습용 파일이 필요합니다.",
            "The model practices predicting the next words in the text. This can teach style but does not guarantee recall. Training weights are required.")),
        (t("AI 질문·답변 생성 학습","Generate and train on Q&A"),t("채팅 모델이 질문과 모범 답안을 만들고 원문과 대조합니다. 근거와 답을 직접 확인하고 맞는 항목만 선택해 저장하거나 학습하세요.",
            "A chat model writes and checks examples. Review the evidence and keep only correct pairs. Save them or train with them."))])
    add("data",tr("데이터"),t("질문과 모범 답변 만들기","Write good examples"),data,[
        (t("한 항목에는 한 가지 주제","One idea per example"),t("질문에 ‘우리 도서관은 언제 쉬나요?’, 답변에 ‘매주 월요일에 쉽니다.’처럼 적고 저장하세요. 나중에 왼쪽에서 선택하면 고칠 수 있습니다.",
            'Try “When is our library closed?” with “It closes every Monday.” Save the pair. Select it on the left to edit.')),
        (t("많은 예시를 넣을 때","Import several examples"),t("가져오기에서 JSON, JSONL, CSV를 선택하세요. 문서나 채팅에서도 만들 수 있습니다. ‘데이터 검사’로 빈 답변과 중복을 살펴보세요.",
            "Import JSON, JSONL or CSV, or use a document or chat. Check data flags empty or duplicate examples.")),
        (t("저장과 학습","Saving and training"),t("저장하면 예시가 데이터 목록에 남습니다. 선택한 항목만 학습하거나 ‘전체 학습’으로 전체 목록을 학습할 수 있습니다. 검색으로 감춘 항목도 전체에 포함됩니다.",
            "Saving adds an example to the list. Train selected uses only your selection. Train all includes all saved examples, even those hidden by a search."))])
    add("training_info",t("학습과 버전","Training"),t("학습 전후에 확인할 것","Before and after training"),data,[
        (t("시작 전","Before you start"),t("학습용 파일과 NVIDIA 그래픽 카드가 필요합니다. Unsloth는 4비트 학습을 가속하는 도구입니다. 학습을 시작하면 누락된 파일을 받을 수 있으며 채팅 모델은 중지됩니다.",
            "Training needs weights and an NVIDIA GPU. Unsloth speeds up 4-bit training. Starting may download missing files and stops the chat model.")),
        (t("학습 정보","Training info"),t("모델을 고르면 학습한 질문과 답을 확인할 수 있습니다. 학습 버전과 폴더에서 버전을 복제한 뒤 새 학습을 시도하세요. 폴더를 바꾸면 두 위치의 변경 사항은 서로 동기화되지 않습니다.",
            "Choose your model to see training history. Duplicate a version before experimenting. If you switch folders, later changes are not synchronized between them.")),
        (t("채팅에서 쓰려면","Use trained weights in chat"),t("학습한 모델을 선택하고 데이터에서 ‘학습 모델 GGUF 내보내기’를 누르세요. 변환한 파일을 모델에서 가져와 실행하세요. 평가에 쓴 문장 외에 새 질문으로도 확인하세요.",
            "Select the matching model. Export the trained GGUF from Data, import it in Models and run it. Test on new questions too.")),
        (t("메모리 다시 쓰기","Reuse memory"),t("학습 모델은 마지막 학습 후 최대 5분간 재사용합니다. 채팅 모델 실행 시 해제되며 데이터에서 캐시와 VRAM을 직접 해제할 수도 있습니다.",
            "The training model is reused for up to five minutes. Starting a chat model releases it. You can also release the cache and VRAM under Data."))])
    add("personal",t("맞춤 설정","Personalize"),t("어디에서 바꿀 수 있나요?","Where can I change this?"),
        (tr("설정"),lambda:studio26.settings(s)),[
        (t("설정 · 앱 전체","Settings · app"),t("언어, 글자 크기, 다크 모드, 웹 검색과 추론의 기본값을 바꿉니다. 화면 언어와 AI가 답하는 언어는 따로 고를 수 있습니다.",
            "Choose text sizes, dark mode, search and reasoning defaults. Display language and reply language are independent.")),
        (t("프로필 · 답변 설정","Profile · replies"),t("오른쪽 위 프로필에서 맞춤 요청과 기억, 답변 길이, 생성 설정을 바꾸세요. 문서와 웹페이지, 상단 고정, 즐겨찾기는 현재 채팅에만 적용됩니다.",
            "Use Profile at the top right for memory, response length and generation. Documents, web pages, pin and favorite apply to this chat only.")),
        (t("나만의 AI","My AI"),t("자주 쓰는 모델과 역할을 이름으로 저장합니다. 예를 들어 ‘영어 선생님’에게 ‘문장을 고치고 이유를 한 줄로 설명해 줘’라고 적으세요.",
            'Save a model and role together. For an English tutor, try “Correct each sentence and give one short reason.”')),
        (tr("프로필"),t("사용자별로 대화와 설정을 정리합니다. 같은 PC에서 접근을 막는 보안 기능은 없습니다.",
            "Organize conversations and preferences by user. Profiles do not restrict access on the same computer."))])
    add("terms",t("용어 풀이","Glossary"),t("낯선 용어 한눈에 보기","AI terms in plain language"),(tr("모델"),visit("models")),[
        ("LLM  ·  "+t("언어 모델","Language model"),t("많은 글을 학습해 문맥에 맞는 말을 이어 쓰는 AI입니다. 자연스럽게 말해도 사실과 다를 수 있습니다.",
            "An AI that learned from text and predicts what comes next. Fluent answers can contain mistakes.")),
        ("GB  ·  VRAM",t("GB는 파일과 메모리의 크기 단위입니다. VRAM은 그래픽 카드의 작업 공간으로 긴 대화와 큰 모델에 더 많이 필요합니다.",
            "GB measures storage or memory. VRAM is working space on the graphics card. Longer chats and larger models need more of it.")),
        (t("토큰 · tok/s · KV","Tokens · tok/s · KV"),t("토큰은 AI가 글을 나눈 조각입니다. tok/s는 초당 처리하는 조각 수입니다. KV 캐시는 앞서 읽은 내용을 재사용하기 위한 메모리입니다.",
            "A token is a piece of text. Tokens per second measure speed. The KV cache stores information about earlier text for reuse.")),
        (t("양자화 · 4비트","Quantization · 4-bit"),t("숫자를 더 적은 공간에 저장해 메모리 사용을 줄입니다. 답변 품질에 영향을 줄 수 있습니다. 처음에는 모델의 기본 형식으로 충분합니다.",
            "Using fewer bits saves memory and can affect quality. Start with the default file format.")),
        (t("추가 학습 · 어댑터","Fine-tuning · adapter"),t("예시로 기존 모델을 더 연습시킵니다. 어댑터는 바뀐 부분을 담는 작은 파일로 원래 모델과 함께 씁니다.",
            "Fine-tuning uses examples to adjust a model. An adapter stores changes and works with the original model."))])
    add("downloads",t("설치와 오류","Setup & errors"),t("막혔을 때 확인할 곳","Troubleshooting"),(tr("설치"),visit("downloads")),[
        (t("처음 설치하기","First installation"),t("대화에는 GGUF 실행 도구와 대화용 모델 하나가 필요합니다. 이전에 받은 도구는 ‘기존 환경 연결’로 연결하세요. 모델은 ‘GGUF 가져오기’를 사용하세요.",
            "For chat, get the GGUF runtime and one chat model. Link existing folders for tools or import a GGUF for a model you already have.")),
        (t("메시지가 전송되지 않아요","Cannot send a message"),t("채팅 상단에서 대화용 모델을 고르고 실행하세요. 실행이 끝나야 메시지를 보낼 수 있습니다. 학습용 파일만 있으면 대화용 파일도 받으세요.",
            "Select a chat model and choose Run. Wait for it to finish loading. If you only have training files, get the chat file too.")),
        (t("메모리가 부족해요","Not enough memory"),t("데이터에서 학습 캐시 및 VRAM을 해제하고 더 작은 모델로 시도하세요. 큰 파일을 받기 전에 디스크 여유 공간도 확인하세요.",
            "Release the training cache and VRAM in Data and try a smaller model. Check disk space before downloading large files.")),
        (t("다운로드나 설치가 실패해요","Installation failed"),t("설치 → 설치 파일 검사로 누락된 파일을 확인하세요. 설치 로그와 오류 로그에서 원인을 확인하거나 복사할 수 있습니다. 공유 전 개인 정보는 지워 주세요.",
            "Use Setup → Verify installation. Open the install or error log to read or copy details. Remove personal information before sharing."))])
    add("keys",t("단축키와 명령","Shortcuts"),t("키보드로 빠르게 사용하기","Keyboard reference"),chat,[
        (t("화면 이동","Navigation"),t("F1   현재 화면 안내\nCtrl+B   사이드바 접기 또는 열기\nCtrl+F   채팅 목록 검색\nCtrl+Shift+F   대화 안에서 검색",
            "F1   Help for this screen\nCtrl+B   Toggle sidebar\nCtrl+F   Search conversations\nCtrl+Shift+F   Find in chat")),
        (t("채팅과 데이터","Chat and data"),t("Enter   보내기 또는 답변 저장\nEsc   답변 생성 중지\nShift+Enter   데이터 답변 줄 바꿈\nDelete   선택한 데이터 삭제\nCtrl+Z   데이터 변경 되돌리기",
            "Enter   Send or save an answer\nEsc   Stop generation\nShift+Enter   New line in a data answer\nDelete   Delete selected data\nCtrl+Z   Undo a data change")),
        (t("채팅 입력창에 명령어만 입력하고 Enter","Type a command alone in Chat and press Enter"),
         t("/json   전체 데이터 내보내기\n/model   학습한 모델 내보내기\n/train-file   파일로 학습\n/import   데이터 가져오기\n/train   저장된 데이터 학습\n/save   마지막 대화 저장\n/help   사용 안내",
           "/json   Export all data\n/model   Export trained model\n/train-file   Train from a file\n/import   Import data\n/train   Train on saved data\n/save   Save last exchange\n/help   Guide"))])
    key=topic if topic in topics else "home"
    show(key)
    buttons[key].focus_set()
    win.layer.bind("<Escape>",lambda e:win.destroy())
    for widget in (*buttons.values(),body,*bottom.winfo_children()):
        widget.bind("<Escape>",lambda e:(win.destroy(),"break")[1])


def explain(widget,ko,en):
    """One short hint beside a focused control, never a separate window."""
    root=widget.winfo_toplevel()
    timer=None
    tip=None
    def hide(event=None):
        nonlocal timer,tip
        if getattr(root,"dismiss_tip",None)==hide:root.dismiss_tip=None
        if timer:
            root.after_cancel(timer)
            timer=None
        if tip:
            if tip.winfo_exists():tip.destroy()
            tip=None
    def draw():
        nonlocal timer,tip
        timer=None
        if not widget.winfo_exists() or not widget.winfo_ismapped() or root.grab_current():return
        other=getattr(root,"dismiss_tip",None)
        if other:other()
        root.dismiss_tip=hide
        tip=tk.Label(root,text=t(ko,en),bg=ui.INK,fg=ui.WHITE,wraplength=335,justify="left",
                     padx=11,pady=7,font=(ui.FACE,10))
        tip.update_idletasks()
        if not tip or not tip.winfo_exists():return
        x=widget.winfo_rootx()-root.winfo_rootx()
        y=widget.winfo_rooty()-root.winfo_rooty()
        top=y-tip.winfo_reqheight()-7
        tip.place(x=max(5,min(x,root.winfo_width()-tip.winfo_reqwidth()-5)),
                  y=top if top>5 else y+widget.winfo_height()+7)
        tip.lift()
    def schedule(event):
        nonlocal timer
        hide()
        timer=root.after(650,draw)
    for event in ("<Enter>","<FocusIn>"):widget.bind(event,schedule,add="+")
    for event in ("<Leave>","<FocusOut>","<Unmap>","<ButtonPress>","<KeyPress>","<Destroy>"):
        widget.bind(event,hide,add="+")


def hints(s):
    for widget,ko,en in [
        (s.navbuttons["data"],"질문·답변을 저장하고 검토합니다. 학습은 직접 시작할 때만 진행됩니다.",
         "Save and review examples. Training starts only when you choose it."),
        (s.navbuttons["models"],"AI 파일을 받거나, 이미 가진 대화용 파일을 가져옵니다.",
         "Download a model or import your own GGUF."),
        (s.navbuttons["training_info"],"모델별 학습 기록, 평가와 버전을 확인합니다.",
         "Review examples, evaluations and versions for each model."),
        (s.navbuttons["downloads"],"대화에는 실행 도구와 모델이 필요합니다. 학습 도구는 선택 사항입니다.",
         "Chat needs the runtime and a model. Training tools are optional."),
        (s.profile_button,"프로필을 전환하거나 개인 맞춤 설정과 프로필 파일을 관리합니다.",
         "Switch profiles, personalize replies or manage profile files."),
        (s.think_switch,"지원하는 모델이 답을 더 검토합니다. 시간이 더 걸릴 수 있습니다.",
         "Compatible models spend more time reasoning before replying."),
        (s.plus,"문서에서 답을 찾거나 장기 기억, 학습, 내보내기 도구를 엽니다.",
         "Find answers in documents, manage memory, train or export."),
        (s.scope,"전체 크기는 대화용과 학습용의 합입니다. GGUF는 대화용 크기만 봅니다.",
         "Total includes chat and training. GGUF filters by chat size alone."),
        (s.mode,"일반 채팅은 모델 하나, 비교는 같은 질문에 두 모델을 사용합니다.",
         "Chat with one model or compare two replies to the same question."),
        (s.send_button,"Enter로 보내기 · 답변 생성 중에는 누르면 멈춥니다.",
         "Enter to send. Press this button during a reply to stop it."),
        (s.model_actions["link"],"가져온 GGUF를 학습하려면 같은 모델의 원본 파일을 연결하세요.",
         "Link the matching original weights to train an imported GGUF."),
        (s.model_actions["delete"],"대화용 파일을 휴지통으로 보냅니다. 학습 파일과 기록은 유지합니다.",
         "Moves the chat file to the Recycle Bin. Training weights and history stay in place."),
        (s.help_button,"현재 화면의 사용법과 용어 풀이를 엽니다.  F1","Open the guide for this page and the glossary.  F1"),
        (s.menu_button,"사이드바 열기 또는 접기  ·  Ctrl+B","Toggle sidebar  ·  Ctrl+B"),
        (s.arrows.winfo_children()[0],"첫 메시지로 이동","Go to the first message"),
        (s.arrows.winfo_children()[1],"마지막 메시지로 이동","Go to the last message")
    ]:explain(widget,ko,en)

