"""Per-message thinking budgets, independent of the visible reply limit."""
from knowledge import t

LEVELS=("low","medium","high","very_high","max")
BUDGETS=dict(zip(LEVELS,(128,256,512,896,1408)))
SECONDS=dict(zip(LEVELS,(3,7,15,30,60)))


def time_limit(value,default=0):
    try:return max(0,min(180,int(value)))
    except (TypeError,ValueError,OverflowError):return default

def labels():
    return tuple(t(ko,en) for ko,en in zip(("낮음","중간","높음","매우 높음","최대"),("Low","Medium","High","Very high","Maximum")))

def valid(value,default):
    return value if value in LEVELS else default

