from datetime import date, datetime, timedelta
import calendar
import os
import sqlite3
import re
import hashlib
from typing import cast

from flask import Flask, request, abort, render_template, redirect, url_for, send_file, session
from flask import g as _g
import argon2

from . import tool

app = Flask(__name__)
conn = sqlite3.connect(os.path.join(app.root_path, "data.db"))
c = conn.cursor()
with open(os.path.join(app.root_path, "database_structure.sql")) as f:
    c.executescript(f.read())
c.close()
conn.close()
g = cast(tool.MyGlobals, _g)
id_rule = re.compile(r"[A-Za-z0-9가-힣_]{1,16}")
bot_pattern = re.compile(r'bot|crawl|spider|slurp|mediapartners|facebookexternalhit|yeti|daumoa|bing|baidu|duckduckgo|curl|wget|python-requests|httpclient|axios|go-http-client|headless|kakaotalk-scrap', re.IGNORECASE)
app.secret_key = os.getenv("GURYEHS_SECRET_KEY")
app.config["SESSION_COOKIE_NAME"] = "guryehs_session"
app.config["SESSION_COOKIE_PATH"] = "/guryehs"

visitor = {}
visits_day = 1

@app.before_request
def before_request():
    global visitor, visits_day
    if request.endpoint == "static": return
    g.db = tool.connect()
    g.user = session["id"] if "id" in session else None
    time = tool.get_utime()
    for i in list(visitor.keys()):
        if time - visitor[i] >= 600:
            del visitor[i]
    today = date.today().toordinal()
    if today != visits_day:
        visits_day = today
        g.db.executemany("INSERT INTO visits (date, value) VALUES(?,0)", ((x,) for x in range(g.db.execute("SELECT MAX(date) FROM visits").fetchone()[0]+1, visits_day+1)))
    if tool.get_admin() < 1 and not bot_pattern.search(request.user_agent.string):
        if g.user is None:
            key = request.remote_addr
        else:
            key = g.user
        if key not in visitor:
            g.db.execute("UPDATE visits SET value = value + 1 WHERE date = ?", (visits_day,))
        visitor[key] = time
@app.teardown_request
def teardown_request(e):
    if hasattr(g, "db"):
        if e is None:
            g.db.commit()
        else:
            g.db.rollback()
        g.db.close()
@app.context_processor
def context_processor():
    args = {}
    args["user"] = g.user
    if g.user is None:
        args["username"] = "(비회원)"
        args["login"] = False
        args["admin_level"] = 0
    else:
        id, real_name, admin_level = g.db.execute("SELECT login_id, real_name, admin FROM users WHERE id = ?", (g.user,)).fetchone()
        args["username"] = f"{real_name}({id})"
        args["login"] = True
        args["admin_level"] = admin_level
    return args
@app.errorhandler(400)
def error_400(_):
    return tool.error("잘못된 방법으로 들어갔습니다.", 400, "400")
@app.errorhandler(403)
def error_403(_):
    return tool.error("아쉽게도, 당신은 여기 들어갈 권한이 없습니다.", 403, "403")
@app.errorhandler(404)
def error_404(_):
    return tool.error("그런 페이지는 없습니다.", 404, "404")
@app.errorhandler(500)
def error_500(_):
    return tool.error("무언가 문제가 있습니다. 관리자에게 문의해주세요.", 500, "500")
