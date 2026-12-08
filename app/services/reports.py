"""PDF (reportlab) and Excel (openpyxl) generation."""
import io, os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, PageBreak
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from PIL import Image
from .knowledge import BY_ID
from . import storage
RC={"Low":"#2e9e4f","Medium":"#e0a800","High":"#e56a00","Critical":"#c0171d"}
ST=getSampleStyleSheet(); SM=ParagraphStyle("sm",parent=ST["Normal"],fontSize=8.5,leading=11)
def _img(name,w=80*mm):
    if not name or not os.path.exists(storage.path(name)): return Spacer(1,1)
    iw,ih=Image.open(storage.path(name)).size; return RLImage(storage.path(name),width=w,height=w*ih/iw)
def _names(f): return "; ".join(BY_ID[t]["name"] for t in f["types"] if t in BY_ID)
def _esc(s): return str(s or "").replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
def daily_pdf(findings,date,project="",inspector="",reg=""):
    b=io.BytesIO(); doc=SimpleDocTemplate(b,pagesize=A4,leftMargin=15*mm,rightMargin=15*mm,topMargin=15*mm,bottomMargin=15*mm,title="Daily Site Inspection")
    s=[Paragraph("Daily Site Inspection Report",ST["Title"]),Paragraph(f"<b>Project:</b> {_esc(project) or '-'} &nbsp; <b>Date:</b> {date} &nbsp; <b>Inspector:</b> {_esc(inspector) or '-'} {('(Reg '+_esc(reg)+')') if reg else ''}",ST["Normal"]),Spacer(1,6)]
    cnt={k:sum(1 for f in findings if f["risk"]==k) for k in RC}
    s.append(Paragraph(f"Findings: <b>{len(findings)}</b> &mdash; Critical {cnt['Critical']}, High {cnt['High']}, Medium {cnt['Medium']}, Low {cnt['Low']}",ST["Normal"]))
    if findings:
        t=Table([["No.","Element","Failures","Width","Risk","Action"]]+[[f["no"],Paragraph(_esc(f["element"]),SM),Paragraph(_names(f),SM),f["width_mm"] if f["width_mm"] is not None else "-",f["risk"],Paragraph(f["action"],SM)] for f in findings],colWidths=[30*mm,25*mm,45*mm,15*mm,18*mm,45*mm],repeatRows=1)
        st=[("BACKGROUND",(0,0),(-1,0),colors.HexColor("#0b3d6b")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.3,colors.grey),("FONTSIZE",(0,0),(-1,-1),8),("VALIGN",(0,0),(-1,-1),"TOP")]
        for i,f in enumerate(findings,1): st.append(("TEXTCOLOR",(4,i),(4,i),colors.HexColor(RC[f["risk"]])))
        t.setStyle(TableStyle(st)); s+=[Spacer(1,8),t]
    for f in findings:
        s+=[PageBreak(),Paragraph(f'{f["no"]} &mdash; {_esc(f["element"])} <font color="{RC[f["risk"]]}">[{f["risk"]}]</font>',ST["Heading2"]),Table([[_img(f.get("annotated") or f.get("photo")),_img(f.get("after_photo"))]],colWidths=[88*mm,88*mm]),
            Paragraph("Left: before (analysed) &nbsp;&nbsp; Right: after repair"+(" (closed "+f["closed"][:10]+")" if f.get("closed") else ""),SM)]
        gps=f"{f['lat']:.5f}, {f['lon']:.5f}" if f.get("lat") is not None else "n/a"
        s.append(Paragraph(f"<b>Type:</b> {f['element_type']} &nbsp; <b>Width:</b> {f['width_mm'] if f['width_mm'] is not None else '-'} mm &nbsp; <b>Length:</b> {f['length_mm'] or '-'} mm &nbsp; <b>SF:</b> {f['sf'] or 'n/a'} &nbsp; <b>Growing:</b> {'Yes' if f['growing'] else 'No'}<br/>"
            f"<b>Logged:</b> {f['created']} &nbsp; <b>GPS:</b> {gps} &nbsp; <b>Weather:</b> {_esc(f['weather']) or '-'} &nbsp; <b>Load:</b> {_esc(f['load']) or '-'}<br/>"
            f"<b>Action:</b> {f['action']} &nbsp; <b>Assigned:</b> {_esc(f['assigned_to']) or '-'} &nbsp; <b>Due:</b> {f['deadline'] or '-'} &nbsp; <b>Status:</b> {f['status']}",ST["Normal"]))
        for i,t in enumerate(f["types"]):
            k=BY_ID.get(t)
            if k: s+=[Paragraph(f"{f['no']}-{chr(65+i)} {k['name']}",ST["Heading4"]),Paragraph(k["what"],SM),Paragraph("<b>Causes:</b> "+"; ".join(k["causes"]),SM),Paragraph("<b>Solutions:</b> "+"; ".join(k["fix"]),SM),Paragraph("<b>Recommendations:</b> "+"; ".join(k["rec"]),SM)]
        if f["notes"]: s.append(Paragraph("<b>Notes:</b> "+_esc(f["notes"]),SM))
        s+=[Spacer(1,4),_img(f.get("signature"),w=40*mm),Paragraph(f"{_esc(f['inspector'])} {('Reg '+_esc(f['reg_no'])) if f.get('reg_no') else ''}",SM)]
    s+=[Spacer(1,10),Paragraph("Decision-support record only. Classifications and risk ratings must be verified by a registered professional engineer.",SM)]
    doc.build(s); return b.getvalue()
