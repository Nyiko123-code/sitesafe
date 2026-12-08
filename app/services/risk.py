"""Risk scoring: crack-width table + failure severity + safety factor + growth."""
from .knowledge import BY_ID
LV=["Low","Medium","High","Critical"]
ACTIONS=["Monitor and re-inspect monthly","Repair within 30 days","Engineer to inspect within 7 days","Stop work / evacuate area and call engineer"]
def width_level(w): return 3 if w>1.0 else 2 if w>=0.5 else 1 if w>=0.2 else 0
def assess(types,width_mm=None,growing=False,sf=None):
    lvl=0; why=[]; fs=[BY_ID[t] for t in types if t in BY_ID]
    for f in fs:
        l=LV.index(f["sev"])
        if f["crack"] and width_mm is not None:
            l=width_level(width_mm)
            if not f["structural"]: l=min(l,2)
        lvl=max(lvl,l)
    if fs and growing: lvl=3; why.append("defect is growing")
    if sf and sf<1.5 and any(f["structural"] and f["sev"]!="Low" for f in fs): lvl=3; why.append(f"safety factor {sf:.2f} < 1.5 on structural defect")
    if "F11" in types: lvl=3; why.append("column buckling/crushing")
    return dict(risk=LV[lvl],action=ACTIONS[lvl],reasons=why)
