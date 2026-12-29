import json, uuid, threading, webbrowser, sqlite3
from pathlib import Path
from http.cookies import SimpleCookie
from http.server import ThreadingHTTPServer
import app

ROOT=Path(__file__).resolve().parent
FOLDER=ROOT/"profiles"
FOLDER.mkdir(exist_ok=True)
lock=threading.RLock()
def save_profile(p):
    path=FOLDER/(p["id"]+".json")
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(p,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    tmp.replace(path)
def merge_memory(p):
    if "active_skills" not in p:
        p["active_skills"]=[name for name,skill in p.get("skills",{}).items() if skill.get("on")]
    legacy=p.pop("personal_settings","")
    if isinstance(legacy,str) and legacy.strip():
        memory=p.get("memory","")
        if not isinstance(memory,str):memory=""
        prior=legacy.strip()
        if "\n"+prior+"\n" not in "\n"+memory+"\n":
            p["memory"]=prior+("\n"+memory if memory else "")
    return p

def profiles():
    result=[]
    for path in FOLDER.glob("*.json"):
        try:
            p=json.loads(path.read_text(encoding="utf-8"))
            if p["id"]==path.stem and len(p["id"])==32 and all(c in "0123456789abcdef" for c in p["id"]):
                result.append(merge_memory(p))
        except (OSError,ValueError,KeyError,TypeError): pass
    return sorted(result,key=lambda p:p["name"])
if not profiles() and (ROOT/"accounts.sqlite3").exists():
    c=sqlite3.connect(ROOT/"accounts.sqlite3")
    try:
        for uid,name in c.execute("SELECT id,name FROM users").fetchall():
            msgs=[{"role":r,"content":t} for r,t in c.execute("SELECT role,content FROM messages WHERE uid=? ORDER BY id",(uid,))]
            save_profile({"id":uuid.uuid4().hex,"name":name,"messages":msgs})
    finally: c.close()
if not profiles():
    save_profile({"id":uuid.uuid4().hex,"name":"기본 프로필","messages":[]})

class Handler(app.Handler):
    def profile(self):
        cookie=SimpleCookie(self.headers.get("Cookie",""))
        key=cookie["myai_profile"].value if "myai_profile" in cookie else ""
        items=profiles()
        return next((p for p in items if p["id"]==key),items[0])
    def user(self):
        p=self.profile()
        return (p["id"],p["name"],1)
    def do_GET(self):
        if self.path=="/me":
            p=self.profile()
            self.reply({"user":{"id":p["id"],"name":p["name"]}});return
        if self.path=="/profiles":
            self.reply([{"id":p["id"],"name":p["name"]} for p in profiles()]);return
        if self.path=="/history":
            self.reply(self.profile()["messages"]);return
        if self.path=="/profile/export":
            self.reply(self.profile());return
        super().do_GET()
    def do_POST(self):
        if self.path not in ("/profile/select","/profile/create","/profile/import","/history","/history/clear","/logout"):
            return super().do_POST()
        try:
            if self.headers.get("Origin")!="http://127.0.0.1:8765": raise ValueError("잘못된 요청")
            size=int(self.headers.get("Content-Length",0))
            if size>20_000_000: raise ValueError("파일이 너무 큽니다.")
            b=json.loads(self.rfile.read(size) or b"{}")
            with lock:
                if self.path=="/profile/select":
                    p=next((p for p in profiles() if p["id"]==b["id"]),None)
                    if not p: raise ValueError("프로필을 찾을 수 없습니다.")
                elif self.path in ("/profile/create","/profile/import"):
                    source=b.get("profile",{}) if self.path=="/profile/import" else b
                    name=source.get("name","").strip()
                    if not 1<=len(name)<=64: raise ValueError("프로필 이름을 확인하세요.")
                    messages=source.get("messages",[])
                    if not isinstance(messages,list) or not all(isinstance(m,dict) and m.get("role") in ("user","assistant") and isinstance(m.get("content"),str) for m in messages):
                        raise ValueError("대화 형식을 확인하세요.")
                    p={"id":uuid.uuid4().hex,"name":name,"messages":messages}
                    save_profile(p)
                elif self.path=="/logout":
                    self.reply({"ok":True});return
                else:
                    p=self.profile()
                    if self.path=="/history/clear": p["messages"]=[]
                    else:
                        if b.get("role") not in ("user","assistant") or not isinstance(b.get("content"),str): raise ValueError("대화 형식 오류")
                        p["messages"].append({"role":b["role"],"content":b["content"]})
                    save_profile(p)
            self.send_response(200);self.send_header("Content-Type","application/json")
            self.send_header("Set-Cookie","myai_profile="+p["id"]+"; HttpOnly; SameSite=Strict; Path=/; Max-Age=31536000")
            self.end_headers();self.wfile.write(b'{"ok":true}')
        except (ValueError,KeyError,TypeError,OSError) as e: self.reply({"error":str(e)},400)

if __name__=="__main__":
    http=ThreadingHTTPServer(("127.0.0.1",8765),Handler)
    threading.Timer(1,lambda:webbrowser.open("http://127.0.0.1:8765/")).start()
    try: http.serve_forever()
    finally:
        if app.core.server and app.core.server.poll() is None: app.core.server.terminate()
