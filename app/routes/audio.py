import os, uuid
from flask import Blueprint, jsonify, request
import config
from ..db import q, x
bp=Blueprint("audio",__name__)
EXT={"audio/webm":"webm","video/webm":"webm","audio/ogg":"ogg","audio/mp4":"m4a","audio/x-m4a":"m4a","audio/mpeg":"mp3","audio/wav":"wav"}

@bp.post("/api/findings/<int:fid>/audio")
def upload_audio(fid):
    """multipart: audio -> attaches (or replaces) the voice recording on a finding."""
    f=request.files.get("audio"); row=q("SELECT id,audio FROM findings WHERE id=?",(fid,),one=True)
    if not f or not row: return jsonify(error="finding or audio not found"),404
    ext=EXT.get((f.mimetype or "").split(";")[0].strip().lower(),"webm")
    name=f"audio_{uuid.uuid4().hex[:12]}.{ext}"
    f.save(os.path.join(config.PHOTO_DIR,name))
    if row.get("audio"):
        try: os.remove(os.path.join(config.PHOTO_DIR,os.path.basename(row["audio"])))
        except OSError: pass
    x("UPDATE findings SET audio=? WHERE id=?",(name,fid))
    return jsonify(ok=True,audio=name)
