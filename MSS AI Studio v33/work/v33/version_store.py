"""Model-specific training folders and version management."""
import json
import os
import shutil
import tempfile
import time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog

from inline import Panel, Messages, askstring
from knowledge import t


def settings():
    import app
    path=app.ROOT/"training-folders.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf8"))


def paths(model):
    import app
    custom=settings().get(model)
    if custom:
        folder=Path(custom)
        return folder/"current",folder/"versions",folder/"trained.json"
    current=app.ROOT/"adapter" if model==app.DEFAULT_TRAINING_MODEL else app.ROOT/"adapters"/model
    return current,app.ROOT/"versions"/model,app.trained_file


def change_folder(model, parent):
    """Copy to a new managed folder before switching. Retain the source for rollback."""
    import app
    app.worker.release()
    mapping=settings()
    if parent:
        target=Path(parent).resolve()/"MSS AI Studio"/model
        current,history,record=paths(model)
        if any(target.is_relative_to(path.resolve()) for path in (current,history)):
            raise ValueError(t("학습 폴더 바깥의 경로를 선택하세요.","Choose a location outside the model data."))
        target.parent.mkdir(exist_ok=True,parents=True)
        if not target.exists():
            with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
                staging=Path(tmp)/"data"
                staging.mkdir()
                for src,name in [(current,"current"),(history,"versions")]:
                    if src.is_dir():
                        shutil.copytree(src,staging/name)
                if model==app.DEFAULT_TRAINING_MODEL and record.exists():
                    shutil.copy2(record,staging/"trained.json")
                (staging/"model.txt").write_text(model,encoding="utf8")
                staging.rename(target)
        elif not (target/"model.txt").is_file() or (target/"model.txt").read_text(encoding="utf8")!=model:
            raise ValueError(t("다른 폴더를 선택하세요. 같은 이름의 폴더가 있습니다.","Choose another location. This name is already in use."))
        mapping[model]=str(target)
    else:
        mapping.pop(model,None)
    config=app.ROOT/"training-folders.json"
    temp=config.with_suffix(".tmp")
    temp.write_text(json.dumps(mapping),encoding="utf8")
    temp.replace(config)


def label(path):
    file=path/"version-name.txt"
    return file.read_text(encoding="utf8").strip() if file.exists() else path.name


def rename(path,name):
    if not name.strip() or len(name)>80 or not name.isprintable():
        raise ValueError(t("이름은 1~80자로 입력하세요.","Enter a name of 1–80 characters."))
    tmp=path/"version-name.tmp"
    tmp.write_text(name.strip(),encoding="utf8")
    tmp.replace(path/"version-name.txt")


def duplicate(model,source,name):
    import app
    current,folder,record=paths(model)
    folder.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        stage=Path(tmp)/"snapshot"
        shutil.copytree(source,stage)
        if source==current and model==app.DEFAULT_TRAINING_MODEL and record.exists():
            shutil.copy2(record,stage/"trained.json")
        rename(stage,name)
        stage.rename(folder/str(time.time_ns()))


def remove(model,version):
    import app,library
    current,folder,record=paths(model)
    if version!=current and version.parent!=folder:
        raise ValueError(str(version))
    if version.is_symlink() or version.is_junction() or not (version/"adapter_config.json").is_file():
        raise ValueError(str(version))
    app.worker.release()
    moved=version==current and model==app.DEFAULT_TRAINING_MODEL and record.is_file()
    if moved:record.replace(current/"trained.json")
    try:
        library.recycle(version)
    except OSError:
        if moved and (current/"trained.json").exists():
            (current/"trained.json").replace(record)
        raise


def manager(s,model):
    import maintenance
    if not model or s.busy or s.chat_busy:
        if model:Messages.showinfo(model,t("작업을 마친 후 열어 주세요.","Finish the current task first."))
        return
    win=Panel(s.root,t("학습 버전과 폴더","Training versions and folders"),"720x530")
    current,folder,_=paths(model)
    ttk.Label(win,text=model,font=("맑은 고딕",12,"bold")).pack(anchor="w")
    ttk.Label(win,text=str(folder),wraplength=625).pack(anchor="w",pady=8)
    def run(fn):
        if s.busy or s.chat_busy:return
        win.destroy()
        def done(_):
            s.load_training_info()
            if not s.exit_pending:manager(s,model)
        s.task(fn,done,blocks_chat=True,label=t("학습 기록 정리 중","Updating training records"))
    def switch(default=False):
        parent=None if default else filedialog.askdirectory(parent=win)
        if not default and not parent:return
        msg=t("처음 지정한 폴더에는 현재 버전과 기존 학습 기록을 복사합니다. 이미 사용한 폴더는 그곳의 기록을 엽니다. 계속할까요?",
              "A new location receives a copy of current data. An existing location opens its own history. Continue?")
        if Messages.askyesno(model,msg,parent=win):run(lambda:change_folder(model,parent))
    def open_folder():
        folder.mkdir(parents=True,exist_ok=True)
        os.startfile(str(folder))
    controls=ttk.Frame(win)
    controls.pack(fill="x",pady=5)
    for title,command in [(t("폴더 변경","Change folder"),switch),(t("폴더 열기","Open folder"),open_folder),
                          (t("기본 위치로 전환","Use default location"),lambda:switch(True))]:
        ttk.Button(controls,text=title,command=command).pack(side="left",padx=3)
    buttons=ttk.Frame(win)
    buttons.pack(side="bottom",fill="x",pady=10)
    items=tk.Listbox(win,font=("맑은 고딕",11),exportselection=False,bd=0,highlightthickness=0)
    items.pack(fill="both",expand=True,pady=6)
    entries=[]
    def refresh(selected=None):
        entries.clear()
        items.delete(0,"end")
        if (current/"adapter_config.json").exists():entries.append(current)
        entries.extend(sorted((p.parent for p in folder.glob("*/adapter_config.json")),reverse=True))
        for path in entries:
            title=label(path)
            if path==current:
                title=t("현재 버전","Current")+("  ·  "+title if title!=path.name else "")
            items.insert("end",title)
        if entries:
            i=entries.index(selected) if selected in entries else 0
            items.selection_set(i)
            items.see(i)
        else:items.insert("end",t("첫 학습이 완료되면 버전이 표시됩니다.","Complete a training run to create a version."))
    def act(action):
        if not entries or not items.curselection() or s.busy:return
        path=entries[items.curselection()[0]]
        title=label(path)
        if action=="restore":
            if path!=current and Messages.askyesno(model,t("현재 버전을 보관하고 복원할까요?","Archive the current version and restore?"),parent=win):
                run(lambda:maintenance.restore(model,path))
        elif action=="delete":
            if Messages.askyesno(model,title+"\n"+t("선택한 버전의 가중치와 기록을 휴지통으로 이동할까요?","Move this version and its records to the Recycle Bin?"),parent=win):
                run(lambda:remove(model,path))
        else:
            suggested=title+(t(" 복사본"," copy") if action=="duplicate" else "")
            name=askstring(model,t("버전 이름","Version name"),initialvalue=suggested,parent=win)
            if not name:return
            if action=="duplicate":
                run(lambda:duplicate(model,path,name))
            else:
                try:
                    rename(path,name)
                    refresh(path)
                except (ValueError,OSError) as error:
                    Messages.showerror(model,str(error),parent=win)
    for action,title in [("restore",t("복원","Restore")),("rename",t("이름 변경","Rename")),
                         ("duplicate",t("복제","Duplicate")),("delete",t("삭제","Delete"))]:
        ttk.Button(buttons,text=title,command=lambda a=action:act(a)).pack(side="left",padx=4)
    refresh()
