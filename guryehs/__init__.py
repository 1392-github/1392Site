from flask import *

from . import tool

app = Flask(__name__)

@app.route("/")
def root():
    tool.update_neis_api()
    return render_template("main.html", meal = tool.meal, timetables = tool.timetables, schedules = tool.schedules)
@app.route("/signup")
def signup():
    return render_template("signup.html")
@app.route("/api/internal/check_duplicate_id")
def check_duplicate_id():
    return "0", 200, {"Content-Type": "text-plain"}