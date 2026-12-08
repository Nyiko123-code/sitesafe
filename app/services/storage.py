import os, uuid, io, base64, config
from PIL import Image
def save_image(im,prefix="p",quality=82):
    name=f"{prefix}_{uuid.uuid4().hex[:12]}.jpg"; im.convert("RGB").save(os.path.join(config.PHOTO_DIR,name),"JPEG",quality=quality); return name
def save_dataurl(s,prefix="sig"):
    if not s or "," not in s: return None
    im=Image.open(io.BytesIO(base64.b64decode(s.split(",",1)[1]))).convert("RGBA"); bg=Image.new("RGB",im.size,"white"); bg.paste(im,mask=im.split()[3]); return save_image(bg,prefix)
def path(name): return os.path.join(config.PHOTO_DIR,os.path.basename(name))
