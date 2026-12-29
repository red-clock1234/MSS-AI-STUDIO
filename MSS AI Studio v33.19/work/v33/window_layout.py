"""Windows DPI setup and coalesced resize layout."""
import sys
import ctypes

def prepare_dpi():
    if sys.platform!="win32":return
    try:
        # Tk 8.6 uses one scaling factor for its widgets. Choose system DPI
        # awareness before Tk creates any HWNDs, keeping native pixels at that DPI.
        set_context=ctypes.windll.user32.SetThreadDpiAwarenessContext
        set_context.argtypes=[ctypes.c_void_p]
        set_context.restype=ctypes.c_void_p
        set_context(ctypes.c_void_p(-2))
    except AttributeError:
        ctypes.windll.user32.SetProcessDPIAware()

def coalesce(widget,render,*,delay=0):
    """Collapse several geometry notifications into one update of the final size."""
    pending=None
    def ready():
        nonlocal pending
        pending=None
        if widget.winfo_exists() and widget.winfo_ismapped():render()
    def schedule(event=None):
        nonlocal pending
        if pending is None:
            pending=widget.after(delay,ready) if delay else widget.after_idle(ready)
    def cancel(event):
        nonlocal pending
        if event.widget==widget and pending is not None:
            widget.after_cancel(pending)
            pending=None
    widget.bind("<Destroy>",cancel,add="+")
    return schedule

