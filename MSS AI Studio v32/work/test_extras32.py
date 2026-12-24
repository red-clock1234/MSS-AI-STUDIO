from pathlib import Path
from unittest.mock import patch
import tempfile,sys,json,tkinter as tk
from tkinter import ttk
work=Path(__file__).resolve().parent
sys.path.insert(0,str(work/"v32"))
import app,desktop,profile_app,core,version_store,documents,reply_box,inline,maintenance
def walk(widget,cls):
    for child in widget.winfo_children():
        if isinstance(child,cls):yield child
        yield from walk(child,cls)
def press(win,text):
    next(b for b in walk(win,ttk.Button) if b["text"]==text).invoke()
with tempfile.TemporaryDirectory(dir=work) as temp:
    base=Path(temp)
    app.ROOT=desktop.ROOT=core.ROOT=base
    core.DATA=base/"data/train.jsonl"
    app.trained_file=base/"trained.json"
    profile_app.FOLDER=base/"profiles"
    profile_app.FOLDER.mkdir()
    profile_app.save_profile(dict(id="b"*32,name="tester",messages=[]))
    (base/"models").mkdir()
    (base/"models"/"Qwen3-0.6B-Q8_0.gguf").write_bytes(b"GGUFtest")
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *e:errors.append(e)
    s=desktop.Studio(root)
    root.after_cancel(s.startup_timer)
    root.after_cancel(s.update_timer)
    root.geometry("960x660+5000+5000")
    s.show_page("chat")
    root.update()
    import examples, time, knowledge, catalog, studio26
    def wait_for(ready):
        start=time.monotonic()
        while not ready():
            root.update()
            time.sleep(.02)
            assert time.monotonic()-start<6,errors
        root.update()
    def close():
        next(walk(root.grab_current(),inline.Panel)).destroy()
        root.update()
    def panel():
        return root.grab_current()
    assert len(examples.TOPICS)==4
    for rows in [*map(lambda x:x[2],examples.TOPICS),examples.ROLES,examples.PREFERENCES,examples.ANSWERS]:
        assert len(rows)==30 and len(set(rows))==30 and all(all(r) for r in rows)
    assert len(catalog.filtered("글쓰기"))==10
    for band in catalog.BANDS:assert len(catalog.filtered("글쓰기",band))==2
    for item in walk(s.suggestions,ttk.Radiobutton):
        item.invoke()
        prompts=[]
        for i in range(15):
            root.update()
            prompts.extend([btn["text"] for btn in s.samples])
            press(s.suggestions,"→")
        assert len(set(prompts))==30
    s.samples[0].invoke()
    root.update()
    assert s.prompt.get() and not s.history and not s.suggestions.winfo_ismapped()
    s.prompt.delete(0,"end")
    for char in ("o","0","한","ㄱ"):
        s.prompt.insert(0,char)
        root.update()
        assert not s.prompt_hint.winfo_ismapped()
        s.prompt.delete(0,"end")
        root.update()
        assert s.prompt_hint.winfo_ismapped()
    s.show_page("data")
    press(s.data,"예시 30개")
    press(panel(),"예시 넣기")
    assert s.q.get() and s.a.get("1.0","end-1c") and not s.rows
    s.show_page("chat")
    for legacy,old,new in [("A","B","A\nB"),("A","A","A"),("A","A\nC","A\nC")]:
        p=dict(memory=old,personal_settings=legacy)
        profile_app.merge_memory(p)
        assert profile_app.merge_memory(p)==dict(memory=new)
    s.show_profile()
    root.update()
    press(panel(),"맞춤 · 기억 · 답변 길이")
    root.update()
    nb=next(walk(panel(),ttk.Notebook))
    assert nb.index("current")==1
    mem=nb.nametowidget(nb.select())
    press(mem,"예시 30개")
    press(panel(),"예시 넣기")
    box=next(walk(mem,tk.Text))
    assert box.get("1.0","end-1c")
    box.insert("end","한"*2200)
    root.update()
    val=box.get("1.0","end-1c")
    assert any(f"{len(val):,}" in b["text"] for b in walk(mem,ttk.Label))
    sizes=next(c for c in walk(mem,ttk.Combobox) if len(c["values"])==19)
    sizes.current(18)
    press(panel(),"저장 및 적용")
    assert s.profile["reply_chars"]==5000 and s.profile["memory"]==val
    for n in knowledge.CHAR_LIMITS[1:]:
        assert knowledge.visible_answer("<think>abc</think>"+"가"*6000,n)=="가"*n
    s.ws.settings(1)
    root.update()
    address=next(w for w in walk(panel(),ttk.Entry) if type(w)==ttk.Entry and w.winfo_ismapped())
    address.insert(0,"example.org/docs")
    with patch("webdoc.page",return_value=("example.org","내용")) as fetch:
        press(panel(),"글 가져오기")
        wait_for(lambda:not address.get())
        fetch.assert_called_once_with("https://example.org/docs")
    close()
    assert not s.profile.get("documents")
    s.history=[dict(role="user",content="A")]
    s.ws.begin_reply()
    s.chat_busy=True
    s.ws.handle("partial","first")
    s.new_chat()
    s.prompt.insert(0,"draft")
    s.send()
    assert not panel() and s.prompt.get()=="draft" and not s.ws.foreground()
    s.ws.handle("partial","later")
    assert not s.ws.live
    s.show_page("models")
    s.events.put(("chat_done","reply to A"))
    wait_for(lambda:not s.chat_busy)
    assert not s.history and s.prompt.get()=="draft"
    assert s.profile["chat_archive"][-1]["messages"][-1]["content"]=="reply to A"
    s.change_chat(-1)
    s.show_page("chat")
    assert s.history[-1]["content"]=="reply to A"
    s.ws.begin_reply()
    s.chat_busy=True
    s.change_chat(-1)
    s.ws.handle("partial","reply 2")
    s.change_chat(-1)
    assert s.ws.live and s.ws.live["text"]=="reply 2"
    s.events.put(("chat_done","reply 2 complete"))
    wait_for(lambda:not s.chat_busy)
    assert s.history[-1]["content"]=="reply 2 complete"
    for width in (1600,960,1920,1180):
        root.geometry(f"{width}x800+5000+5000")
        root.update()
        assert sum(frame.winfo_ismapped() for frame in s.pages.values())==1
        assert s.sidebar.winfo_width()==222 and s.sidebar.winfo_x()==0
    if sys.platform=="win32":assert hasattr(root,"file_drop_handler")
    assert not errors,errors
    print("PASS 120 prompts, data, profiles, long memory, 19 lengths, URL, chat routing, drafts and resize")
    s.finish_close()