@app.route("/")
def main():
    tool.update_neis_api()
    student_count = g.db.execute("SELECT COUNT(*) FROM users WHERE accepted = 1 AND type = 1").fetchone()[0]
    total_count = g.db.execute("SELECT COUNT(*) FROM users WHERE accepted = 1").fetchone()[0]
    grade_1_count = g.db.execute("SELECT COUNT(*) FROM users WHERE accepted = 1 AND grade = 1").fetchone()[0]
    grade_2_count = g.db.execute("SELECT COUNT(*) FROM users WHERE accepted = 1 AND grade = 2").fetchone()[0]
    grade_3_count = g.db.execute("SELECT COUNT(*) FROM users WHERE accepted = 1 AND grade = 3").fetchone()[0]
    graduate_count = g.db.execute("SELECT COUNT(*) FROM users WHERE accepted = 1 AND type = 2").fetchone()[0]
    exit_count = g.db.execute("SELECT COUNT(*) FROM users WHERE accepted = 1 AND type = 3").fetchone()[0]
    accepted = 1 if g.user is None else g.db.execute("SELECT accepted FROM users WHERE id = ?", (g.user,)).fetchone()[0]
    visits = g.db.execute("SELECT COALESCE(MAX(value), 0) FROM visits WHERE date = ?", (visits_day,)).fetchone()[0]
    return render_template("main.html", meal = tool.meal, timetables = tool.timetables, schedules = tool.schedules,
                           student_count = student_count, total_count = total_count, grade_1_count = grade_1_count,
                           grade_2_count = grade_2_count, grade_3_count = grade_3_count, graduate_count = graduate_count,
                           exit_count = exit_count, total_student = 217, visits = visits, accepted = accepted)
