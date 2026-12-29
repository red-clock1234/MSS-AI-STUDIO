
"""Track cancellable MCP work separately from installs and training."""
from contextvars import ContextVar
from queue import Empty, Queue
from threading import Event, Thread
from tkinter import ttk

from knowledge import Stopped, t

cancel_signal=ContextVar("mcp_cancel_signal",default=None)


def check():
    event=cancel_signal.get()
    if event is not None and event.is_set():raise Stopped()


def submit(s, work, done, owner=None):
    if getattr(s,"mcp_job",None) is not None or s.exit_pending:
        s.notify(t("MCP 작업이 진행 중입니다.","An MCP task is running."))
        return False
    event=s.mcp_job=Event()
    if owner is not None:
        header=owner.heading.master if hasattr(owner,"heading") else owner
        control=ttk.Button(header,text=t("MCP 중지","Stop MCP"),command=s.stop_mcp)
        control.pack(side="right")
        s.mcp_stop_control=control
        def closed(destroyed):
            if destroyed.widget is owner and getattr(s,"mcp_job",None) is event:cancel(s)
        owner.bind("<Destroy>",closed,add="+")
    s.activity.start("mcp",t("MCP 연결 및 도구","MCP connections and tools"),("mcp","",""))
    s.refresh_status()
    def worker():
        token=cancel_signal.set(event)
        try:result=(True,work())
        except Exception as error:result=(False,error)
        finally:cancel_signal.reset(token)
        s.events.put(("mcp_job_done",(event,done,result)))
    Thread(target=worker,daemon=True).start()
    return True


def complete(s,job,done,result):
    if getattr(s,"mcp_job",None) is not job:return
    s.mcp_job=None
    clear_control(s)
    s.activity.finish("mcp","done" if result[0] else "error")
    done(*result)


def clear_control(s):
    control=getattr(s,"mcp_stop_control",None)
    s.mcp_stop_control=None
    if control is not None and control.winfo_exists():control.destroy()


def cancel(s):
    event=getattr(s,"mcp_job",None)
    if event is None:return False
    event.set()
    s.mcp_job=None
    clear_control(s)
    getattr(s,"mcp_connecting",{}).clear()
    s.activity.finish("mcp","cancelled")
    return True


def interruptible(run,operation):
    result=Queue()
    def execute():
        token=cancel_signal.set(run.stop)
        try:
            check()
            result.put((True,operation()))
        except Exception as error:
            result.put((False,error))
        finally:cancel_signal.reset(token)
    run.check()
    Thread(target=execute,daemon=True).start()
    while True:
        run.check()
        try:success,value=result.get(timeout=.12)
        except Empty:continue
        run.check()
        if success:return value
        raise value

