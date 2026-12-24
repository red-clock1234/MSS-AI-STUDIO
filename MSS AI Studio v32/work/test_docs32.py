from pathlib import Path
import sys,tempfile,tkinter as tk,json,time
from tkinter import ttk
from unittest.mock import patch
work=Path(__file__).resolve().parent
sys.path.insert(0,str(work/'v32'))
import app,core,workspace,knowledge,profile_app,desktop,webdoc,inline

def find(root,cls):
    for c in root.winfo_children():
        if isinstance(c,cls):yield c
        yield from find(c,cls)
def click(widget,text):
    b=next(b for b in find(widget,ttk.Button) if b["text"]==text)
    assert b.winfo_ismapped(),text
    b.invoke()
def pump(condition):
    end=time.monotonic()+5
    while time.monotonic()<end:
        root.update()
        if condition():return
        time.sleep(.04)
    raise AssertionError("timeout")
with tempfile.TemporaryDirectory(dir=work) as folder:
    base=Path(folder)
    app.ROOT=core.ROOT=desktop.ROOT=base
    core.DATA=base/'data/train.jsonl'
    profile_app.FOLDER=base/'profiles'
    profile_app.FOLDER.mkdir()
    profile_app.save_profile(dict(id='a'*32,name='test',messages=[]))
    (base/'models').mkdir()
    (base/'models'/'sample.gguf').write_bytes(b"GGUF123")
    root=tk.Tk()
    s=desktop.Studio(root)
    root.after_cancel(s.startup_timer)
    root.after_cancel(s.update_timer)
    root.geometry("960x660")
    root.update()
    source=base/'test.txt'
    source.write_text("이번 프로젝트는 해바라기입니다. "*500,encoding="utf8")
    s.ws.settings(1,[source])
    root.update()
    panel=root.grab_current()
    next(find(panel,ttk.Entry)).get()
    entry=next(e for e in find(panel,ttk.Entry) if type(e)==ttk.Entry and e.winfo_ismapped())
    entry.insert(0,"https://www.python.org/about/")
    listing=next(find(panel,tk.Listbox))
    with patch.object(webdoc,"page",return_value=("https://www.python.org/about/","Python is a programming language.")):
        click(panel,"글 가져오기")
        pump(lambda:listing.size()==2)
    listing.selection_set(0)
    combo=next(v for v in find(panel,ttk.Combobox) if v.winfo_ismapped())
    combo.current(1)
    def respond(self,messages,**kw):
        assert '해바라기' in messages[0]['content']
        if "valid" in messages[0]["content"]:return '{"valid":true}'
        return json.dumps(dict(question="프로젝트 이름은?",answer="해바라기"))
    s.running_model="sample.gguf"
    from types import SimpleNamespace
    s.proc=SimpleNamespace(poll=lambda:None)
    with patch.object(knowledge.Generation,"stream",respond):
        with patch.object(app,"runtime_ready",return_value=True):
            click(panel,"학습 데이터 생성")
            root.update()
            click(root.grab_current(),"생성 시작")
        pump(lambda:not s.busy and root.grab_current() is not None)
        assert app.jobs['total']==1
        root.update()
        click(root.grab_current(),"선택 항목 저장")
    assert core.rows()==[dict(question="프로젝트 이름은?",answer="해바라기")]
    assert len(s.profile["documents"])==2
    assert s.page=="data"
    s.proc=None
    root.destroy()
    print("PASS document settings, URL import, selection, full document, duplicate suppression, save")
