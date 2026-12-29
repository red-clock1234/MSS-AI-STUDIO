"""Shared dimensions, typography, palette and Windows appearance preferences."""
from dataclasses import dataclass
from pathlib import Path
import ctypes
from functools import cache

SPACING=(4,8,12,16,24,32,48)
SM, MD, LG, XL, PAGE, SECTION, WIDE=SPACING
CONTROL_RADIUS=8
CARD_RADIUS=12
BUBBLE_RADIUS=16
COMPOSER_RADIUS=19
CHAT_WIDTH=880
HOME_WIDTH=1240
PROFILE_WIDTH=920
SETUP_WIDTH=1160

@dataclass(frozen=True)
class Colors:
    background:str
    surface:str
    border:str
    text:str
    muted:str
    primary:str
    hover:str
    pressed:str
    selected:str
    surface_hover:str
    button_text:str
    success:str
    warning:str
    error:str

LIGHT=Colors("#f8fafc","#ffffff","#e2e8f0","#1e293b","#64748b","#2563eb","#1d4ed8","#1e40af","#dbeafe","#f1f5f9","#ffffff","#157047","#92400e","#b42318")
DARK=Colors("#111827","#1f2937","#374151","#f3f4f6","#9ca3af","#60a5fa","#93c5fd","#3b82f6","#1e3a5f","#2d3748","#111827","#6ee7b7","#fcd34d","#fda4af")
colors=LIGHT
face="맑은 고딕"
code="Consolas"

def windows_dark():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
            return winreg.QueryValueEx(key,"AppsUseLightTheme")[0]==0
    except (ImportError,OSError):
        return False

def reduced_motion():
    try:
        value=ctypes.c_int(1)
        ok=ctypes.windll.user32.SystemParametersInfoW(0x1042,0,ctypes.byref(value),0)
        return bool(ok and not value.value)
    except AttributeError:
        return False

@cache
def load_fonts():
    folder=Path(__file__).with_name("fonts")
    try:
        add_font=ctypes.windll.gdi32.AddFontMemResourceEx
        add_font.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong)]
        add_font.restype=ctypes.c_void_p
    except AttributeError:
        return False
    loaded=False
    for path in sorted(folder.glob("Pretendard-*.otf")):
        try:
            data=path.read_bytes()
        except OSError:
            continue
        buffer=ctypes.create_string_buffer(data)
        count=ctypes.c_ulong()
        if add_font(buffer,len(data),None,ctypes.byref(count)):loaded=True
    return loaded

def configure(root,dark):
    global colors,face,code
    from tkinter import font
    colors=DARK if dark else LIGHT
    private=load_fonts()
    families=set(font.families(root))
    candidate=font.Font(root=root,family="Pretendard",size=11) if private else None
    available="Pretendard" in families or candidate is not None and candidate.actual("family")=="Pretendard"
    face="Pretendard" if available else "맑은 고딕"
    code="Cascadia Code" if "Cascadia Code" in families else "Consolas"
    for family in ("TkDefaultFont","TkTextFont","TkMenuFont","TkHeadingFont"):
        font.nametofont(family,root=root).configure(family=face,size=11)
    font.nametofont("TkFixedFont",root=root).configure(family=code,size=10)

def typeface(size=14,weight="normal"):
    # Tk points let Windows DPI scale the logical pixel sizes.
    return (face,max(8,round(size*.75)),weight)

