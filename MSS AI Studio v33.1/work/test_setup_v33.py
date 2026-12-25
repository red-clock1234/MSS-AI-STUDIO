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
setup = work / 'setup-v33.1.py'
with tempfile.TemporaryDirectory(dir=work) as path:
    install = Path(path)/'installed'
    for updating in [False, True]:
        ns = {}
        try:
            with patch.object(tk.Tk, 'mainloop'):
                exec(compile(setup.read_bytes(), str(setup), 'exec'), ns)
            assert ns['root'].title() == 'MSS AI Studio v33.1 설치'
            assert ns['logo'].width() == 110
            assert ns['logo_icon'].width() == 96
            ns['lang'].set("English");ns['translate']()
            assert ns['root'].title()=='Install MSS AI Studio v33.1' and ns['btn'].cget('text')=='Install'
            ns['target'].set(str(install))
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
            with patch.object(threading, 'Thread', SynchronousThread), patch.object(subprocess,'run'), patch.object(messagebox,'askyesno', return_value=True), patch.object(messagebox,'showinfo') as done, patch.object(messagebox,'showerror') as error:
                ns['btn'].invoke()
                ns['root'].update()
                assert done.called and not error.called
                assert __import__("json").loads((install/"language.json").read_text())["ui"]=="en"
            for source in (work/'v33').iterdir():
                if source.suffix in {'.html','.py'}:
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




