"""Create local text-based files with explicit destination selection."""
import re,os,tempfile,json
import file_access
import tkinter as tk
from tkinter import ttk,filedialog
from pathlib import Path
from inline import Panel,Messages
from knowledge import t

KINDS={"HTML":"html","SVG":"svg","Markdown":"md","TXT":"txt","CSV":"csv","JSON":"json",
       "JSONL":"jsonl","Python":"py","JavaScript":"js","JSX":"jsx","CSS":"css","TSX":"tsx","XML":"xml","YAML":"yaml"}
EXTENSIONS={k.lower():v for k,v in KINDS.items()}
EXTENSIONS.update({v:v for v in KINDS.values()})
EXTENSIONS.update(text="txt",htm="html",html5="html",react="jsx",typescript="ts",ts="ts",sql="sql",yml="yaml")

KINDS.update(TypeScript="ts",SQL="sql")

def save(parent,kind,content,*,source=None,protected=()):
    if file_access.mode()=="off":
        file_access.permit(parent,"save")
        return
    ext=EXTENSIONS.get(kind.lower(),"txt")
    name=filedialog.asksaveasfilename(parent=parent,title=t("파일 저장","Save file"),initialfile=(source.stem+"-copy."+ext) if source else "MSS-"+("index" if ext=="html" else "answer")+"."+ext,
        defaultextension="."+ext,filetypes=[(ext.upper(),"*."+ext)],confirmoverwrite=False)
    if not name:return
    target=Path(name)
    if target.suffix.lower()!="."+ext:
        Messages.showerror(t("확장자 확인","Check file type"),t("선택한 형식의 확장자를 사용하세요.","Use the selected file extension.")+"  ."+ext,parent=parent)
        return
    try:
        if target.is_symlink() or any(target.resolve()==p.resolve() or (target.exists() and target.samefile(p)) for p in protected if p):
            Messages.showerror(t("원본 보호","Original protected"),t("원본과 다른 이름을 선택하세요.","Choose another name."),parent=parent)
            return
        if not file_access.permit(parent,"save",[target]):return
        data=content.encode("utf-8-sig" if ext=="csv" else "utf8")
        with tempfile.TemporaryDirectory(dir=target.parent) as folder:
            tmp=Path(folder)/"document"
            tmp.write_bytes(data)
            os.replace(tmp,target)
    except OSError as exc:
        Messages.showerror(t("저장 실패","Save failed"),str(exc),parent=parent)
        return
    return target

def is_workspace_request(query):
    return query.startswith(("[파일 만들기 · ","[Create file · "))

def requested(query):
    marker=re.match(r"^\[(?:파일 만들기|Create file) · ([\w]+)\]",query)
    if marker and marker[1] in KINDS:return KINDS[marker[1]]
    if not re.search(r"만들|생성|작성|저장|create|generate|write|save",query,re.I):return
    match=re.search(r"(?<![a-z0-9])("+"|".join(EXTENSIONS)+r")(?![a-z0-9])",query,re.I)
    if match and (match[1].lower() in ("html","svg","jsx","tsx") or re.search("파일|file",query,re.I)):
        return EXTENSIONS[match[1].lower()]

def instruction(kind):
    return (f"\nThe app can save {kind} files. Return a complete, usable {kind} document inside one fenced code block "
            f"labelled {kind}. Do not claim you wrote to disk. Use inline styling and no external resources for HTML.") if kind else ""

def finalize(kind,answer):
    if not kind:return answer
    fence=chr(96)*3
    if fence not in answer:
        return fence+kind+"\n"+answer.rstrip()+"\n"+fence
    return re.sub(r"(?m)^"+fence+r"(?:txt|text)?[ \t]*\n",fence+kind+"\n",answer,count=1) if re.search(r"(?m)^"+fence+r"(?:\w+)",answer) is None else answer

