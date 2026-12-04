from flask import *

app = Flask(__name__)

@app.route("/")
def root():
    return render_template("master.html")