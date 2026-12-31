import hashlib
import os
import subprocess

from dotenv import load_dotenv
from flask import *
import requests
from werkzeug.middleware.dispatcher import DispatcherMiddleware
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.serving import run_simple

load_dotenv()

from guryehs import app as guryehs

root_app = Flask(__name__)
@root_app.errorhandler(404)
def error_404(_):
    return render_template("404.html", url = request.url, chounwiki = "https://1392year1.pythonanywhere.com" + request.full_path.rstrip("?")), 404
@root_app.route("/")
def root():
    return render_template("root.html")
@root_app.route("/update", methods = ["GET", "POST"])
def update():
    if request.method == "POST":
        if hashlib.sha256(request.form["password"].encode("utf-8")).hexdigest() != os.getenv("UPDATE_PASSWORD"):
            abort(403)
        if "restart" in request.form:
            requests.post(f"https://www.pythonanywhere.com/api/v0/user/1392year/webapps/1392year.pythonanywhere.com/reload/", 
                          headers={"Authorization": "Token " + os.getenv("API_TOKEN")})
            return redirect("/")
        else:
            if "force" in request.form:
                r = subprocess.Popen(["git", "fetch", "origin", "main"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT).communicate()[0].decode("utf-8")
                return render_template("update_result.html", password = request.form["password"], result =
                                                       r + "\n" + subprocess.Popen(["git", "reset", "--hard", "origin/main"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT).communicate()[0].decode("utf-8"))
            else:
                return render_template("update_result.html", password = request.form["password"], result =
                                       subprocess.Popen(["git", "pull", "origin", "main"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT).communicate()[0].decode("utf-8"))
    return render_template("update.html")
@root_app.route("/robots.txt")
def robots():
    return send_file("robots.txt")
@root_app.route("/googleffd35452540a72dc.html")
def google_search_console():
    return "google-site-verification: googleffd35452540a72dc.html"
@root_app.route("/w/<path:name>")
def redirect_chounwiki(name):
    return redirect("https://1392year1.pythonanywhere.com/w/" + name, 301)

if __name__ == "__main__":
    guryehs.debug = True
    root_app.debug = True

app = ProxyFix(DispatcherMiddleware(root_app, {
        "/guryehs": guryehs
    }), x_for=1, x_host=1, x_port=1, x_prefix=1, x_proto=1)

if __name__ == "__main__":
    run_simple("127.0.0.1", 5000, app, use_reloader=True, use_debugger=True)