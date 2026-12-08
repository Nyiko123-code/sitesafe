"""V2 detection pipeline (all optional engines degrade gracefully):
 1. Vision engine (scikit-image/scipy): ridge-filter crack segmentation -> skeleton length, distance-transform max width, orientation; colour/texture cues
    for rust, efflorescence, damp, honeycombing.
 2. YOLOv8 (ultralytics + models/failure_yolov8.pt): class names mapped to F01-F16 through models/classes.json.
 3. Vision-LLM second opinion (AI_API_KEY).
Rules combine detections with element type for suggestions."""
import io, os, json, base64
import numpy as np
from PIL import Image, ImageDraw, ImageOps
from scipy import ndimage as ndi
from skimage.filters import sato, threshold_otsu
from skimage.morphology import skeletonize, remove_small_objects
import config
from .knowledge import BY_ID
_yolo=None
def yolo_available(): return os.path.exists(config.MODEL_PATH)
def _load_yolo():
    global _yolo
    if _yolo is None:
        from ultralytics import YOLO
        _yolo=YOLO(config.MODEL_PATH)
    return _yolo
def load_image(data,max_side=900):
    im=ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    s=max_side/max(im.size)
    return im.resize((int(im.width*s),int(im.height*s))) if s<1 else im
def crack_analysis(im,mm_per_px=None):
    g=np.asarray(im.convert("L"),dtype=float)/255
    r=sato(g,sigmas=[1,2,3],black_ridges=True)
    if r.max()<=0: return None
    th=max(threshold_otsu(r)*1.2,r.max()*0.15)
    mask=remove_small_objects(r>th,min_size=max(40,int(g.size*0.0002)))
    lab,n=ndi.label(mask,structure=np.ones((3,3)))
    if n==0: return None
    sizes=ndi.sum(mask,lab,range(1,n+1)); m=lab==(int(np.argmax(sizes))+1)
    sk=skeletonize(m); ys,xs=np.nonzero(sk)
    if len(xs)<25: return None
    dt=ndi.distance_transform_edt(m)
    width_px=float(2*dt[sk].max()); length_px=float(len(xs))*1.1
    pts=np.c_[xs-xs.mean(),ys-ys.mean()]; ev,evec=np.linalg.eigh(np.cov(pts.T)); v=evec[:,1]
    ang=float(np.degrees(np.arctan2(-v[1],v[0]))%180)
    out=dict(width_px=width_px,length_px=length_px,angle=ang,elongation=float(np.sqrt(ev[1]/max(ev[0],1e-9))),mask=m,skeleton=sk,bbox=[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())])
    if mm_per_px: out["width_mm"]=round(width_px*mm_per_px,2); out["length_mm"]=round(length_px*mm_per_px,1)
    return out
def colour_cues(im):
    a=np.asarray(im.resize((256,max(1,int(256*im.height/im.width)))))/255.0
    mx=a.max(2); mn=a.min(2); sat=np.where(mx>0,(mx-mn)/np.maximum(mx,1e-6),0); r,g,b=a[...,0],a[...,1],a[...,2]
    rust=((r>g*1.15)&(g>b*1.1)&(sat>0.45)&(mx>0.25)&(mx<0.85)).mean(); white=((sat<0.1)&(mx>0.82)).mean()
    gray=a.mean(2); damp=(gray<gray.mean()*0.55).mean()
    gx=np.abs(np.diff(gray,axis=1))[:-1,:]; gy=np.abs(np.diff(gray,axis=0))[:,:-1]; edge=((gx+gy)>0.27).mean()
    return dict(rust=float(rust),white=float(white),damp=float(damp),edge=float(edge))
def rule_suggestions(c,cues,element_type="Beam"):
    s={}
    def add(i,sc,why):
        if i not in s or s[i]["score"]<sc: s[i]=dict(id=i,score=round(min(sc,.95),2),why=why,source="vision")
    wd=c.get("width_mm") if c else None
    if c and c["elongation"]>3:
        ang=c["angle"]; vert=abs(ang-90)<25; horiz=ang<25 or ang>155; diag=not vert and not horiz; w=wd if wd is not None else 0.3
        if diag and element_type in("Beam","Column"): add("F04",.6,f"diagonal crack ({ang:.0f} deg) in {element_type.lower()}")
        elif diag and element_type=="Wall": add("F13",.55,"stepped/diagonal wall crack")
        elif diag: add("F02",.55,f"diagonal crack ({ang:.0f} deg), settlement pattern")
        elif vert and element_type in("Beam","Column","Slab"): add("F03",.6 if w>.3 else .4,"vertical crack in "+element_type.lower())
        elif w<.2: add("F01",.5,"fine crack")
        else: add("F03",.4,"crack-like feature")
        if element_type=="Column" and vert and w>.5: add("F11",.4,"wide vertical crack in column")
    elif c: add("F05",.35,"irregular crack network")
    if cues["rust"]>.04: add("F07",.35+cues["rust"]*4,f"rust-coloured area {cues['rust']*100:.1f}%")
    if cues["rust"]>.04 and element_type=="Steel member": add("F14",.4+cues["rust"]*3,"rust on steel")
    if cues["rust"]>.08: add("F06",.3+cues["rust"]*2,"heavy rust staining; possible spalling")
    if cues["white"]>.06: add("F09",.3+cues["white"]*2,f"white deposits {cues['white']*100:.1f}%")
    if cues["damp"]>.25 and cues["edge"]<.08: add("F09",.35,"large dark/damp area")
    if cues["edge"]>.18: add("F08",.3+cues["edge"],"rough, high-texture surface (voids/spalling)")
    if element_type=="Foundation": add("F12",.3,"foundation element")
    if element_type=="Roof / truss": add("F15",.3,"timber/roof element")
    return list(s.values())
