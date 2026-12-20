import json, hashlib, os, sys, subprocess, threading, urllib.request, zipfile, shutil, webbrowser
import sqlite3, secrets, hmac, tempfile
from http.cookies import SimpleCookie
from pathlib import Path
from http.server import ThreadingHTTPServer
import core

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
MODEL_SOURCES = {
    "Qwen3-0.6B": ("ggml-org/Qwen3-0.6B-GGUF", "Qwen3-0.6B-Q4_0.gguf"),
    "Qwen3-1.7B": ("ggml-org/Qwen3-1.7B-GGUF", "Qwen3-1.7B-Q4_K_M.gguf"),
    "Qwen3-4B": ("ggml-org/Qwen3-4B-GGUF", "Qwen3-4B-Q4_K_M.gguf"),
    "Llama-3.2-3B-Instruct": ("bartowski/Llama-3.2-3B-Instruct-GGUF", "Llama-3.2-3B-Instruct-Q4_K_M.gguf"),
    "Phi-4-mini-instruct": ("bartowski/microsoft_Phi-4-mini-instruct-GGUF", "microsoft_Phi-4-mini-instruct-Q4_K_M.gguf"),
    "Gemma-3-4B-it": ("bartowski/google_gemma-3-4b-it-GGUF", "google_gemma-3-4b-it-Q4_K_M.gguf"),
    "Gemma-4-E2B": ("bartowski/google_gemma-4-E2B-it-GGUF", "google_gemma-4-E2B-it-Q4_K_M.gguf"),
    "Gemma-4-E4B": ("bartowski/google_gemma-4-E4B-it-GGUF", "google_gemma-4-E4B-it-Q4_K_M.gguf"),
    "Ministral-3-3B": ("bartowski/mistralai_Ministral-3-3B-Instruct-2512-GGUF", "Ministral-3-3B-Instruct-2512-Q4_K_M.gguf"),
}
import urllib.parse
QUANTS = ["Q3_K_M","Q4_K_M","Q5_K_M","Q6_K","Q8_0"]
VARIANTS = {}
VARIANT_SIZES = {}
variant_lock = threading.Lock()
def variants(name):
    repo,_=MODEL_SOURCES[name]
    req=urllib.request.Request("https://huggingface.co/api/models/"+repo+"?blobs=true",headers={"User-Agent":"MSS-AI-Studio"})
    with urllib.request.urlopen(req,timeout=20) as r: files=json.load(r).get("siblings",[])
    found={}
    for q in QUANTS:
        matches=[f["rfilename"] for f in files if f.get("rfilename","").endswith("-"+q+".gguf")
                 and "/" not in f["rfilename"] and not f["rfilename"].lower().startswith(("mmproj","mtp-"))]
        if matches:
            key=name+"|"+q
            with variant_lock:
                filename=sorted(matches)[0]
                VARIANTS[key]=(repo,filename)
                VARIANT_SIZES[key]=next((f.get("size",0) for f in files if f.get("rfilename")==filename),0)
            found[q]=key
    return found
MODELS = list(MODEL_SOURCES)
jobs = {"status": "준비 완료", "busy": False, "percent": None}
progress_hook = None
def run_hidden(*args, **kwargs):
    return subprocess.run(*args, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0), **kwargs)
trained_file = ROOT / "trained.json"
DB = ROOT / "accounts.sqlite3"
def db():
    c=sqlite3.connect(DB,timeout=15)
    c.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT UNIQUE, salt BLOB, hash BLOB, admin INTEGER)")
    c.execute("CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, uid INTEGER, expires INTEGER)")
    c.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, uid INTEGER, role TEXT, content TEXT)")
    return c
def password_hash(p,salt):
    return hashlib.pbkdf2_hmac("sha256",p.encode(),salt,600000)
def digest(row):
    return hashlib.sha256(json.dumps([row["question"], row["answer"]], ensure_ascii=False).encode()).hexdigest()
def trained():
    try: return set(json.loads(trained_file.read_text(encoding="utf-8")))
    except FileNotFoundError: return set()