@app.route("/login", methods = ["GET", "POST"])
def login():
    if request.method == "POST":
        fetch = g.db.execute("SELECT id, password FROM users WHERE login_id = ?", (request.form["id"],)).fetchone()
        if fetch is None:
            return tool.error("존재하지 않는 아이디입니다.")
        id, password = fetch
        try:
            tool.hasher.verify(password, request.form["password"])
        except argon2.exceptions.VerificationError:
            return tool.error("비밀번호가 일치하지 않습니다.")
        if "keep_login" in request.form:
            session.permanent = True
        session["id"] = id
        return redirect(url_for("main"))
    return render_template("login.html")
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("main"))
@app.route("/signup", methods = ["GET", "POST"])
def signup():
    if request.method == "POST":
        for i in ["agree_policy", "agree_collect_privacy_common", "agree_give_privacy_common",
                  "id", "password", "real_name", "verify_type"]:
            if tool.check_form_empty(i):
                abort(400)
        user_type = request.form.get("user_type", 0, type=int)
        if user_type < 1 or user_type > 3:
            abort(400)
        match user_type:
            case 1:
                grade = request.form.get("grade", 0, type=int)
                if grade < 1 or grade > 3:
                    abort(400)
                clas = request.form.get("class", 0, type=int)
                if clas < 1 or clas > 4:
                    abort(400)
                no = request.form.get("no", 0, type=int)
                if no < 1 or no > 20:
                    abort(400)
                if g.db.execute("SELECT EXISTS (SELECT 1 FROM users WHERE grade = ? AND class_no = ? AND student_no = ?)",
                                (grade, clas, no)).fetchone()[0]:
                    return tool.error("이미 가입한 학생입니다.")
                graduate_entrance_year = None
            case 2:
                graduate_entrance_year = request.form.get("graduate_year", 0, type=int)
                if graduate_entrance_year < 1900 or graduate_entrance_year > 2099:
                    abort(400)
                grade = None
                clas = None
                no = None
            case 3:
                graduate_entrance_year = request.form.get("entrance_year", 0, type=int)
                if graduate_entrance_year < 1900 or graduate_entrance_year > 2099:
                    abort(400)
                grade = None
                clas = None
                no = None
        if id_rule.fullmatch(request.form["id"]) is None: abort(400)
        if g.db.execute("SELECT EXISTS (SELECT 1 FROM users WHERE login_id = ?)", (request.form["id"],)).fetchone()[0]: abort(400)
        has_old_1 = not tool.check_form_empty("old_class_1")
        has_old_2 = not tool.check_form_empty("old_class_2")
        has_old_3 = not tool.check_form_empty("old_class_3")
        if has_old_1 != (not tool.check_form_empty("old_no_1")): abort(400)
        if has_old_2 != (not tool.check_form_empty("old_no_2")): abort(400)
        if has_old_3 != (not tool.check_form_empty("old_no_3")): abort(400)
        if user_type == 1:
            if grade <= 1: has_old_1 = False
            if grade <= 2: has_old_2 = False
            has_old_3 = False
        gender = request.form.get("gender", 0, type=int)
        if gender < 0 or gender > 2: abort(400)
        has_birthday = not tool.check_form_empty("birth_month")
        if has_birthday != (not tool.check_form_empty("birth_day")): abort(400)
        verify_type = request.form.get("verify_type", 0, type=int)
        time = tool.get_utime()
        user_extra = [
            ("requested_time", str(time)),
            ("verify_type", str(verify_type))
        ]
        agrees = ["policy_261218", "collect_privacy_common_261218", "give_privacy_common_261218"]
        match verify_type:
            case 1: 
                if user_type != 1: abort(400)
            case 2:
                verify_file = request.files.get("verify_file")
                if tool.check_form_empty("agree_give_privacy_verify"): abort(400)
                if verify_file is None or verify_file.filename == "": abort(400)
                if not verify_file.mimetype.startswith("image/"): abort(400)
                user_extra.append(("verify_mimetype", verify_file.mimetype))
                agrees.append("give_privacy_verify_261218")
            case _:
                abort(400)
        if "agree_collect_privacy_option" in request.form:
            if has_old_1:
                old_class_1 = request.form.get("old_class_1", 0, type=int)
                old_no_1 = request.form.get("old_no_1", 0, type=int)
                if old_class_1 < 1 or old_class_1 > 4 or old_no_1 < 1 or old_no_1 > 20:
                    abort(400)
                user_extra.append(("old_class_1", old_class_1))
                user_extra.append(("old_no_1", old_no_1))
            if has_old_2:
                old_class_2 = request.form.get("old_class_2", 0, type=int)
                old_no_2 = request.form.get("old_no_2", 0, type=int)
                if old_class_2 < 1 or old_class_2 > 4 or old_no_2 < 1 or old_no_2 > 20:
                    abort(400)
                user_extra.append(("old_class_2", old_class_2))
                user_extra.append(("old_no_2", old_no_2))
            if has_old_3:
                old_class_3 = request.form.get("old_class_3", 0, type=int)
                old_no_3 = request.form.get("old_no_3", 0, type=int)
                if old_class_3 < 1 or old_class_3 > 4 or old_no_3 < 1 or old_no_3 > 20:
                    abort(400)
                user_extra.append(("old_class_3", old_class_3))
                user_extra.append(("old_no_3", old_no_3))
            birth_year = request.form.get("birth_year", 0, type=int)
            if birth_year != 0:
                if birth_year < 1900 or birth_year > 2099:
                    abort(400)
                user_extra.append(("birth_year", birth_year))
            if has_birthday:
                birth_month = request.form.get("birth_month", 0, type=int)
                birth_day = request.form.get("birth_day", 0, type=int)
                if birth_month < 1 or birth_month > 12:
                    abort(400)
                if birth_day < 1 or birth_day > calendar.monthrange(birth_year if birth_year else 2024, birth_month)[1]: abort(400)
                user_extra.append(("birth_month", birth_month))
                user_extra.append(("birth_day", birth_day))
            gender = request.form.get("gender", 0, type=int)
            if gender < 0 or gender > 2:
                abort(400)
            if gender != 0:
                user_extra.append(("gender", gender))
            agrees.append("give_privacy_option_261218")
        c = g.db.cursor()
        c.execute("""INSERT INTO users (login_id, password, real_name, accepted, type, grade, class_no, student_no,
                  graduate_entrance_year, admin) VALUES(?,?,?,0,?,?,?,?,?,0)""", (request.form["id"],
                  tool.hasher.hash(request.form["password"]), request.form["real_name"], user_type, grade, clas, no, graduate_entrance_year))
        id = c.lastrowid
        tool.set_user_extras(id, user_extra)
        for i in agrees:
            tool.set_agree(id, i, True)
        if verify_type == 2:
            verify_file.save(os.path.join(app.root_path, "verify_file", str(id)))
        session["id"] = id
        return redirect(url_for("accept_status"))
    return render_template("signup.html")
