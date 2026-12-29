"""Resolve separate dataset files without moving the user's unified data."""
import hashlib
from pathlib import Path
import re

def path(unified,model=""):
    if not model:return Path(unified)
    safe=re.sub(r"[^A-Za-z0-9_-]","-",model).strip("-")[:45] or "model"
    suffix=hashlib.sha256(model.encode()).hexdigest()[:12]
    return Path(unified).parent/"by-model"/f"{safe}-{suffix}.jsonl"

