from language import tr, preferences
import json, hashlib, os, sys, subprocess, threading, urllib.request, zipfile, shutil, webbrowser
import sqlite3, secrets, hmac, tempfile
import time
import re
from http.cookies import SimpleCookie
from pathlib import Path
from http.server import ThreadingHTTPServer
import core
from warm_worker import worker

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
MODEL_SOURCES = {
    "Qwen3-0.6B": ("ggml-org/Qwen3-0.6B-GGUF", "Qwen3-0.6B-Q4_0.gguf"),
    "Qwen3-1.7B": ("ggml-org/Qwen3-1.7B-GGUF", "Qwen3-1.7B-Q4_K_M.gguf"),
    "Qwen3-4B": ("ggml-org/Qwen3-4B-GGUF", "Qwen3-4B-Q4_K_M.gguf"),
    "Llama-3.2-3B-Instruct": ("bartowski/Llama-3.2-3B-Instruct-GGUF", "Llama-3.2-3B-Instruct-Q4_K_M.gguf"),
    "Phi-4-mini-instruct": ("bartowski/microsoft_Phi-4-mini-instruct-GGUF", "microsoft_Phi-4-mini-instruct-Q4_K_M.gguf"),
    "Gemma-3-4B-it": ("bartowski/google_gemma-3-4b-it-GGUF", "google_gemma-3-4b-it-Q4_K_M.gguf"),
    "Gemma-4-E2B": ("unsloth/gemma-4-E2B-it-GGUF", "gemma-4-E2B-it-Q4_K_M.gguf"),
    "Gemma-4-E4B": ("unsloth/gemma-4-E4B-it-GGUF", "gemma-4-E4B-it-Q4_K_M.gguf"),
    "Ministral-3-3B": ("bartowski/mistralai_Ministral-3-3B-Instruct-2512-GGUF", "Ministral-3-3B-Instruct-2512-Q4_K_M.gguf"),
    "Qwen2.5-Coder-1.5B-Instruct": ("unsloth/Qwen2.5-Coder-1.5B-Instruct-GGUF", "Qwen2.5-Coder-1.5B-Instruct-Q4_K_M.gguf"),
    "DeepSeek-R1-Distill-Qwen-1.5B": ("unsloth/DeepSeek-R1-Distill-Qwen-1.5B-GGUF", "DeepSeek-R1-Distill-Qwen-1.5B-UD-Q4_K_XL.gguf"),
    "DeepSeek-R1-Distill-Qwen-7B": ("unsloth/DeepSeek-R1-Distill-Qwen-7B-GGUF", "DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf"),
    "DeepSeek-R1-Distill-Llama-8B": ("unsloth/DeepSeek-R1-Distill-Llama-8B-GGUF", "DeepSeek-R1-Distill-Llama-8B-UD-Q4_K_XL.gguf"),
}
TRAINING_SOURCES = {
    "Qwen3-0.6B": "unsloth/Qwen3-0.6B-unsloth-bnb-4bit",
    "Qwen3-1.7B": "unsloth/Qwen3-1.7B-bnb-4bit",
    "Qwen3-4B": "unsloth/Qwen3-4B-unsloth-bnb-4bit",
    "Llama-3.2-3B-Instruct": "unsloth/Llama-3.2-3B-Instruct-bnb-4bit",
    "Phi-4-mini-instruct": "unsloth/Phi-4-mini-instruct-unsloth-bnb-4bit",
    "Gemma-3-4B-it": "unsloth/gemma-3-4b-it-unsloth-bnb-4bit",
    "Gemma-4-E2B": "unsloth/gemma-4-E2B-it-unsloth-bnb-4bit",
    "Gemma-4-E4B": "unsloth/gemma-4-E4B-it-unsloth-bnb-4bit",
    "Ministral-3-3B": "unsloth/Ministral-3-3B-Instruct-2512-unsloth-bnb-4bit",
    "Qwen2.5-Coder-1.5B-Instruct": "unsloth/Qwen2.5-Coder-1.5B-Instruct-bnb-4bit",
    "DeepSeek-R1-Distill-Qwen-1.5B": "unsloth/DeepSeek-R1-Distill-Qwen-1.5B-bnb-4bit",
    "DeepSeek-R1-Distill-Qwen-7B": "unsloth/DeepSeek-R1-Distill-Qwen-7B-unsloth-bnb-4bit",
    "DeepSeek-R1-Distill-Llama-8B": "unsloth/DeepSeek-R1-Distill-Llama-8B-unsloth-bnb-4bit",
}
import catalog
catalog.register(MODEL_SOURCES, TRAINING_SOURCES)
MODEL_CATEGORIES = dict(catalog.GROUPS)
# Existing downloads, adapters and local files stay accessible outside the download catalog.
LEGACY = tuple(name for name in MODEL_SOURCES if name not in catalog.PICKS)
import urllib.parse
QUANTS = ["Q3_K_M","Q4_K_M","Q5_K_M","Q6_K","Q8_0"]
VARIANTS = {}
VARIANT_SIZES = {}
variant_lock = threading.Lock()
def gpu_layers():
    try:
        settings=json.loads((ROOT/"appearance.json").read_text())
        if settings.get("gpu",True) is False:
            return "0"
    except (OSError,ValueError,AttributeError):
        pass
    return "99"

