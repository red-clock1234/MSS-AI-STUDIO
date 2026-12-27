"""One-time Windows installer worker. The desktop app never dispatches this plan."""
from pathlib import Path
import json
import sys
import threading
import traceback

def execute(plan,stop_file,emit):
    import app,hub
    from knowledge import t
    tasks=hub.missing(plan)
    for i,(title,job) in enumerate(tasks,1):
        if stop_file.exists():raise app.DownloadCancelled()
        app.check_cancel()
        app.jobs.update(status=title,percent=None)
        done=threading.Event()
        def report():
            while not done.wait(.4):
                if stop_file.exists():
                    app.cancel_download.set()
                percent=app.jobs.get("percent")
                status=str(app.jobs.get("status") or title)
                if percent is not None:
                    status+=f"  {percent}%  ·  "+t("예상 대기 시간 ","Time left ")+app.eta()
                emit(i,len(tasks),status,percent or 0)
        emit(i,len(tasks),title,0)
        monitor=threading.Thread(target=report,daemon=True)
        monitor.start()
        try:
            job()
        finally:
            done.set()
            monitor.join()
        emit(i,len(tasks),title,100)

if __name__=="__main__":
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import app
    def emit(*args):
        print("STEP "+json.dumps(args),flush=True)
    try:
        kind=int(sys.argv[5]) if len(sys.argv)>5 else -1
        execute(dict(model=sys.argv[1],runtime=sys.argv[2]=="1",environment=sys.argv[3]=="1",
                     chat=kind in (0,2),train=kind in (1,2)),Path(sys.argv[4]),emit)
    except app.DownloadCancelled:
        sys.exit(2)
    except Exception as error:
        (app.ROOT/"setup-download.log").write_text(traceback.format_exc(),encoding="utf8")
        print("ERROR "+json.dumps(str(error)[-420:]),flush=True)
        sys.exit(1)
