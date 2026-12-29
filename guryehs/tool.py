import calendar
import os
import sqlite3
from datetime import date, datetime, timedelta
import time
from typing import cast
from functools import wraps

from flask import request, current_app, render_template, redirect, url_for, abort
from flask import g as _g
from flask.ctx import _AppCtxGlobals
import requests
import argon2

neis_day = date.min
meal = [(None, "(없음)"), (None, "(없음)"), (None, "(없음)")]
timetables = ""
timetables_index = {
    "11": 0,
    "12": 1,
    "13": 2,
    "14": 3,
    "21": 4,
    "22": 5,
    "23": 6,
    "24": 7,
    "31": 8,
    "32": 9,
    "33": 10,
    "34": 11
}
timetables_start = [0, -1, -2, -3, -4, 2, 1]
timetables_end = [4, 3, 2, 1, 0, 6, 5]
schedules = ""
hasher = argon2.PasswordHasher(memory_cost=19456)
user_types = [None, "재학생", "졸업생", "전출생"]

class MyGlobals(_AppCtxGlobals):
    db: sqlite3.Connection
    user: int
g = cast(MyGlobals, _g)
def update_neis_api(ignore_cache=False):
    global neis_day, meal, timetables, schedules
    today = date.today()
    if ignore_cache or neis_day != today:
        neis_day = today
        # 식사 가져오기
        try:
            result = requests.get("https://open.neis.go.kr/hub/mealServiceDietInfo", params={"Key": os.getenv("NEIS_API_KEY"), "Type": "json",
            "ATPT_OFCDC_SC_CODE": os.getenv("ATPT_OFCDC_SC_CODE"), "SD_SCHUL_CODE": os.getenv("SD_SCHUL_CODE"), "MLSV_YMD": today.strftime("%Y%m%d")}).json()
            if "mealServiceDietInfo" in result: # INFO-200이나 오류일 경우 RESULT가 바로 나오니 구분 필요
                meal = [(None, "(없음)"),(None, "(없음)"),(None, "(없음)")]
                for i in result["mealServiceDietInfo"][1]["row"]:
                    code = int(i["MMEAL_SC_CODE"])
                    if 1 <= code <= 3:
                        meal[code-1] = (i["CAL_INFO"], i["DDISH_NM"])
            else:
                code = result["RESULT"]["CODE"]
                if code == "INFO-200":
                    meal = [(None, "(없음)"), (None, "(없음)"), (None, "(없음)")]
                else:
                    raise Exception(f'{code}: {result["RESULT"]["MESSAGE"]}')
        except Exception as e:
            print("식사 가져오기 오류:", e)
            meal = [(None, "내부 오류가 발생했습니다.<br>관리자에게 문의해주세요."),
                    (None, "내부 오류가 발생했습니다.<br>관리자에게 문의해주세요."),
                    (None, "내부 오류가 발생했습니다.<br>관리자에게 문의해주세요.")]
        # 시간표 가져오기
        tables = []
        for i in timetables_index:
            tables.append((i, [
                ["","","","",""],
                ["","","","",""],
                ["","","","",""],
                ["","","","",""],
                ["","","","",""],
                ["","","","",""],
                ["","","","",""]
            ]))
        error = False
        start = today + timedelta(timetables_start[today.weekday()])
        end = today + timedelta(timetables_end[today.weekday()])
        try:
            result = requests.get("https://open.neis.go.kr/hub/hisTimetable", params={"Key": os.getenv("NEIS_API_KEY"), "Type": "json",
            "pSize": "1000", "ATPT_OFCDC_SC_CODE": os.getenv("ATPT_OFCDC_SC_CODE"), "SD_SCHUL_CODE": os.getenv("SD_SCHUL_CODE"),
            "TI_FROM_YMD": start.strftime("%Y%m%d"), "TI_TO_YMD": end.strftime("%Y%m%d")}).json()
            if "hisTimetable" in result:
                for i in result["hisTimetable"][1]["row"]:
                    if i["GRADE"] and i["CLASS_NM"]: # 학년, 반이 공백이 아니면
                        cl = i["GRADE"][-1] + i["CLASS_NM"][-1]
                        if cl in timetables_index:
                            p = int(i["PERIO"])
                            if 1 <= p <= 7:
                                w = datetime.strptime(i["ALL_TI_YMD"], "%Y%m%d").weekday()
                                if w <= 4:
                                    tables[timetables_index[cl]][1][p-1][w] = i["ITRT_CNTNT"].replace("과학탐구실험", "과학탐구 실험")
                                    # 과학탐구실험이 띄어쓰기 없이 붙어 있어서 너무 넓어짐
            else:
                code = result["RESULT"]["CODE"]
                if code != "INFO-200":
                    raise Exception(f'{code}: {result["RESULT"]["MESSAGE"]}')
        except Exception as e:
            print("시간표 가져오기 오류:", e)
            error = True
        timetables = render_template("timetables.html", start = start.strftime("%Y-%m-%d"), end = end.strftime("%Y-%m-%d"),
                                     timetables = tables, error = error)
        # 학사일정 가져오기
        year = today.year
        month = today.month
        _, days = calendar.monthrange(year, month)
        schs = []
        schs2 = []
        for i in range(1, days+1):
            schs.append([i, date(year, month, i).weekday(), ""])
            schs2.append([])
        try:
            result = requests.get("https://open.neis.go.kr/hub/SchoolSchedule", params={"Key": os.getenv("NEIS_API_KEY"), "Type": "json",
            "ATPT_OFCDC_SC_CODE": os.getenv("ATPT_OFCDC_SC_CODE"), "SD_SCHUL_CODE": os.getenv("SD_SCHUL_CODE"),
            "AA_FROM_YMD": f"{year}{month:02d}01", "AA_TO_YMD": f"{year}{month:02d}{days:02d}"}).json()
            if "SchoolSchedule" in result:
                for i in result["SchoolSchedule"][1]["row"]:
                    event = i["EVENT_NM"]
                    grade = [i["ONE_GRADE_EVENT_YN"]=="Y",i["TW_GRADE_EVENT_YN"]=="Y",i["THREE_GRADE_EVENT_YN"]=="Y"]
                    if not all(grade):
                        event += f'({", ".join((str(x+1) for x in range(3) if grade[x]))}학년)'
                    schs2[int(i["AA_YMD"][-2:])-1].append(event)
                for i in range(len(schs2)):
                    schs[i][2] = ", ".join(schs2[i])
            else:
                code = result["RESULT"]["CODE"]
                if code != "INFO-200":
                    raise Exception(f'{code}: {result["RESULT"]["MESSAGE"]}')
        except Exception as e:
            print("학사일정 가져오기 오류:", e)
            schs[0][2] = "내부 오류가 발생했습니다. 관리자에게 문의해주세요."
        schedules = render_template("schedules.html", month = f"{year}년 {month}월", schedules = schs)
