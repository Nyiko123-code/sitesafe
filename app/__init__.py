import os
import config

def create_app():
    from flask import Flask, request, jsonify
    from flask_cors import CORS
    from .db import init_db
    app=Flask(__name__,static_folder="static",static_url_path="")
    app.config["MAX_CONTENT_LENGTH"]=40*1024*1024
    CORS(app); init_db()
    @app.before_request
    def auth():
        if config.API_TOKEN and request.path.startswith("/api/") and request.headers.get("X-Token")!=config.API_TOKEN \
           and request.args.get("token")!=config.API_TOKEN:
            return jsonify(error="unauthorised"),401
    from .routes import core, findings, reports, audio
    for m in (core,findings,reports,audio): app.register_blueprint(m.bp)
    @app.route("/")
    def index(): return app.send_static_file("index.html")
    @app.errorhandler(Exception)
    def err(e):
        code=getattr(e,"code",500); return jsonify(error=str(e)),code if isinstance(code,int) else 500
    return app
