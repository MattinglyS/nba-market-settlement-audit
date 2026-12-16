from flask import Flask, jsonify, render_template, request
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import timedelta
from threading import Thread
import db
from providers import now_et
from sync import refresh

app=Flask(__name__)
db.init()
@app.get("/")
def index():
    return render_template("index.html")
@app.get("/api/data")
def data():
    today=now_et().date()
    return jsonify(db.snapshot(str(today-timedelta(days=2)),str(today)))
@app.post("/api/refresh")
def update():
    Thread(target=refresh,daemon=True).start()
    return jsonify({"message":"Refresh requested; data will update when complete."}),202

if __name__=="__main__":
    Thread(target=refresh,daemon=True).start()
    scheduler=BackgroundScheduler(timezone="America/New_York")
    scheduler.add_job(refresh,"interval",minutes=5,max_instances=1,coalesce=True)
    scheduler.start()
    app.run(host="127.0.0.1",port=8080,debug=False)
