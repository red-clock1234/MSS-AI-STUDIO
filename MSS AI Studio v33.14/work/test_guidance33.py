from pathlib import Path
import sys,json,tkinter as tk,tempfile,time
from tkinter import ttk
from unittest.mock import patch,Mock
work=Path(__file__).resolve().parent
sys.path.insert(0,str(work/"v33"))
import app,core,desktop,guidance,inline,language,profile_app,personal,studio26,library

def walk(parent,kind):
    for w in parent.winfo_children():
        if isinstance(w,kind):yield w
        yield from walk(w,kind)

def check_layout(win):
    root.update()
    for b in walk(win,ttk.Button):
        if b.winfo_ismapped():
            assert b.winfo_width() >= b.winfo_reqwidth()-3,(b["text"],b.winfo_width(),b.winfo_reqwidth())
            assert b.winfo_height()>=b.winfo_reqheight()-3,(b["text"],b.winfo_height(),b.winfo_reqheight())

def close():
    layer=root.grab_current()
    next(walk(layer,inline.Panel)).destroy()
    root.update()

for lang,scale in [("ko",1.333),("en",1.67),("ko",2.0),("en",2.0),("ko",2.333),("en",2.667)]:
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        base=Path(tmp)
        app.ROOT=core.ROOT=desktop.ROOT=base
        core.DATA=base/"data/train.jsonl"
        profile_app.FOLDER=base/"profiles"
        profile_app.FOLDER.mkdir()
        app.trained_file=base/"trained.json"
        language.path=base/"language.json"
        language.preferences.update(ui=lang,reply=lang)
        (base/"models").mkdir()
        profile_app.save_profile(dict(id="e"*32,name="test",messages=[]))
        root=tk.Tk()
        root.tk.call("tk","scaling",scale)
        if lang=="en":
            (base/"appearance.json").write_text('{"dark":true,"size":12}')
        errors=[]
        root.report_callback_exception=lambda *args:errors.append(args)
        with patch.object(app,"runtime_ready",return_value=False) as runtime, patch.object(app,"fetch_batch") as download,patch.object(app,"train") as train:
            s=desktop.Studio(root)
            root.after_cancel(s.update_timer)
            root.geometry(("960x660" if scale<=2 else "1320x820" if scale<2.5 else "1500x950")+"+5000+5000")
            root.update()
            assert s.page=="home" and s.guide_stage=="runtime" and not s.rows
            s.home_link.invoke()
            assert s.page=="downloads"
            check_layout(s.downloads)
            s.command_help()
            root.update()
            layer=panel=s.pages["help"]
            assert root.grab_current() is None and panel.winfo_ismapped()
            topics=[b for b in walk(panel,ttk.Button) if b.cget("width")==17]
            assert len(topics)==10,len(topics)
            for b in topics:
                b.invoke()
                root.update()
                body=next(walk(panel,tk.Text)).get("1.0","end-1c")
                assert len(body)>100
                if lang=="en":assert not any("가"<=c<="힣" for c in body)
            check_layout(layer)
            s.show_page("downloads")
            runtime.return_value=True
            s.show_page("home")
            assert s.guide_stage=="model"
            s.home_link.invoke()
            assert s.page=="models" and s.library_tabs.index("current")==1
            check_layout(s.models)
            s.show_page("home")
            s.select_catalog("Qwen3.5-9B")
            assert s.family.get()=="Qwen3.5-9B"
            s.download()
            check_layout(root.grab_current())
            close()
            (base/"models"/"sample.gguf").write_bytes(b"GGUFtest")
            s.reload()
            s.show_page("home")
            assert s.guide_stage=="start"
            s.home_link.invoke()
            assert s.page=="chat"
            s.proc=Mock()
            s.proc.poll.return_value=None
            s.running_model=s.model.get()
            s.refresh_status()
            assert s.guide_stage=="ready"
            s.ws.web.set(True)
            s.refresh_status()
            root.update()
            assert s.web_banner.winfo_ismapped()
            s.show_page("data")
            check_layout(s.data)
            assert not s.web_banner.winfo_ismapped()
            assert not s.rows and s.list.size()==0 and s.empty_data.winfo_ismapped()
            s.q.insert(0,"Example")
            s.a.insert("1.0","Answer")
            s.add()
            assert len(s.rows)==1
            s.undo_data()
            assert not s.rows
            s.show_page("training_info")
            check_layout(s.training_info)
            studio26.settings(s)
            check_layout(root.grab_current())
            close()
            s.show_page("home")
            s.prompt.insert(0,"keep")
            language.preferences["ui"]="ko" if lang=="en" else "en"
            personal.refresh(s)
            assert s.prompt.get()=="keep" and not s.rows
            assert s.help_button["text"]==("사용 안내" if lang=="en" else "Guide")
            assert not download.called and not train.called
            assert not list(walk(root,tk.Toplevel))
            assert not errors,errors
            s.proc=None
            s.finish_close()
    print("PASS",lang,scale,"new install, guidance, size, help, model readiness, data and language switch")