def create(s):
    import studio_ui as ui
    win=Panel(s.root,t("파일 작업","File workspace"),"820x585")
    top=ttk.Frame(win)
    top.pack(fill="x",pady=8)
    docs=[]
    current=[None]
    picker=ttk.Combobox(top,state="readonly",width=22)
    picker.pack(side="left",padx=5,fill="x",expand=True)
    box=ttk.Combobox(top,state="readonly",values=list(KINDS),width=12)
    box.pack(side="left",padx=4)
    access=ttk.Button(top,style="Quiet.TButton")
    access.pack(side="right")
    def refresh_mode():
        access.configure(text=t("권한 · ","Access · ")+file_access.label()+" ▾")
        update_state()
    access.configure(command=lambda:file_access.choose(win,refresh_mode))
    controls=ttk.Frame(win)
    controls.pack(fill="x",pady=3)
    info=tk.StringVar()
    ttk.Label(win,textvariable=info,wraplength=710,foreground=ui.MUTED).pack(anchor="w",pady=6)
    foot=ttk.Frame(win)
    foot.pack(side="bottom",fill="x",pady=8)
    task=ttk.Entry(win)
    task.pack(side="bottom",fill="x",pady=(2,4))
    ttk.Label(win,text=t("AI에 요청할 내용 · 선택 사항","Instructions for AI · optional")).pack(side="bottom",anchor="w",pady=(6,2))
    body=ttk.Frame(win)
    body.pack(fill="both",expand=True)
    content=tk.Text(body,wrap="word",font=(ui.FACE,11),padx=12,pady=10,bg=ui.SIDE,fg=ui.INK,insertbackground=ui.INK,undo=True,relief="flat")
    scroll=ttk.Scrollbar(body,command=content.yview)
    scroll.pack(side="right",fill="y")
    content.configure(yscrollcommand=scroll.set)
    content.pack(fill="both",expand=True)
    def remember():
        if current[0] is not None:
            docs[current[0]].update(text=content.get("1.0","end-1c"),kind=box.get(),task=task.get())
    def update_state():
        doc=docs[current[0]]
        active=file_access.mode()!="off"
        writable=active and doc["edit"]
        content.configure(state="normal" if writable else "disabled")
        edit.configure(state="normal" if active and not writable else "disabled")
        update_original.configure(state="normal" if writable and doc["path"] else "disabled")
        direct.configure(text=t("다른 이름으로 저장","Save as") if doc["path"] else t("직접 저장","Save directly"),state="normal" if active else "disabled")
        request.configure(state="normal" if active else "disabled")
        if not active:info.set(t("파일 작업이 꺼져 있습니다. 위 권한을 눌러 변경하세요.","File access is off. Change permissions above."))
        elif doc["path"]:info.set((t("복사본 편집 중","Editing copy") if writable else t("읽기 전용","Read only"))+"  ·  "+str(doc["path"]))
        else:info.set(t("내용을 직접 작성해 저장하거나 아래에 요청을 적어 AI와 함께 만드세요.","Write and save a file, or describe it below to request a draft."))
    def show(index):
        remember()
        current[0]=index
        doc=docs[index]
        picker["values"]=[f"{i+1}   "+(d["path"].name if d["path"] else t("새 파일","New file")) for i,d in enumerate(docs)]
        picker.current(index)
        box.set(doc["kind"])
        content.configure(state="normal")
        content.delete("1.0","end")
        content.insert("1.0",doc["text"])
        content.edit_reset()
        task.delete(0,"end")
        task.insert(0,doc["task"])
        update_state()
        content.focus_set()
    picker.bind("<<ComboboxSelected>>",lambda _:show(picker.current()))
    def add(path=None,text="",kind="HTML",raw=None,encoding="utf8"):
        docs.append(dict(path=path,text=text,original=text,kind=kind,edit=not path,task="",raw=raw,encoding=encoding))
        show(len(docs)-1)
    def begin():
        doc=docs[current[0]]
        if file_access.permit(win,"edit",[doc["path"]]):
            doc["edit"]=True
            update_state()
            content.focus_set()
    def load(paths=()):
        if file_access.mode()=="off":
            file_access.permit(win,"open")
            return
        types={v:k for k,v in KINDS.items()}
        types.update(yml="YAML",htm="HTML",markdown="Markdown")
        paths=list(map(Path,paths or filedialog.askopenfilenames(parent=win,filetypes=[(t("텍스트와 코드","Text and code")," ".join("*."+ext for ext in types))])))
        if not paths or not file_access.permit(win,"open",paths):return
        errors=[]
        for p in paths:
            try:
                kind=types.get(p.suffix[1:].lower())
                if not kind or not p.is_file() or p.stat().st_size>2*1024**2:
                    raise ValueError(t("2MB 이하 텍스트·코드 파일만 열 수 있습니다.","Use text or code files up to 2 MB."))
                raw=p.read_bytes()
                if b"\0" in raw:raise ValueError(t("바이너리 파일입니다.","Binary file."))
                encoding="utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf8"
                try:text=raw.decode(encoding)
                except UnicodeDecodeError:
                    encoding="cp949"
                    text=raw.decode(encoding)
                add(p,text,kind,raw,encoding)
            except (ValueError,OSError) as exc:errors.append(p.name+" · "+str(exc))
        if errors:Messages.showerror(t("열 수 없는 파일","Could not open"),"\n".join(errors),parent=win)
    win.layer.attach=load
    def leave():
        remember()
        if any(d["text"]!=d["original"] or d["task"] for d in docs):
            if not Messages.askyesno(t("파일 작업","File workspace"),t("저장하지 않은 편집 내용과 요청을 닫을까요?","Close unsaved edits and requests?"),parent=win):return
        win.destroy()
    win.on_close=leave
    def prepare():
        remember()
        doc=docs[current[0]]
        message=doc["task"].strip()
        text=doc["text"]
        if doc["path"] and not message:
            task.focus_set()
            info.set(t("어떻게 수정할지 아래에 적어 주세요.","Describe the changes below."))
            return
        if not (message or text.strip()):task.focus_set();return
        if text and (message or doc["path"]):
            if not file_access.permit(win,"share",[doc["path"]] if doc["path"] else []):return
            message+="\n"+t("원본 내용(JSON 문자열)","Source (JSON string)")+" · "+json.dumps(text,ensure_ascii=False)
        elif not message:message=text
        if s.prompt.get().strip() and not Messages.askyesno(t("채팅 입력란","Message draft"),t("현재 입력 중인 글을 교체할까요?","Replace your current draft?"),parent=win):return
        s.draft_text.set("["+t("파일 만들기","Create file")+" · "+box.get()+"] "+message)
        doc["task"]=""
        if len(docs)>1 or (text and doc["text"]!=doc["original"] and doc["path"]):
            task.delete(0,"end")
            info.set(t("요청을 입력란에 넣었습니다. 작업을 저장하고 뒤로 가서 전송하세요.","Draft ready. Save your work, then go back to send it."))
            return
        win.destroy()
        s.prompt.focus_set()
        s.prompt.icursor("end")
        s.prompt.xview_moveto(1)
    def overwrite():
        remember()
        doc=docs[current[0]]
        target=doc["path"]
        if not target or not doc["edit"] or file_access.mode()=="off":return
        if not Messages.askyesno(t("원본 파일에 저장","Save changes to original"),
                                t("다음 파일에 편집한 내용을 저장할까요?","Save your changes to this file?")+"\n\n"+str(target),
                                parent=win,compact=True):return
        try:
            if target.is_symlink() or not target.is_file() or target.stat().st_size>2*1024**2 or target.read_bytes()!=doc["raw"]:
                raise ValueError(t("파일이 밖에서 변경되었습니다. 다시 열어 확인하세요.","The original changed outside the app. Reopen it to check."))
            payload=doc["text"].encode(doc["encoding"])
            with tempfile.TemporaryDirectory(dir=target.parent) as folder:
                temporary=Path(folder)/"document"
                temporary.write_bytes(payload)
                os.replace(temporary,target)
            doc.update(raw=payload,original=doc["text"])
            info.set(t("원본에 저장됨 · ","Original saved · ")+str(target))
        except (OSError,ValueError) as error:
            Messages.showerror(t("저장 실패","Save failed"),str(error),parent=win)
    def store():
        remember()
        doc=docs[current[0]]
        path=save(win,KINDS[box.get()],doc["text"],source=doc["path"],protected=[item["path"] for item in docs])
        if path:
            doc.update(original=doc["text"])
            info.set(t("저장됨 · ","Saved · ")+str(path))
            if len(docs)==1 and not doc["task"]:
                win.destroy()
                s.notify(t("저장됨 · ","Saved · ")+path.name)
    ttk.Button(controls,text=t("＋ 새 파일","＋ New"),command=add).pack(side="left")
    ttk.Button(controls,text=t("파일 열기","Open files"),command=load).pack(side="left",padx=6)
    edit=ttk.Button(controls,text=t("편집 시작","Start editing"),command=begin)
    edit.pack(side="left")
    direct=ttk.Button(foot,command=store)
    direct.pack(side="left")
    update_original=ttk.Button(foot,text=t("원본에 저장","Save original"),command=overwrite)
    update_original.pack(side="left",padx=6)
    request=ttk.Button(foot,text=t("채팅에 요청 넣기","Add to chat"),command=prepare,style="Accent.TButton")
    request.pack(side="right")
    add()
    refresh_mode()

