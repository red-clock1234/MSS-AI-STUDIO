"""Count saved rows selected by a training operation without mutating them."""
import json
from collections import Counter

def signature(row):
    return json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(",",":"))

def selected_saved(saved,selected):
    # Only rows actually selected from Data are eligible. Imports and chat examples are independent.
    ids=Counter(map(id,selected))
    matches=[]
    for row in saved:
        if ids[id(row)]:
            matches.append(signature(row))
            ids[id(row)]-=1
    return tuple(matches)

def remove_saved(current,signatures):
    pending=Counter(signatures)
    remaining=[]
    for row in current:
        key=signature(row)
        if pending[key]:pending[key]-=1
        else:remaining.append(row)
    return remaining,len(current)-len(remaining)