def register_xlsx(findings):
    wb=Workbook(); ws=wb.active; ws.title="Defect Register"
    ws.append(["No","Date","Element","Element type","Failures","Width mm","Length mm","Growing","SF","Risk","Action","Inspector","Assigned","Deadline","Status","Lat","Lon","Weather","Load","Notes"])
    for c in ws[1]: c.font=Font(bold=True,color="FFFFFF"); c.fill=PatternFill("solid",fgColor="0B3D6B")
    for f in findings:
        ws.append([f["no"],f["created"],f["element"],f["element_type"],_names(f),f["width_mm"],f["length_mm"],"Yes" if f["growing"] else "No",f["sf"],f["risk"],f["action"],f["inspector"],f["assigned_to"],f["deadline"],f["status"],f["lat"],f["lon"],f["weather"],f["load"],f["notes"]])
        c=ws.cell(ws.max_row,10); c.fill=PatternFill("solid",fgColor=RC[f["risk"]].lstrip("#")); c.font=Font(color="FFFFFF",bold=True)
    for col in ws.columns: ws.column_dimensions[col[0].column_letter].width=min(40,max(10,max(len(str(c.value or "")) for c in col)+2))
    ws.freeze_panes="A2"; ws.auto_filter.ref=ws.dimensions
    b=io.BytesIO(); wb.save(b); return b.getvalue()
def checklist_pdf(name,items,ticks,signed_by,project):
    b=io.BytesIO(); doc=SimpleDocTemplate(b,pagesize=A4); s=[Paragraph(f"Compliance Checklist: {_esc(name)}",ST["Title"]),Paragraph(f"Project: {_esc(project) or '-'} &nbsp; Date: {datetime.now():%Y-%m-%d}",ST["Normal"]),Spacer(1,8)]
    t=Table([["","Item"]]+[["[X]" if (i<len(ticks) and ticks[i]) else "[ ]",Paragraph(x,ST["Normal"])] for i,x in enumerate(items)],colWidths=[15*mm,150*mm])
    t.setStyle(TableStyle([("GRID",(0,0),(-1,-1),.3,colors.grey),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#0b3d6b")),("TEXTCOLOR",(0,0),(-1,0),colors.white)]))
    s+=[t,Spacer(1,14),Paragraph(f"Signed by: <b>{_esc(signed_by) or '____________'}</b>",ST["Normal"])]; doc.build(s); return b.getvalue()
