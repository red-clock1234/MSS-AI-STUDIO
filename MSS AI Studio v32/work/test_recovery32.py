import io,json,sys,tempfile,urllib.error
from pathlib import Path
from unittest.mock import patch
work=Path(__file__).resolve().parent
sys.path.insert(0,str(work/'v32'))
import app,knowledge,studio26
family="DeepSeek-R1-Distill-Llama-8B"
revision=app.catalog.TRAIN_REVISIONS[family]
sizes={"config.json":2,"model.safetensors":8,"tokenizer.json":3,"tokenizer_config.json":2}
def index(sha):
    return io.BytesIO(json.dumps(dict(sha=sha,siblings=[dict(rfilename=n,size=size) for n,size in sizes.items()])).encode())
with tempfile.TemporaryDirectory(dir=work) as d:
    app.ROOT=Path(d)
    dest=app.training_base(family)
    dest.mkdir(parents=True)
    meta=dest/app.MODEL_METADATA
    meta.write_text(json.dumps(dict(revision="old",files=sizes)))
    (dest/"config.json").write_bytes(b"xx")
    (dest/"model.safetensors.part").write_bytes(b"xx")
    def fetch(url,path):
        assert "/new/" in url
        assert not path.exists()
        path.write_bytes(b"y"*sizes[url.split("/")[-1]])
    def simulate(url,path):
        if revision in url:raise urllib.error.HTTPError("test",404,"not found",{},None)
        fetch(url,path)
    with patch("urllib.request.urlopen",side_effect=[index(revision),index("new")]),patch.object(app,"download",side_effect=simulate):
        app.download_training_model(family)
    with patch("urllib.request.urlopen",side_effect=AssertionError),patch.object(app,"download",side_effect=fetch):
        app.download_training_model(family)
    assert not app.missing_training_model_files(model=family)
    with patch("urllib.request.urlopen",side_effect=AssertionError),patch.object(app,"download",side_effect=AssertionError):
        app.download_training_model(family)
    assert (dest/"config.json").read_bytes()==b"yy"
    assert list(dest.glob("previous-*/config.json"))
    assert list(dest.glob("previous-*/model.safetensors.part"))
class Run:
    def check(self):pass
    def stream(self,messages,**kwargs):
        self.truncated=len(messages)==1
        return "이어" if self.truncated else "집니다."
assert knowledge.respond(Run(),[dict(role="user",content="test")],"ko",limit=192)=="이어집니다."
p={"auto_memory":False}
studio26.remember(p,"내 이름은 테스트")
assert not p.get("memory")
print("PASS stale manifest, 404 recovery, partial isolation, offline reuse, continuation, memory off")