def job(fn):
    if jobs["busy"]: raise ValueError("작업이 진행 중입니다.")
    jobs.update(busy=True, status="작업 시작", percent=None)
    def run():
        try: fn(); jobs["status"] = "완료"
        except Exception as e: jobs["status"] = "오류: " + str(e)
        finally: jobs["busy"] = False
    threading.Thread(target=run, daemon=True).start()
def download(url, path):
    req = urllib.request.Request(url, headers={"User-Agent":"MyAI-Studio"})
    with urllib.request.urlopen(req, timeout=45) as r, open(path, "wb") as f:
        total=int(r.headers.get("Content-Length",0))
        done=0
        jobs["percent"]=0 if total else None
        while True:
            chunk=r.read(1024*1024)
            if not chunk: break
            f.write(chunk);done+=len(chunk)
            if total:
                fraction=min(1,done/total)
                batch=jobs.get("batch")
                jobs["percent"]=round((batch[0]+fraction)*100/batch[1]) if batch else round(fraction*100)
                if progress_hook:
                    progress_hook(done,total)
        if total and done!=total: raise IOError("다운로드가 중단되었습니다.")
        jobs["percent"]=100
def runtime():
    jobs["status"] = "llama.cpp 다운로드 중"
    req = urllib.request.Request("https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=30",
                                 headers={"User-Agent":"MyAI-Studio"})
    with urllib.request.urlopen(req,timeout=30) as r: releases = json.load(r)
    main=[]; extras=[]
    for release in releases:
        cuda = [a for a in release["assets"] if "win" in a["name"].lower() and "x64" in a["name"].lower()
                and "cuda" in a["name"].lower() and "12." in a["name"] and a["name"].endswith(".zip")]
        main = [a for a in cuda if "cudart" not in a["name"].lower()]
        extras = [a for a in cuda if "cudart" in a["name"].lower()]
        if main and extras:
            version = next((v for v in ["12.4","12.8","12.6","12.9"] if v in main[0]["name"]),None)
            if version:
                main=[a for a in main if version in a["name"]]
                extras=[a for a in extras if version in a["name"]]
                if main and extras: break
        main=[]; extras=[]
    if not main: raise ValueError("CUDA 12 x64 배포를 찾지 못했습니다. 기존 runtime을 사용하세요.")
    dest = ROOT / "runtime"; dest.mkdir(exist_ok=True)
    # Stage all files before replacing the installed runtime.
    with tempfile.TemporaryDirectory(prefix="runtime-stage-",dir=ROOT) as stage:
        stage=Path(stage)
        unpack=stage/"files";unpack.mkdir()
        packages=[main[0]] + extras[:1]
        for index,a in enumerate(packages):
            global progress_hook
            previous_hook=progress_hook
            if previous_hook:
                progress_hook=lambda done,total,i=index: previous_hook(
                    "CUDA 패키지 다운로드 중 · "+str(i+1)+"/"+str(len(packages))+
                    " · "+str(round(done/1048576))+"/"+str(round(total/1048576))+" MB",
                    40+int(20*(i+done/total)/len(packages)))
            tmp=stage/"download.zip"
            try: download(a["browser_download_url"],tmp)
            finally: progress_hook=previous_hook
            if not zipfile.is_zipfile(tmp):
                raise IOError("ZIP 다운로드가 불완전합니다. 다시 설치하세요.")
            with zipfile.ZipFile(tmp) as z:
                bad=z.testzip()
                if bad: raise IOError("손상된 ZIP 항목: "+bad)
                for entry in z.infolist():
                    name=Path(entry.filename.replace("\\","/")).name
                    if name.lower().endswith((".dll",".exe")):
                        with z.open(entry) as src, (unpack/name).open("wb") as out:
                            shutil.copyfileobj(src,out)
            tmp.unlink()
        required=["llama-server.exe","ggml-cuda.dll","cudart64_12.dll","cublas64_12.dll","cublasLt64_12.dll"]
        available={p.name.lower() for p in unpack.iterdir()}
        if any(n.lower() not in available for n in required):
            raise IOError("CUDA 실행 파일 일부가 배포 ZIP에 없습니다.")
        for p in unpack.iterdir(): shutil.copy2(p,dest/p.name)
