
from pathlib import Path
import json,sys,tempfile,time,tkinter as tk
from tkinter import ttk
from unittest.mock import Mock,patch
work=Path(__file__).resolve().parent
sys.path.insert(0,str(work/"v33"))
import app,comparison,core,desktop,knowledge,language,mascot,profile_app,reasoning_levels,reply_box,studio26

def walk(w,cls):
    for child in w.winfo_children():
        if isinstance(child,cls):yield child
        yield from walk(child,cls)

def click(w,txt):
    next(b for b in walk(w,ttk.Button) if b.cget("text")==txt).invoke()

def pump(root,seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        root.update();time.sleep(.012)
    root.update()

with tempfile.TemporaryDirectory(dir=work) as path:
    base=Path(path)
    app.ROOT=core.ROOT=desktop.ROOT=base
    app.trained_file=base/"trained.json"
    core.DATA=base/"data/train.jsonl"
    profile_app.FOLDER=base/"profiles"
    profile_app.FOLDER.mkdir()
    language.path=base/"language.json"
    language.preferences.update(ui="ko",reply="ko")
    profile_app.save_profile({"id":"a"*32,"name":"A","messages":[{"role":"user","content":"기존 대화"}],"folders":["작업"]})
    profile_app.save_profile({"id":"b"*32,"name":"B","messages":[{"role":"user","content":"다른 프로필"}]})
    studio26.save_prefs({"preload":False,"expert":True,"reasoning_base":"medium","reasoning_high":"high"})
    models=base/"models"
    models.mkdir()
    choices=[app.MODEL_SOURCES[name][1] for name in ("Qwen3.5-9B","phi-4")]
    for name in choices:(models/name).write_bytes(b"GGUFfake")
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *args:errors.append(args)
    with patch.object(mascot,"reduced_motion",return_value=False):s=desktop.Studio(root)
    root.after_cancel(s.update_timer)
    root.geometry("1080x730+5000+5000")
    s.show_page("folders")
    root.update()
    panel=s.pages["folders"]
    next(walk(panel,ttk.Combobox)).set("작업")
    click(panel,"폴더에서 새 채팅")
    root.update()
    assert s.page=="chat" and s.profile["folder"]=="작업" and not s.history
    assert s.profile["room_id"] and any(x["messages"][0]["content"]=="기존 대화" for x in s.profile["chat_archive"])
    assert s.fox.blink_timer and s.fox.winfo_ismapped()
    s.fox.event_generate("<Button-1>")
    pump(root,.05)
    assert s.fox.pose.startswith("ear"),s.fox.pose
    pump(root,.48)
    assert s.fox.pose=="idle" and s.fox.blink_timer
    s.fox.after_cancel(s.fox.blink_timer)
    s.fox.blink()
    assert s.fox.pose=="blink0"
    pump(root,.38)
    assert s.fox.pose=="idle" and s.fox.blink_timer

    assert s.think_switch.winfo_ismapped() and not s.thinking_slider.winfo_ismapped()
    assert s.reasoning_level()=="medium"
    s.think_switch.invoke()
    assert s.reasoning_mode.get() and s.reasoning_level()=="high"
    s.loadchat()
    assert s.reasoning_level()=="high"

    from tkinter import ttk
    from reasoning_levels import LevelSlider

    def children(widget,cls):
        for child in widget.winfo_children():
            if isinstance(child,cls):yield child
            yield from children(child,cls)

    def change_control(index):
        studio26.settings(s,focus="chat")
        root.update()
        panel=root.grab_current()
        mode=next(box for box in children(panel,ttk.Combobox) if "기본 추론 버튼" in box["values"])
        mode.current(index)
        mode.event_generate("<<ComboboxSelected>>")
        root.update()
        visible=[slider for slider in children(panel,LevelSlider) if slider.winfo_ismapped()]
        assert len(visible)==(1 if index else 2)
        if index:visible[0].set("medium")
        next(button for button in children(panel,ttk.Button) if button.cget("text")=="적용").invoke()
        root.update()

    change_control(1)
    assert studio26.prefs()["reasoning_control"]=="level"
    assert s.thinking_slider.winfo_ismapped() and not s.think_switch.winfo_ismapped()
    assert s.reasoning_level()=="medium" and s.reasoning_budget()==192
    slider=s.thinking_slider
    slider.event_generate("<Button-1>",x=slider.track_start+slider.step,y=17)
    slider.event_generate("<B1-Motion>",x=slider.track_start+4*slider.step,y=17)
    assert s.reasoning_level()=="medium"  # A drag only commits on release.
    slider.event_generate("<ButtonRelease-1>",x=slider.track_start+4*slider.step,y=17)
    assert s.reasoning_level()=="max" and s.reasoning_budget()==1792 and s.reasoning_duration()==60
    slider.move(-4)
    assert not s.reasoning_active() and s.reasoning_duration()==0
    slider.move(4)
    s.loadchat()
    assert s.reasoning_level()=="max"
    change_control(0)
    assert studio26.prefs()["reasoning_control"]=="button"
    assert s.think_switch.winfo_ismapped() and not s.thinking_slider.winfo_ismapped()
    assert s.reasoning_level()=="high"

    with patch.object(s,"start") as launch,patch.object(app,"runtime_ready",return_value=True):
        s.model.set(choices[0]);s.remember_chat_model(True)
        launch.assert_not_called()
        settings=studio26.prefs()
        studio26.save_prefs(dict(settings,auto_run_chat_model=True))
        s.model.set(choices[1]);s.remember_chat_model(True)
        launch.assert_called_once()
        s.busy=True
        s.model.set(choices[0]);s.remember_chat_model(True)
        assert launch.call_count==1 and s.pending_chat_model
        s.busy=False
        s.start_pending_chat_model()
        assert launch.call_count==2

    s.open_commands()
    root.update()
    assert not any(w.winfo_ismapped() for w in s.tools.extra)
    assert s.tools.expand.winfo_ismapped()
    s.tools.expand.invoke()
    root.update()
    assert all(w.winfo_ismapped() for w in s.tools.extra)
    s.tools.hide()
    s.open_commands()
    root.update()
    assert not any(w.winfo_ismapped() for w in s.tools.extra)
    s.tools.hide()

    captured=[]
    def popup(menu,*_):captured.append(menu)
    s.chat_profile_button.invoke()
    root.update()
    with patch.object(tk.Menu,"tk_popup",popup):
        click(root.grab_current(),"변경")
        menu=captured[-1]
        assert menu.winfo_exists()
        menu.invoke(1)
        menu.destroy()
    assert s.profile["name"]=="B" and s.history[0]["content"]=="다른 프로필"
    assert s.page=="chat"

    entry={"role":"assistant","content":"응답입니다.","model":"Giant-Model-With-A-Very-Long-Meaningful-Revision-Suffix-Not-Truncated.gguf",
           "rate":17.8,"char_count":[86,150]}
    s.messages.append("assistant",entry["content"],entry=entry)
    root.update()
    caption=s.messages.lanes.winfo_children()[-1].captions[0][0].cget("text")
    assert "Not-Truncated" in caption and "17.8 tokens/s" in caption and "86/150" in caption
    reply_box.show_formats(root,'<?xml version="1.0"?><root key="v">hello</root>')
    root.update()
    modal=root.grab_current()
    assert next(walk(modal,ttk.Combobox)).get()=="XML"
    assert any(text.tag_ranges("element") for text in walk(modal,tk.Text))
    assert not errors,errors
    s.finish_close()

def packets(data):
    packet=Mock(status=200)
    packet.__iter__=lambda _:iter([b'data: '+json.dumps({"choices":[{"delta":{"content":data}}]}).encode()+b'\n',b'data: [DONE]\n'])
    return packet
for level in reasoning_levels.LEVELS:
    run=knowledge.Generation("fixture")
    run.thinking_level=level
    run.thinking_tokens=reasoning_levels.BUDGETS[level]
    conn=Mock()
    conn.getresponse.return_value=packets("Answer")
    with patch.object(knowledge.http.client,"HTTPConnection",return_value=conn):
        assert run.stream([{"role":"user","content":"Q"}],enable_thinking=True)=="Answer"
    request=json.loads(conn.request.call_args.args[2])
    assert request["reasoning_budget_tokens"]==reasoning_levels.BUDGETS[level]
    assert request["reasoning_effort"]==reasoning_levels.EFFORTS[level]
    assert request["chat_template_kwargs"]["enable_thinking"]==(level!="low")
run=knowledge.Generation()
with patch.object(knowledge,"complete",side_effect=["반갑습니다. 테스트 문장입니다.","This is the English answer."]) as generation:
    assert knowledge.respond(run,[{"role":"system","content":"Use Korean."},{"role":"user","content":"질문"}],"en",limit=90)=="This is the English answer."
    assert "English" in generation.call_args.args[1][0]["content"]
with patch.object(knowledge,"complete",side_effect=["回答中","한국어 답변입니다."]):
    assert knowledge.respond(run,[{"role":"user","content":"Question"}],"ko",limit=90)=="한국어 답변입니다."
print("PASS folder chat, profile picker, mascot, exclusive reasoning button and slider, queued model autostart, collapsed tools, full metrics, rounded XML, language validation and 5 budgets")

