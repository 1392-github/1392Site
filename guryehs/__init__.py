from flask import *

from . import tool

app = Flask(__name__)

@app.route("/")
def root():
    tool.update_neis_api()
    return render_template("main.html", meal = tool.meal, timetables = tool.timetables, schedules = tool.schedules)