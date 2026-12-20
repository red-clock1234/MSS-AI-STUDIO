import base64, io, os, sys, zipfile, subprocess, threading, shutil
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

PAYLOAD = "__PAYLOAD__"
root=tk.Tk()
root.title("MSS AI Studio 설치")
root.geometry("600x390")
target=tk.StringVar(value=str(Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "MSSAIStudio"))
legacy=tk.StringVar()
gpu=tk.BooleanVar(value=True)
model=tk.BooleanVar(value=False)
status=tk.StringVar(value="설치 위치를 선택하세요.")
percent=tk.IntVar(value=0)
def choose(var):
    p=filedialog.askdirectory()
    if p: var.set(p)
ttk.Label(root,text="MSS AI Studio 설치",font=("Malgun Gothic",18,"bold")).pack(pady=12)
for label,var in [("설치 폴더",target),("기존 MyAI 폴더 가져오기 (선택)",legacy)]:
    ttk.Label(root,text=label).pack(anchor="w",padx=15)
    row=ttk.Frame(root);row.pack(fill="x",padx=15,pady=3)
    ttk.Entry(row,textvariable=var).pack(side="left",fill="x",expand=True)
    ttk.Button(row,text="찾기",command=lambda v=var:choose(v)).pack(side="right")
ttk.Checkbutton(root,text="Python · PyTorch · Unsloth GPU 학습 환경 설치",variable=gpu).pack(anchor="w",padx=15)
ttk.Label(root,text="AI 모델은 설치 후 앱의 AI 모델 탭에서 선택합니다.").pack(anchor="w",padx=15)
ttk.Label(root,textvariable=status,wraplength=560).pack(pady=8)
ttk.Progressbar(root,maximum=100,variable=percent).pack(fill="x",padx=18)
percent_label=ttk.Label(root,text="0%");percent_label.pack()
def install():
    dest=Path(target.get()).resolve()
    old=Path(legacy.get()).resolve() if legacy.get().strip() else None
    def is_mss_folder(folder):
        return (folder/"app.py").is_file() and (folder/"core.py").is_file() and (
            (folder/"profile_app.py").is_file() or (folder/"desktop.py").is_file())
    updating=is_mss_folder(dest)
    if not updating and dest.exists() and any(dest.iterdir()):
        base=dest/"MSS-AI-Studio"
        dest=base
        n=2
        while dest.exists() and not is_mss_folder(dest) and any(dest.iterdir()):
            dest=base.with_name("MSS-AI-Studio-"+str(n));n+=1
        updating=is_mss_folder(dest)
        target.set(str(dest))
    if updating:
        if not messagebox.askyesno("자동 업데이트","기존 MSS AI Studio를 자동 업데이트할까요?\n\n프로그램 파일만 교체하고 모델, 프로필, 학습 데이터와 환경은 유지합니다. 실행 중인 MSS AI Studio를 먼저 종료하세요."):return
    elif not messagebox.askyesno("설치 시작","선택한 항목을 설치합니다. GPU 패키지는 수 GB를 다운로드할 수 있습니다. 계속할까요?"):return
    btn.configure(state="disabled")
    install_gpu, install_model = gpu.get() and not updating, model.get() and not updating
    def update(s,n):
        root.after(0,lambda:(status.set(s),percent.set(n),percent_label.configure(text=str(n)+"% · 단계 진행률")))
    def worker():
        try:
            update("프로그램 파일 설치 중…",10)
            dest.mkdir(parents=True,exist_ok=True)
            if updating:
                from datetime import datetime
                backup=dest/("code-backup-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
                backup.mkdir()
                with zipfile.ZipFile(io.BytesIO(base64.b64decode(PAYLOAD))) as z:
                    for name in z.namelist():
                        if name not in ("app.py","core.py","profile_app.py","desktop.py","train_lora.py","export_gguf.py","index.html"): continue
                        if (dest/name).exists(): shutil.copy2(dest/name,backup/name)
                        (dest/name).write_bytes(z.read(name))
            else:
                with zipfile.ZipFile(io.BytesIO(base64.b64decode(PAYLOAD))) as z: z.extractall(dest)
            update("기존 데이터 가져오는 중…",25)
            if old and old!=dest and not updating:
                for name in ["data","models","runtime","adapter","trained.json","profiles"]:
                    src=old/name; out=dest/name
                    if src.is_dir(): shutil.copytree(src,out,dirs_exist_ok=True)
                    elif src.is_file(): shutil.copy2(src,out)
                if (old/"accounts.sqlite3").exists() and not (dest/"profiles").exists():
                    import sqlite3, uuid, json
                    folder=dest/"profiles";folder.mkdir()
                    conn=sqlite3.connect((old/"accounts.sqlite3").as_uri()+"?mode=ro",uri=True)
                    try:
                        for uid,name in conn.execute("SELECT id,name FROM users").fetchall():
                            msgs=[{"role":r,"content":t} for r,t in conn.execute("SELECT role,content FROM messages WHERE uid=? ORDER BY id",(uid,))]
                            key=uuid.uuid4().hex
                            (folder/(key+".json")).write_text(json.dumps({"id":key,"name":name,"messages":msgs},ensure_ascii=False,indent=2),encoding="utf-8")
                    finally: conn.close()
            sys.path.insert(0,str(dest))
            import app
            app.progress_hook=lambda s,n:update(s,n)
            if install_gpu:
                update("PyTorch · Unsloth GPU 학습 환경 설치 중…",45); app.trainenv()
            if install_model:
                update("모델 다운로드 중…",80); app.fetch_model("Qwen3-1.7B")
            update("바로가기 생성 중…",90)
            pythonw=Path(sys.executable).with_name("pythonw.exe")
            if not pythonw.exists(): pythonw=Path(sys.executable)
            env=os.environ.copy()
            env.update(MYAI_TARGET=str(dest),MYAI_PYTHON=str(pythonw))
            ps="""$s=New-Object -ComObject WScript.Shell;$l=$s.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'MSS AI Studio.lnk'));$l.TargetPath=$env:MYAI_PYTHON;$l.Arguments='"'+(Join-Path $env:MYAI_TARGET 'desktop.py')+'"';$l.WorkingDirectory=$env:MYAI_TARGET;$l.Save()"""
            subprocess.run(["powershell","-NoProfile","-Command",ps],env=env,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
            update("설치 완료",100)
            root.after(0,lambda:(messagebox.showinfo("완료","바탕화면에 MSS AI Studio 바로가기를 만들었습니다."),root.destroy()))
        except Exception as e:
            import traceback
            msg=str(e)
            log=Path(target.get())/"setup-error.log"
            try: log.write_text(traceback.format_exc(),encoding="utf-8")
            except OSError: pass
            root.after(0,lambda:(status.set("설치 오류: "+msg),btn.configure(state="normal"),
                messagebox.showerror("설치 상세 오류",msg+"\\n로그: "+str(log))))
    threading.Thread(target=worker,daemon=True).start()
btn=ttk.Button(root,text="설치 시작",command=install);btn.pack(pady=5)
root.mainloop()