def fetch_model(name):
    jobs["status"] = name + " 다운로드 중"
    repo, file = VARIANTS[name] if name in VARIANTS else MODEL_SOURCES[name]
    folder = ROOT/"models"; folder.mkdir(exist_ok=True)
    if (folder/file).exists(): return
    tmp = folder/(file+".part")
    download("https://huggingface.co/"+repo+"/resolve/main/"+file, tmp)
    tmp.rename(folder/file)
def fetch_batch(names):
    try:
        for i,name in enumerate(names):
            jobs["batch"]=(i,len(names))
            fetch_model(name)
            jobs["percent"]=round((i+1)*100/len(names))
    finally: jobs.pop("batch",None)
def trainenv():
    jobs["status"] = "GPU 학습 환경 설치 중"
    v = ROOT/".venv"/"Scripts"/"python.exe"
    if not v.exists(): run_hidden([sys.executable, "-m", "venv", str(ROOT/".venv")], check=True)
    for args in [["torch","--index-url","https://download.pytorch.org/whl/cu128"],
                 ["torchao"],["unsloth","accelerate"]]:
        run_hidden([str(v),"-m","pip","install",*args],check=True)
    run_hidden([str(v),"-c","import torch; assert torch.cuda.is_available()"],check=True)
def train():
    data = core.rows()
    if not data: raise ValueError("학습 데이터가 없습니다.")
    v = ROOT/".venv"/"Scripts"/"python.exe"
    jobs["status"] = "학습 중"
    run_hidden([str(v),"-u",str(ROOT/"train_lora.py")],check=True)
    trained_file.write_text(json.dumps(sorted(trained() | {digest(r) for r in data})),encoding="utf-8")

