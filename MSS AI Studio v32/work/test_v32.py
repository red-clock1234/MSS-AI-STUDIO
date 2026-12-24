from pathlib import Path
import sys,tempfile,tkinter as tk,time
from unittest.mock import patch
work=Path(__file__).resolve().parent;sys.path.insert(0,str(work/'v32'))
import app,core,desktop,profile_app
with tempfile.TemporaryDirectory(dir=work) as folder:
 base=Path(folder);app.ROOT=core.ROOT=desktop.ROOT=base;core.DATA=base/'data/train.jsonl';app.trained_file=base/'trained.json'
 profile_app.FOLDER=base/'profiles';profile_app.FOLDER.mkdir();profile_app.save_profile({'id':'a'*32,'name':'test','messages':[]})
 packages=(base/app.TRAINING_PYTHON).parents[1]/'Lib/site-packages';packages.mkdir(parents=True)
 for name in ('peft','bitsandbytes','transformers','accelerate','unsloth','torchvision'):(packages/name).mkdir()
 python=base/app.TRAINING_PYTHON;python.parent.mkdir();python.touch()
 root=tk.Tk();s=desktop.Studio(root);root.update();assert s.training_engine=='unsloth'
 import catalog,personal,language
 language.path=base/"language.json"
 s.prompt.insert(0,"채팅")
 language.store("en","all");personal.refresh(s);root.update()
 assert s.page_title.get()=="Home" and s.prompt.get()=="채팅"
 assert s.navbuttons["models"].text=="Models" and s.table.heading("role")["text"]=="Purpose"
 s.show_page("models");s.purpose.set("코딩");s.filter_models();assert len(s.table.get_children())==10
 language.store("ko","ko");personal.refresh(s);s.prompt.delete(0,"end")
 assert s.navbuttons["models"].text=="모델"
 rows=[dict(question="우리 팀의 프로젝트 이름은?",answer="별빛")]
 with patch.object(app,"training_records",return_value=rows):
  for mode in ("ko","en","all"):
   msgs,hit=personal.compose([dict(role="user",content="우리 팀의 프로젝트 이름은?")],"model","",mode)
   assert hit[0] and "별빛" in msgs[0]["content"]
   assert personal.retrieve("model","내일 날씨") is None
   assert personal.retrieve("model","우리 팀의 프로젝트 이름은 뭐야?")
 print("PASS languages, content unchanged and retrieval")
 assert len(catalog.PICKS)==len(set(app.MODEL_SOURCES[x] for x in catalog.PICKS))==len(set(app.TRAINING_SOURCES[x] for x in catalog.PICKS))==51
 s.show_page("models")
 for band,low,high in zip(catalog.BANDS,[1,3,8,18,32],[3,8,18,32,50]):
  assert len(catalog.GROUPS[band])==10+(band==catalog.BANDS[2])
  for name in catalog.GROUPS[band]:
   assert low<=catalog.PICKS[name][2]/1e9<high
   assert app.model_family(app.MODEL_SOURCES[name][1])==name,name
  for purpose in catalog.PURPOSES:
   assert len(catalog.filtered(purpose))==10+(purpose=='범용')
   s.category.set(band);s.purpose.set(purpose);s.filter_models();root.update()
   assert len(s.table.get_children())==2+(purpose=='범용' and band==catalog.BANDS[2]) and s.table.get_children()==catalog.filtered(purpose,band)
   s.table.selection_set(s.table.get_children()[1]);root.update()
   assert s.family.get()==s.table.get_children()[1]
   assert band in s.spec.get() and purpose in s.spec.get()
 s.select_catalog('Qwen3-0.6B');root.update();assert s.family.get()=='Qwen3-0.6B'
 s.purpose.set('추론');s.filter_models();root.update();assert len(s.table.get_children())==10
 s.show_page('chat');s.toggle_thinking();assert s.reasoning_mode.get()
 s.read_model_settings();assert not s.reasoning_mode.get()
 s.toggle_options();root.update();assert s.options.winfo_manager()
 s.toggle_options();s.open_commands();root.update();assert len(s.tools.buttons)==12;s.tools.hide()
 s.prompt.insert(0,'테스트');s.new_chat();root.update();assert s.recent.size()==3
 s.change_chat(-1);root.update();assert s.prompt.get()=='테스트'
 s.history=[dict(role='user',content='테스트')];s.arrange_chat();s.messages.append('user','테스트')
 for event in ('chat_done','chat_error','cancel'):
  s.chat_busy=True;s.refresh_status();root.update()
  row=s.messages.wait_row
  assert row.winfo_ismapped() and s.status.get()==""
  assert s.messages.lanes.winfo_children()[-1]==row
  delay=s.messages.wait_timer;time.sleep(.04);root.update()
  assert delay!=s.messages.wait_timer
  if event=='cancel':s.chat_cancelled=True;s.refresh_status()
  s.events.put(('chat_done' if event=='cancel' else event,'ok'))
  time.sleep(.12);root.update()
  assert s.messages.wait_row is None and s.messages.wait_timer is None and not s.chat_busy
 print("PASS 51 unique models, 25 intersections, recent chat, tools and inline spinner success/error/cancel")
 with patch.object(app.time,"monotonic",return_value=100):app.meter("파이썬",0,100,reset=True)
 with patch.object(app.time,"monotonic",return_value=110):
  app.meter("파이썬",25,100)
  assert app.eta()=="00:30"
  s.busy=True;s.refresh_status()
  assert "25% · 예상 대기 시간 00:30" in s.status.get()
  s.busy=False
 from tkinter import simpledialog
 family=app.DEFAULT_TRAINING_MODEL
 def mock_dialog(dialog,parent,title):
  panel=tk.Frame(root);dialog.body(panel);assert dialog.engine_picker.get()=='Unsloth 4비트 가속';dialog.apply();panel.destroy()
 (base/'models').mkdir(exist_ok=True)
 (base/'models'/app.MODEL_SOURCES[family][1]).write_bytes(b'GGUF')
 with patch.object(desktop.Dialog,'__init__',mock_dialog):
  assert s.choose_training_model(root,2,running_chat=False,needs_environment=False,fixed_model=family)==(family,'unsloth')
 rows=[{'question':'q','answer':'a'}]
 def capture(cmd,log,*args,**kw):
  assert cmd[-2:]==['--engine','unsloth']
  adapter=Path(cmd[cmd.index('--output')+1]);adapter.mkdir();(adapter/'adapter_config.json').write_text('{}')
 with patch.object(app,'missing_training_model_files',return_value=[]),patch.object(app.worker,'run',side_effect=capture):
  app.train(rows,model=family,engine='unsloth')
 assert app.training_records(family)==rows
 with (patch.object(s,'choose_training_model',return_value=(family,'unsloth')),patch.object(app,'missing_training_model_files',return_value=[]),patch.object(app,'train',return_value='done') as train,patch.object(app,'trainenv') as install):
  assert s.train(rows)
  end=time.monotonic()+4
  while s.busy and time.monotonic()<end:root.update();time.sleep(.03)
  assert not s.busy and train.call_args.kwargs['engine']=='unsloth';install.assert_not_called()
 s.close()
print('PASS: optional Unsloth selection, existing environment reuse, engine option passed to trainer and adapter metadata saved')


