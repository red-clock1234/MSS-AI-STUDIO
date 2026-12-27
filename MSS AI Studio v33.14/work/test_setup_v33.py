from pathlib import Path
import os
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import messagebox
from unittest.mock import patch

work = Path(__file__).resolve().parent
setup = work / 'setup-v33.14.py'
with tempfile.TemporaryDirectory(dir=work) as path:
    install = Path(path)/'installed'
    for updating in [False, True]:
        ns = {}
        try:
            with patch.object(tk.Tk, 'mainloop'):
                exec(compile(setup.read_bytes(), str(setup), 'exec'), ns)
            assert ns['root'].title() == 'MSS AI Studio v33.14 설치'
            assert ns['logo'].width() == 116
            assert ns['logo_icon'].width() == 96
            ns['lang'].set("English");ns['translate']()
            assert ns['root'].title()=='Install MSS AI Studio v33.14' and ns['btn'].cget('text')=='Install'
            ns['target'].set(str(install))
            ns['root'].update()
            assert ns['btn'].winfo_ismapped() and ns['size_note'].get().startswith("Only")
            assert len(ns['MODEL_OPTIONS'])==21
            assert ns["model_name"].get()=="None" and ns["selection_for_install"]()==("",False,False,0)
            ns["chat_files"].set(True)
            assert ns["selection_for_install"]()==("",True,False,0)
            ns["chat_files"].set(False)
            if updating:
                ns['chat_files'].set(True)
                ns['train_files'].set(True)
                ns["model_name"].set("Qwen3.5-9B")
                ns["kind_picker"].current(2)
                assert '25.02 GB' in ns['size_note'].get()
                assert ns['btn'].winfo_y()>ns['bundle'].winfo_y()+ns['bundle'].winfo_height()
            from unittest.mock import Mock
            extras=Mock(side_effect=[OSError("interrupted"),None] if updating else [None])
            if updating:ns["install_extras"]=extras
            if updating:
                (install/'data').mkdir()
                (install/'data/train.jsonl').write_text('existing data', encoding='utf-8')
                (install/'desktop.py').write_text('# existing source', encoding='utf-8')
                (install/'markdown_it'/'LICENSE').write_text('old license', encoding='utf-8')
                for i in range(6):
                    folder=install/f"code-backup-20250101-000000-00000{i}"
                    folder.mkdir()
                    for filename in ("core.py","app.py"):(folder/filename).write_text("old")
                (install/"code-backup-20250101-000000-000000"/"keep.json").write_text("keep")
            class SynchronousThread:
                def __init__(self, *, target, daemon): self.target = target
                def start(self): self.target()
            with patch.object(threading, 'Thread', SynchronousThread), patch.object(subprocess,'run',side_effect=[OSError("shortcut failure"),None] if updating else [None]) as shortcut, patch.object(messagebox,'askretrycancel',return_value=True) as retry,patch.object(messagebox,'askyesno', return_value=True), patch.object(messagebox,'showinfo') as done, patch.object(messagebox,'showerror') as error:
                ns['btn'].invoke()
                ns['root'].update()
                assert done.called and not error.called
                if updating:
                    assert extras.call_count==retry.call_count==shortcut.call_count==2
                    assert extras.call_args.args[1]==("Qwen3.5-9B",True,True,2)
                assert __import__("json").loads((install/"language.json").read_text())["ui"]=="en"
            subprocess.run([sys.executable,"-I","-X","utf8",str(install/"setup_downloads.py"),"Qwen3.5-9B","0","0",str(install/"stop")],check=True,timeout=25)
            for source in (work/'v33').iterdir():
                if source.name!='examples.py' and source.suffix in {'.html','.py'}:
                    assert (install/source.name).read_bytes()==source.read_bytes()
            assert (install/'logo.png').read_bytes() == (work/'v33/logo.png').read_bytes()
            assert (install/'markdown_it'/'main.py').is_file()
            assert (install/'markdown_it'/'LICENSE').is_file()
            assert (install/'mdurl'/'LICENSE').is_file()
            if updating:
                backups=sorted(install.glob("code-backup-*"))
                assert len(backups)==4 and (backups[0]/"keep.json").exists() and backups[1].name.endswith("000004")
                backup=backups[-1]
                assert (backup/'markdown_it'/'LICENSE').read_text(encoding='utf-8') == 'old license'
                assert (backup/'desktop.py').read_text(encoding='utf-8') == '# existing source'
                assert (install/'data/train.jsonl').read_text(encoding='utf-8') == 'existing data'
        finally:
            os.chdir(work.parent)
            sys.path[:] = [p for p in sys.path if p != str(install)]
print('PASS: MSS AI Studio setup window, fresh install payload, update backup and existing data preservation in temporary folders')




