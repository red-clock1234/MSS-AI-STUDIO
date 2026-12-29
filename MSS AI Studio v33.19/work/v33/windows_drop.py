"""Receive file drops in our own Tk window."""
import ctypes as c
from ctypes import wintypes as w


def enable(root, receive):
    user, shell, common = c.windll.user32, c.windll.shell32, c.windll.comctl32
    # WM_SIZE transitions get one non-erasing invalidation after Tk settles.
    # Tk already handles ordinary sizing; forcing ERASE caused a visible blank frame.
    redraw=user.RedrawWindow
    redraw.argtypes=(w.HWND,c.c_void_p,w.HANDLE,w.UINT)
    pending=None
    previous_state=0
    def repaint():
        nonlocal pending
        pending=None
        if root.winfo_viewable():
            redraw(hwnd,None,None,0x0001 | 0x0020 | 0x0080) # INVALIDATE, NOERASE, ALLCHILDREN
    callback_type = c.WINFUNCTYPE(c.c_ssize_t,w.HWND,w.UINT,w.WPARAM,w.LPARAM,c.c_size_t,c.c_size_t)
    user.GetParent.restype = w.HWND
    hwnd = user.GetParent(w.HWND(root.winfo_id()))
    common.DefSubclassProc.restype = c.c_ssize_t
    common.DefSubclassProc.argtypes = (w.HWND,w.UINT,w.WPARAM,w.LPARAM)
    common.SetWindowSubclass.argtypes = (w.HWND,callback_type,c.c_size_t,c.c_size_t)
    common.RemoveWindowSubclass.argtypes = (w.HWND,callback_type,c.c_size_t)
    shell.DragQueryFileW.argtypes = (w.HANDLE,w.UINT,w.LPWSTR,w.UINT)
    shell.DragAcceptFiles.argtypes = (w.HWND,w.BOOL)
    shell.DragFinish.argtypes = (w.HANDLE,)

    @callback_type
    def handler(handle,message,wp,lp,number,data):
        nonlocal pending,previous_state
        if message==0x0005: # WM_SIZE
            state=int(wp)
            if state!=previous_state and state in (0,2):
                if pending is not None:root.after_cancel(pending)
                pending=root.after(48,repaint)
            previous_state=state
        if message == 0x233:  # WM_DROPFILES
            paths = []
            try:
                for i in range(shell.DragQueryFileW(wp,0xffffffff,None,0)):
                    size = shell.DragQueryFileW(wp,i,None,0)+1
                    buf = c.create_unicode_buffer(size)
                    shell.DragQueryFileW(wp,i,buf,size)
                    paths.append(buf.value)
            finally:
                shell.DragFinish(wp)
            root.after_idle(receive,paths)
            return 0
        if message == 0x82:
            common.RemoveWindowSubclass(handle,handler,number)
        return common.DefSubclassProc(handle,message,wp,lp)

    root.file_drop_handler = handler
    if common.SetWindowSubclass(hwnd,handler,1,0):
        shell.DragAcceptFiles(hwnd,True)