class Handler(core.Handler):
    def user(self):
        try:
            cookie=SimpleCookie(self.headers.get("Cookie",""))
            token=cookie["myai_session"].value
            import time
            with db() as c:
                return c.execute("SELECT users.id,name,admin FROM sessions JOIN users ON users.id=sessions.uid WHERE token=? AND expires>?",(token,int(time.time()))).fetchone()
        except (KeyError,ValueError): return None
    def authenticated(self):
        u=self.user()
        if not u: self.reply({"error":"로그인이 필요합니다."},401)
        return u
    def do_GET(self):
        if self.path.startswith("/variants?"):
            try:
                name=urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)["name"][0]
                if name not in MODEL_SOURCES: raise ValueError("모델을 찾을 수 없습니다.")
                result=variants(name)
                self.reply({"variants":result,"files":{q:VARIANTS[k][1] for q,k in result.items()},
                            "sizes":{q:VARIANT_SIZES[k] for q,k in result.items()}})
            except Exception as e: self.reply({"error":str(e)},400)
        elif self.path == "/":
            data=(ROOT/"index.html").read_bytes()
            self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8")
            self.end_headers(); self.wfile.write(data)
        elif self.path == "/me":
            u=self.user()
            self.reply({"user": {"name":u[1],"admin":bool(u[2])} if u else None})
        elif not self.authenticated(): return
        elif self.path == "/history":
            with db() as c:
                items=c.execute("SELECT role,content FROM messages WHERE uid=? ORDER BY id",(self.user()[0],)).fetchall()
            self.reply([{"role":r,"content":t} for r,t in items])
        elif self.path == "/catalog":
            seen=trained()
            self.reply({"catalog":MODELS,"sources":MODEL_SOURCES,"models":core.models(),"rows":[dict(r,trained=digest(r) in seen) for r in core.rows()] if self.user()[2] else [],
                        "job":jobs,"runtime":(ROOT/"runtime"/"llama-server.exe").exists()})
        elif self.path == "/export":
            self.reply({"error":"POST 사용"},405)
        elif self.user()[2]: super().do_GET()
        else: self.reply({"error":"권한 없음"},403)
    def do_POST(self):
        if self.path in ("/login","/register","/logout","/history","/history/clear"):
            try:
                if self.headers.get("Origin") != "http://127.0.0.1:8765": raise ValueError("잘못된 요청")
                size=int(self.headers.get("Content-Length",0))
                if size>1000000: raise ValueError("요청이 너무 큽니다.")
                b=json.loads(self.rfile.read(size) or b"{}")
                import time
                if self.path in ("/login","/register"):
                    name=b.get("name","").strip(); p=b.get("password","")
                    if not 1<=len(name)<=64 or not 8<=len(p)<=256: raise ValueError("이름과 8자 이상 비밀번호를 입력하세요.")
                    with db() as c:
                        if self.path=="/register":
                            salt=secrets.token_bytes(16)
                            admin=not c.execute("SELECT 1 FROM users LIMIT 1").fetchone()
                            c.execute("INSERT INTO users(name,salt,hash,admin) VALUES(?,?,?,?)",(name,salt,password_hash(p,salt),int(admin)))
                        row=c.execute("SELECT id,salt,hash FROM users WHERE name=?",(name,)).fetchone()
                        if not row or not hmac.compare_digest(password_hash(p,row[1]),row[2]): raise ValueError("로그인 정보가 올바르지 않습니다.")
                        token=secrets.token_urlsafe(32)
                        c.execute("INSERT INTO sessions VALUES(?,?,?)",(token,row[0],int(time.time())+86400))
                    data=b'{"ok":true}'
                    self.send_response(200);self.send_header("Content-Type","application/json")
                    self.send_header("Set-Cookie","myai_session="+token+"; HttpOnly; SameSite=Strict; Path=/; Max-Age=86400")
                    self.end_headers();self.wfile.write(data);return
                u=self.authenticated()
                if not u:return
                with db() as c:
                    if self.path=="/logout":
                        cookie=SimpleCookie(self.headers.get("Cookie",""))
                        c.execute("DELETE FROM sessions WHERE token=?",(cookie["myai_session"].value,))
                    elif self.path=="/history/clear": c.execute("DELETE FROM messages WHERE uid=?",(u[0],))
                    else:
                        if b.get("role") not in ("user","assistant") or not isinstance(b.get("content"),str): raise ValueError("대화 형식 오류")
                        c.execute("INSERT INTO messages(uid,role,content) VALUES(?,?,?)",(u[0],b["role"],b["content"]))
                self.reply({"ok":True});return
            except (ValueError,sqlite3.Error,KeyError) as e:
                self.reply({"error":"이미 존재하는 계정입니다." if isinstance(e,sqlite3.IntegrityError) else str(e)},400);return
        u=self.authenticated()
        if not u:return
        if self.path!="/chat" and not u[2]:
            self.reply({"error":"관리자만 사용할 수 있습니다."},403);return
        if self.path not in ("/job","/export"):
            return super().do_POST()
        try:
            if self.headers.get("Origin") != "http://127.0.0.1:8765": raise ValueError("잘못된 요청")
            b=json.loads(self.rfile.read(min(int(self.headers.get("Content-Length",0)),1000000)))
            if self.path=="/export":
                rows=core.rows(); seen=trained(); mode=b["mode"]
                if mode=="trained": rows=[r for r in rows if digest(r) in seen]
                if mode=="new": rows=[r for r in rows if digest(r) not in seen]
                if mode=="selected": rows=[r for r in rows if digest(r) in b.get("ids",[])]
                self.reply(rows); return
            action=b["action"]
            if action=="runtime": job(runtime)
            elif action=="environment": job(trainenv)
            elif action=="train": job(train)
            elif action=="download" and (b["name"] in MODELS or b["name"] in VARIANTS): job(lambda:fetch_model(b["name"]))
            elif action=="batch":
                names=list(dict.fromkeys(b.get("names",[])))
                if not names or any(n not in MODELS and n not in VARIANTS for n in names): raise ValueError("모델을 선택하세요.")
                job(lambda:fetch_batch(names))
            else: raise ValueError("잘못된 작업")
            self.reply({"ok":True})
        except Exception as e: self.reply({"error":str(e)},400)

if __name__=="__main__":
    http=ThreadingHTTPServer(("127.0.0.1",8765),Handler)
    threading.Timer(1,lambda:webbrowser.open("http://127.0.0.1:8765/")).start()
    try: http.serve_forever()
    finally:
        if core.server and core.server.poll() is None: core.server.terminate()
