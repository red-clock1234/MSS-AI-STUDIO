import tempfile
# MODEL_OPTIONS is injected from the same catalog as the desktop app.
bundle=ttk.Frame(root)
bundle.pack(fill="x",padx=16,pady=(7,0))
localized_widget(ttk.Label(bundle,font=("Malgun Gothic",10,"bold")),"설치할 때 함께 받기 · 선택 사항","Download during installation · Optional").pack(anchor="w")
chat_files=tk.BooleanVar()
train_files=tk.BooleanVar()
model_name=tk.StringVar()
model_kind=tk.StringVar()
def model_choice():
    return MODEL_NAMES.get(model_name.get(),"")
def selection_for_install():
    return (model_choice(),chat_files.get(),train_files.get(),max(0,kind_picker.current()))
switches=[]
def switch(parent,var,ko,en):
    row=ttk.Frame(parent)
    row.pack(fill="x",pady=1)
    c=tk.Canvas(row,width=40,height=22,takefocus=True,highlightthickness=0,cursor="hand2")
    c.pack(side="left")
    text=localized_widget(ttk.Label(row,cursor="hand2"),ko,en)
    text.pack(side="left",padx=6)
    def draw(*_):
        c.delete("all")
        c.create_line(11,11,29,11,width=20,capstyle="round",fill="#098764" if var.get() else "#98a4ac")
        x=29 if var.get() else 11
        c.create_oval(x-7,4,x+7,18,fill="white",outline="")
        if c.focus_get()==c:c.create_rectangle(0,0,39,21)
    def toggle(event):
        if not busy[0]:var.set(not var.get())
    for w in (text,c):w.bind("<Button-1>",toggle)
    for event in ("<space>","<Return>"):c.bind(event,toggle)
    for event in ("<FocusIn>","<FocusOut>"):c.bind(event,draw)
    var.trace_add("write",draw)
    draw()
    switches.append(c)
busy=[False]
stop=threading.Event()
switch(bundle,chat_files,"대화 환경 설치  ·  GGUF 실행 도구","Chat runtime  ·  GGUF tools")
switch(bundle,train_files,"학습 환경 설치  ·  CUDA, PyTorch, Unsloth (NVIDIA GPU 필요)","Training tools  ·  CUDA, PyTorch, Unsloth (NVIDIA GPU required)")
file_row=ttk.Frame(bundle)
file_row.pack(fill="x",pady=3)
localized_widget(ttk.Label(file_row),"모델 다운로드","Model download").pack(side="left",padx=(0,6))
kind_picker=ttk.Combobox(file_row,state="disabled",width=18,textvariable=model_kind)
kind_picker.pack(side="right",padx=(6,0))
model_picker=ttk.Combobox(file_row,textvariable=model_name,state="readonly",height=9)
model_picker.pack(side="left",fill="x",expand=True)
def model_labels(*_):
    current=model_choice()
    ix=max(0,kind_picker.current())
    model_picker["values"]=[T("없음","None"),*MODEL_NAMES]
    kind_picker["values"]=[T("대화용","Chat"),T("학습용","Training"),T("대화용 + 학습용","Chat + training")]
    kind_picker.current(ix)
    if not current:model_picker.current(0)
lang.trace_add("write",model_labels)
model_labels()
size_note=tk.StringVar()
ttk.Label(bundle,textvariable=size_note).pack(anchor="w",pady=2)
def size_hint(*_):
    name,chat,train,kind=selection_for_install()
    kind_picker.configure(state="readonly" if name and not busy[0] else "disabled")
    if name:
        chat_size,weights=MODEL_OPTIONS[name]
        gb=(chat_size/1e9 if kind!=1 else 0)+(weights if kind!=0 else 0)
        size_note.set(T(f"모델 약 {gb:.2f} GB · 실행 및 학습 환경은 별도 선택",f"Models ~{gb:.2f} GB · select runtimes separately"))
    else:
        size_note.set(T("모델 없이 선택한 환경만 설치합니다.","Install selected tools without a model.") if chat or train else T("지금은 앱만 설치합니다.","Only the app will be installed."))
