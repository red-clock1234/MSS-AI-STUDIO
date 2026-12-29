
from pathlib import Path
import sys,tempfile,time,tkinter as tk
from tkinter import ttk
from unittest.mock import Mock,patch
work=Path(__file__).resolve().parent
sys.path.insert(0,str(work/"v33"))
import app,connections,core,desktop,guidance,inline,language,mascot,mcp_chat,profile_app,studio26
from urllib.error import HTTPError

def walk(w,cls):
    for child in w.winfo_children():
        if isinstance(child,cls):yield child
        yield from walk(child,cls)

def wait(root,rule,limit=5):
    until=time.monotonic()+limit
    while not rule() and time.monotonic()<until:
        root.update()
        time.sleep(.02)
    root.update()
    assert rule()

with tempfile.TemporaryDirectory(dir=work) as path:
    base=Path(path)
    app.ROOT=core.ROOT=desktop.ROOT=base
    core.DATA=base/"data/train.jsonl"
    app.trained_file=base/"trained.json"
    language.path=base/"language.json"
    language.preferences.update(ui="ko",reply="ko")
    profile_app.FOLDER=base/"profiles"
    profile_app.FOLDER.mkdir()
    profile={"id":"c"*32,"room_id":"original","name":"테스트","messages":[],"folder":"업무","agent":"작가",
             "agents":{"작가":{"model":"","role":"문서 작성"}}, "mcp_connected":[connections.NOTION_URL]}
    profile_app.save_profile(profile)
    studio26.save_prefs({"preload":False})
    model=app.MODEL_SOURCES["phi-4"][1]
    (base/"models").mkdir()
    (base/"models"/model).write_bytes(b"GGUFfixture")
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *args:errors.append(args)
    with patch.object(mascot,"reduced_motion",return_value=True):
        s=desktop.Studio(root)
        root.after_cancel(s.update_timer)
        root.geometry("1060x720+5000+5000")
        s.show_page("chat")
        root.update()
        assert s.fox.motion_enabled and s.fox.blink_timer
        with patch.object(s.fox,"draw",wraps=s.fox.draw) as poses:
            wait(root,lambda:any(call.args==("blink2",) for call in poses.call_args_list),6.7)
            wait(root,lambda:s.fox.pose=="idle")
            s.fox.event_generate("<Button-1>")
            wait(root,lambda:any(str(call.args[0]).startswith("ear") for call in poses.call_args_list))
        s.fox.set_motion("system")
        assert not s.fox.motion_enabled and s.fox.blink_timer is None
        s.fox.set_motion("on")

    # Exercise a real dwell timer and pointer bindings on an empty chat.
    s.show_page("data")
    root.update()
    assert not s.fox.dwell_timer
    s.fox.dwell_ms=500
    s.show_page("chat")
    root.update()
    s.fox.event_generate("<Motion>",x=4,y=4)
    assert s.fox.pose=="idle"
    wait(root,lambda:s.fox.pose=="gaze-00")
    s.fox.event_generate("<Leave>")
    assert s.fox.pose=="gaze-00"
    wait(root,lambda:s.fox.pose=="idle")
    wait(root,lambda:s.fox.pose=="tilt2")
    wait(root,lambda:s.fox.pose=="idle")
    assert s.fox.tilted and s.fox.dwell_timer is None

    attachment=base/"fox-drop.txt"
    attachment.write_text("Test file",encoding="utf-8")
    def complete_attachment(load,done,**_):
        done(load())
    with patch.object(s,"task",side_effect=complete_attachment),patch("file_access.mode",return_value="auto"),patch("file_access.permit",return_value=True):
        s.ws.docs_drop([str(attachment)])
        wait(root,lambda:s.fox.pose=="perk2")
        assert "fox-drop.txt" in s.profile["pending_files"]
        wait(root,lambda:s.fox.pose=="idle")

    s.chat_profile_button.invoke()
    root.update()
    layer=root.grab_current()
    labels=[w.cget("text") for w in walk(layer,ttk.Label)]
    assert all(any(x in label for label in labels) for x in ("프로필 · 테스트","프리셋 · 작가","프로젝트 · 업무"))
    next(walk(layer,inline.Panel)).destroy()
    root.update()

    menus=[]
    with patch.object(tk.Menu,"tk_popup",lambda menu,*xy:menus.append(menu)):
        s.model_pill.invoke()
        menu=menus[-1]
        assert menu.type(0)=="checkbutton" and "자동 실행" in menu.entrycget(0,"label")
        menu.invoke(0)
        assert studio26.prefs()["auto_run_chat_model"]
        menu.invoke(0)
        assert not studio26.prefs()["auto_run_chat_model"]
        menu.destroy()
    s.model.set(model)
    s.has_runtime=False
    guidance.refresh(s)
    s.refresh_status()
    assert s.model_state.cget("text")=="실행 환경 필요"
    s.draft_text.set("그대로 둘 초안")
    s.send()
    assert s.prompt.get()=="그대로 둘 초안" and not s.history
    s.has_runtime=True
    s.chat_files=[model]
    s.guide_token=None
    s.refresh_status()
    assert s.run_button.cget("text")=="실행 후 보내기"
    fake=Mock()
    fake.poll.return_value=None
    def start_task(work,done,**kw):
        s.proc=fake
        done("started")
    root.update()
    original_y=s.composer.winfo_y()
    with patch.object(s.fox,"draw",wraps=s.fox.draw) as poses:
        with patch("design.reduced_motion",return_value=False),patch.object(s,"task",side_effect=start_task),patch.object(app,"runtime_ready",return_value=True),patch.object(s.ws,"answer",side_effect=s.savehistory):
            s.run_button.invoke()
        assert s.running_model==model and not s.prompt.get()
        wait(root,lambda:any(call.args==("nod2",) for call in poses.call_args_list))
        assert s.model_ready_notice.winfo_ismapped() and "모델 준비됨" in s.model_ready_notice.cget("text")
        wait(root,lambda:any(call.args==("tail0",) for call in poses.call_args_list))
    wait(root,lambda:s.chat_slide_timer is None)
    assert s.composer.winfo_y()>original_y
    wait(root,lambda:s.fox.pose=="idle")
    assert s.fox.winfo_ismapped() and s.history and not s.hero_details.winfo_ismapped()
    up,down=s.arrows.winfo_children()
    assert {arrow.key:arrow.accessible_name for arrow in (up,down)}=={"jump-up":"첫 메시지로 이동","jump-down":"마지막 메시지로 이동"},[(arrow.key,arrow.accessible_name) for arrow in (up,down)]
    assert all(arrow.itemcget(arrow.find_all()[-1],"width")=="2.8" for arrow in (up,down))
    s.ws.stream_text("첫 답변")
    wait(root,lambda:not s.fox.winfo_ismapped())
    s.ws.clear_live()
    assert not s.fox.motion_timer and not s.fox.dwell_timer
    assert s.model_ready_notice.winfo_ismapped()
    wait(root,lambda:not s.model_ready_notice.winfo_ismapped())
    assert [m["content"] for m in s.history]==["그대로 둘 초안"]
    s.proc=None

    s.activity.start("task","다운로드",("models","phi-4",""))
    s.show_page("home")
    s.activity_button.invoke()
    root.update()
    layer=root.grab_current()
    assert any("다운로드" in w.cget("text") or "다운로드" in str(w.cget("textvariable")) for w in walk(layer,ttk.Label))
    next(walk(layer,inline.Panel)).destroy()
    s.activity.finish("task","done")
    assert s.activity_result.winfo_manager()
    with patch.object(s,"select_catalog") as go:
        s.activity_result.invoke()
        go.assert_called_once_with("phi-4")
    s.new_chat()
    s.show_page("chat")
    s.open_activity_target(("chat",profile["id"],"original"))
    assert s.profile["room_id"]=="original"
    question={"role":"user","content":"Notion에 내용을 추가해줘","mcp_key":connections.NOTION_URL}
    error={"role":"assistant","content":"링크가 필요합니다","mcp_recovery":{"kind":"notion_page","key":connections.NOTION_URL}}
    s.history[:]=[question,error]
    s.savehistory()
    s.loadchat()
    root.update()
    with patch.object(inline,"askstring",return_value="https://www.notion.so/Notes-aabbccdd12345678abcd0123456789ab"):
        next(b for b in walk(s.messages,ttk.Button) if b.cget("text")=="페이지 링크 입력").invoke()
    assert "대상 페이지 링크" in s.prompt.get() and question["content"] in s.prompt.get()
    assert mcp_chat.recovery_for(HTTPError(connections.NOTION_URL,401,"expired",{},None))=="reconnect"
    answer={"role":"assistant","content":"\x60\x60\x60xml\n<item>테스트</item>\n\x60\x60\x60"}
    s.history.append(answer)
    s.messages.append("assistant",answer["content"],entry=answer)
    root.update()
    assert any(b.cget("text")=="상세 보기" and b.winfo_ismapped() for b in walk(s.messages,ttk.Button))
    for kind in ("chat_error","chat_done"):
        studio26.new_room(s)
        root.update()
        s.proc=fake
        s.running_model=model
        s.model.set(model)
        s.draft_text.set("전환 확인")
        with patch.object(s.ws,"answer",side_effect=s.ws.begin_reply):
            s.send()
        assert s.chat_intro and s.fox.winfo_ismapped()
        s.chat_busy=True
        s.chat_cancelled=kind=="chat_done"
        s.events.put((kind,"한국어 답변 테스트 오류"))
        wait(root,lambda:not s.fox.winfo_ismapped())
        assert s.chat_intro is None and not s.chat_busy
        s.proc=None
    assert not errors,errors
    s.finish_close()
print("PASS slow fox gaze, composer slide, first-reply transition, model menu switch, bold arrows, and chat regression checks")

