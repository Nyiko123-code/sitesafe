# SiteSafe – Structural Failure Inspector (full app)

**Live demo:** [https://sitesafe-5oqc.onrender.com/](https://sitesafe-5oqc.onrender.com/)

Flask + SQLite backend, vanilla HTML/CSS/JS frontend (installable PWA, offline queue).

## Run
```
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python run.py            # http://localhost:5000
```
Production: `gunicorn -w 2 -b 0.0.0.0:5000 "app:create_app()"` or `docker build -t sitesafe . && docker run -p 5000:5000 -v sitesafe-data:/data sitesafe`.

## Structure
- `app/routes/` – core (calc, elements, QR, checklists), findings (detect, CRUD, after-photo), reports (PDF, Excel, CSV)
- `app/services/` – beam.py, detector.py (V2 pipeline), risk.py, charts.py (Matplotlib), reports.py (reportlab/openpyxl), qr.py, knowledge.py
- `app/static/` – index.html, css/, js/app.js, sw.js, manifest.json
- `train/train_yolo.py` + `dataset.yaml` – train YOLOv8 on your labelled photos; weights go to `models/failure_yolov8.pt`
- `tests/` – pytest for beam maths, risk rules, detector, reports

## V2 AI detection
1. Vision engine (always on): ridge-filter crack segmentation → max width, length, orientation + rust/efflorescence/damp/texture cues.
2. YOLOv8 (optional): `pip install ultralytics`, train with `train/train_yolo.py`, map class names to F01–F16 in `models/classes.json`.
3. AI second opinion (optional): set `AI_API_KEY` (+ `AI_API_URL`, `AI_MODEL`) for any OpenAI-compatible vision API.

## Config (env vars)
`SITESAFE_DATA`, `SITESAFE_TOKEN` (require X-Token), `SITESAFE_BASE_URL` (URL inside QR codes), `YOLO_WEIGHTS`, `AI_API_KEY`.
Camera/GPS/service worker need HTTPS (or localhost).

Decision-support only: verify all findings with a registered engineer (ECSA).
