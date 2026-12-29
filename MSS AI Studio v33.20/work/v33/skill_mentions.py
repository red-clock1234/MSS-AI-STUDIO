
"""Resolve explicit, per-message references against the current library."""
import re


def marker(name):
    return '@"'+name+'"' if re.search(r"\s",name) else "@"+name


def spans(text,library):
    canonical={name.casefold():name for name in library if isinstance(name,str) and name}
    if not canonical:return
    names=sorted(canonical,key=len,reverse=True)
    aliases="|".join(map(re.escape,names))
    pattern=re.compile(r'(?<![\w@])@(?:"('+aliases+r')"|('+aliases+r'))(?=$|[\s,.!?，。！？:;])',re.I)
    for match in pattern.finditer(text):
        yield match.start(),match.end(),canonical[(match[1] or match[2]).casefold()]


def resolve(text,library):
    selected=[]
    pieces=[]
    end=0
    for start,stop,name in spans(text,library):
        pieces.append(text[end:start])
        end=stop
        if name not in selected:selected.append(name)
    pieces.append(text[end:])
    return "".join(pieces).strip(),selected

