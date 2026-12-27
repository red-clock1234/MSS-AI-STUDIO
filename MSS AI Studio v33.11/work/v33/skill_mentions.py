"""Resolve explicit, per-message skill references against the current library."""
import re

def marker(name):
    return '@"'+name+'"' if re.search(r"\s",name) else "@"+name

def resolve(text,library):
    names=sorted((name for name in library if name and isinstance(name,str)),key=len,reverse=True)
    if not names:return text,[]
    escaped="|".join(map(re.escape,names))
    pattern=re.compile(r'(?<![\w@])@(?:"('+escaped+r')"|('+escaped+r'))(?=$|[\s,.!?，。！？:;])')
    selected=[]
    def replace(match):
        name=match[1] or match[2]
        if name not in selected:selected.append(name)
        return ""
    return pattern.sub(replace,text).strip(),selected