@app.route("/accept_status")
@tool.login_required(allow_non_accepted=True, allow_denied=True)
def accept_status():
    accepted = g.db.execute("SELECT accepted FROM users WHERE id = ?", (g.user,)).fetchone()[0]
    if accepted == 0:
        # 승인 대기 중
        info = tool.get_user_extras(g.user, ["requested_time", "verify_type"])
        requested_time = datetime.fromtimestamp(int(info["requested_time"]))
        verify_type = int(info["verify_type"])
        return render_template("accept_status.html", accepted = 0, date = requested_time.strftime("%Y-%m-%d %H:%M:%S"),
                               auto_deny_date = (requested_time + timedelta(3)).strftime("%Y-%m-%d %H:%M:%S"), verify_type = verify_type)
    elif accepted == 1:
        # 승인 완료
        return render_template("accept_status.html", accepted = 1)
    elif accepted == 2:
        # 승인 반려
        return render_template("accept_status.html", accepted = 2, why_denied = tool.get_user_extra(g.user, "why_denied"))
@app.route("/api/internal/check_duplicate_id")
def check_duplicate_id():
    id = request.args.get("id", "")
    if id_rule.fullmatch(id) is None: return "2", {"Content-Type": "text/plain"}
    if g.db.execute("SELECT EXISTS (SELECT 1 FROM users WHERE login_id = ?)", (id,)).fetchone()[0]:
        return "1", {"Content-Type": "text/plain"}
    return "0", {"Content-Type": "text/plain"}
@app.route("/verify_file/<int:id>")
@tool.login_required(allow_non_accepted=True)
def verify_file(id):
    if id != g.user and tool.get_admin() < 1:
        abort(403)
    if tool.get_user_extra(id, "verify_type", "1") == "1":
        abort(404)
    return send_file(os.path.join(app.root_path, "verify_file", str(id)), tool.get_user_extra(id, "verify_mimetype"))
@app.route("/admin")
def admin_menu():
    # 참고로, 여기 권한 체크 없는 이유는 어차피 메뉴밖에 없어서임
    return render_template("admin_menu.html")
@app.route("/admin/manage_requests")
@tool.admin_required(1)
def manage_requests():
    return render_template("manage_requests.html", requests = g.db.execute("SELECT id, login_id, real_name, type, grade, class_no, student_no, graduate_entrance_year FROM users WHERE accepted = 0").fetchall())
@app.route("/admin/manage_requests/<int:id>", methods = ["GET", "POST"])
@tool.admin_required(1)
def manage_requests_1(id):
    if request.method == "POST":
        if not g.db.execute("SELECT EXISTS (SELECT 1 FROM users WHERE id = ? AND accepted = 0)", (id,)).fetchone()[0]:
            abort(400)
        result = request.form.get("result", 0, type=int)
        if result not in (1, 2):
            abort(400)
        if result == 1:
            g.db.execute("UPDATE users SET accepted = 1 WHERE id = ?", (id,))
            tool.set_user_extra(id, "signup_time", str(tool.get_utime()))
        else:
            g.db.execute("UPDATE users SET accepted = 2, real_name = '', type = 0, grade = NULL, class_no = NULL, student_no = NULL, graduate_entrance_year = NULL WHERE id = ?", (id,))
            tool.set_user_extra(id, "why_denied", request.form["why_denied"])
            tool.set_user_extra(id, "denied_time", str(tool.get_utime()))
        tool.delete_user_extras(id, ["requested_time", "verify_type", "verify_mimetype"])
        path = os.path.join(app.root_path, "verify_file", str(id))
        if os.path.exists(path):
            os.remove(path)
        return redirect(url_for("manage_requests"))
    fetch = g.db.execute("SELECT login_id, real_name, type FROM users WHERE id = ? AND accepted = 0", (id,)).fetchone()
    if fetch is None:
        abort(404)
    login_id, name, type = fetch
    type = tool.user_types[type]
    return render_template("manage_requests_1.html", id = id, login_id = login_id, name = name, type = type, verify_type = tool.get_user_extra(id, "verify_type"))
@app.route("/policy")
def policy():
    # 임시 라우터, 추후 게시판으로 전환 예정
    return render_template("policy.html")
@app.route("/privacy")
def privacy():
    # 임시 라우터, 추후 게시판으로 전환 예정
    return render_template("privacy.html")
