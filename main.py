from dotenv import load_dotenv
from flask import *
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

if __name__ == "__main__":
    guryehs.debug = True
    root_app.debug = True

app = ProxyFix(DispatcherMiddleware(root_app, {
        "/guryehs": guryehs
    }), x_for=1, x_host=1, x_port=1, x_prefix=1, x_proto=1)

if __name__ == "__main__":
    run_simple("127.0.0.1", 5000, app, use_reloader=True, use_debugger=True)