def error(message, code = 400, title = "오류"):
    return render_template("error.html", title = title, message = message), code
def is_null_or_whitespace(text):
    return text is None or text == "" or text.isspace()
def check_form_empty(key, whitespace=True):
    value = request.form.get(key)
    if whitespace:
        return is_null_or_whitespace(value)
    else:
        return value is None or value == ""
def connect():
    conn = sqlite3.connect(os.path.join(current_app.root_path, "data.db"))
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn
def get_user_extra(user: int, key: str, default: str | None = None):
    c = g.db.cursor()
    r = c.execute("SELECT value FROM user_extras WHERE user_id = ? AND key = ?", (user, key)).fetchone()
    if r is None:
        return default
    else:
        return r[0]
def get_user_extras(user: int, keys: list[str]):
    if not keys: return {}
    c = g.db.cursor()
    return dict(c.execute(f"SELECT key, value FROM user_extras WHERE user_id = ? AND key IN ({','.join('?' * len(keys))})", (user,) + tuple(keys)).fetchall())
def set_user_extra(user: int, key: str, value: str):
    c = g.db.cursor()
    c.execute("INSERT INTO user_extras (user_id, key, value) VALUES(?,?,?) ON CONFLICT(user_id, key) DO UPDATE SET value = excluded.value", (user, key, value))
def set_user_extras(user: int, items: list[tuple[str, str]] | dict[str, str]):
    if not items: return
    if isinstance(items, dict):
        items = items.items()
    c = g.db.cursor()
    c.executemany("INSERT INTO user_extras (user_id, key, value) VALUES(?,?,?) ON CONFLICT(user_id, key) DO UPDATE SET value = excluded.value",
              ((user, x[0], str(x[1])) for x in items))
def delete_user_extra(user: int, key: str):
    g.db.execute("DELETE FROM user_extras WHERE user_id = ? AND key = ?", (user, key))
def delete_user_extras(user: int, keys: list[str]):
    g.db.executemany("DELETE FROM user_extras WHERE user_id = ? AND key = ?", ((user, x) for x in keys))
def get_utime():
    return int(time.time())
def get_admin(user = None):
    if user is None: user = g.user
    if user is None: return 0
    return g.db.execute("SELECT admin FROM users WHERE id = ?", (user,)).fetchone()[0]
def login_required(allow_non_accepted=False, allow_denied=False):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if g.user is None:
                return redirect(url_for("login"))
            if not (allow_non_accepted and allow_denied):
                accepted = g.db.execute("SELECT accepted FROM users WHERE id = ?", (g.user,)).fetchone()[0]
                if not allow_non_accepted and accepted == 0:
                    return redirect(url_for("accept_status"))
                if not allow_denied and accepted == 2:
                    return redirect(url_for("accept_status"))
            return func(*args, **kwargs)
        return wrapper
    return decorator
def admin_required(level: int):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if g.user is None:
                return redirect(url_for("login"))
            if get_admin() < level:
                abort(403)
            return func(*args, **kwargs)
        return wrapper
    return decorator
def get_username(id = None):
    if id == None:
        id = g.user
    return g.db.execute("SELECT login_id FROM users WHERE id = ?", (id,)).fetchone()[0]
def get_agree(user: int, type: int) -> bool:
    f = g.db.execute("SELECT agree FROM user_agrees WHERE user_id = ? AND type = ?", (user, type)).fetchone()
    if f is None:
        return False
    return bool(f[0])
def set_agree(user: int, type: int, agree: bool):
    if agree == get_agree(user, type):
        return
    g.db.execute("INSERT INTO user_agrees (user_id, type, agree) VALUES(?,?,?) ON CONFLICT(user_id, type) DO UPDATE SET agree = excluded.agree", (user, type, int(agree)))
    g.db.execute("INSERT INTO user_agree_logs (user_id, type, agree, time) VALUES(?,?,?,?)", (user, type, int(agree), get_utime()))