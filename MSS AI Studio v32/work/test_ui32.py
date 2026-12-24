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
    assert s.ws.doc_label.get()=="문서추가하기(0)"
    doc=next(b for b in walk(root,ttk.Button) if str(b.cget("textvariable"))==str(s.ws.doc_label))
    print("composer",[(b.winfo_width(),b.winfo_reqwidth()) for b in (s.prompt,doc,s.model,s.send_button)])
    assert doc.winfo_ismapped() and s.model.winfo_ismapped()
    s.open_commands()
    root.update()
    print("menu",s.tools.panel.winfo_height(),s.shell.winfo_height())
    s.tools.hide()
    doc.invoke()
    press(root.grab_current(),"문서 직접 학습")
    path=base/"source.txt"
    path.write_text("문서 학습 테스트입니다. "*400,encoding="utf8")
    win=root.grab_current()
    win.attach([path])
    with patch.object(s,"train") as train:
        press(win,"직접 학습 준비")
        parts=train.call_args.args[0]
        assert len(parts)>1 and all("text" in part and "question" not in part for part in parts)
    import studio26
    for value,consent in [(True,False),(True,True),(False,True)]:
        studio26.settings(s)
        root.update()
        win=root.grab_current()
        switches=list(walk(win,inline.Switch))
        assert len(switches)==7
        for sw in switches[-2:]:
            if sw.variable.get()!=value:sw.toggle()
        button=next(b for b in walk(win,ttk.Button) if b["text"]=="적용")
        assert button.winfo_ismapped() and button.winfo_rooty()+button.winfo_height()<=root.winfo_rooty()+root.winfo_height()
        with patch.object(inline.Messages,"askyesno",return_value=consent):
            button.invoke()
        if not consent:
            assert not s.ws.web.get() and not switches[-2].variable.get()
            next(walk(win,inline.Panel)).destroy()
            continue
        assert s.ws.web.get()==s.reasoning_mode.get()==value,errors
        s.ws.web.set(not value)
        s.toggle_thinking()
        studio26.new_room(s)
        assert s.ws.web.get()==s.reasoning_mode.get()==value
        s.read_model_settings()
        assert s.ws.web.get()==s.reasoning_mode.get()==value
        s.running_model="Qwen3-0.6B-Q8_0.gguf"
        s.history=[dict(role="user",content="기본값 확인")]
        with patch("knowledge.search",return_value=[("https://example.org","mock evidence")]) as lookup, patch("knowledge.respond",return_value="응답") as respond, patch("app.training_records",return_value=[]):
            s.ws.answer()
            event,payload=s.events.get(timeout=3)
            assert event=="chat_done",(event,payload)
            assert lookup.call_count==int(value)
            if value:lookup.assert_called_once_with("기본값 확인")
            assert respond.call_args.kwargs["enable_thinking"]==value
            assert ("mock evidence" in respond.call_args.args[1][0]["content"])==value
        s.chat_busy=False
        s.history=[]
        s.running_model=None
        s.refresh_status()
    print("PASS web permission, saved defaults, temporary override, search and reasoning request flags")
    s.show_page("downloads")
    root.update()
    assert s.setup_state[1].get().startswith("대화 1")
    print("setup",[(b["text"],b.winfo_ismapped()) for b in walk(s.downloads,ttk.Button)])
    s.show_page("chat")
    source="**제목**\n\n```svg\n<svg></svg>\n```"
    s.history.append(dict(role="assistant",content=source))
    s.messages.append("assistant",source,entry=s.history[-1])
    root.update()
    press(s.messages,"형식")
    win=root.grab_current()
    box=next(walk(win,ttk.Combobox))
    for i in range(5):
        box.current(i)
        box.event_generate("<<ComboboxSelected>>")
        root.update()
        result=next(walk(win,tk.Text)).get("1.0","end-1c")
        if i==2:assert "<strong>" in result
        if i==3:assert result.startswith("<svg")
        if i==4:assert result.strip()=="<svg></svg>"
    next(walk(win,inline.Panel)).destroy()
    assert not errors,errors
    s.finish_close()
    family=app.DEFAULT_TRAINING_MODEL
    adapter=app.training_adapter(family)
    adapter.mkdir(parents=True)
    (adapter/"adapter_config.json").write_text("{}")
    (adapter/"adapter_model.safetensors").write_bytes(b"training")
    version_store.rename(adapter,"first")
    version_store.duplicate(family,adapter,"copy")
    version_store.change_folder(family,base/"external")
    new,folder,_=version_store.paths(family)
    assert version_store.label(new)=="first"
    snapshot=next(folder.iterdir())
    assert version_store.label(snapshot)=="copy"
    with patch("library.recycle",side_effect=lambda p:p.rename(base/"trash")):
        version_store.remove(family,snapshot)
    assert not snapshot.exists() and new.exists()
    version_store.change_folder(family,None)
    assert app.training_adapter(family)==adapter
    print("PASS direct document, output formats, model folders, version names, duplication and deletion")