for var in (model_name,model_kind,chat_files,train_files,lang):var.trace_add("write",size_hint)
size_hint()
def lock_choices(locked):
    busy[0]=locked
    size_hint()
    model_picker.configure(state="disabled" if locked else "readonly")
    selector.configure(state="disabled" if locked else "readonly")
    for child in root.winfo_children():
        for w in child.winfo_children():
            if type(w)==ttk.Entry or (type(w)==ttk.Button and w!=btn):
                w.configure(state="disabled" if locked else "normal")
def request_stop():
    if busy[0]:
        stop.set()
        status.set(T("진행 중인 단계를 안전하게 멈추는 중…","Stopping the current step…"))
    else:root.destroy()
root.protocol("WM_DELETE_WINDOW",request_stop)
def install_extras(dest,selection,choice):
    ko=choice=="ko"
    model,chat,training,kind=selection
    if not (chat or training or model):return
    def running():
        btn.configure(text=T("다운로드 중지","Stop downloads"),command=request_stop,state="normal")
    root.after(0,running)
    problem=""
    with tempfile.TemporaryDirectory() as tmp:
        cancel=Path(tmp)/"stop"
        args=[sys.executable,"-I","-X","utf8",str(dest/"setup_downloads.py"),model,str(int(chat)),str(int(training)),str(cancel),str(kind)]
        with subprocess.Popen(args,cwd=dest,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding="utf8",
                              errors="replace",creationflags=subprocess.CREATE_NO_WINDOW) as proc:
            for line in proc.stdout:
                if stop.is_set():cancel.touch(exist_ok=True)
                if line.startswith("STEP "):
                    i,n,title,pct=json.loads(line[5:])
                    fraction=int(90+9*(i-1+pct/100)/n)
                    def progress(title=title,n=n,i=i,fraction=fraction):
                        percent.set(fraction)
                        percent_label.configure(text=T(f"다운로드 {i}/{n}",f"Download {i}/{n}"))
                        if not stop.is_set():status.set(title[:145])
                    root.after(0,progress)
                elif line.startswith("ERROR "):problem=json.loads(line[6:])
                elif line.strip():problem=line.strip()[:300]
            rc=proc.wait()
    if rc:
        if rc==2:problem="다운로드를 중지했습니다." if ko else "Downloads stopped."
        raise RuntimeError(problem or ("설치 폴더의 setup-download.log를 확인하세요." if ko else "See setup-download.log in your install folder."))
def pending_extras(dest,selection,choice,reason,complete):
    lock_choices(False)
    status.set(T("앱 설치 완료 · 추가 다운로드 미완료","App installed · Downloads incomplete"))
    percent_label.configure(text=T("완료된 파일은 건너뜁니다.","Completed files will be skipped."))
    def retry():
        if in_use(dest):
            messagebox.showwarning("MSS AI Studio",T("앱을 먼저 종료하세요.","Close the app first."))
            return
        stop.clear()
        lock_choices(True)
        def resume():
            try:
                install_extras(dest,selection,choice)
                complete()
            except Exception as exc:
                root.after(0,lambda msg=str(exc):pending_extras(dest,selection,choice,msg,complete))
        threading.Thread(target=resume,daemon=True).start()
    btn.configure(text=T("실패한 단계부터 다시 시도","Retry failed step"),state="normal",command=retry)
    if not messagebox.askretrycancel("MSS AI Studio",reason+"\n\n"+T("설치된 앱은 그대로 사용할 수 있습니다. 실패한 단계부터 다시 시도할까요? 취소하면 설치를 종료합니다.","You can use the installed app. Retry from the failed step? Cancel closes Setup.")):
        root.destroy()
    else:retry()

