"""Fast term matching on Windows x64 and a portable fallback."""
import ctypes as c
from pathlib import Path

try:
    native = c.CDLL(str(Path(__file__).with_name("search.dll"))).match_terms
    native.argtypes = [c.c_wchar_p,c.c_size_t,c.POINTER(c.c_wchar_p),c.c_int,c.POINTER(c.c_uint8),c.c_size_t]
    native.restype = None
except (OSError,AttributeError):
    native = None


def matches(text, words):
    normalized = text.casefold()
    words = sorted(words)
    starts = range(0,len(text),440)
    if (not native or not 0<len(words)<=256 or len(normalized)!=len(text)
            or len(normalized.encode("utf-16-le"))!=2*len(text)):
        for start in starts:
            block = text[start:start+540].casefold()
            yield start,{key for key in words if key in block}
        return
    keys = (c.c_wchar_p*len(words))(*words)
    flags = (c.c_uint8*(len(words)*len(starts)))()
    native(normalized,len(text),keys,len(words),flags,len(starts))
    for i,start in enumerate(starts):
        row = flags[i*len(words):(i+1)*len(words)]
        yield start,{word for word,hit in zip(words,row) if hit}
