import json
from datetime import datetime
from flask import Blueprint, jsonify, request
from ..db import q, x, finding_out
from ..services import detector, risk, storage
bp=Blueprint("findings",__name__)
def _f(v):
    try: return float(v) if v not in(None,"") else None
    except ValueError: return None
def _next_no():
    d=datetime.now().strftime("%Y%m%d"); n=q("SELECT COUNT(*) n FROM findings WHERE no LIKE ?",(f"SF-{d}-%",),one=True)["n"]+1; return f"SF-{d}-{n:03d}"

@bp.post("/api/detect")
def detect():
    """Analyse a photo without saving. form: image, mm_per_px, element_type"""
    data=request.files["image"].read()
    res,im,ann=detector.detect(data,_f(request.form.get("mm_per_px")),request.form.get("element_type","Beam"))
    res["annotated"]="/api/photos/"+storage.save_image(ann,"tmp")
    return jsonify(res)

@bp.post("/api/findings")
def create():
    """multipart: image, fields (JSON string) -> saves a numbered finding with detection, risk and photos."""
    f=json.loads(request.form.get("fields","{}")); data=request.files["image"].read()
    etype=f.get("element_type","Beam"); res,im,ann=detector.detect(data,_f(f.get("mm_per_px")),etype)
    width=_f(f.get("width_mm")); width=width if width is not None else res["width_mm"]
    length=_f(f.get("length_mm")); length=length if length is not None else res["length_mm"]
    types=f.get("types") or [s["id"] for s in res["suggestions"] if s["score"]>=.5]
    element=(f.get("element") or "Unassigned").strip()
    sf=_f(f.get("sf"))
    if sf is None:
        c=q("SELECT sf FROM calcs WHERE element=? ORDER BY id DESC LIMIT 1",(element,),one=True); sf=c["sf"] if c else None
    prev=q("SELECT width_mm FROM findings WHERE element=? AND width_mm IS NOT NULL ORDER BY id DESC LIMIT 1",(element,),one=True)
    growing=1 if f.get("growing") else 0
    if prev and width is not None and width>prev["width_mm"]*1.2 and width-prev["width_mm"]>=0.05: growing=1   # auto-detect growth vs previous scan
    rk=risk.assess(types,width,bool(growing),sf)
    if element!="Unassigned" and not q("SELECT code FROM elements WHERE code=?",(element,),one=True): x("INSERT INTO elements(code,type) VALUES(?,?)",(element,etype))
    photo=storage.save_image(im,"photo"); annotated=storage.save_image(ann,"ann"); sig=storage.save_dataurl(f.get("signature"))
    no=_next_no()
    fid=x("""INSERT INTO findings(no,element,element_type,types,width_mm,length_mm,orientation,growing,sf,risk,action,inspector,reg_no,weather,load,notes,lat,lon,assigned_to,deadline,photo,annotated,signature,detections,source,created)
             VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
      (no,element,etype,json.dumps(types),width,length,f.get("orientation"),growing,sf,rk["risk"],rk["action"]+(" ("+"; ".join(rk["reasons"])+")" if rk["reasons"] else ""),
       f.get("inspector"),f.get("reg_no"),f.get("weather"),f.get("load"),f.get("notes"),_f(f.get("lat")),_f(f.get("lon")),f.get("assigned_to"),f.get("deadline"),photo,annotated,sig,
       json.dumps(res["suggestions"]),",".join(res["engines"]),datetime.now().isoformat(timespec="seconds")))
    return jsonify(finding_out(q("SELECT * FROM findings WHERE id=?",(fid,),one=True)))

@bp.get("/api/findings")
def listing():
    sql,a="SELECT * FROM findings WHERE 1=1",[]
    for k,col in(("status","status"),("risk","risk"),("element","element")):
        if request.args.get(k): sql+=f" AND {col}=?"; a.append(request.args[k])
    if request.args.get("date"): sql+=" AND created LIKE ?"; a.append(request.args["date"]+"%")
    return jsonify([finding_out(r) for r in q(sql+" ORDER BY id DESC",a)])

@bp.get("/api/findings/<int:fid>")
def one(fid):
    r=q("SELECT * FROM findings WHERE id=?",(fid,),one=True); return (jsonify(finding_out(r)) if r else (jsonify(error="not found"),404))

@bp.patch("/api/findings/<int:fid>")
def patch(fid):
    d=request.get_json(force=True); cols=[c for c in("status","assigned_to","deadline","notes","types","width_mm","growing") if c in d]
    if not cols: return jsonify(error="nothing to update"),400
    vals=[json.dumps(d[c]) if c=="types" else d[c] for c in cols]
    x(f"UPDATE findings SET {','.join(c+'=?' for c in cols)} WHERE id=?",vals+[fid])
    r=q("SELECT * FROM findings WHERE id=?",(fid,),one=True)
    if r and ("types" in d or "width_mm" in d or "growing" in d):
        rk=risk.assess(json.loads(r["types"]),r["width_mm"],bool(r["growing"]),r["sf"]); x("UPDATE findings SET risk=?,action=? WHERE id=?",(rk["risk"],rk["action"],fid))
    if d.get("status")=="Closed": x("UPDATE findings SET closed=? WHERE id=? AND closed IS NULL",(datetime.now().isoformat(timespec="seconds"),fid))
    return jsonify(finding_out(q("SELECT * FROM findings WHERE id=?",(fid,),one=True)))

@bp.post("/api/findings/<int:fid>/after")
def after(fid):
    im=detector.load_image(request.files["image"].read()); name=storage.save_image(im,"after")
    x("UPDATE findings SET after_photo=?,status='Closed',closed=? WHERE id=?",(name,datetime.now().isoformat(timespec="seconds"),fid)); return jsonify(ok=True,after_photo=name)

@bp.delete("/api/findings/<int:fid>")
def delete(fid): x("DELETE FROM findings WHERE id=?",(fid,)); return jsonify(ok=True)
