import io, json
from flask import Blueprint, jsonify, request, send_file, send_from_directory
import config
from ..db import q, x
from ..services import beam, charts, qr, knowledge, reports, risk
bp=Blueprint("core",__name__)
def _png(b): return send_file(io.BytesIO(b),mimetype="image/png")

@bp.get("/api/failures")
def failures(): return jsonify(failures=knowledge.FAILURES,checklists=knowledge.CHECKLISTS)

@bp.get("/api/photos/<path:name>")
def photo(name): return send_from_directory(config.PHOTO_DIR,name)

@bp.get("/api/health")
def health():
    from ..services.detector import yolo_available
    return jsonify(ok=True,yolo_weights=yolo_available(),ai_configured=bool(config.AI_API_KEY))

@bp.get("/api/stats")
def stats():
    rows=q("SELECT risk,status,deadline FROM findings")
    from datetime import date
    today=date.today().isoformat(); op=[r for r in rows if r["status"]!="Closed"]
    return jsonify(total=len(rows),open=len(op),critical=sum(r["risk"]=="Critical" for r in op),high=sum(r["risk"]=="High" for r in op),
                   overdue=sum(1 for r in op if r["deadline"] and r["deadline"]<today))

# ---- beam calculator
@bp.post("/api/calc/beam")
def calc_beam():
    d=request.get_json(force=True)
    try: r=beam.analyse(float(d["L"]),float(d["w"]),float(d["P"]),float(d["a"]),float(d["b"]),float(d["h"]),float(d["E"]),float(d["limit"]),float(d.get("defl_div",250)))
    except (ValueError,KeyError) as e: return jsonify(error=str(e)),400
    import base64
    out={k:v for k,v in r.items() if k not in("x","V","M","defl")}
    out["chart"]="data:image/png;base64,"+base64.b64encode(charts.beam_charts(r)).decode()
    out["stress_chart"]="data:image/png;base64,"+base64.b64encode(charts.stress_chart(r,float(d["h"]))).decode()
    code=(d.get("element") or "").strip()
    if code:
        _ensure_element(code,d.get("element_type","Beam"))
        x("INSERT INTO calcs(element,inputs,results,sf) VALUES(?,?,?,?)",(code,json.dumps(d),json.dumps(out,default=str)[:20000],r["sf"])); out["saved_to"]=code
    return jsonify(out)

# ---- elements
def _ensure_element(code,etype="Beam",loc=""):
    if not q("SELECT code FROM elements WHERE code=?",(code,),one=True): x("INSERT INTO elements(code,type,location) VALUES(?,?,?)",(code,etype,loc))
@bp.get("/api/elements")
def elements():
    rows=q("SELECT * FROM elements ORDER BY code")
    for r in rows:
        c=q("SELECT sf FROM calcs WHERE element=? ORDER BY id DESC LIMIT 1",(r["code"],),one=True); r["sf"]=c["sf"] if c else None
        r["findings"]=q("SELECT COUNT(*) n FROM findings WHERE element=?",(r["code"],),one=True)["n"]
    return jsonify(rows)
@bp.post("/api/elements")
def new_element():
    d=request.get_json(force=True); code=d["code"].strip()
    if not code: return jsonify(error="code required"),400
    _ensure_element(code,d.get("type","Beam"),d.get("location","")); return jsonify(ok=True)
@bp.get("/api/elements/<code>")
def element(code):
    e=q("SELECT * FROM elements WHERE code=?",(code,),one=True)
    if not e: return jsonify(error="not found"),404
    e["calcs"]=q("SELECT id,sf,created,inputs FROM calcs WHERE element=? ORDER BY id DESC",(code,))
    e["findings"]=q("SELECT no,types,width_mm,risk,status,created,photo FROM findings WHERE element=? ORDER BY id DESC",(code,))
    for f in e["findings"]: f["types"]=json.loads(f["types"] or "[]")
    return jsonify(e)
@bp.get("/api/elements/<code>/qr.png")
def element_qr(code): return _png(qr.element_qr(code))
@bp.get("/api/elements/<code>/trend.png")
def element_trend(code): return _png(charts.trend_chart(code,q("SELECT width_mm,created FROM findings WHERE element=? ORDER BY created",(code,))))

# ---- checklists
@bp.get("/api/checklists/<name>")
def get_checklist(name):
    r=q("SELECT * FROM checklists WHERE name=?",(name,),one=True) or {}
    return jsonify(items=knowledge.CHECKLISTS.get(name,[]),ticks=json.loads(r.get("ticks") or "[]"),signed_by=r.get("signed_by",""),project=r.get("project",""))
@bp.post("/api/checklists/<name>")
def save_checklist(name):
    d=request.get_json(force=True)
    x("INSERT INTO checklists(name,ticks,signed_by,project,updated) VALUES(?,?,?,?,CURRENT_TIMESTAMP) ON CONFLICT(name) DO UPDATE SET ticks=excluded.ticks,signed_by=excluded.signed_by,project=excluded.project,updated=CURRENT_TIMESTAMP",
      (name,json.dumps(d.get("ticks",[])),d.get("signed_by",""),d.get("project","")))
    return jsonify(ok=True)
@bp.get("/api/checklists/<name>/pdf")
def checklist_pdf(name):
    r=q("SELECT * FROM checklists WHERE name=?",(name,),one=True) or {}
    pdf=reports.checklist_pdf(name,knowledge.CHECKLISTS.get(name,[]),json.loads(r.get("ticks") or "[]"),r.get("signed_by",""),r.get("project",""))
    return send_file(io.BytesIO(pdf),mimetype="application/pdf",download_name=f"checklist_{name.split()[0]}.pdf")
