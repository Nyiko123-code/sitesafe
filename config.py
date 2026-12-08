import os
BASE=os.path.abspath(os.path.dirname(__file__))
DATA=os.getenv("SITESAFE_DATA",os.path.join(BASE,"data"))
DB_PATH=os.path.join(DATA,"sitesafe.db")
PHOTO_DIR=os.path.join(DATA,"photos")
MODEL_PATH=os.getenv("YOLO_WEIGHTS",os.path.join(BASE,"models","failure_yolov8.pt"))
CLASS_MAP=os.path.join(BASE,"models","classes.json")   # {"crack":"F03","spalling":"F06",...}
API_TOKEN=os.getenv("SITESAFE_TOKEN","")   # if set, clients must send header X-Token
AI_API_KEY=os.getenv("AI_API_KEY","")      # optional vision-LLM second opinion
AI_API_URL=os.getenv("AI_API_URL","https://api.openai.com/v1/chat/completions")
AI_MODEL=os.getenv("AI_MODEL","gpt-4o-mini")
BASE_URL=os.getenv("SITESAFE_BASE_URL","http://localhost:5000")  # used inside QR codes
os.makedirs(PHOTO_DIR,exist_ok=True)
