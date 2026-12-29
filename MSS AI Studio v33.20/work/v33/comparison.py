"""Concurrent inference with independent cancellation, ports and progress."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import os
import socket
import subprocess
import time
import urllib.request
import app
import knowledge
from knowledge import t

def allocations(names,existing):
    import hub
    gpu=hub.inspect_gpu() if app.gpu_layers()!="0" else None
    free=gpu[1] if gpu else 0
    result=[]
    for name in names:
        if name==existing:
            result.append(None)
            continue
        path=app.ROOT/"models"/name
        try:size=sum((path.parent/n).stat().st_size for n in app.catalog.local_parts(name))/1048576
        except OSError:size=float("inf")
        cache=app.catalog.KV_MIB.get(app.model_family(name)) or 384
        need=size+2*cache+768
        if free>=need:
            result.append("99")
            free-=need
        else:
            result.append("0")
    return result

def ports_for(layers):
    held=[]
    try:
        ports=[]
        for layer in layers:
            if layer is None:
                ports.append(8080)
            else:
                sock=socket.socket()
                held.append(sock)
                sock.bind(("127.0.0.1",0))
                ports.append(sock.getsockname()[1])
        return ports
    finally:
        for sock in held:sock.close()

@contextmanager
def server(name,port,layers):
    if layers is None:
        yield
        return
    exe=app.runtime_dir()/"llama-server.exe"
    args=[str(exe),"-m",str(app.ROOT/"models"/name),"--host","127.0.0.1",
          "--port",str(port),"-ngl",layers,"-c","4096","-t",str(max(1,(os.cpu_count() or 4)//2))]
    proc=subprocess.Popen(args,cwd=exe.parent,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT,
                          creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        deadline=time.monotonic()+180
        while proc.poll() is None and time.monotonic()<deadline:
            app.check_cancel()
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/health",timeout=1).close()
                break
            except OSError:
                time.sleep(.2)
        else:
            raise RuntimeError(t("모델을 시작할 수 없습니다. 사용 가능한 메모리와 모델 파일을 확인하세요.",
                                 "Model failed to start. Check available memory and model files."))
        yield
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:proc.wait(8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(4)

def run_pair(runs,existing,messages,limit,reasoning,report,*,mode="all"):
    names=[run.model for run in runs]
    layers=allocations(names,existing)
    ports=ports_for(layers)
    def one(i):
        run=runs[i]
        try:
            app.check_cancel()
            report(i,"loading","")
            with server(run.model,ports[i],layers[i]):
                app.check_cancel()
                report(i,"writing","")
                answer=knowledge.respond(run,[dict(m) for m in messages],mode,port=ports[i],limit=limit,
                    enable_thinking=reasoning,emit=lambda text:report(i,"writing",text))
                result=("done",knowledge.visible_answer(answer,run.characters),run.rate)
                report(i,*result[:2])
                return result
        except (knowledge.Stopped,app.DownloadCancelled):
            result=("stopped",run.partial or t("중지됨","Stopped"),None)
        except Exception as exc:
            result=("stopped",run.partial or t("중지됨","Stopped"),None) if app.cancel_download.is_set() else ("error",str(exc)[:600],None)
        report(i,*result[:2])
        return result
    with ThreadPoolExecutor(max_workers=2,thread_name_prefix="compare") as pool:
        return list(pool.map(one,range(len(runs))))

