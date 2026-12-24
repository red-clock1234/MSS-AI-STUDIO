from pathlib import Path
from unittest.mock import patch
import os,sys,io,time,json,tempfile,zipfile,tkinter as tk,threading
from tkinter import ttk
work=Path(__file__).resolve().parent
sys.path.insert(0,str(work/'v32'))
import app,core,desktop,profile_app,knowledge,maintenance,workspace
def walk(widget,cls):
    for c in widget.winfo_children():
        if isinstance(c,cls):
            yield c
        yield from walk(c,cls)
def press(win,text):
    next(c for c in walk(win,ttk.Button) if c['text']==text).invoke()

with tempfile.TemporaryDirectory(dir=work) as folder:
    base=Path(folder)
    app.ROOT=core.ROOT=desktop.ROOT=base
    core.DATA=base/'data/train.jsonl'
    app.trained_file=base/'trained.json'
    profile_app.FOLDER=base/'profiles'
    profile_app.FOLDER.mkdir()
    profile_app.save_profile(dict(id='a'*32,name='example',messages=[dict(role='user',content='**test**'),dict(role='assistant',content='abc')]))
    if 'dark' in sys.argv:
        (base/'appearance.json').write_text('{"dark":true,"size":13}')
    (base/'models').mkdir()
    (base/'models/sample.gguf').write_bytes(b'GGUF123')
    root=tk.Tk()
    s=desktop.Studio(root)
    s.show_page('chat')
    root.after_cancel(s.update_timer)
    root.after_cancel(s.startup_timer)
    root.update()
    s.ws.settings(0,create=True)
    editor=root.grab_current()
    next(walk(editor,ttk.Entry)).insert(0,"demo")
    next(walk(editor,tk.Text)).insert("1.0","Helpful")
    press(editor,"저장하고 채팅하기")
    s.ws.settings()
    root.update()
    win=root.grab_current()
    nb=next(walk(win,ttk.Notebook))
    for i in range(4):
        nb.select(i)
        root.update()
    mem=nb.nametowidget(nb.tabs()[1])
    next(walk(mem,tk.Text)).insert('1.0','Snow')
    room=nb.nametowidget(nb.tabs()[2])
    assert not list(walk(room,ttk.Combobox))
    for c in walk(room,desktop.workspace.Switch):c.toggle()
    press(win,'저장 및 적용')
    import studio26
    studio26.folder_panel(s)
    next(walk(root.grab_current(),ttk.Combobox)).set('first')
    press(root.grab_current(),'현재 채팅 이동')
    assert s.profile['agent']=='demo'  and s.profile['favorite'] and s.profile['folder']=='first'
    path=base/'doc.docx'
    with zipfile.ZipFile(path,'w') as z:
        z.writestr('word/document.xml','<doc><p><r><t>Snow is white</t></r></p></doc>')
    assert knowledge.read_doc(path)=='Snow is white'
    s.ws.docs_drop([path])
    press(root.grab_current(),'문서 직접 학습')
    press(root.grab_current(),'저장 및 적용')
    assert s.profile['documents']=={'doc.docx':'Snow is white'}
    s.new_chat()
    assert not s.profile['documents'] and s.profile['memory']=='Snow'
    s.change_chat(-1)
    assert s.profile['pinned'] and s.profile['documents']
    s.ws.remember(s.history[0])
    s.ws.edit(1)
    win=root.grab_current()
    next(walk(win,tk.Text)).insert('end','123')
    press(win,'메시지 수정')
    assert s.history[1]['content']=='abc123'
    s.ws.sidebar()
    root.update()
    assert not s.sidebar.winfo_ismapped()
    s.ws.sidebar()
    s.ws.find()
    next(walk(root.grab_current(),desktop.Panel)).destroy()
    s.ws.stream_text("test")
    s.ws.clear_live()
    s.show_page('training_info')
    s.ws.versions()
    next(walk(root.grab_current(),desktop.Panel)).destroy()
    s.finish_close()
    print('PASS UI, documents, AI, folders, memory, edit, sidebar')
    family=app.DEFAULT_TRAINING_MODEL
    adapter=app.training_adapter(family)
    adapter.mkdir()
    (adapter/'adapter_config.json').write_text('{}')
    weights=adapter/'adapter_model.safetensors'
    weights.write_bytes(b'1')
    maintenance.archive_adapter(family,adapter)
    weights.write_bytes(b'2')
    maintenance.restore(family,next((base/'versions'/family).iterdir()))
    assert weights.read_bytes()==b'1'
    assert len(list((base/'versions'/family).iterdir()))==2
    class Response(io.BytesIO):
        status=200
        headers={'Content-Length':str(1024**2),'ETag':'"test"'}
        def read(self,n):
            data=super().read(n)
            if self.status==200:
                maintenance.pause.set()
            return data
    def http(req,timeout):
        if req.get_header('Range'):
            assert req.get_header('Range')=='bytes=524288-'
            r=Response(b'b'*524288)
            r.status=206
            r.headers={'Content-Range':'bytes 524288-1048575/1048576'}
            return r
        return Response(b'a'*1048576)
    def resume():
        maintenance.pause.wait(3)
        time.sleep(.2)
        maintenance.pause.clear()
    with patch('urllib.request.urlopen',side_effect=http):
        threading.Thread(target=resume).start()
        maintenance.download("https://example.org/test",base/'sample.part')
    assert (base/'sample.part').read_bytes()==b'a'*524288+b'b'*524288
    print('PASS restore, pause and resume')
