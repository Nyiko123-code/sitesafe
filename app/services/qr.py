import io, qrcode, config
def element_qr(code):
    img=qrcode.make(f"{config.BASE_URL}/#element={code}"); b=io.BytesIO(); img.save(b,"PNG"); return b.getvalue()