def pending(room):
    names=room.get("pending_files")
    documents=room.get("documents") or {}
    return [name for name in names if isinstance(name,str) and name in documents] if isinstance(names,list) else []


def record(entry,room):
    names=pending(room)
    if names:entry["attachments"]=names
    room["pending_files"]=[]


def attach(s,paths=None):
    if s.page!="chat" or s.root.grab_current():return
    s.tools.hide()
    if file_access.mode()=="off":
        file_access.permit(s.root,"open")
        return "break"
    formats={".pdf",".xlsx",".docx",".md",".txt",".csv",".json",".jsonl"}
    if paths is None:
        paths=filedialog.askopenfilenames(parent=s.root,title=t("파일 첨부","Attach files"),filetypes=[
            (t("지원되는 파일","Supported files")," ".join("*"+ext for ext in sorted(formats)))])
    if paths and file_access.permit(s.root,"share",paths):
        from knowledge import read_doc
        import profile_app,uuid
        owner=s.profile["id"]
        if not s.profile.get("room_id"):s.profile["room_id"]=uuid.uuid4().hex
        room_id=s.profile["room_id"]
        def load():
            items=[]
            failures=[]
            for name in paths:
                path=Path(name)
                try:
                    if path.suffix.lower() not in formats:
                        raise ValueError(t("지원하지 않는 형식입니다.","Unsupported file type."))
                    items.append((path.name,read_doc(path)))
                except Exception as error:
                    failures.append(path.name+" · "+str(error))
            return items,failures
        def done(result):
            items,failures=result
            profile=s.profile if s.profile["id"]==owner else next((p for p in profile_app.profiles() if p["id"]==owner),None)
            room=next((r for r in [profile,*profile.get("chat_archive",[])] if r.get("room_id")==room_id),None) if profile else None
            if room is None:return
            documents=room.setdefault("documents",{})
            queued=pending(room)
            for name,value in items:
                if name in documents and documents[name]!=value:
                    base=Path(name)
                    index=2
                    while f"{base.stem} ({index}){base.suffix}" in documents:index+=1
                    name=f"{base.stem} ({index}){base.suffix}"
                documents[name]=value
                if name not in queued:queued.append(name)
            if items:room.update(use_docs=True,pending_files=queued)
            if profile is s.profile:
                s.savehistory()
                if room is s.profile:
                    s.refresh_attachments()
                    if items and s.page=="chat" and not s.history:
                        s.fox.set_room((owner,room_id))
                        s.fox.react("perk")
            else:profile_app.save_profile(profile)
            s.ws.doc_label.set(s.ws.doc_title())
            s.notify(t(f"파일 {len(items)}개를 첨부했습니다.",f"Attached {len(items)} files."))
            if failures:Messages.showerror(t("일부 파일을 열 수 없습니다","Some files could not be opened"),"\n".join(failures),parent=s.root)
        s.task(load,done,label=t("파일 첨부 중","Attaching files"))
    return "break"

