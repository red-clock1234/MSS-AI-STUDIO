from pathlib import Path
import sys,os,tempfile,json,threading,time
work=Path(__file__).resolve().parent
sys.path.insert(0,str(work/'v28'))
import app
with tempfile.TemporaryDirectory(dir=work) as tmp:
 root=app.ROOT=Path(tmp)
 app.TRAINING_PYTHON=Path(sys.executable)
 model="Qwen3-0.6B"
 base=app.training_base(model);base.mkdir(parents=True)
 for f in ('config.json','tokenizer_config.json','tokenizer.json','model.safetensors'):(base/f).write_text('{}')
 (root/'train_lora.py').write_text("""
import sys,os,json,time
from pathlib import Path
for line in sys.stdin:
 a=json.loads(line);data=json.loads(Path(a[a.index('--data')+1]).read_text('utf8'))
 for n in (0,1,2):print('MSS_STEP '+json.dumps(['train',n,2]),flush=True)
 if data['question']=='cancel':time.sleep(15)
 if data['question']=='fail':sys.exit(4)
 dest=Path(a[a.index('--output')+1]);dest.mkdir()
 (dest/'adapter_config.json').write_text(str(os.getpid()))
 print('MSS_COMMIT',flush=True)
""")
 def run(q):
  app.train([dict(question=q,answer='ans')],model=model)
  assert app.eta()=='00:00'
  return app.worker.process.pid
 a=run('ok');token=app.worker.generation
 assert run('ok')==a
 app.worker.release(token)
 assert app.worker.process.pid==a
 def check_cancel():
  app.cancel_download.set()
 t=threading.Timer(.3,check_cancel);t.start()
 try:run('cancel');raise AssertionError()
 except app.DownloadCancelled:pass
 finally:app.cancel_download.clear()
 assert not app.worker.process and app.training_records(model)==[dict(question='ok',answer='ans')]
 b=run('ok');assert a!=b
 (app.training_adapter(model)/'adapter_config.json').write_text('changed')
 c=run('ok');assert c!=b
 (base/'config.json').write_text('{"hidden_size":5000}')
 assert c!=run('ok')
 try:run('fail');raise AssertionError()
 except RuntimeError:pass
 assert not app.worker.process
 run('ok');app.worker.release(app.worker.generation)
 assert not app.worker.process
 print('PASS restart, stale timer, cancellation, failure, saved adapter, release, progress')

