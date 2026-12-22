from pathlib import Path
import os,sys,tempfile,tkinter as tk,time
from unittest.mock import patch
from tkinter import ttk
work=Path(__file__).resolve().parent
sys.path.insert(0,str(work/'v26'))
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
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(a)
    s=desktop.Studio(root)
    root.update()
    assert s.page=='home' and not s.ws.monitor_enabled.is_set()
    assert '23:44' not in s.recent.get(0) and s.chat_picker.get()=='연습'
    assert not list(walk(root,tk.Toplevel))
    for i in range(2):
        studio26.settings(s)
        root.update()
        next(walk(root.grab_current(),inline.Switch)).toggle()
        press(root.grab_current(),"적용")
        root.update()
        assert not errors,errors
    s.show_page('models')
    assert len(s.inventory.get_children())==2
    def choose():
        boxes=list(walk(root.grab_current(),ttk.Combobox))
        assert len(boxes[0]['values'])==2
        press(root.grab_current(),'학습 시작')
    root.after(200,choose)
    assert s.choose_training_model(root,1,running_chat=False,needs_environment=False)
    with patch('app.runtime_ready',return_value=True), patch.object(s.ws,'compare') as compare:
        studio26.new_room(s,2)
        s.prompt.insert(0,'내 이름은 테스트')
        s.send()
        assert s.profile['memory']=='내 이름은 테스트'
        assert s.mode.current()==0 and compare.called
        s.ws.comparing=False
        s.mode.current(1)
        studio26.change_mode(s)
        s.prompt.insert(0,'두번째')
        s.send()
        assert s.mode.current()==1 and compare.call_count==2
        s.ws.comparing=False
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

