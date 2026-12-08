import sys,os,io
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
import numpy as np
from PIL import Image, ImageDraw
from app.services import beam, risk, detector, charts, reports, qr, knowledge
def test_beam_udl_matches_closed_form():
    r=beam.analyse(5,10,0,2.5,230,450,30,25); assert abs(r["Mmax"]-10*25/8)<0.05
    I=0.23*0.45**3/12; assert abs(r["deflection"]-5*10e3*5**4/(384*30e9*I)*1e3)<0.05*r["deflection"]
def test_risk_rules():
    assert risk.assess(["F01"],0.1)["risk"]=="Low"
    assert risk.assess(["F03"],0.3)["risk"]=="Medium"
    assert risk.assess(["F03"],0.7)["risk"]=="High"
    assert risk.assess(["F03"],1.2)["risk"]=="Critical"
    assert risk.assess(["F03"],0.1,sf=1.3)["risk"]=="Critical"
    assert risk.assess(["F01"],0.1,growing=True)["risk"]=="Critical"
def _crack_img():
    im=Image.new("RGB",(600,400),(190,190,185)); d=ImageDraw.Draw(im); d.line([(300,20),(310,120),(295,220),(305,380)],fill=(30,30,30),width=5); return im
def test_detector_finds_vertical_crack():
    b=io.BytesIO(); _crack_img().save(b,"PNG"); res,im,ann=detector.detect(b.getvalue(),0.1,"Beam")
    assert res["width_mm"] and 0.2<res["width_mm"]<1.5 and res["length_mm"]>20
    assert any(s["id"] in("F03","F01") for s in res["suggestions"])
def test_reports_and_charts():
    r=beam.analyse(5,10,20,2.5,230,450,30,25); assert charts.beam_charts(r)[:4]==b"\x89PNG" and charts.stress_chart(r,450)[:4]==b"\x89PNG"
    f=dict(no="SF-1",element="B-12",element_type="Beam",types=["F03"],width_mm=.6,length_mm=300,growing=0,sf=1.4,risk="High",action="x",status="Open",created="2026-12-07T10:00:00",
           inspector="T",reg_no="",weather="",load="",notes="",lat=None,lon=None,assigned_to="",deadline="",photo=None,annotated=None,after_photo=None,signature=None,closed=None)
    assert reports.daily_pdf([f],"2026-12-07")[:4]==b"%PDF" and reports.register_xlsx([f])[:2]==b"PK" and reports.checklist_pdf("NHBRC",knowledge.CHECKLISTS["NHBRC"],[True],"A","P")[:4]==b"%PDF"
    assert qr.element_qr("B-12")[:4]==b"\x89PNG" and charts.trend_chart("B-12",[f])[:4]==b"\x89PNG"
