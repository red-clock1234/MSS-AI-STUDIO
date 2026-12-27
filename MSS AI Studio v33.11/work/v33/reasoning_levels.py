"""Per-message thinking budgets, independent of the visible reply limit."""
from knowledge import t

LEVELS=("low","medium","high","very_high","max")
BUDGETS=dict(zip(LEVELS,(128,256,512,896,1408)))

def labels():
    return tuple(t(ko,en) for ko,en in zip(("낮음","중간","높음","매우 높음","최대"),("Low","Medium","High","Very high","Maximum")))

def valid(value,default):
    return value if value in LEVELS else default

