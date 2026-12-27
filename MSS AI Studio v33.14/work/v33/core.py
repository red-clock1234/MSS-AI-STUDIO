import json
import subprocess
import threading
import webbrowser
import time
import sys
import shutil
import urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "train.jsonl"
model = None
server = None
training = None
log = []
lock = threading.Lock()


def rows(path=None):
    source=DATA if path is None else path
    return [json.loads(s) for s in source.read_text(encoding="utf-8-sig").splitlines() if s.strip()] if source.exists() else []


def models():
    import catalog
    return sorted(p.name for p in (ROOT / "models").glob("*.gguf") if catalog.visible(p))


def request_ai(messages, *, enable_thinking=False):
    def request(context):
        data = json.dumps({"model": "local", "messages": context, "max_tokens": 512,
                           "chat_template_kwargs": {"enable_thinking": enable_thinking}}).encode()
        req = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions", data=data,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=180) as response:
            return json.load(response)["choices"][0]["message"]["content"]

    try:
        return request(messages)
    except urllib.error.HTTPError as error:
        if error.code != 400 or len(messages) < 2 or messages[0]["role"] != "system" or messages[1]["role"] != "user":
            raise
        detail = error.read(4096).decode("utf-8", "replace").lower()
        if not any(term in detail for term in ("system role", "system message", "roles must alternate", "only user", "role system")):
            raise
        # Some chat templates accept user/assistant roles only.
        first = dict(messages[1], content=messages[0]["content"] + "\n\n" + messages[1]["content"])
        return request([first, *messages[2:]])


def monitor(proc):
    for line in proc.stdout:
        log.append(line.rstrip())
        if len(log) > 300:
            del log[:100]
    proc.wait()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def reply(self, obj, status=200):
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            data = (ROOT / "web.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(data)
        elif self.path == "/state":
            self.reply({"models": models(), "rows": rows(), "active": model,
                        "training": bool(training and training.poll() is None), "log": log[-30:]})
        else:
            self.reply({"error": "없음"}, 404)

    def do_POST(self):
        global server, model, training
        # Only requests from the local page are accepted.
        if self.headers.get("Origin") != "http://127.0.0.1:8765":
            self.reply({"error": "잘못된 요청"}, 403)
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if self.path.startswith("/upload?"):
                name = unquote(self.path.split("?", 1)[1])
                if Path(name).name != name or "/" in name or "\\" in name or not name.lower().endswith(".gguf"):
                    raise ValueError("GGUF 파일 이름을 확인하세요.")
                if not 0 < size <= 20_000_000_000:
                    raise ValueError("파일 크기를 확인하세요.")
                folder = ROOT / "models"
                folder.mkdir(exist_ok=True)
                dest = folder / name
                if dest.exists():
                    raise ValueError("같은 이름의 모델이 있습니다.")
                temp = dest.with_suffix(".uploading")
                try:
                    with temp.open("xb") as f:
                        remaining = size
                        while remaining:
                            chunk = self.rfile.read(min(1024 * 1024, remaining))
                            if not chunk:
                                raise ValueError("업로드가 중단되었습니다.")
                            f.write(chunk)
                            remaining -= len(chunk)
                    temp.rename(dest)
                except Exception:
                    temp.unlink(missing_ok=True)
                    raise
                self.reply({"ok": True})
                return
            if size > 10_000_000:
                raise ValueError("파일이 너무 큽니다.")
            body = json.loads(self.rfile.read(size) or b"{}")
            if self.path == "/browse-model":
                python = Path(sys.executable)
                if python.name.lower() == "pythonw.exe":
                    python = python.with_name("python.exe")
                picker = ("import tkinter as t; from tkinter import filedialog; "
                          "r=t.Tk(); r.withdraw(); r.attributes('-topmost',True); "
                          "p=filedialog.askopenfilename(title='GGUF 모델 선택',"
                          "filetypes=[('GGUF 모델','*.gguf')]); "
                          "print(p.encode('utf-8').hex()); r.destroy()")
                result = subprocess.run([str(python), "-c", picker], capture_output=True,
                                        text=True, check=True)
                selected = bytes.fromhex(result.stdout.strip()).decode("utf-8")
                if not selected:
                    self.reply({"cancelled": True})
                    return
                src = Path(selected)
                if src.suffix.lower() != ".gguf":
                    raise ValueError("GGUF 파일을 선택하세요.")
                folder = ROOT / "models"
                folder.mkdir(exist_ok=True)
                dest = folder / src.name
                if src.resolve() != dest.resolve():
                    if dest.exists():
                        raise ValueError("같은 이름의 모델이 이미 있습니다.")
                    temp = dest.with_suffix(".copying")
                    try:
                        shutil.copyfile(src, temp)
                        temp.rename(dest)
                    except Exception:
                        temp.unlink(missing_ok=True)
                        raise
                self.reply({"ok": True})
                return
            elif self.path == "/data":
                items = body["rows"]
                if not isinstance(items, list) or not all(isinstance(x, dict) and
                    isinstance(x.get("question"), str) and isinstance(x.get("answer"), str)
                    and x["question"].strip() and x["answer"].strip() for x in items):
                    raise ValueError("질문과 답변을 확인하세요.")
                if training and training.poll() is None:
                    raise ValueError("학습 중에는 데이터를 저장할 수 없습니다.")
                DATA.parent.mkdir(exist_ok=True)
                DATA.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items), encoding="utf-8")
            elif self.path == "/start":
                name = body["name"]
                if name not in models():
                    raise ValueError("모델을 선택하세요.")
                if server and server.poll() is None:
                    server.terminate()
                    server.wait(timeout=15)
                import app
                exe = app.runtime_dir() / "llama-server.exe"
                if not exe.exists():
                    raise ValueError("runtime에 llama-server.exe가 필요합니다.")
                import app
                server = subprocess.Popen([str(exe), "-m", str(ROOT / "models" / name),
                    "--host", "127.0.0.1", "--port", "8080", "-ngl", app.gpu_layers(), "-c", "2048"],
                    cwd=exe.parent, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW)
                model = name
            elif self.path == "/chat":
                if not server or server.poll() is not None:
                    raise ValueError("먼저 모델을 실행하세요.")
                self.reply({"answer": request_ai(body["messages"])})
                return
            elif self.path == "/stop":
                if server and server.poll() is None:
                    server.terminate()
                model = None
            elif self.path == "/quit":
                if training and training.poll() is None:
                    raise ValueError("학습 중에는 종료할 수 없습니다.")
                if server and server.poll() is None:
                    server.terminate()
                threading.Thread(target=self.server.shutdown, daemon=True).start()
            elif self.path == "/train":
                if training and training.poll() is None:
                    raise ValueError("이미 학습 중입니다.")
                python = ROOT / ".venv" / "Scripts" / "python.exe"
                if not python.exists():
                    raise ValueError(".venv 학습 환경이 필요합니다. 기존 README.md를 참고하세요.")
                log.clear()
                training = subprocess.Popen([str(python), "-u", str(ROOT / "train_lora.py")],
                    cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", errors="replace")
                threading.Thread(target=monitor, args=(training,), daemon=True).start()
            else:
                raise ValueError("알 수 없는 기능")
            self.reply({"ok": True})
        except Exception as e:
            self.reply({"error": str(e)}, 400)


if __name__ == "__main__":
    http = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    threading.Timer(1, lambda: webbrowser.open("http://127.0.0.1:8765")).start()
    try:
        http.serve_forever()
    finally:
        if server and server.poll() is None:
            server.terminate()
