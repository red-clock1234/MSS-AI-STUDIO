"""Download recovery, local diagnostics and adapter snapshots."""
from pathlib import Path
import json
import hashlib
import time
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.request
import urllib.error
from knowledge import t

pause = threading.Event()
transferring = threading.Event()


def transfer(url, path):
    import app
    info = path.with_name(path.name+".resume")
    app.check_cancel()
    try:
        state = json.loads(info.read_text())
        offset = path.stat().st_size if state["url"] == url else 0
    except (OSError, ValueError, KeyError, TypeError):
        state, offset = {}, 0
    headers = {"User-Agent":"MSS-AI-Studio/25", "Accept-Encoding":"identity"}
    if offset:
        headers["Range"] = f"bytes={offset}-"
        if state.get("etag"):
            headers["If-Range"] = state["etag"]
    try:
        response = urllib.request.urlopen(urllib.request.Request(url,headers=headers), timeout=45)
    except urllib.error.HTTPError as e:
        if e.code != 416 or not offset:
            raise
        info.unlink(missing_ok=True)
        return transfer(url,path)
    with response:
        if response.status == 206:
            match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)",response.headers.get("Content-Range",""))
            if not match or int(match[1]) != offset:
                raise ValueError("Invalid Content-Range")
            total = int(match[3])
        else:
            offset = 0
            total = int(response.headers.get("Content-Length",0))
        with path.open("ab" if offset else "wb") as stream:
            info.write_text(json.dumps({"url":url,"etag":response.headers.get("ETag")}), encoding="ascii")
            phase = app.jobs["status"]
            app.meter(phase,0,max(0,total-offset),reset=True)
            done = offset
            transferring.set()
            try:
                while True:
                    app.check_cancel()
                    if pause.is_set():
                        break
                    chunk = response.read(512*1024)
                    if not chunk:
                        if total and done != total:
                            raise IOError(t("전송 중단 · 다시 다운로드하면 이어받습니다.","Interrupted. Retry to resume."))
                        info.unlink(missing_ok=True)
                        app.meter(phase,done,done)
                        return True
                    stream.write(chunk)
                    done += len(chunk)
                    if total:
                        app.meter(phase,done-offset,total-offset)
                        app.jobs["percent"] = int(100*done/total)
                        if app.progress_hook:
                            app.progress_hook(done,total)
            finally:
                if not pause.is_set():
                    transferring.clear()
    try:
        while pause.is_set():
            if app.cancel_download.wait(.15):
                app.check_cancel()
    finally:
        transferring.clear()
    return False


def download(url, path):
    try:
        while not transfer(url, Path(path)):
            pass
    finally:
        pause.clear()
        transferring.clear()


