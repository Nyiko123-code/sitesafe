import io, csv
from datetime import date
from flask import Blueprint, request, send_file, Response
from ..db import q, finding_out
from ..services import reports
bp=Blueprint("reports",__name__)
def _rows(): return [finding_out(r) for r in q("SELECT * FROM findings ORDER BY id")]
@bp.get("/api/reports/daily.pdf")
def daily():
    d=request.args.get("date") or date.today().isoformat()
    rows=[finding_out(r) for r in q("SELECT * FROM findings WHERE created LIKE ? ORDER BY id",(d+"%",))]
    pdf=reports.daily_pdf(rows,d,request.args.get("project",""),request.args.get("inspector",""),request.args.get("reg",""))
    return send_file(io.BytesIO(pdf),mimetype="application/pdf",download_name=f"daily_inspection_{d}.pdf")
@bp.get("/api/reports/register.xlsx")
def xlsx(): return send_file(io.BytesIO(reports.register_xlsx(_rows())),mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",download_name="defect_register.xlsx")
@bp.get("/api/reports/register.csv")
def csv_():
    b=io.StringIO(); w=csv.writer(b); w.writerow(["No","Date","Element","Failures","Width_mm","Risk","Action","Assigned","Deadline","Status"])
    for f in _rows(): w.writerow([f["no"],f["created"],f["element"],"; ".join(f["types"]),f["width_mm"],f["risk"],f["action"],f["assigned_to"],f["deadline"],f["status"]])
    return Response(b.getvalue(),mimetype="text/csv",headers={"Content-Disposition":"attachment; filename=defect_register.csv"})
