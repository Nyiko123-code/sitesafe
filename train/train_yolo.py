"""V2: train your own YOLOv8 structural-failure detector.
1. Collect/label images (Roboflow Universe has public crack / spalling / corrosion datasets; check each licence). Export in YOLOv8 format into data/dataset/.
2. Edit train/dataset.yaml class names to match your labels, and map them to F01-F16 in models/classes.json.
3. pip install ultralytics ; python train/train_yolo.py --epochs 100
Result is copied to models/failure_yolov8.pt, which the app picks up automatically."""
import argparse, shutil, os
p=argparse.ArgumentParser(); p.add_argument("--data",default="train/dataset.yaml"); p.add_argument("--epochs",type=int,default=100); p.add_argument("--imgsz",type=int,default=640); p.add_argument("--base",default="yolov8n.pt")
a=p.parse_args()
from ultralytics import YOLO
model=YOLO(a.base); r=model.train(data=a.data,epochs=a.epochs,imgsz=a.imgsz,project="train/runs",name="failures",exist_ok=True)
best=os.path.join(str(r.save_dir),"weights","best.pt"); os.makedirs("models",exist_ok=True); shutil.copy(best,"models/failure_yolov8.pt"); print("saved models/failure_yolov8.pt")
