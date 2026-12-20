import json, queue, threading, traceback, subprocess, uuid
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import app
import profile_app as profiles
import core
import urllib.request, webbrowser

VERSION = 13
RELEASE_API = "https://api.github.com/repos/red-clock1234/MSS-AI-STUDIO/releases/latest"
RELEASE_PAGE = "https://github.com/red-clock1234/MSS-AI-STUDIO/releases"

ROOT=Path(__file__).resolve().parent

class Studio:
    def __init__(self,root):
        self.root=root
        root.title("MSS AI Studio")
        root.geometry("1000x700")
        root.configure(bg="#111111")
        style=ttk.Style()
        style.theme_use("clam")
        style.configure(".",background="#f5f5f5",foreground="#161616",font=("맑은 고딕",10))
        style.configure("TButton",padding=8)
        style.configure("TNotebook.Tab",padding=(18,9))
        self.events=queue.Queue()
        self.busy=False
        self.proc=None
        self.history=[]
        self.rows=[]
        self.selected=set()
        self.edit=-1
        self.profile=profiles.profiles()[0]
        ttk.Label(root,text="MSS AI Studio",font=("맑은 고딕",19,"bold")).pack(anchor="w",padx=18,pady=12)
        bar=ttk.Frame(root);bar.pack(fill="x",padx=12)
        self.profilebox=ttk.Combobox(bar,state="readonly",width=24)
        self.profilebox.pack(side="left")
        self.profilebox.bind("<<ComboboxSelected>>",self.switch)
        ttk.Button(bar,text="프로필 추가",command=self.newprofile).pack(side="left")
        ttk.Button(bar,text="프로필 JSON 저장",command=self.exportprofile).pack(side="left")
        ttk.Button(bar,text="프로필 가져오기",command=self.importprofile).pack(side="left")
        tabs=ttk.Notebook(root);tabs.pack(fill="both",expand=True,padx=12,pady=10)
        self.chat=ttk.Frame(tabs,padding=12);self.models=ttk.Frame(tabs,padding=12)
        self.data=ttk.Frame(tabs,padding=12);self.setup=ttk.Frame(tabs,padding=12)
        for frame,title in [(self.chat,"대화"),(self.models,"AI 모델"),(self.data,"학습 데이터"),(self.setup,"설치 및 학습")]:
            tabs.add(frame,text=title)
        self.status=tk.StringVar(value="준비 완료")
        ttk.Label(root,textvariable=self.status).pack(anchor="w",padx=14)
        self.progress=ttk.Progressbar(root,maximum=100)
        self.progress.pack(fill="x",padx=14,pady=8)
        cb=ttk.Frame(self.chat);cb.pack(fill="x")
        self.model=ttk.Combobox(cb,state="readonly",width=55);self.model.pack(side="left",fill="x",expand=True)
        ttk.Button(cb,text="모델 실행",command=self.start).pack(side="left")
        self.messages=tk.Text(self.chat,wrap="word",state="disabled")
        self.messages.pack(fill="both",expand=True,pady=8)
        self.prompt=ttk.Entry(self.chat);self.prompt.pack(side="left",fill="x",expand=True)
        self.prompt.bind("<Return>",lambda e:self.send())
        ttk.Button(self.chat,text="보내기",command=self.send).pack(side="left")
        ttk.Button(self.chat,text="대화 저장 → 학습",command=self.savepair).pack(side="left")
        self.family=ttk.Combobox(self.models,values=app.MODELS,state="readonly")
        self.family.pack(fill="x");self.family.current(0)
        self.family.bind("<<ComboboxSelected>>",lambda e:self.variants())
        ttk.Button(self.models,text="모델 크기 새로고침",command=self.variants).pack(anchor="w",pady=8)
        ttk.Label(self.models,text="선택 형식 · Q3_K_M / Q4_K_M / Q5_K_M / Q6_K / Q8_0 (지원 버전 표시)").pack(anchor="w")
        self.choices=tk.Listbox(self.models,selectmode="multiple",height=8,exportselection=False)
        self.choices.pack(fill="both",expand=True)
        ttk.Button(self.models,text="선택 버전 다운로드",command=self.download).pack(anchor="w",pady=8)
        ttk.Button(self.models,text="GGUF 파일 가져오기",command=self.importmodel).pack(anchor="w")
        self.variantkeys=[]
        self.search=tk.StringVar()
        ttk.Entry(self.data,textvariable=self.search).pack(fill="x")
        self.search.trace_add("write",lambda *a:self.render())
        split=ttk.Panedwindow(self.data,orient="horizontal");split.pack(fill="both",expand=True,pady=8)
        left=ttk.Frame(split);right=ttk.Frame(split)
        split.add(left,weight=1);split.add(right,weight=1)
        self.list=tk.Listbox(left,selectmode="extended",exportselection=False)
        self.list.pack(fill="both",expand=True);self.list.bind("<<ListboxSelect>>",self.select)
        self.visible=[]
        ttk.Button(left,text="선택 일괄 삭제",command=self.remove).pack(side="left")
        ttk.Button(left,text="선택 JSON 내보내기",command=lambda:self.export("selected")).pack(side="left")
        ttk.Label(right,text="질문").pack(anchor="w")
        self.q=ttk.Entry(right);self.q.pack(fill="x")
        ttk.Label(right,text="답변").pack(anchor="w")
        self.a=tk.Text(right,height=7,wrap="word");self.a.pack(fill="both",expand=True)
        self.q.bind("<Return>",lambda e:self.a.focus_set())
        self.a.bind("<Return>",self.enteradd)
        ttk.Button(right,text="추가 / 수정 적용",command=self.add).pack(side="left")
        ttk.Button(right,text="새 항목",command=self.reset).pack(side="left")
        ttk.Button(right,text="추가 학습 시작",command=self.train).pack(side="left")
        ttk.Button(self.data,text="학습 모델 GGUF 내보내기",command=self.exportmodel).pack(anchor="w",pady=5)
        ttk.Button(self.data,text="전체 JSON 내보내기",command=lambda:self.export("all")).pack(side="left")
        ttk.Button(self.data,text="학습 JSON 가져오기",command=self.importdata).pack(side="left")
        ttk.Button(self.setup,text="PyTorch · Unsloth 설치",command=lambda:self.task(app.trainenv)).pack(anchor="w")
        ttk.Button(self.setup,text="GGUF 실행 환경 설치",command=lambda:self.task(app.runtime)).pack(anchor="w")
        ttk.Button(self.setup,text="추가 학습 시작",command=self.train).pack(anchor="w")
        ttk.Button(self.setup,text="학습 모델 GGUF 내보내기",command=self.exportmodel).pack(anchor="w")
        ttk.Button(self.setup,text="오류 로그 열기",command=self.logs).pack(anchor="w")
        self.reload()
        self.loadchat()
        root.protocol("WM_DELETE_WINDOW",self.close)
        root.after(100,self.poll)
        root.after(300,self.variants)
        root.after(1500,self.check_update)

    def check_update(self):
        def check():
            try:
                req=urllib.request.Request(RELEASE_API,headers={"User-Agent":"MSS-AI-Studio"})
                with urllib.request.urlopen(req,timeout=8) as r: release=json.load(r)
                import re
                tag=release.get("tag_name","")
                match=re.fullmatch(r"v?(\d+)",tag)
                if match and int(match.group(1))>VERSION:
                    self.events.put(("update",tag))
            except Exception:
                pass
        threading.Thread(target=check,daemon=True).start()

    def task(self,fn,done=None):
        if self.busy: messagebox.showinfo("작업 중","현재 작업이 끝날 때까지 기다리세요.");return
        self.busy=True;app.jobs["percent"]=None
        self.status.set("작업 중…");self.progress.configure(mode="indeterminate");self.progress.start(12)
        def run():
            try: self.events.put(("done",(done,fn())))
            except Exception: self.events.put(("error",traceback.format_exc()))
        threading.Thread(target=run,daemon=True).start()
    def poll(self):
        if self.busy and app.jobs.get("percent") is not None:
            self.progress.stop()
            self.progress.configure(mode="determinate",value=app.jobs["percent"])
            self.status.set(str(app.jobs["percent"])+"% · "+app.jobs["status"])
        try:
            while True:
                kind,value=self.events.get_nowait()
                if kind=="done":
                    self.busy=False;self.progress.stop();self.status.set("완료")
                    callback,result=value
                    if callback: callback(result)
                elif kind=="error":
                    self.busy=False;self.progress.stop()
                    (ROOT/"error.log").write_text(value,encoding="utf-8")
                    self.status.set("오류 · error.log 확인")
                    messagebox.showerror("상세 오류",value[-1800:]+"\n\n전체 내용은 error.log에 저장했습니다.")
                elif kind=="update":
                    win=tk.Toplevel(self.root);win.title("업데이트 권장")
                    ttk.Label(win,text=value+" 새 버전이 있습니다.").pack(padx=22,pady=16)
                    row=ttk.Frame(win);row.pack(padx=12,pady=10)
                    def open_release():
                        win.destroy();webbrowser.open(RELEASE_PAGE)
                    ttk.Button(row,text="지금 업데이트",command=open_release).pack(side="left")
                    ttk.Button(row,text="나중에",command=win.destroy).pack(side="left",padx=8)
        except queue.Empty: pass
        self.root.after(100,self.poll)
    def reload(self):
        self.profilelist=profiles.profiles()
        self.profilebox["values"]=[p["name"] for p in self.profilelist]
        self.profilebox.current(next((i for i,p in enumerate(self.profilelist) if p["id"]==self.profile["id"]),0))
        self.model["values"]=core.models()
        if core.models(): self.model.current(0)
        try: self.rows=core.rows()
        except Exception: self.rows=[]
        self.visible=[];self.render()
    def switch(self,event=None):
        if self.busy: return
        self.profile=self.profilelist[self.profilebox.current()];self.loadchat()
    def newprofile(self):
        from tkinter.simpledialog import askstring
        name=askstring("프로필","프로필 이름")
        if name:
            self.profile={"id":uuid.uuid4().hex,"name":name,"messages":[]}
            profiles.save_profile(self.profile);self.reload();self.loadchat()
    def loadchat(self):
        self.history=list(self.profile["messages"])
        self.messages.configure(state="normal");self.messages.delete("1.0","end");self.messages.configure(state="disabled")
        for m in self.history: self.line(("나: " if m["role"]=="user" else "AI: ")+m["content"])
    def line(self,s):
        self.messages.configure(state="normal");self.messages.insert("end",s+"\n\n")
        self.messages.see("end");self.messages.configure(state="disabled")
    def start(self):
        name=self.model.get()
        if not name: return
        def run():
            exe=ROOT/"runtime"/"llama-server.exe"
            if not exe.exists(): raise FileNotFoundError("설치 및 학습에서 GGUF 실행 환경을 설치하세요.")
            if self.proc and self.proc.poll() is None: self.proc.terminate();self.proc.wait()
            self.proc=subprocess.Popen([str(exe),"-m",str(ROOT/"models"/name),"--host","127.0.0.1","--port","8080","-ngl","99","-c","2048"],
                cwd=exe.parent,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
            import time,urllib.request
            for _ in range(180):
                if self.proc.poll() is not None: raise RuntimeError("모델 실행 실패. GPU 및 runtime 파일을 확인하세요.")
                try:
                    urllib.request.urlopen("http://127.0.0.1:8080/health",timeout=1).close();return
                except OSError: time.sleep(1)
            raise TimeoutError("모델 로딩 시간 초과")
        self.task(run)
    def send(self):
        q=self.prompt.get().strip()
        if not q or self.busy:return
        if not self.proc or self.proc.poll() is not None:
            messagebox.showinfo("모델","먼저 모델을 실행하세요.");return
        self.prompt.delete(0,"end");self.line("나: "+q)
        self.history.append({"role":"user","content":q});self.savehistory()
        messages=list(self.history[-5:])
        def done(a):
            self.history.append({"role":"assistant","content":a});self.line("AI: "+a);self.savehistory()
        self.task(lambda:core.request_ai(messages),done)
    def savehistory(self):
        self.profile["messages"]=self.history;profiles.save_profile(self.profile)
    def variants(self):
        name=self.family.get()
        def done(v):
            self.variantkeys=list(v.values())
            self.choices.delete(0,"end")
            for q,key in v.items():
                size=app.VARIANT_SIZES.get(key,0)
                self.choices.insert("end",q+(f" · {size/1e9:.2f} GB" if size else ""))
        self.task(lambda:app.variants(name),done)
    def download(self):
        keys=[self.variantkeys[i] for i in self.choices.curselection()]
        if keys:self.task(lambda:app.fetch_batch(keys),lambda _:self.reload())
    def importmodel(self):
        import shutil
        f=filedialog.askopenfilename(filetypes=[("GGUF","*.gguf")])
        if not f:return
        dest=ROOT/"models"/Path(f).name
        if dest.exists():messagebox.showinfo("모델","같은 이름의 파일이 있습니다.");return
        def copy():
            dest.parent.mkdir(exist_ok=True);shutil.copyfile(f,dest)
        self.task(copy,lambda _:self.reload())
    def render(self):
        if not hasattr(self,"list"):return
        self.list.delete(0,"end");self.visible=[]
        for i,r in enumerate(self.rows):
            if self.search.get().lower() in (r["question"]+r["answer"]).lower():
                self.visible.append(i);self.list.insert("end",r["question"]+" | "+r["answer"][:35])
    def select(self,event=None):
        s=self.list.curselection()
        if s:
            self.edit=self.visible[s[0]];r=self.rows[self.edit]
            self.q.delete(0,"end");self.q.insert(0,r["question"])
            self.a.delete("1.0","end");self.a.insert("1.0",r["answer"])
    def reset(self):
        self.edit=-1;self.q.delete(0,"end");self.a.delete("1.0","end")
    def persist(self):
        p=ROOT/"data"/"train.jsonl";p.parent.mkdir(exist_ok=True)
        p.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in self.rows),encoding="utf-8")
        self.render()
    def enteradd(self,e):
        if e.state&1:return
        self.add();return "break"
    def add(self):
        q=self.q.get().strip();a=self.a.get("1.0","end").strip()
        if not q or not a:return
        r={"question":q,"answer":a}
        if self.edit<0:self.rows.append(r)
        else:self.rows[self.edit]=r
        self.persist();self.reset()
    def remove(self):
        ids=[self.visible[i] for i in self.list.curselection()]
        if ids and messagebox.askyesno("삭제","선택 항목을 삭제할까요?"):
            for i in sorted(ids,reverse=True):del self.rows[i]
            self.persist();self.reset()
    def export(self,mode):
        ids=[self.visible[i] for i in self.list.curselection()]
        data=self.rows if mode=="all" else [self.rows[i] for i in ids]
        f=filedialog.asksaveasfilename(initialfile="MSS-AI-Studio-"+mode+".json",defaultextension=".json")
        if f:Path(f).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    def importdata(self):
        f=filedialog.askopenfilename(filetypes=[("JSON","*.json *.jsonl")])
        if not f:return
        try:
            t=Path(f).read_text(encoding="utf-8-sig")
            v=[json.loads(l) for l in t.splitlines() if l.strip()] if f.endswith(".jsonl") else json.loads(t)
            if isinstance(v,dict):v=[v]
            if not all(isinstance(r.get("question"),str) and isinstance(r.get("answer"),str) for r in v):raise ValueError("질문·답변 형식 오류")
            self.rows.extend({"question":r["question"],"answer":r["answer"]} for r in v);self.persist()
        except Exception as e:messagebox.showerror("가져오기",str(e))
    def savepair(self):
        if len(self.history)>=2 and self.history[-1]["role"]=="assistant":
            self.rows.append({"question":self.history[-2]["content"],"answer":self.history[-1]["content"]});self.persist()
    def train(self):
        if messagebox.askyesno("학습","저장된 데이터로 Qwen3 1.7B 추가 학습을 시작할까요?"):self.task(app.train)
    def exportmodel(self):
        from tkinter.simpledialog import askstring
        if not (ROOT/"adapter"/"adapter_config.json").exists():
            messagebox.showinfo("내보내기","먼저 추가 학습을 완료하세요.");return
        if not (ROOT/".venv"/"Scripts"/"python.exe").exists():
            messagebox.showinfo("내보내기","PyTorch · Unsloth 학습 환경을 설치하세요.");return
        quant=askstring("GGUF 크기","q4_k_m (추천), q8_0, f16 중 선택",initialvalue="q4_k_m")
        if quant is None:return
        quant=quant.strip().lower()
        if quant not in ("q4_k_m","q8_0","f16"):
            messagebox.showerror("크기","지원하는 크기를 선택하세요.");return
        folder=filedialog.askdirectory(title="GGUF 저장 위치 선택")
        if not folder:return
        dest=Path(folder)/("MSS-AI-Studio-Qwen3-1.7B-"+quant+"-"+uuid.uuid4().hex[:8])
        if not messagebox.askyesno("내보내기","모델 변환에 인터넷과 추가 디스크 공간이 필요할 수 있습니다. 진행할까요?"):return
        def convert():
            log=ROOT/"gguf-export.log"
            with log.open("w",encoding="utf-8") as f:
                result=subprocess.run([str(ROOT/".venv"/"Scripts"/"python.exe"),str(ROOT/"export_gguf.py"),str(dest),quant],
                    cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
            if result.returncode:
                raise RuntimeError("GGUF 변환 실패. "+str(log)+"\n"+log.read_text(encoding="utf-8",errors="replace")[-1200:])
            return str(dest)
        self.task(convert,lambda path:messagebox.showinfo("내보내기 완료","저장 위치\n"+path))
    def exportprofile(self):
        f=filedialog.asksaveasfilename(initialfile="MSS-AI-Studio-profile.json",defaultextension=".json")
        if f:Path(f).write_text(json.dumps(self.profile,ensure_ascii=False,indent=2),encoding="utf-8")
    def importprofile(self):
        f=filedialog.askopenfilename(filetypes=[("JSON","*.json")])
        if not f:return
        try:
            p=json.loads(Path(f).read_text(encoding="utf-8-sig"))
            if not isinstance(p["name"],str) or not all(m["role"] in ("user","assistant") and isinstance(m["content"],str) for m in p["messages"]):raise ValueError("프로필 형식 오류")
            p={"id":uuid.uuid4().hex,"name":p["name"],"messages":p["messages"]}
            profiles.save_profile(p);self.profile=p;self.reload();self.loadchat()
        except Exception as e:messagebox.showerror("프로필",str(e))
    def logs(self):
        p=ROOT/"error.log"
        messagebox.showinfo("오류 로그",p.read_text(encoding="utf-8")[-3000:] if p.exists() else "저장된 오류가 없습니다.")
    def close(self):
        if self.busy:messagebox.showinfo("작업 중","작업 완료 후 종료하세요.");return
        if self.proc and self.proc.poll() is None:self.proc.terminate()
        self.root.destroy()

if __name__=="__main__":
    root=tk.Tk()
    Studio(root)
    root.mainloop()