def run_yolo(im):
    if not yolo_available(): return [],"YOLO weights not found (models/failure_yolov8.pt); using vision engine only"
    try: model=_load_yolo()
    except Exception as e: return [],f"ultralytics unavailable: {e}"
    cmap=json.load(open(config.CLASS_MAP)) if os.path.exists(config.CLASS_MAP) else {}
    res=model.predict(np.asarray(im),conf=0.25,verbose=False)[0]; out=[]
    for b in res.boxes:
        name=res.names[int(b.cls)]; fid=cmap.get(name)
        if fid in BY_ID: out.append(dict(id=fid,score=round(float(b.conf),2),why=f"YOLOv8: {name}",source="yolov8",box=[round(float(v)) for v in b.xyxy[0].tolist()]))
    return out,None
def ai_second_opinion(im):
    if not config.AI_API_KEY: return []
    import requests
    buf=io.BytesIO(); im.save(buf,"JPEG",quality=80); b64=base64.b64encode(buf.getvalue()).decode()
    prompt='You assist a structural site inspector. Return ONLY JSON {"failures":[{"id":"F01..F16","confidence":0-1,"reason":"short"}]}. IDs: '+json.dumps({k:v["name"] for k,v in BY_ID.items()})
    body={"model":config.AI_MODEL,"messages":[{"role":"user","content":[{"type":"text","text":prompt},{"type":"image_url","image_url":{"url":"data:image/jpeg;base64,"+b64}}]}]}
    r=requests.post(config.AI_API_URL,headers={"Authorization":"Bearer "+config.AI_API_KEY},json=body,timeout=60)
    t=r.json()["choices"][0]["message"]["content"]; t=t[t.find("{"):t.rfind("}")+1]
    return [dict(id=f["id"],score=float(f.get("confidence",.5)),why="AI: "+f.get("reason",""),source="ai") for f in json.loads(t).get("failures",[]) if f.get("id") in BY_ID]
def annotate(im,c,dets):
    im=im.copy(); d=ImageDraw.Draw(im,"RGBA")
    if c is not None:
        for x,y in zip(*np.nonzero(c["mask"])[::-1]): d.point((int(x),int(y)),fill=(255,40,40,150))
        for x,y in zip(*np.nonzero(c["skeleton"])[::-1]): d.point((int(x),int(y)),fill=(255,230,0,255))
        d.rectangle(c["bbox"],outline=(255,230,0,255),width=2)
    for k in dets:
        if k.get("box"): d.rectangle(k["box"],outline=(0,200,255,255),width=3); d.text((k["box"][0]+3,k["box"][1]+3),f'{k["id"]} {k["score"]}',fill=(0,200,255,255))
    return im
def detect(data,mm_per_px=None,element_type="Beam",use_ai=True):
    """mm_per_px must refer to the image as sent (client scales to <=900px, same as load_image)."""
    im=load_image(data); scale=float(mm_per_px) if mm_per_px else None
    c=crack_analysis(im,scale); cues=colour_cues(im); sug=rule_suggestions(c,cues,element_type)
    yd,warn=run_yolo(im); engines=["vision (scikit-image)"]
    if yd: engines.append("YOLOv8")
    ai=[]
    if use_ai and config.AI_API_KEY:
        try:
            ai=ai_second_opinion(im)
            if ai: engines.append("AI vision")
        except Exception as e: warn=(warn or "")+f" AI error: {e}"
    merged={}
    for s in sug+yd+ai:
        k=s["id"]
        if k not in merged: merged[k]=dict(s)
        else:
            if s["source"]!=merged[k]["source"]: merged[k]["why"]+=" + "+s["why"]; merged[k]["source"]+="+"+s["source"]
            merged[k]["score"]=round(min(.97,max(merged[k]["score"],s["score"])+.1),2)
            if s.get("box"): merged[k]["box"]=s["box"]
    allsug=sorted(merged.values(),key=lambda s:-s["score"])
    res=dict(suggestions=allsug,cues=cues,engines=engines,warning=warn,yolo_ready=yolo_available(),
             width_mm=c.get("width_mm") if c else None,length_mm=c.get("length_mm") if c else None,width_px=c["width_px"] if c else None,angle=c["angle"] if c else None)
    return res,im,annotate(im,c,yd)