def variants(name):
    repo,_=MODEL_SOURCES[name]
    req=urllib.request.Request("https://huggingface.co/api/models/"+repo+"?blobs=true",headers={"User-Agent":"MSS-AI-Studio"})
    with urllib.request.urlopen(req,timeout=20) as r: files=json.load(r).get("siblings",[])
    found={}
    for q in (*QUANTS, "Q4_0", "UD-Q4_K_XL"):
        matches=[f["rfilename"] for f in files if re.search(r"[-_.]" + re.escape(q) + r"\.gguf$", f.get("rfilename", ""), re.I)
                 and "/" not in f["rfilename"] and not f["rfilename"].lower().startswith(("mmproj","mtp-"))]
        if matches:
            key=name+"|"+q
            with variant_lock:
                filename=sorted(matches)[0]
                VARIANTS[key]=(repo,filename)
                VARIANT_SIZES[key]=next((f.get("size",0) for f in files if f.get("rfilename")==filename),0)
            found[q]=key
    return found
MODELS = [*catalog.PICKS, *LEGACY]


def model_family(filename):
    filename = Path(filename).name.casefold()
    for name, (_, default) in MODEL_SOURCES.items():
        if filename == default.casefold():
            return name
    # Never mistake a distilled model for its underlying family.
    if "llama-3.1-8b-instruct" in filename:
        return "Meta-Llama-3.1-8B-Instruct"
    for family in sorted(MODEL_SOURCES, key=len, reverse=True):
        if re.search(r"(?:^|[-_.])" + re.escape(family.casefold()) + r"(?:[-_.]|$)", filename):
            return family
    normalized = re.sub(r"[^a-z0-9]", "", filename)
    for family in sorted(MODEL_SOURCES, key=len, reverse=True):
        if re.sub(r"[^a-z0-9]", "", family.casefold()) in normalized:
            return family
    return None


def model_bundle_ready(family, gguf_names):
    return (any(model_family(name) == family for name in gguf_names)
            and not missing_training_model_files(model=family))


def download_model_bundle(family, variants_to_fetch=()):
    """Download one catalog model for both workflows, sharing its base across GGUF variants."""
    if family not in MODEL_SOURCES or any(key.partition("|")[0] != family for key in variants_to_fetch):
        raise ValueError(tr("같은 모델에 속한 버전을 선택하세요."))
    keys = tuple(dict.fromkeys(variants_to_fetch)) or (family,)
    fetch_batch(keys)
    check_cancel()
    download_training_model(family)
    selected = VARIANTS[keys[0]][1] if keys[0] in VARIANTS else MODEL_SOURCES[family][1]
    return selected
jobs = {"status": tr("준비 완료"), "busy": False, "percent": None}
progress_hook = None
cancel_download = threading.Event()


def meter(phase, done=0, total=0, *, reset=False):
    now = time.monotonic()
    if reset or jobs.get("phase") != phase or jobs.get("total") != total or done < jobs.get("done", 0):
        jobs.update(started=now, phase=phase, total=total)
    if done and (done != jobs.get("done") or now == jobs["started"]):
        jobs["deadline"] = now + (now-jobs["started"])*(total-done)/done
    jobs.update(status=phase, done=done, percent=min(100, int(100*done/total)) if total else None)


def eta():
    if jobs.get("percent") == 100:
        return "00:00"
    done, total = jobs.get("done", 0), jobs.get("total", 0)
    if not done or not total or jobs.get("phase") != jobs["status"]:
        return f"{tr("계산 중")}"
    import math
    remaining = math.ceil(jobs["deadline"]-time.monotonic())
    if remaining <= 0:
        return f"{tr("다시 계산 중")}"
    h, rest = divmod(remaining, 3600)
    return (f"{h:02d}:" if h else "") + f"{rest//60:02d}:{rest%60:02d}"


class DownloadCancelled(Exception):
    pass


def check_cancel():
    if cancel_download.is_set():
        raise DownloadCancelled()


def run_hidden(*args, **kwargs):
    return subprocess.run(*args, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0), **kwargs)


def log_tail(path, limit=6000):
    if not path.is_file():
        return ""
    with path.open("rb") as stream:
        stream.seek(max(0, path.stat().st_size - limit))
        return stream.read().decode("utf-8", errors="replace").strip()


