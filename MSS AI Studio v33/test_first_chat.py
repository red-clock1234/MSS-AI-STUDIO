from pathlib import Path
from unittest.mock import patch
import sys, tempfile, time, tkinter as tk
from tkinter import ttk
base=Path(__file__).parent
sys.path.insert(0,str(base/"work/v33"))
import app,core,desktop,profile_app,preview
def children(w):
 for c in w.winfo_children():
  yield c
  yield from children(c)
with tempfile.TemporaryDirectory(dir=base/"work") as temp:
 data=Path(temp)
 app.ROOT=desktop.ROOT=core.ROOT=data
 profile_app.FOLDER=data/"profiles"
 profile_app.FOLDER.mkdir()
 profile_app.save_profile(dict(id="a"*32,name="Test",messages=[
  dict(role="user",content="첫 질문"),dict(role="assistant",content="첫 답변입니다.")]))
 root=tk.Tk();root.geometry("1100x760+5000+5000")
 errors=[];root.report_callback_exception=lambda *args:errors.append(args)
 start=time.perf_counter()
 s=desktop.Studio(root)
 root.after_cancel(s.startup_timer);root.after_cancel(s.update_timer)
 assert s.chat_render_pending and not s.messages.bubbles
 s.show_page("chat");root.update()
 assert len(s.messages.bubbles)==2 and not s.chat_render_pending
 assert any("첫 답변입니다" in c.get("1.0","end-1c") for c in children(s.messages) if isinstance(c,tk.Text))
 s.show_profile();root.update()
 assert len([c for c in children(s.profile_window) if isinstance(c,ttk.Frame) and c.cget("style")=="Profile.TFrame"])==3
 s.profile_window.withdraw()
 s.show_page("models");s.show_page("chat");root.update()
 assert len(s.messages.bubbles)==2
 s.messages.append("assistant",chr(96)*3+"svg\n<svg viewBox='0 0 30 30'><circle cx='15' cy='15' r='10'/></svg>\n"+chr(96)*3)
 root.update()
 b=next(c for c in children(s.messages) if isinstance(c,ttk.Button) and c.cget("text") in ("결과 보기","Show result"))
 with patch.object(preview,"screenshot",return_value=(base/"work/v33/logo-icon.png").read_bytes()):
  b.invoke()
  for i in range(80):
   root.update()
   labels=[c for c in children(s.messages) if isinstance(c,ttk.Label) and hasattr(c,"picture")]
   if labels:break
   time.sleep(.02)
  assert labels
 assert not errors,errors
 print("PASS first chat, profile, inline SVG",round(time.perf_counter()-start,3))
 s.finish_close()