def hardware():
    try:
        data = subprocess.check_output(["nvidia-smi","--query-gpu=memory.used,memory.total",
                       "--format=csv,noheader,nounits"], text=True, timeout=4,
                       creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        return "  ".join(f"VRAM {int(u)/1024:.1f}/{int(v)/1024:.1f} GB"
                         for u,v in (line.split(",") for line in data.splitlines()))
    except (OSError,ValueError,subprocess.SubprocessError):
        return "VRAM —"


def diagnose(error):
    text = str(error).lower()
    for phrases,ko,en in [
        (("out of memory","cuda error","cudamalloc","failed to allocate"),"VRAM 부족 가능성 · 학습 캐시를 해제하고 작은 모델을 선택하세요.","Check VRAM. Release the training cache or use a smaller model."),
        (("no space","disk full","winerror 112","errno 28"),"설치 드라이브의 여유 공간을 확인하세요.","Check free disk space."),
        (("http error 404",),"저장소에 요청한 파일이 없습니다. 오류 로그에서 모델과 파일명을 확인하세요.","File unavailable. Check the repository and filename in the error log."),
        (("timed out","urlopen","connection","http error","getaddrinfo"),"네트워크와 서버 상태를 확인하고 다시 시도하세요.","Check the network and server, then retry."),
        (("no module","importerror","cuda","torch","unsloth","dll"),"설치에서 CUDA 드라이버와 학습 환경을 확인하세요.","Check the CUDA driver and training packages under Install."),
        (("permission","access is denied","winerror 32"),"파일을 사용하는 프로그램과 폴더 쓰기 권한을 확인하세요.","Check folder access and programs using this file."),
        (("context","exceed_context","n_ctx"),"대화나 문서가 너무 깁니다. 새 채팅 또는 짧은 답변을 선택하세요.","Start a new chat or choose a shorter answer."),
        (("no such file","not found","파일"),"설치 파일 검사 후 누락된 항목을 다시 받으세요.","Run file verification and download missing components.")]:
        if any(k in text for k in phrases):
            return t(ko,en)
    return t("설치의 에러 로그에서 상세 원인을 확인하세요.","See the error log under Install.")


def inspect_install(root):
    import app
    lines = []
    manifest = root / "integrity.json"
    if manifest.exists():
        for name,digest in json.loads(manifest.read_text()).items():
            item = root/name
            if not item.is_file() or hashlib.sha256(item.read_bytes()).hexdigest()!=digest:
                lines.append(name)
    else:
        lines.append("integrity.json")
    lines.extend("runtime/"+f for f in app.RUNTIME_REQUIRED
                 if not (app.runtime_dir()/f).is_file() or not (app.runtime_dir()/f).stat().st_size)
    v = root/app.TRAINING_PYTHON
    packages = v.parents[1]/"Lib"/"site-packages"
    if not v.is_file():
        lines.append(str(v.name))
    for package in ("torch","unsloth","peft","bitsandbytes","transformers","accelerate"):
        if not (packages/package).is_dir():
            lines.append(package)
    sizes = {app.MODEL_SOURCES[key][1]:row[2] for key,row in app.catalog.PICKS.items()}
    for group in app.catalog.PARTS.values():
        members={Path(remote).name:size for remote,size in group}
        sizes.update(members)
        if any((root/"models"/name).exists() for name in members):
            lines.extend(name for name in members if not (root/"models"/name).is_file())
    for gguf in (root/"models").glob("*.gguf"):
        with gguf.open("rb") as src:
            if src.read(4)!=b"GGUF" or sizes.get(gguf.name,gguf.stat().st_size)!=gguf.stat().st_size:
                lines.append(gguf.name)
    for model in app.TRAINING_SOURCES:
        folder = app.training_base(model)
        if folder.is_dir() and app.missing_training_model_files(folder,model=model):
            lines.append(model+" · "+t("학습 파일","Training weights"))
    return lines


def version_parts(value):
    match = re.fullmatch(r"v?([0-9]+)(?:\.([0-9]+))?(?:\.([0-9]+))?", str(value))
    return tuple(int(part or 0) for part in match.groups()) if match else None


def get_release(current, *, timeout=10):
    repository = "red-clock1234/MSS-AI-STUDIO"
    request = urllib.request.Request(f"https://api.github.com/repos/{repository}/releases/latest", headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "MSS-AI-Studio",
    })
    with urllib.request.urlopen(request, timeout=timeout) as response:
        release = json.load(response)
    tag = release.get("tag_name", "")
    latest = version_parts(tag)
    if latest is None:
        raise ValueError(t("릴리스 버전 이름을 읽을 수 없습니다.", "Unsupported release version."))
    if latest <= version_parts(current):
        return None
    filename = f"MSS-AI-Studio-Setup-{tag}.exe"
    url = f"https://github.com/{repository}/releases/download/{tag}/{filename}"
    asset = next((item for item in release.get("assets", []) if item.get("browser_download_url") == url), None)
    if asset is None or asset.get("state") != "uploaded":
        raise ValueError(t("최신 릴리스에 Windows 설치 파일이 없습니다.", "No Windows installer in the latest release."))
    digest = asset.get("digest") or ""
    if not re.fullmatch("sha256:[a-f0-9]{64}", digest):
        raise ValueError(t("릴리스에 SHA-256 값이 없습니다.","Missing release SHA-256."))
    return tag, url, digest


def get_installer(release):
    import app
    tag,url,digest = release
    folder = app.ROOT/"updates"
    folder.mkdir(exist_ok=True)
    target = folder/f"MSS-AI-Studio-Setup-{tag}.exe"
    partial = target.with_suffix(".part")
    download(url,partial)
    with partial.open("rb") as stream:
        actual = "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != digest:
        partial.unlink(missing_ok=True)
        raise ValueError(t("설치 파일이 릴리스와 일치하지 않습니다. 다시 다운로드해 주세요.",
                           "The installer failed verification. Download it again."))
    partial.replace(target)
    return target


def archive_adapter(model, adapter):
    import app
    if not (adapter/"adapter_config.json").is_file():
        return
    import version_store
    folder = version_store.paths(model)[1]
    folder.mkdir(parents=True,exist_ok=True)
    name = time.strftime("%Y-%m-%d %H-%M-%S")+f"-{time.time_ns()%10**9:09}"
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        snapshot = Path(tmp)/"saved"
        shutil.copytree(adapter,snapshot)
        if model==app.DEFAULT_TRAINING_MODEL and app.trained_path().exists():
            shutil.copy2(app.trained_path(),snapshot/"trained.json")
        snapshot.replace(folder/name)


def restore(model, version):
    import app
    adapter = app.training_adapter(model)
    app.worker.release()
    adapter.parent.mkdir(exist_ok=True,parents=True)
    archive_adapter(model,adapter)
    with tempfile.TemporaryDirectory(dir=adapter.parent) as tmp:
        stage = Path(tmp)
        copy = stage/"copy"
        shutil.copytree(version,copy)
        if not (copy/"adapter_config.json").is_file() or not (copy/"adapter_model.safetensors").is_file():
            raise ValueError(t("어댑터가 불완전합니다.","Incomplete adapter."))
        if adapter.exists():
            adapter.replace(stage/"old")
        try:
            copy.replace(adapter)
            if model==app.DEFAULT_TRAINING_MODEL:
                metadata = adapter/"trained.json"
                if not metadata.exists():
                    metadata.write_text(json.dumps([app.digest(row) for row in app.training_records(model)]))
                metadata.replace(app.trained_path())
        except OSError:
            if adapter.exists():
                adapter.replace(copy)
            if (stage/"old").exists():
                (stage/"old").replace(adapter)
            raise
    return t("학습 버전 복원 완료","Training version restored")
