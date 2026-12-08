"""Run: python run.py  (dev)   |   gunicorn -w 2 -b 0.0.0.0:5000 "app:create_app()"  (production)"""
import os
from app import create_app
app=create_app()
if __name__=="__main__": app.run(host="0.0.0.0",port=int(os.getenv("PORT",5000)),debug=bool(os.getenv("DEBUG")))
