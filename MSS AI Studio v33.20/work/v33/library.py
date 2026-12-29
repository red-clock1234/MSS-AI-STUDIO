"""Installed GGUF inventory and local Transformers weight associations."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import tkinter as tk
import design
from tkinter import ttk,filedialog
import app
import core
from inline import Messages
from knowledge import t
from language import tr


def key(filename):
    return "local-"+hashlib.sha256(filename.casefold().encode()).hexdigest()[:18]


def local_sources():
    try:
        items=json.loads((app.ROOT/"local-models.json").read_text(encoding="utf-8"))
        return {k:v for k,v in items.items() if isinstance(v,str) and Path(v).is_absolute()}
    except (OSError,ValueError,AttributeError):
        return {}


def source(model):
    if model.startswith("local-"):
        for name,path in local_sources().items():
            if key(name)==model:
                return Path(path)


def family(filename):
    return app.model_family(filename) or key(filename)


def installed():
    files=[]
    for name in core.models():
        path=app.ROOT/"models"/name
        try:
            with path.open("rb") as stream:
                if stream.read(4)==b"GGUF":
                    files.append(name)
        except OSError:
            continue
    return files


def link(name):
    folder=filedialog.askdirectory(title=t("같은 모델의 원본 Transformers 가중치 폴더","Matching Transformers weights"))
    if not folder:
        return False
    if not app.checkpoint_present(Path(folder)):
        Messages.showerror(tr("모델"),t("config.json, 토크나이저와 Safetensors 가중치가 필요합니다.","Select a folder containing config.json, tokenizer and Safetensors."))
        return False
    sources=local_sources()
    sources[name]=str(Path(folder).resolve())
    target=app.ROOT/"local-models.json"
    tmp=target.with_suffix(".tmp")
    tmp.write_text(json.dumps(sources,ensure_ascii=False),encoding="utf-8")
    tmp.replace(target)
    return True


def weights_only(files):
    chat_families={family(name) for name in files}
    return [model for model in app.MODELS if model not in chat_families
            and app.training_base(model).is_dir() and not app.missing_training_model_files(model=model)]


def installed_size(name):
    gguf=app.ROOT/"models"/name
    model=family(name)
    base=app.training_base(model)
    weights=sum(p.stat().st_size for p in base.iterdir() if p.is_file() and not p.name.endswith((".part",".resume"))) if base.is_dir() else 0
    return sum((gguf.parent/n).stat().st_size for n in app.catalog.local_parts(name)),weights


def format_size(size):
    if size>=1e9:
        return f"{size/1e9:.2f} GB"
    if size>=1e6:
        return f"{size/1e6:.1f} MB"
    return f"{size/1e3:.1f} KB" if size else "—"


def refresh(s):
    if not hasattr(s,"inventory"):
        return
    tree=s.inventory
    previous=tree.selection()
    tree.delete(*tree.get_children())
    files=installed()
    for name in files:
        a,b=installed_size(name)
        running=name==s.running_model and s.proc and s.proc.poll() is None
        title=app.catalog.TITLES.get(family(name),name.removesuffix(".gguf"))
        if running:title+="   • "+t("실행 중","Running")
        tree.insert("","end",iid=name,values=(title,format_size(a),format_size(b),format_size(a+b)),tags=("running",) if running else ())
    for model in weights_only(files):
        size=sum(file.stat().st_size for file in app.training_base(model).iterdir() if file.is_file() and not file.name.endswith(".part"))
        files.append(model)
        tree.insert("","end",iid=model,values=(model,"—",format_size(size),format_size(size)))
    if files:
        selected=next((n for n in (*previous,s.model.get()) if n in files),files[0])
        tree.selection_set(selected)
        tree.see(selected)
    if hasattr(s,"empty_models"):
        if not files:s.empty_models.place(relx=.5,rely=.52,anchor="center")
        else:s.empty_models.place_forget()
    s.library_tabs.tab(0,text=tr("설치된 모델")+f"  {len(files)}")
    families=list(dict.fromkeys(n if n in app.MODELS else family(n) for n in files))
    current=s.info_model.get()
    preferred=family(s.model.get()) if s.model.get() in files else ""
    s.info_model.configure(values=families,state="readonly" if families else "disabled")
    s.info_model.set(next((n for n in [current,preferred,*families] if n in families),""))
    s.load_training_info()
    describe(s)


def describe(s):
    names=s.inventory.selection()
    training_only=bool(names and names[0] in app.MODELS)
    for key,button in s.model_actions.items():
        button.configure(state="disabled" if not names or (training_only and key in ("copy","delete","link")) else "normal")
    s.model_actions["use"].configure(text=t("GGUF 받기","Get GGUF") if training_only else tr("모델 사용"))
    if not names:
        s.local_info.set(t("다운로드 탭에서 모델을 추가하세요.","Add a model from Downloads."))
        return
    if names[0] in app.MODELS:
        s.local_info.set(t("학습용만 설치됨","Training only")+" · "+names[0])
        return
    model=family(names[0])
    if model.startswith("local-") and not source(model):
        status=t("대화용 파일 있음 · 학습하려면 원본 연결","Chat file installed · Link weights for training")
    elif app.missing_training_model_files(model=model):
        status=t("대화용 파일 있음 · 학습할 때만 추가 파일 필요","Chat file installed · Extra files only for training")
    else:
        status=t("대화용과 학습용 파일 있음","Chat and training files installed")
    s.local_info.set(status+"   ·   "+names[0])


def copy_model(name,*,source_dir=None):
    root=source_dir or app.ROOT/"models"
    files=app.catalog.local_parts(name)
    split=len(files)>1
    path=app.ROOT/"models" if source_dir else filedialog.askdirectory(title=t("복사할 폴더","Copy to folder")) if split else filedialog.asksaveasfilename(initialfile=name,defaultextension=".gguf",filetypes=[("GGUF","*.gguf")])
    if not path:return
    if source_dir:
        path.mkdir(exist_ok=True)
        if not app.catalog.visible(root/name) or any(not app.valid_gguf(root/n) for n in files):
            Messages.showinfo(tr("모델"),t("같은 폴더에 분할된 GGUF 파일이 모두 있는지 확인하세요.","Put all GGUF parts in the same folder."))
            return
    targets=[Path(path)/n if split else Path(path) for n in files]
    if any(dest.exists() for dest in targets):
        Messages.showinfo(tr("모델"),t("같은 이름의 파일이 있습니다.","File already exists."))
        return
    def copy():
        total=sum((root/n).stat().st_size for n in files)
        done=0
        with tempfile.TemporaryDirectory(dir=targets[0].parent) as tmp:
            for n in files:
                with (root/n).open("rb") as inp,(Path(tmp)/n).open("wb") as out:
                    while chunk:=inp.read(4*1024**2):
                        app.check_cancel()
                        out.write(chunk)
                        done+=len(chunk)
                        app.meter(t("모델 복사","Copy model"),done,total)
            app.check_cancel()
            for n,dest in reversed(list(zip(files,targets))):(Path(tmp)/n).rename(dest)
        return t("복사 완료","Copied")
    return copy


def recycle(path):
    import ctypes as c
    from ctypes import wintypes as w
    class Operation(c.Structure):
        _fields_=[("hwnd",w.HWND),("op",w.UINT),("source",w.LPCWSTR),("target",w.LPCWSTR),
                  ("flags",w.WORD),("aborted",w.BOOL),("mapping",w.LPVOID),("title",w.LPCWSTR)]
    data=c.create_unicode_buffer(str(path)+"\0")
    op=Operation(None,3,c.cast(data,w.LPCWSTR),None,0x40|0x10|0x04|0x400)
    err=c.windll.shell32.SHFileOperationW(c.byref(op))
    if err or op.aborted:
        raise OSError(f"Recycle failed ({err})")


def action(s,command):
    sel=s.inventory.selection()
    if not sel:
        return
    name=sel[0]
    path=app.ROOT/"models"/name
    if name in app.MODELS:
        if command=="open":
            os.startfile(str(app.training_base(name)))
        elif not (s.busy or s.chat_busy or s.exit_pending):
            if command=="train":s.train(fixed_model=name)
            if command=="use":
                if name in app.catalog.PICKS:
                    s.select_catalog(name)
                    s.download()
                else:s.importmodel()
        return
    if name not in installed() or path.resolve()!=path or path.parent!=app.ROOT/"models":
        refresh(s)
        return
    if command=="open":
        subprocess.Popen(["explorer.exe","/select,",str(path)])
        return
    if s.busy or s.chat_busy or s.exit_pending:
        Messages.showinfo(tr("모델"),tr("작업 중"))
        return
    if command=="use":
        s.model.set(name)
        s.remember_chat_model()
        s.show_page("chat")
        s.start()
    elif command=="copy":
        work=copy_model(name)
        if work:
            s.task(work,lambda _:s.reload(),label=tr("복사"),cancellable=True)
    elif command=="link":
        if app.model_family(name):
            Messages.showinfo(tr("모델"),t("등록된 모델은 추가 학습 시 원본 파일을 자동으로 준비합니다.","Catalog model weights are prepared automatically."))
        elif link(name):
            refresh(s)
    elif command=="train":
        s.train(fixed_model=family(name))
    elif command=="delete":
        parts=app.catalog.local_parts(name)
        if not Messages.askyesno(tr("삭제"),t(f"파일 {len(parts)}개",f"{len(parts)} files")+"\n"+"\n".join(parts)+"\n"+t("이 GGUF를 휴지통으로 이동할까요? 학습 가중치와 기록은 보관합니다.","Move this GGUF to the Recycle Bin? Training weights and history are retained.")):
            return
        try:
            if s.running_model==name and s.proc and s.proc.poll() is None:
                s.proc.terminate()
                s.proc.wait(10)
                s.running_model=None
            for n in parts:recycle(path.parent/n)
            if name==s.model.get():
                s.model.set("")
                s.last_chat_model=""
            s.reload()
            s.remember_chat_model()
        except (OSError,subprocess.TimeoutExpired) as error:
            Messages.showerror(tr("모델"),str(error))


def sort_inventory(tree,column):
    last,descending=getattr(tree,"sort_choice",(None,True))
    descending=not descending if last==column else False
    tree.sort_choice=column,descending
    def key(row):
        value=tree.set(row,column)
        if column=="name":return value.casefold()
        units={"GB":1e9,"MB":1e6,"KB":1e3,"B":1}
        parts=value.split()
        return float(parts[0])*units.get(parts[1],1) if len(parts)==2 else -1
    for position,row in enumerate(sorted(tree.get_children(),key=key,reverse=descending)):
        tree.move(row,"",position)

def build(s):
    tabs=s.library_tabs=ttk.Notebook(s.models)
    tabs.pack(fill="both",expand=True)
    local=ttk.Frame(tabs,padding=(6,12))
    catalog=ttk.Frame(tabs,padding=(6,10))
    tabs.add(local,text=tr("설치된 모델"))
    tabs.add(catalog,text=tr("다운로드"))
    from polish import rounded_panel
    table_card,table_body=rounded_panel(local,fill=design.colors.surface)
    tree=s.inventory=ttk.Treeview(table_body,columns=("name","gguf","weights","total"),show="headings",selectmode="browse")
    tree.tag_configure("running",foreground=design.colors.success)
    for key,label,width in zip(tree["columns"],("모델","GGUF","학습 가중치","전체 크기"),(280,95,110,110)):
        tree.heading(key,text=tr(label),command=lambda col=key:sort_inventory(tree,col))
        tree.column(key,width=width,stretch=key=="name",anchor="w" if key=="name" else "center")
    s.model_actions={}
    toolbar=ttk.Frame(local)
    toolbar.pack(fill="x",pady=(2,8))
    for key,label in [("use","모델 사용"),("train","추가 학습"),("copy","복사"),("open","파일 위치"),("delete","삭제")]:
        s.model_actions[key]=ttk.Button(toolbar,text=tr(label),width=10,style="Accent.TButton" if key=="use" else "Danger.TButton" if key=="delete" else "TButton",
                   command=lambda k=key:action(s,k))
        s.model_actions[key].pack(side="right" if key=="delete" else "left",padx=(0,4))
    aux=ttk.Frame(local)
    aux.pack(fill="x",pady=(0,8))
    ttk.Button(aux,text=tr("GGUF 가져오기"),command=s.importmodel).pack(side="left")
    s.model_actions["link"]=ttk.Button(aux,text=tr("원본 연결"),command=lambda:action(s,"link"))
    s.model_actions["link"].pack(side="left",padx=6)
    ttk.Button(aux,text=tr("새로고침"),command=s.reload).pack(side="right")
    s.local_info=tk.StringVar()
    ttk.Label(local,textvariable=s.local_info,wraplength=610).pack(side="bottom",anchor="w",pady=9)
    scroll=ttk.Scrollbar(table_body,command=tree.yview)
    def scroll_state(first,last):
        scroll.set(first,last)
        if float(first)<=0 and float(last)>=1:scroll.pack_forget()
        elif not scroll.winfo_manager():scroll.pack(side="right",fill="y",before=tree)
    tree.configure(yscrollcommand=scroll_state)
    table_card.pack(fill="both",expand=True)
    tree.pack(fill="both",expand=True)
    tree.bind("<<TreeviewSelect>>",lambda e:describe(s))
    tree.bind("<Double-1>",lambda e:action(s,"use"))
    from language import caption
    s.empty_models=empty=ttk.Frame(local,padding=10)
    ttk.Label(empty,text=caption("아직 설치한 모델이 없습니다","No models installed yet"),font=("맑은 고딕",13,"bold")).pack(pady=4)
    ttk.Label(empty,text=caption("먼저 대화용 모델 하나를 받거나 가지고 있는 GGUF 파일을 가져오세요.",
                                 "Download a chat model or import a GGUF file you already have.")).pack(pady=(2,10))
    ttk.Button(empty,text=caption("모델 고르기  →","Browse models  →"),style="Accent.TButton",
               command=lambda:tabs.select(1)).pack()
    return catalog


def guide(s):
    from inline import Panel
    win=Panel(s.root,tr("전체 비교표"),"1050x580")
    box=tk.Text(win,wrap="word",padx=16,pady=12,font=("맑은 고딕",11))
    box.pack(fill="both",expand=True)
    import webbrowser
    for name,(band,role,size,train,score,url) in app.catalog.PICKS.items():
        box.insert("end",app.catalog.TITLES[name]+"    ·    "+" / ".join(map(tr,app.catalog.ROLES[name]))+"\n","bold")
        box.insert("end",f"GGUF {size/1e9:.2f} GB   +   {tr('학습 가중치')} {train:.2f} GB   ·   {tr('전체 크기')} ≈ {size/1e9+train:.2f} GB\n")
        box.insert("end",t("모델 페이지","Model page")+"  ↗\n\n",name)
        box.tag_configure(name,foreground="#139d83",underline=True)
        box.tag_bind(name,"<Button-1>",lambda e,link=url:webbrowser.open(link))
    box.tag_configure("bold",font=("맑은 고딕",12,"bold"))
    box.configure(state="disabled")

