"""Use the Tk editor's font for the Windows IME composition window."""

import sys


def match_composition_font(widget, tk_font):
    if sys.platform != "win32":
        return

    def apply_font():
        if widget.winfo_exists() and widget.focus_get() == widget:
            _set_font(widget, tk_font)

    def on_ime_key(event):
        if event.keycode == 229:  # VK_PROCESSKEY
            apply_font()
            widget.after_idle(apply_font)

    widget.bind("<FocusIn>", lambda event: widget.after_idle(apply_font), add="+")
    widget.bind("<KeyRelease>",on_ime_key,add="+")
    widget.bind("<KeyPress>", on_ime_key, add="+")


if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    class LogFont(ctypes.Structure):
        _fields_ = [
            ("height", wintypes.LONG),
            ("width", wintypes.LONG),
            ("escapement", wintypes.LONG),
            ("orientation", wintypes.LONG),
            ("weight", wintypes.LONG),
            ("italic", wintypes.BYTE),
            ("underline", wintypes.BYTE),
            ("strikeout", wintypes.BYTE),
            ("charset", wintypes.BYTE),
            ("out_precision", wintypes.BYTE),
            ("clip_precision", wintypes.BYTE),
            ("quality", wintypes.BYTE),
            ("pitch_and_family", wintypes.BYTE),
            ("face", wintypes.WCHAR * 32),
        ]

    imm = ctypes.WinDLL("imm32")
    imm.ImmGetContext.argtypes = [wintypes.HWND]
    imm.ImmGetContext.restype = wintypes.HANDLE
    imm.ImmReleaseContext.argtypes = [wintypes.HWND, wintypes.HANDLE]
    imm.ImmReleaseContext.restype = wintypes.BOOL
    imm.ImmSetCompositionFontW.argtypes = [wintypes.HANDLE, ctypes.POINTER(LogFont)]
    imm.ImmSetCompositionFontW.restype = wintypes.BOOL
    get_focus = ctypes.WinDLL("user32").GetFocus
    get_focus.argtypes = []
    get_focus.restype = wintypes.HWND

    def _set_font(widget, tk_font):
        actual = tk_font.actual()
        size = tk_font.cget("size")
        # Match the rendered glyph cell even with fractional Windows display scaling.
        pixels = min(tk_font.metrics("linespace"),round(widget.winfo_fpixels(f"{size}p"))) if size > 0 else abs(size)
        composition = LogFont()
        composition.height = -max(1, pixels)
        composition.weight = 700 if actual["weight"] == "bold" else 400
        composition.italic = actual["slant"] == "italic"
        composition.underline = actual["underline"]
        composition.strikeout = actual["overstrike"]
        composition.charset = 1  # DEFAULT_CHARSET
        composition.face = actual["family"][:31]

        # Tk places the composition caret on the top-level client window.
        top = widget.winfo_toplevel()
        windows = dict.fromkeys((widget.winfo_id(), get_focus(), top.winfo_id(), int(top.frame(), 16)))
        for window in windows:
            if not window:
                continue
            context = imm.ImmGetContext(window)
            if not context:
                continue
            try:
                imm.ImmSetCompositionFontW(context, ctypes.byref(composition))
            finally:
                imm.ImmReleaseContext(window, context)
        return False
