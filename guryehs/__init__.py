import os
from datetime import date

import requests
from flask import *

meal_day = date.min
meal = [(None, "(없음)"),(None, "(없음)"),(None, "(없음)")]

app = Flask(__name__)

@app.route("/")
def root():
    # 식사 가져오기
    global meal, meal_day
    today = date.today()
    if meal_day != today:
        meal_day = today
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
                    meal = [(None, "(없음)"),(None, "(없음)"),(None, "(없음)")]
                else:
                    raise Exception(f'{code}: {result["RESULT"]["MESSAGE"]}')
        except Exception as e:
            print("식사 가져오기 오류:", e)
            meal = [(None, "내부 오류가 발생했습니다.<br>관리자에게 문의해주세요."),
                    (None, "내부 오류가 발생했습니다.<br>관리자에게 문의해주세요."),
                    (None, "내부 오류가 발생했습니다.<br>관리자에게 문의해주세요.")]
    return render_template("main.html", meal = meal)