@app.route("/member/edit_user", methods = ["GET", "POST"])
@tool.login_required(allow_non_accepted=True)
def edit_user():
    if request.method == "POST":
        if "agree_collect_privacy_option" in request.form:
            user_type = g.db.execute("SELECT type FROM users WHERE id = ?", (g.user,))
            has_old_1 = not tool.check_form_empty("old_class_1")
            has_old_2 = not tool.check_form_empty("old_class_2")
            has_old_3 = not tool.check_form_empty("old_class_3")
            if has_old_1 != (not tool.check_form_empty("old_no_1")): abort(400)
            if has_old_2 != (not tool.check_form_empty("old_no_2")): abort(400)
            if has_old_3 != (not tool.check_form_empty("old_no_3")): abort(400)
            if user_type == 1:
                if grade <= 1: has_old_1 = False
                if grade <= 2: has_old_2 = False
                has_old_3 = False
            gender = request.form.get("gender", 0, type=int)
            if gender < 0 or gender > 2: abort(400)
            has_birthday = not tool.check_form_empty("birth_month")
            if has_birthday != (not tool.check_form_empty("birth_day")): abort(400)
            user_extra = []
            delete_user_extra = []
            if has_old_1:
                old_class_1 = request.form.get("old_class_1", 0, type=int)
                old_no_1 = request.form.get("old_no_1", 0, type=int)
                if old_class_1 < 1 or old_class_1 > 4 or old_no_1 < 1 or old_no_1 > 20:
                    abort(400)
                user_extra.append(("old_class_1", old_class_1))
                user_extra.append(("old_no_1", old_no_1))
            else:
                delete_user_extra.append("old_class_1")
                delete_user_extra.append("old_no_1")
            if has_old_2:
                old_class_2 = request.form.get("old_class_2", 0, type=int)
                old_no_2 = request.form.get("old_no_2", 0, type=int)
                if old_class_2 < 1 or old_class_2 > 4 or old_no_2 < 1 or old_no_2 > 20:
                    abort(400)
                user_extra.append(("old_class_2", old_class_2))
                user_extra.append(("old_no_2", old_no_2))
            else:
                delete_user_extra.append("old_class_2")
                delete_user_extra.append("old_no_2")
            if has_old_3:
                old_class_3 = request.form.get("old_class_3", 0, type=int)
                old_no_3 = request.form.get("old_no_3", 0, type=int)
                if old_class_3 < 1 or old_class_3 > 4 or old_no_3 < 1 or old_no_3 > 20:
                    abort(400)
                user_extra.append(("old_class_3", old_class_3))
                user_extra.append(("old_no_3", old_no_3))
            else:
                delete_user_extra.append("old_class_3")
                delete_user_extra.append("old_no_3")
            birth_year = request.form.get("birth_year", 0, type=int)
            if birth_year == 0:
                delete_user_extra.append("birth_year")
            else:
                if birth_year < 1900 or birth_year > 2099:
                    abort(400)
                user_extra.append(("birth_year", birth_year))
            if has_birthday:
                birth_month = request.form.get("birth_month", 0, type=int)
                birth_day = request.form.get("birth_day", 0, type=int)
                if birth_month < 1 or birth_month > 12:
                    abort(400)
                if birth_day < 1 or birth_day > calendar.monthrange(birth_year if birth_year else 2024, birth_month)[1]: abort(400)
                user_extra.append(("birth_month", birth_month))
                user_extra.append(("birth_day", birth_day))
            else:
                delete_user_extra.append("birth_month")
                delete_user_extra.append("birth_day")
            gender = request.form.get("gender", 0, type=int)
            if gender < 0 or gender > 2:
                abort(400)
            if gender == 0:
                delete_user_extra.append("gender")
            else:
                user_extra.append(("gender", gender))
            tool.set_user_extras(g.user, user_extra)
            tool.set_agree(g.user, "give_privacy_option_261218", True)
        else:
            delete_user_extra = ["old_class_1", "old_no_1", "old_class_2", "old_no_2", "old_class_3", "old_no_3", "gender", "birth_year", "birth_month", "birth_day"]
            tool.set_agree(g.user, "give_privacy_option_261218", False)
        tool.delete_user_extras(g.user, delete_user_extra)
    login_id, real_name, type, grade, clas, no, graduate_entrance_year = g.db.execute("SELECT login_id, real_name, type, grade, class_no, student_no, graduate_entrance_year FROM users WHERE id = ?", (g.user,)).fetchone()
    e = tool.get_user_extras(g.user, ["old_class_1", "old_no_1", "old_class_2", "old_no_2", "old_class_3", "old_no_3", "gender", "birth_year", "birth_month", "birth_day"])
    return render_template("edit_user.html", login_id=login_id, real_name=real_name, grade=grade, type=type,
                           type_str=tool.user_types[type], clas=clas, no=no, graduate_entrance_year=graduate_entrance_year,
                           old_class_1=e.get("old_class_1", ""), old_class_2=e.get("old_class_2", ""), old_class_3=e.get("old_class_3", ""),
                           old_no_1=e.get("old_no_1", ""), old_no_2=e.get("old_no_2", ""), old_no_3=e.get("old_no_3", ""),
                           gender=e.get("gender", "0"), birth_year=e.get("birth_year", ""), birth_month=e.get("birth_month", ""),
                           birth_day=e.get("birth_day", ""), agree=tool.get_agree(g.user, "give_privacy_option_261218"))