def stop_process_tree(process):
    if process.poll() is not None:
        return
    if sys.platform == "win32":
        try:
            run_hidden(["taskkill", "/T", "/F", "/PID", str(process.pid)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            pass
    if process.poll() is None:
        process.kill()


def run_logged(command, log, *, timeout=None, idle_timeout=None, cancellable=False):
    """Keep live command output and stop stalled installers with an actionable error."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    if cancellable:
        check_cancel()
    phase = jobs["status"]
    meter(phase, reset=True)
    with log.open("ab") as output:
        output.write(("\n" + jobs["status"] + "\n").encode("utf-8"))
        output.flush()
        with subprocess.Popen(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                              stdout=output, stderr=subprocess.STDOUT,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as process:
            started = last_output = time.monotonic()
            previous_size = log.stat().st_size
            while process.poll() is None:
                if cancellable and cancel_download.is_set():
                    stop_process_tree(process)
                    raise DownloadCancelled()
                now = time.monotonic()
                size = log.stat().st_size
                if size != previous_size:
                    previous_size, last_output = size, now
                    lines = log_tail(log, 3000).splitlines()
                    if lines:
                        jobs["detail"] = lines[-1].strip()[:120] if "%" not in lines[-1] else ""
                        progress = next((re.fullmatch(r"Progress (\d+) of (\d+)", line.strip())
                                         for line in reversed(lines) if re.fullmatch(r"Progress (\d+) of (\d+)", line.strip())), None)
                        if progress and int(progress[2]) > 0 and lines[-1].lstrip().startswith("Progress "):
                            meter(phase, int(progress[1]), int(progress[2]), reset=jobs.get("percent") is None)
                        else:
                            jobs["percent"] = None
                if (timeout and now - started >= timeout) or (idle_timeout and now - last_output >= idle_timeout):
                    stop_process_tree(process)
                    raise TimeoutError(f"{jobs['status']}{tr(' 시간 초과. 설치에서 로그를 확인하세요.\n로그: ')}{log.name}")
                try:
                    process.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    pass
            if process.returncode:
                raise RuntimeError(f"{jobs['status']}{tr(' 실패 (종료 코드 ')}{process.returncode}).\n{log_tail(log, 2500)}{tr('\n로그: ')}{log.name}")


def local_paths():
    try:
        data=json.loads((ROOT/"local-paths.json").read_text(encoding="utf8"))
        return data if isinstance(data,dict) else {}
    except (ValueError,OSError):
        return {}

def runtime_dir():
    return ROOT/Path(local_paths().get("runtime","runtime"))

TRAINING_PYTHON=Path(local_paths().get("training",".venv"))/"Scripts"/"python.exe"
TRAINING_BASE = Path("models") / "Qwen3-1.7B-training"
DEFAULT_TRAINING_MODEL = "Qwen3-1.7B"
MODEL_METADATA = ".mss-training-source.json"


def training_base(model):
    if model.startswith("local-") and re.fullmatch("local-[a-f0-9]{18}",model):
        import library
        return library.source(model) or ROOT/"models"/(model+"-training")
    if model not in TRAINING_SOURCES:
        raise ValueError(tr("지원하는 학습용 모델을 선택하세요."))
    folder = ROOT / "models"
    canonical = folder / f"{model}-training"
    alternatives = (canonical, folder / model, folder / TRAINING_SOURCES[model].split("/")[-1])
    return next((candidate for candidate in alternatives if checkpoint_present(candidate)), canonical)


def training_adapter(model):
    training_base(model)  # Verify model is in the catalog before using it as a directory name.
    import version_store
    return version_store.paths(model)[0]


def training_payload(files):
    support = {"config.json", "tokenizer.json", "tokenizer_config.json", "tokenizer.model", "tekken.json",
               "special_tokens_map.json", "added_tokens.json", "vocab.json", "merges.txt", "chat_template.jinja",
               "generation_config.json", "preprocessor_config.json", "processor_config.json",
               "image_processor_config.json", "video_preprocessor_config.json", "feature_extractor_config.json"}
    weights = {"model.safetensors"} if "model.safetensors" in files else {
        name for name in files if name == "model.safetensors.index.json"
        or re.fullmatch(r"model(?:\.safetensors)?-\d+-of-\d+\.safetensors", name)}
    return {name: size for name, size in files.items() if name in support or name in weights}


def training_records(model):
    try:
        return json.loads((training_adapter(model) / "training-info.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def read_model_manifest(folder):
    path = folder / MODEL_METADATA
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
        files = manifest["files"]
        if (isinstance(files, dict) and files and isinstance(manifest["revision"], str)
                and all(isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9_.-]+\.[a-z0-9]+", name)
                        and isinstance(size, int) and size >= 0 for name, size in files.items())):
            files = training_payload(files)
            if "config.json" in files and any(name.endswith(".safetensors") for name in files):
                return dict(manifest, files=files)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def checkpoint_present(folder):
    """Accept complete local Transformers checkpoints from versions without a manifest."""
    manifest = read_model_manifest(folder)
    if manifest:
        return all(model_file_present(folder / name, size) for name, size in manifest["files"].items())
    if not model_file_present(folder / "config.json") or not model_file_present(folder / "tokenizer_config.json"):
        return False
    tokenizer = any(model_file_present(folder / name) for name in ("tokenizer.json", "tokenizer.model", "tekken.json"))
    tokenizer = tokenizer or all(model_file_present(folder / name) for name in ("vocab.json", "merges.txt"))
    if not tokenizer:
        return False
    if model_file_present(folder / "model.safetensors"):
        return True
    try:
        with (folder / "model.safetensors.index.json").open(encoding="utf-8") as stream:
            shards = set(json.load(stream)["weight_map"].values())
        return bool(shards) and all(re.fullmatch(r"[A-Za-z0-9_.-]+\.safetensors", name)
                                    and model_file_present(folder / name) for name in shards)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def model_file_present(path, size=0):
    try:
        actual_size = path.stat().st_size if path.is_file() else 0
    except OSError:
        return False
    return actual_size > 0 and (not size or actual_size == size)


def missing_training_model_files(folder=None, *, model=DEFAULT_TRAINING_MODEL):
    folder = folder if folder is not None else training_base(model)
    manifest = read_model_manifest(folder)
    if manifest:
        sizes = manifest["files"]
    else:
        return [] if checkpoint_present(folder) else [tr("모델 가중치 및 토크나이저")]
    return [name for name, size in sizes.items() if not model_file_present(folder / name, size)]


def download_training_model(model=DEFAULT_TRAINING_MODEL):
    try:
        return fetch_weights(model)
    except urllib.error.HTTPError as error:
        if error.code!=404:raise
        return fetch_weights(model,refresh=True)

def fetch_weights(model,refresh=False):
    check_cancel()
    dest = training_base(model)
    pending = missing_training_model_files(dest, model=model)
    if not pending:
        return f"{model}{tr(' 학습 파일이 이미 있습니다.')}"
    if model.startswith("local-"):
        raise FileNotFoundError(tr("원본 연결"))
    dest.mkdir(parents=True, exist_ok=True)
    repo = TRAINING_SOURCES[model]
    manifest = read_model_manifest(dest)
    pinned=catalog.TRAIN_REVISIONS.get(model)
    if refresh or not manifest or manifest.get("repo",repo)!=repo or (pinned and manifest["revision"]!=pinned and not manifest.get("refreshed")):
        jobs["status"] = f"{model}{tr(' 학습 파일 목록 확인 중')}"
        revision = "/revision/" + catalog.TRAIN_REVISIONS[model] if model in catalog.PICKS and not refresh else ""
        request = urllib.request.Request(f"https://huggingface.co/api/models/{repo}{revision}?blobs=true", headers={"User-Agent": "MSS-AI-Studio"})
        with urllib.request.urlopen(request, timeout=30) as response:
            metadata = json.load(response)
        files = {}
        for item in metadata["siblings"]:
            name = item["rfilename"]
            if re.fullmatch(r"[A-Za-z0-9_.-]+\.(?:json|jinja|model|txt|safetensors|tiktoken)", name):
                files[name] = item.get("size", 0) or 0
        files = training_payload(files)
        if "config.json" not in files or not any(name.endswith(".safetensors") for name in files):
            raise ValueError(f"{model}{tr(' 저장소에서 학습용 설정과 Safetensors를 찾을 수 없습니다.')}")
        if manifest and (manifest["revision"]!=metadata["sha"] or manifest.get("repo",repo)!=repo):
            # Keep incompatible pieces apart from the new revision, including partial transfers.
            old=dest/("previous-"+hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()[:12])
            old.mkdir(exist_ok=True)
            for filename in set(files)|set(manifest["files"]):
                for part in (filename,filename+".part"):
                    if (dest/part).is_file():
                        (dest/part).replace(old/part)
        manifest = {"revision": metadata["sha"], "files": files,"repo":repo,"refreshed":refresh}
        path = dest / MODEL_METADATA
        temp_manifest = path.with_suffix(".tmp")
        temp_manifest.write_text(json.dumps(manifest), encoding="utf-8")
        temp_manifest.replace(path)
        pending = missing_training_model_files(dest, model=model)
    try:
        for index, name in enumerate(pending):
            jobs.update(percent=None, status=f"{model}{tr(' 학습 파일 · ')}{index + 1}/{len(pending)} · {name}",
                        detail="", batch=(index, len(pending)))
            tmp = dest / (name + ".part")
            url = f"https://huggingface.co/{repo}/resolve/{manifest['revision']}/{name}"
            download(url, tmp)
            size = manifest["files"][name]
            if not tmp.stat().st_size or (size and size != tmp.stat().st_size):
                raise IOError(f"{name}{tr(' 다운로드 파일 크기가 맞지 않습니다.')}")
            tmp.replace(dest / name)
    finally:
        jobs.pop("batch", None)
    return f"{model}{tr(' 학습 파일 준비 완료')}"

trained_file = ROOT / "trained.json"
DB = ROOT / "accounts.sqlite3"
def db():
    c=sqlite3.connect(DB,timeout=15)
    c.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT UNIQUE, salt BLOB, hash BLOB, admin INTEGER)")
    c.execute("CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, uid INTEGER, expires INTEGER)")
    c.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, uid INTEGER, role TEXT, content TEXT)")
    return c
def password_hash(p,salt):
    return hashlib.pbkdf2_hmac("sha256",p.encode(),salt,600000)
def digest(row):
    if "text" in row:
        return hashlib.sha256(("document:"+row["text"]).encode()).hexdigest()
    return hashlib.sha256(json.dumps([row["question"], row["answer"]], ensure_ascii=False).encode()).hexdigest()
def trained_path():
    import version_store
    return version_store.paths(DEFAULT_TRAINING_MODEL)[2]

def trained():
    try: return set(json.loads(trained_path().read_text(encoding="utf-8")))
    except FileNotFoundError: return set()
def job(fn):
    if jobs["busy"]: raise ValueError(tr("작업이 진행 중입니다."))
    jobs.update(busy=True, status=tr("작업 시작"), percent=None)
    def run():
        try: fn(); jobs["status"] = f"{tr("완료")}"
        except Exception as e: jobs["status"] = tr("오류: ") + str(e)
        finally: jobs["busy"] = False
    threading.Thread(target=run, daemon=True).start()
from maintenance import download, archive_adapter
RUNTIME_REQUIRED = ("llama-server.exe", "ggml-cuda.dll", "cudart64_12.dll", "cublas64_12.dll", "cublasLt64_12.dll")


def runtime_ready():
    return all((runtime_dir() / name).is_file() and (runtime_dir() / name).stat().st_size
               for name in RUNTIME_REQUIRED)


def runtime():
    check_cancel()
    if runtime_ready():
        return f"{tr("GGUF 실행 환경이 이미 설치되어 있습니다.")}"
    jobs["status"] = f"{tr("llama.cpp 다운로드 중")}"
    req = urllib.request.Request("https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=30",
                                 headers={"User-Agent":"MyAI-Studio"})
    with urllib.request.urlopen(req,timeout=30) as r: releases = json.load(r)
    main=[]; extras=[]
    for release in releases:
        cuda = [a for a in release["assets"] if "win" in a["name"].lower() and "x64" in a["name"].lower()
                and "cuda" in a["name"].lower() and "12." in a["name"] and a["name"].endswith(".zip")]
        main = [a for a in cuda if "cudart" not in a["name"].lower()]
        extras = [a for a in cuda if "cudart" in a["name"].lower()]
        if main and extras:
            version = next((v for v in ["12.4","12.8","12.6","12.9"] if v in main[0]["name"]),None)
            if version:
                main=[a for a in main if version in a["name"]]
                extras=[a for a in extras if version in a["name"]]
                if main and extras: break
        main=[]; extras=[]
    if not main: raise ValueError(tr("CUDA 12 x64 배포를 찾지 못했습니다. 기존 runtime을 사용하세요."))
    if runtime_dir()!=ROOT/"runtime":raise RuntimeError(tr("GGUF 실행 환경 다운로드")+" · "+str(runtime_dir()))
    dest = ROOT / "runtime"; dest.mkdir(exist_ok=True)
    cache = ROOT / "runtime-cache"
    cache.mkdir(exist_ok=True)
    # Stage all files before replacing the installed runtime.
    with tempfile.TemporaryDirectory(prefix="runtime-stage-",dir=ROOT) as stage:
        stage=Path(stage)
        unpack=stage/"files";unpack.mkdir()
        packages=[main[0]] + extras[:1]
        for index,a in enumerate(packages):
            check_cancel()
            jobs.update(status=f"{tr("GGUF 실행 환경 다운로드 중")}", detail=f"{tr("실행 파일")}" if index == 0 else f"{tr("CUDA 실행 라이브러리")}")
            archive = cache / (str(int(a["id"])) + ".zip")
            if not archive.is_file() or archive.stat().st_size != a["size"] or not zipfile.is_zipfile(archive):
                part = archive.with_suffix(".part")
                jobs["batch"] = (index, len(packages))
                try:
                    download(a["browser_download_url"], part)
                    if part.stat().st_size != a["size"] or not zipfile.is_zipfile(part):
                        raise IOError(tr("GGUF 패키지 다운로드가 불완전합니다."))
                    part.replace(archive)
                finally:
                    jobs.pop("batch", None)

            meter(tr("실행 파일 검사 및 압축 해제"))
            with zipfile.ZipFile(archive) as z:
                bad=z.testzip()
                if not bad:
                    for entry in z.infolist():
                        check_cancel()
                        name=Path(entry.filename.replace("\\","/")).name
                        if name.lower().endswith((".dll",".exe")):
                            with z.open(entry) as src, (unpack/name).open("wb") as out:
                                shutil.copyfileobj(src,out)
            if bad:
                archive.unlink()
                raise IOError(tr("손상된 GGUF 패키지 항목: ") + bad)
            meter(tr("실행 파일 준비"), index + 1, len(packages))
        available={p.name.lower() for p in unpack.iterdir()}
        if any(n.lower() not in available for n in RUNTIME_REQUIRED):
            raise IOError(tr("CUDA 실행 파일 일부가 배포 ZIP에 없습니다."))
        check_cancel()
        for p in unpack.iterdir(): shutil.copy2(p,dest/p.name)
    return f"{tr("GGUF 실행 환경 준비 완료")}"
def gguf_files(name):
    repo,file=VARIANTS[name] if name in VARIANTS else MODEL_SOURCES[name]
    expected=VARIANT_SIZES.get(name,catalog.PICKS[name][2] if name in catalog.PICKS else 0)
    return catalog.PARTS.get(file,((file,expected),))

def valid_gguf(path,expected=0):
    if not model_file_present(path,expected):return False
    try:
        with path.open("rb") as stream:return stream.read(4)==b"GGUF"
    except OSError:return False

def gguf_present(name):
    return all(valid_gguf(ROOT/"models"/Path(remote).name,size) for remote,size in gguf_files(name))

def fetch_model(name):
    repo,_=VARIANTS[name] if name in VARIANTS else MODEL_SOURCES[name]
    folder=ROOT/"models"
    folder.mkdir(exist_ok=True)
    revision=catalog.GGUF_REVISIONS.get(name,"main")
    changed=False
    files=gguf_files(name)
    for index,(remote,expected) in enumerate(files,1):
        check_cancel()
        file=Path(remote).name
        final=folder/file
        if valid_gguf(final,expected):continue
        meter(name+tr(" 다운로드 중")+f"  {index}/{len(files)}")
        tmp=folder/(file+".part")
        download("https://huggingface.co/"+repo+"/resolve/"+revision+"/"+remote,tmp)
        if expected and tmp.stat().st_size!=expected:
            raise IOError(file+tr(" 다운로드 파일 크기가 맞지 않습니다."))
        if not valid_gguf(tmp):
            raise IOError(file+tr(" 파일이 GGUF 형식이 아닙니다."))
        tmp.replace(final)
        changed=True
    return changed

def fetch_batch(names):
    count = 0
    try:
        for i,name in enumerate(names):
            check_cancel()
            jobs["batch"]=(i,len(names))
            count += bool(fetch_model(name))
            meter(tr("모델 파일 준비"), i+1, len(names))
    finally: jobs.pop("batch",None)
    return f"{tr('모델 ')}{count}{tr('개 다운로드 완료 · 기존 파일 ')}{len(names) - count}{tr('개 건너뜀')}"
def cuda_build(driver,capability):
    major=int(driver.split('.')[0])
    sm=round(float(capability)*10)
    if sm<60:
        raise RuntimeError("4-bit training requires an NVIDIA GPU with compute capability 6.0 or higher.")
    if major>=580 and sm>=75:return "cu130"
    if major>=570 and sm>=80:return "cu128"
    if major>=560 and sm<100:return "cu126"
    raise RuntimeError("NVIDIA 드라이버를 업데이트하세요. / Update the NVIDIA driver.")

def detect_cuda():
    try:
        result=run_hidden(["nvidia-smi","--query-gpu=name,driver_version,compute_cap","--format=csv,noheader"],
                          capture_output=True,text=True,timeout=15,check=True)
        name,driver,sm=map(str.strip,result.stdout.splitlines()[0].rsplit(",",2))
        return name,driver,sm,cuda_build(driver,sm)
    except (IndexError,ValueError,OSError,subprocess.SubprocessError) as exc:
        raise RuntimeError(tr("NVIDIA GPU를 확인하지 못했습니다. NVIDIA 드라이버 설치 상태를 확인하세요.")) from exc

def cuda_probe(python):
    return [str(python), "-c", "import torch; "
            "print(torch.__version__, torch.version.cuda); "
            "assert torch.cuda.is_available(), 'CUDA is unavailable'; "
            "assert (torch.ones(2,device='cuda')+1).sum().item()==4; "
            "print(torch.cuda.get_device_name(0))"]

def training_environment_requirements(model, engine):
    accelerated = engine == "unsloth"
    vision = accelerated or model.lower().startswith(("gemma-3-", "gemma-4-", "ministral-3-"))
    python = ROOT / TRAINING_PYTHON
    if not python.is_file():
        return vision, ["Python"]
    packages = python.parents[1] / "Lib" / "site-packages"
    wanted = [("torch", "PyTorch"), ("transformers", "Transformers"), ("peft", "PEFT"),
              ("bitsandbytes", "bitsandbytes"), ("accelerate", "Accelerate")]
    if vision:
        wanted.append(("torchvision", "TorchVision"))
    if accelerated:
        wanted.append(("unsloth", "Unsloth"))
    return vision, [label for name, label in wanted if not (packages / name).is_dir()]


def check_training_env(log, *, cancellable=False, accelerated=False):
    python = ROOT / TRAINING_PYTHON
    if not python.is_file():
        raise FileNotFoundError(tr("설치에서 4비트 학습 환경를 다운로드하세요."))
    jobs.update(status=tr("4비트 학습 환경 및 CUDA 확인 중"), detail="")
    run_logged(cuda_probe(python),log,timeout=90,cancellable=cancellable)
    run_logged([str(python), "-c", ("import unsloth; " if accelerated else "") + "import accelerate, transformers, peft, bitsandbytes; "
                "print('QLoRA training packages ready')"],
               log, timeout=180, cancellable=cancellable)


def trainenv(*, vision=False, accelerated=False, cuda_only=False):
    worker.release()
    python = ROOT / TRAINING_PYTHON
    log = ROOT / "training-install.log"
    log.write_text("", encoding="utf-8")
    vision = vision or accelerated
    vision_ready = (python.parents[1] / "Lib" / "site-packages" / "torchvision").is_dir()
    if python.is_file() and (not vision or vision_ready):
        try:
            if cuda_only:
                jobs.update(status="CUDA · GPU",detail="")
                run_logged(cuda_probe(python),log,timeout=90,cancellable=True)
                return "CUDA · GPU 확인 완료 / GPU ready"
            check_training_env(log, cancellable=True, accelerated=accelerated)
        except (RuntimeError, TimeoutError, OSError):
            pass
        else:
            return f"{tr("선택한 학습 환경이 이미 준비되어 있습니다.")}"
    if TRAINING_PYTHON.is_absolute():
        raise RuntimeError("External environment incomplete. "+str(python))
    name,driver,sm,build=detect_cuda()
    with log.open("a",encoding="utf8") as output:
        output.write(f"{name} · {driver} · SM {sm} · {build}\\n")
    steps = []
    if not python.is_file() or not (python.parents[1] / "Lib" / "site-packages" / "pip").is_dir():
        steps.append((tr("Python 가상 환경 준비"), [sys.executable, "-m", "venv", str(python.parents[1])]))
    pip = [str(python), "-m", "pip", "--disable-pip-version-check", "--timeout", "60", "--retries", "2",
           "install", "--no-input", "--progress-bar", "raw"]
    # Resolve torch and torchvision from ONE CUDA index. Never fall back to CPU wheels.
    extras=["transformers>=5.10,<6","peft","accelerate","bitsandbytes"]
    if accelerated:extras.append("unsloth==2026.12.13")
    cmd=pip+["--index-url","https://download.pytorch.org/whl/"+build,"torch"]
    if vision or vision_ready:cmd.append("torchvision")
    if python.is_file():
        current=run_hidden([str(python),"-c","import torch;print(torch.version.cuda)"],
                           capture_output=True,text=True,timeout=60)
        target=build[2:-1]+"."+build[-1]
        if current.stdout.strip()!=target:cmd.extend(["--upgrade","--force-reinstall"])
    steps.append((f"{name} · CUDA {build[2:-1]}.{build[-1]}",cmd))
    if not cuda_only:
        steps.append((tr("CUDA 4비트 학습 환경 설치"),pip+["--index-url","https://pypi.org/simple","--extra-index-url",
                    "https://download.pytorch.org/whl/"+build,"torch"]+extras))
    for index, (label, command) in enumerate(steps, 1):
        status = f"{index}/{len(steps) + 1}{tr('단계 · ')}{label}"
        jobs.update(status=status, detail="", percent=None)
        if progress_hook:
            progress_hook(status, 35 + round(45 * index / (len(steps) + 1)))
        if not cuda_only and index==len(steps):
            installed=run_hidden([str(python),"-c","import torch;print(torch.__version__)"],
                                 capture_output=True,text=True,timeout=90,check=True).stdout.strip()
            if not installed.endswith("+"+build):
                raise RuntimeError(f"Expected {build}, found torch {installed}.")
            command[command.index("torch")]="torch=="+installed
        run_logged(command, log, timeout=3600, idle_timeout=720, cancellable=True)
    if cuda_only:
        run_logged(cuda_probe(python),log,timeout=90,cancellable=True)
        return f"{name} · CUDA {build[2:-1]}.{build[-1]} · GPU OK"
    check_training_env(log, cancellable=True, accelerated=accelerated)
    return f"{tr("4비트 학습 환경 설치 및 CUDA 확인 완료")}"
def train(*args, **kwargs):
    try:
        return _train(*args, **kwargs)
    except BaseException:
        worker.release()
        raise


def _train(selected_rows=None, *, before_training=None, model=DEFAULT_TRAINING_MODEL, engine="unsloth"):
    if engine not in ("standard", "unsloth"):
        raise ValueError(tr("지원하는 4비트 학습 방식을 선택하세요."))
    data = core.rows() if selected_rows is None else selected_rows
    if not data: raise ValueError(tr("학습 데이터가 없습니다."))
    if missing_training_model_files(model=model):
        raise FileNotFoundError(f"{tr('설치에서 ')}{model}{tr(' 학습용 파일을 다운로드하세요.')}")
    v = ROOT / TRAINING_PYTHON
    log = ROOT / "training.log"
    log.write_text("", encoding="utf-8")
    if not v.is_file():
        raise FileNotFoundError(tr("설치에서 4비트 학습 환경을 준비하세요."))
    check_cancel()
    if before_training:
        before_training()
    jobs.update(status=f"{model}{tr(' 추가 학습 중')}", detail="", percent=None)
    # Train and record completion against the same snapshot.
    adapter = training_adapter(model)
    adapter.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="mss-training-", dir=adapter.parent) as directory:
        stage = Path(directory)
        dataset = Path(directory) / "train.jsonl"
        dataset.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in data), encoding="utf-8")
        try:
            worker.run([str(v), "-u", str(ROOT/"train_lora.py"), "--data", str(dataset),
                        "--base", str(training_base(model)), "--adapter", str(adapter),
                        "--output", str(stage / "new-adapter"), "--engine", engine], log, data)
            check_cancel()
        except BaseException:
            worker.release()
            raise
        new_adapter = stage / "new-adapter"
        if not (new_adapter / "adapter_config.json").is_file():
            raise RuntimeError(tr("학습 결과 어댑터를 찾을 수 없습니다."))
        records = {row["question"]: row for row in training_records(model)}
        records.update({row["question"]: {"question": row["question"], "answer": row["answer"]} for row in data if "text" not in row})
        (new_adapter / "training-info.json").write_text(json.dumps(list(records.values()), ensure_ascii=False), encoding="utf-8")
        if model != DEFAULT_TRAINING_MODEL:
            record = adapter / "trained.json"
            previous = set(json.loads(record.read_text(encoding="utf-8"))) if record.is_file() else set()
            (new_adapter / "trained.json").write_text(json.dumps(sorted(previous | {digest(r) for r in data})), encoding="utf-8")
        archive_adapter(model, adapter)
        old_adapter = stage / "old-adapter"
        if adapter.exists():
            adapter.replace(old_adapter)
        try:
            new_adapter.replace(adapter)
        except OSError:
            if old_adapter.exists():
                old_adapter.replace(adapter)
            raise
        marker = stage/"completed-key"
        if marker.exists():
            key = marker.read_text()
            if re.fullmatch("[a-f0-9]{64}",key):
                shutil.rmtree(ROOT/"checkpoints"/key,ignore_errors=True)
    if model == DEFAULT_TRAINING_MODEL:
        trained_path().write_text(json.dumps(sorted(trained() | {digest(r) for r in data})),encoding="utf-8")
    worker.committed(adapter)
    return f"{model}{tr(' 추가 학습 완료')}"

class Handler(core.Handler):
    def user(self):
        try:
            cookie=SimpleCookie(self.headers.get("Cookie",""))
            token=cookie["myai_session"].value
            import time
            with db() as c:
                return c.execute("SELECT users.id,name,admin FROM sessions JOIN users ON users.id=sessions.uid WHERE token=? AND expires>?",(token,int(time.time()))).fetchone()
        except (KeyError,ValueError): return None
    def authenticated(self):
        u=self.user()
        if not u: self.reply({"error":"로그인이 필요합니다."},401)
        return u
    def do_GET(self):
        if self.path.startswith("/variants?"):
            try:
                name=urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)["name"][0]
                if name not in MODEL_SOURCES: raise ValueError("모델을 찾을 수 없습니다.")
                result=variants(name)
                self.reply({"variants":result,"files":{q:VARIANTS[k][1] for q,k in result.items()},
                            "sizes":{q:VARIANT_SIZES[k] for q,k in result.items()}})
            except Exception as e: self.reply({"error":str(e)},400)
        elif self.path == "/":
            data=(ROOT/"index.html").read_bytes()
            self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8")
            self.end_headers(); self.wfile.write(data)
        elif self.path == "/me":
            u=self.user()
            self.reply({"user": {"name":u[1],"admin":bool(u[2])} if u else None})
        elif not self.authenticated(): return
        elif self.path == "/history":
            with db() as c:
                items=c.execute("SELECT role,content FROM messages WHERE uid=? ORDER BY id",(self.user()[0],)).fetchall()
            self.reply([{"role":r,"content":t} for r,t in items])
        elif self.path == "/catalog":
            seen=trained()
            self.reply({"catalog":list(catalog.PICKS),"sources":catalog.GGUF,"models":core.models(),"rows":[dict(r,trained=digest(r) in seen) for r in core.rows()] if self.user()[2] else [],
                        "job":dict(jobs, eta=eta()),"runtime":(runtime_dir()/"llama-server.exe").exists()})
        elif self.path == "/export":
            self.reply({"error":"POST 사용"},405)
        elif self.user()[2]: super().do_GET()
        else: self.reply({"error":"권한 없음"},403)
    def do_POST(self):
        if self.path in ("/login","/register","/logout","/history","/history/clear"):
            try:
                if self.headers.get("Origin") != "http://127.0.0.1:8765": raise ValueError("잘못된 요청")
                size=int(self.headers.get("Content-Length",0))
                if size>1000000: raise ValueError("요청이 너무 큽니다.")
                b=json.loads(self.rfile.read(size) or b"{}")
                import time
                if self.path in ("/login","/register"):
                    name=b.get("name","").strip(); p=b.get("password","")
                    if not 1<=len(name)<=64 or not 8<=len(p)<=256: raise ValueError("이름과 8자 이상 비밀번호를 입력하세요.")
                    with db() as c:
                        if self.path=="/register":
                            salt=secrets.token_bytes(16)
                            admin=not c.execute("SELECT 1 FROM users LIMIT 1").fetchone()
                            c.execute("INSERT INTO users(name,salt,hash,admin) VALUES(?,?,?,?)",(name,salt,password_hash(p,salt),int(admin)))
                        row=c.execute("SELECT id,salt,hash FROM users WHERE name=?",(name,)).fetchone()
                        if not row or not hmac.compare_digest(password_hash(p,row[1]),row[2]): raise ValueError("로그인 정보가 올바르지 않습니다.")
                        token=secrets.token_urlsafe(32)
                        c.execute("INSERT INTO sessions VALUES(?,?,?)",(token,row[0],int(time.time())+86400))
                    data=b'{"ok":true}'
                    self.send_response(200);self.send_header("Content-Type","application/json")
                    self.send_header("Set-Cookie","myai_session="+token+"; HttpOnly; SameSite=Strict; Path=/; Max-Age=86400")
                    self.end_headers();self.wfile.write(data);return
                u=self.authenticated()
                if not u:return
                with db() as c:
                    if self.path=="/logout":
                        cookie=SimpleCookie(self.headers.get("Cookie",""))
                        c.execute("DELETE FROM sessions WHERE token=?",(cookie["myai_session"].value,))
                    elif self.path=="/history/clear": c.execute("DELETE FROM messages WHERE uid=?",(u[0],))
                    else:
                        if b.get("role") not in ("user","assistant") or not isinstance(b.get("content"),str): raise ValueError("대화 형식 오류")
                        c.execute("INSERT INTO messages(uid,role,content) VALUES(?,?,?)",(u[0],b["role"],b["content"]))
                self.reply({"ok":True});return
            except (ValueError,sqlite3.Error,KeyError) as e:
                self.reply({"error":"이미 존재하는 계정입니다." if isinstance(e,sqlite3.IntegrityError) else str(e)},400);return
        u=self.authenticated()
        if not u:return
        if self.path!="/chat" and not u[2]:
            self.reply({"error":"관리자만 사용할 수 있습니다."},403);return
        if self.path not in ("/job","/export"):
            return super().do_POST()
        try:
            if self.headers.get("Origin") != "http://127.0.0.1:8765": raise ValueError("잘못된 요청")
            b=json.loads(self.rfile.read(min(int(self.headers.get("Content-Length",0)),1000000)))
            if self.path=="/export":
                rows=core.rows(); seen=trained(); mode=b["mode"]
                if mode=="trained": rows=[r for r in rows if digest(r) in seen]
                if mode=="new": rows=[r for r in rows if digest(r) not in seen]
                if mode=="selected": rows=[r for r in rows if digest(r) in b.get("ids",[])]
                self.reply(rows); return
            action=b["action"]
            if action=="runtime": job(runtime)
            elif action=="environment": job(lambda:trainenv(accelerated=True))
            elif action=="train": job(train)
            elif action=="download" and (b["name"] in MODELS or b["name"] in VARIANTS): job(lambda:fetch_model(b["name"]))
            elif action=="batch":
                names=list(dict.fromkeys(b.get("names",[])))
                if not names or any(n not in MODELS and n not in VARIANTS for n in names): raise ValueError("모델을 선택하세요.")
                job(lambda:fetch_batch(names))
            else: raise ValueError("잘못된 작업")
            self.reply({"ok":True})
        except Exception as e: self.reply({"error":str(e)},400)

if __name__=="__main__":
    http=ThreadingHTTPServer(("127.0.0.1",8765),Handler)
    threading.Timer(1,lambda:webbrowser.open("http://127.0.0.1:8765/")).start()
    try: http.serve_forever()
    finally:
        if core.server and core.server.poll() is None: core.server.terminate()
