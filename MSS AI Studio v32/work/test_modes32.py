from pathlib import Path
import os,sys,tempfile,tkinter as tk,time
from unittest.mock import patch
from tkinter import ttk
work=Path(__file__).resolve().parent
sys.path.insert(0,str(work/'v32'))
import app,core,desktop,profile_app,knowledge,studio26,inline,library,search_index,personal
def walk(widget,cls):
    for c in widget.winfo_children():
        if isinstance(c,cls):
            yield c
        yield from walk(c,cls)
def press(win,text):
    next(c for c in walk(win,ttk.Button) if c["text"]==text).invoke()
with tempfile.TemporaryDirectory(dir=work) as folder:
    base=Path(folder)
    app.ROOT=core.ROOT=desktop.ROOT=base
    core.DATA=base/'data/train.jsonl'
    profile_app.FOLDER=base/'profiles'
    profile_app.FOLDER.mkdir()
    profile_app.save_profile(dict(id='a'*32,name='example',messages=[dict(role='user',content='연습')],updated="12/22 23:44"))
    (base/'models').mkdir()
    for name in ['Qwen3-0.6B-Q8_0.gguf','DeepSeek-R1-Distill-Llama-8B-Q4_K_M.gguf']:
        (base/'models'/name).write_bytes(b'GGUF123')
    root=tk.Tk();root.geometry('1100x760+5000+5000')
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(a)
    s=desktop.Studio(root)
    root.update()
    assert s.page=='home' and not s.ws.monitor_enabled.is_set()
    assert '23:44' not in s.recent.get(0) and s.chat_picker.get()=='연습'
    assert not list(walk(root,tk.Toplevel))
    import json,training_data
    sample=base/"sample.json"
    sample.write_text(json.dumps([{"instruction":"Explain","input":"AI","output":"Answer"},
        {"conversations":[{"from":"human","value":"first"},{"from":"gpt","value":"A"},{"from":"human","value":"second"},{"from":"gpt","value":"B"}]},
        {"messages":[{"role":"user","content":"q"},{"role":"assistant","content":"a"}]}]))
    rows=training_data.read_training_file(sample)
    assert len(rows)==4 and "first" in rows[2]["question"]
    with patch("desktop.filedialog.askopenfilename",return_value=str(sample)),patch.object(s,"train") as train:
        s.train_file()
        root.update()
        win=root.grab_current()
        choices=next(walk(win,tk.Listbox))
        choices.selection_clear(0,"end")
        choices.selection_set(2)
        press(win,"선택 저장 후 학습")
        train.assert_called_once_with([rows[2]])
    s.ws.settings(4)
    root.update()
    win=root.grab_current()
    next(button for button in walk(win,ttk.Radiobutton) if "Creative" in button["text"] or "창의" in button["text"]).invoke()
    press(win,"저장 및 적용")
    assert s.profile["sampling"]=="creative"
    path=app.training_adapter(s.info_model.get())
    path.mkdir(parents=True,exist_ok=True)
    (path/"run-metrics.json").write_text(json.dumps(dict(engine="test",examples=1,steps=2,seconds=1.2,peak_mib=420,loss=[[1,1.8],[2,1.2]])))
    s.ws.metrics()
    root.update()
    assert not errors,errors
    root.grab_current().destroy()
    s.show_page("home")
    print("PASS dataset formats, train selected only, generation presets and metrics chart")
    for i in range(2):
        studio26.settings(s)
        root.update()
        next(walk(root.grab_current(),inline.Switch)).toggle()
        press(root.grab_current(),"적용")
        root.update()
        assert not errors,errors
    s.show_page('models')
    assert len(s.inventory.get_children())==2
    assert set(s.info_model["values"])=={"Qwen3-0.6B","DeepSeek-R1-Distill-Llama-8B"}
    with patch.object(library,"installed",return_value=[]):
        s.show_page("training_info")
        assert not s.info_model.get() and s.info_model.instate(["disabled"])
    s.show_page("models")
    s.brand.set("Gemma")
    s.filter_models()
    assert s.table.get_children() and all("gemma" in x.lower() for x in s.table.get_children())
    s.purpose.set("코딩")
    s.filter_models()
    assert not s.table.get_children()
    s.purpose.set("전체")
    s.brand.set("DeepSeek")
    s.filter_models()
    assert all(x.startswith("DeepSeek") for x in s.table.get_children())
    s.brand.current(0)
    s.select_catalog("gemma-4-26B-A4B-it")
    family=s.family.get()
    for i in range(3):
        with patch.object(s,"task",side_effect=lambda fn,*args,**kw:fn()),patch.object(app,"fetch_batch") as chat,patch.object(app,"download_training_model") as train:
            s.download()
            root.update()
            list(walk(root.grab_current(),ttk.Button))[i+1].invoke()
            assert (chat.called,train.called)==[(True,False),(False,True),(True,True)][i],errors
    with patch.object(app,"missing_training_model_files",side_effect=lambda model: [] if model==family else ["missing"]):
        app.training_base(family).mkdir()
        library.refresh(s)
        assert family in s.inventory.get_children() and family in s.info_model["values"]
        s.inventory.selection_set(family)
        with patch.object(s,"train") as train:
            library.action(s,"train")
            train.assert_called_once_with(fixed_model=family)
    library.refresh(s)
    assert not errors,errors
    print("PASS brand, empty filter, three download choices, training-only inventory")
    def choose():
        boxes=list(walk(root.grab_current(),ttk.Combobox))
        assert len(boxes[0]['values'])==2
        press(root.grab_current(),'학습 시작')
    root.after(200,choose)
    assert s.choose_training_model(root,1,running_chat=False,needs_environment=False)
    with patch('app.runtime_ready',return_value=True), patch.object(s.ws,'compare') as compare:
        studio26.new_room(s)
        assert s.page=="chat" and s.mode.current()==0 and not root.grab_current()
        studio26.once(s)
        s.prompt.insert(0,'내 이름은 테스트')
        s.send()
        assert s.messages.wait_row and s.messages.wait_timer
        assert s.profile['memory']=='내 이름은 테스트'
        assert s.mode.current()==0 and compare.called
        s.ws.comparing=False
        s.mode.current(1)
        studio26.change_mode(s)
        s.prompt.insert(0,'두번째')
        s.send()
        assert s.mode.current()==1 and compare.call_count==2
        s.ws.comparing=False
    assert len(s.mode["values"])==2
    studio26.folder_panel(s)
    root.update()
    next(walk(root.grab_current(),ttk.Combobox)).set("연구")
    press(root.grab_current(),"현재 채팅 이동")
    root.update()
    assert s.profile["folder"]=="연구" and s.recent_indices[:2]==["연구",0],s.recent_indices
    studio26.toggle_folder(s,"연구")
    assert 0 not in s.recent_indices
    studio26.toggle_folder(s,"연구")
    s.ws.settings(0,create=True)
    root.update()
    win=root.grab_current()
    next(walk(win,ttk.Entry)).insert(0,"도우미")
    press(win,"저장하고 채팅하기")
    root.update()
    assert "도우미" in s.profile["agents"],errors
    studio26.settings(s)
    win=root.grab_current()
    for toggle in list(walk(win,inline.Switch))[2:4]:
        toggle.toggle()
    press(win,"적용")
    assert app.gpu_layers()=="0" and not studio26.prefs()["preload"]
    with patch.object(s,"start") as start:
        s.auto_start_model()
        assert not start.called
    assert app.catalog.GEMMA in app.catalog.filtered("범용","50–90 GB")
    print("PASS folders, My AI, GPU, preload, Gemma")
    studio26.choose_ai(s)
    win=root.grab_current()
    press(win,"기본 AI")
    assert not s.profile["agent"]
    studio26.choose_ai(s)
    win=root.grab_current()
    next(b for b in walk(win,ttk.Button) if b["text"].startswith("도우미")).invoke()
    assert s.profile["agent"]=="도우미"
    studio26.locations(s)
    root.update()
    root.grab_current().destroy()
    s.history.extend([dict(role="assistant",content="테스트 "*200,model=n,comparison=True,group="pair") for n in ["A","B"]])
    s.savehistory()
    s.loadchat()
    root.update()
    last=s.messages.lanes.pack_slaves()[-1]
    assert last.second_entry["model"]=="B"
    left,right=last.winfo_children()
    assert abs(right.winfo_x()-last.winfo_width()/2)<2,(right.winfo_x(),last.winfo_width())
    assert len(list(walk(right,tk.Button)))==6
    assert not errors,errors
    print("PASS comparison layout, action buttons, spinner, AI selection, locations")
    s.ws.settings(1)
    root.update()

    press(root.grab_current(),'취소')
    root.update()
    assert not errors,errors
    s.close()
    print('PASS home, theme toggles, modes, memory, titles, installed-only, no additional windows')
assert not knowledge.korean_text('한국어 문법中的 문장')
assert not knowledge.korean_text('이 단어는 I am going입니다.')
assert knowledge.korean_text('Python과 MSS AI Studio입니다.')
with patch("core.request_ai",side_effect=AssertionError):
    assert personal.learned_reply([dict(role="user",content="끝말잇기가 뭐야?")],None,"","ko",False)[0].startswith("끝말잇기는")
docs={"sample":("문서에 적힌 일정과 테스트를 확인하세요. "*24000)+"해바라기 프로젝트 기한은 내일입니다."}
t=time.perf_counter()
hits=knowledge.snippets(docs,"해바라기 프로젝트 기한")
native=time.perf_counter()-t
with patch.object(search_index,"native",None):
    t=time.perf_counter()
    assert hits==knowledge.snippets(docs,"해바라기 프로젝트 기한")
    fallback=time.perf_counter()-t
print("Native search",round(native,4),"Python",round(fallback,4))