@app.route("/member/edit_user/change_password", methods = ["GET", "POST"])
@tool.login_required(allow_non_accepted=True)
def change_password():
    if request.method == "POST":
        if tool.check_form_empty("new_password"):
            abort(400)
        password = g.db.execute("SELECT password FROM users WHERE id = ?", (g.user,)).fetchone()[0]
        try:
            tool.hasher.verify(password, request.form["current_password"])
        except argon2.exceptions.VerificationError:
            return tool.error("비밀번호가 일치하지 않습니다.")
        g.db.execute("UPDATE users SET password = ? WHERE id = ?", (tool.hasher.hash(request.form["new_password"]), g.user))
        return redirect(url_for("edit_user"))
    return render_template("change_password.html")
@app.route("/member/edit_user/withdraw", methods = ["GET", "POST"])
@tool.login_required(allow_non_accepted=True, allow_denied=True)
def withdraw():
    # TODO: 게시판 기능 구현 시 no_cooltime 조건에 "아무 활동이 없을 것" 추가
    no_cooltime = bool(g.db.execute("SELECT accepted != 1 OR (SELECT ?2 - CAST(value AS INTEGER) < 604800 FROM user_extras WHERE user_id = ?1 AND key = 'signup_time') FROM users WHERE id = ?1", (g.user, tool.get_utime())).fetchone()[0])
    if request.method == "POST":
        password = g.db.execute("SELECT password FROM users WHERE id = ?", (g.user,)).fetchone()[0]
        try:
            tool.hasher.verify(password, request.form["password"])
        except argon2.exceptions.VerificationError:
            return tool.error("비밀번호가 일치하지 않습니다.")
        if not no_cooltime:
            g.db.execute("INSERT INTO withdraw_resignup_block (user, expired) VALUES(?,?)", (
                hashlib.sha256(g.db.execute("SELECT type||real_name||CASE type WHEN 1 THEN grade||class_no||printf('%02d', student_no) ELSE graduate_entrance_year END FROM users WHERE id = ?", (g.user,)).fetchone()[0].encode("utf-8")).hexdigest(),
                tool.get_utime() + 2592000
            ))
        g.db.execute("DELETE FROM users WHERE id = ?", (g.user,))
        session.clear()
        return redirect(url_for("main"))
    return render_template("withdraw.html", no_cooltime = no_cooltime)
@app.route("/visits")
def visits():
    visits = g.db.execute("SELECT date, value FROM visits ORDER BY date").fetchall()
    dates = [date.fromordinal(x[0]).strftime("%Y-%m-%d") for x in visits]
    values = [x[1] for x in visits]
    return render_template("visits.html", dates = dates, values = values)