var form = document.getElementById("main-form");
var id_check = false;
var month_days = [0, 31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
var id_result = document.getElementById("id-result");
form.addEventListener("submit", e => {
    if (document.querySelector('[data-phase="3"]').hidden) {
        e.preventDefault();
        return;
    }
    if (!form.verify_type.value) {
        alert("인증 방식을 선택하세요.");
        e.preventDefault();
        return;
    }
    if (form.verify_type.value === "2") {
        if (!form.verify_file.files || form.verify_file.files.length === 0) {
            alert("인증 서류를 선택하세요.");
            e.preventDefault();
            return;
        }
        if (!form.agree_give_privacy_verify.checked) {
            alert("비대면 인증 서류 수집 및 이용에 동의해주세요.");
            e.preventDefault();
            return;
        }
    }
})
form.addEventListener("click", e => {
    var t = e.target;
    var phase = t.parentElement;
    if (t.classList.contains("previous-phase")) {
        phase.hidden = true;
        document.querySelector(`[data-phase="${Number(phase.dataset.phase)-1}"]`).hidden = false;
    }
    else if (t.classList.contains("next-phase")) {
        if ("requiredAgree" in t.dataset) {
            for (const i of t.dataset.requiredAgree.split(" ")) {
                if (!form[i].checked) {
                    alert(`${form[i].dataset.agreeName}에 동의해주세요.`);
                    return;
                }
            }
        }
        if (phase.dataset.phase === "1") {
            document.getElementById("privacy_option").hidden = !form.agree_collect_privacy_option.checked;
        }
        else if (phase.dataset.phase === "2") {
            if (!form.user_type.value) {
                alert("회원 구분을 선택해주세요.");
                return;
            }
            if (!form.id.value) {
                alert("아이디를 입력해주세요.");
                return;
            }
            if (!id_check) {
                alert("아이디 중복 확인을 해주세요.")
                return;
            }
            if (!form.password.value) {
                alert("비밀번호를 입력해주세요.");
                return;
            }
            if (form.password_check.value != form.password.value) {
                alert("비밀번호 확인을 비밀번호와 동일하게 입력해주세요.");
                return;
            }
            if (!form.real_name.value) {
                alert("성명을 입력해주세요.")
                return;
            }
            switch (form.user_type.value) {
                case "1":
                    if (!form.grade.value || !form.class.value || !form.no.value) {
                        alert("현재 학번을 입력하세요.");
                        return;
                    }
                    break;
                case "2":
                    if (!form.graduate_year.value) {
                        alert("졸업 연도를 입력하세요.");
                        return;
                    }
                    break;
                case "3":
                    if (!form.entrance_year.value) {
                        alert("입학 연도를 입력하세요.");
                        return;
                    }
                    break;
            }
            if (Boolean(form.old_class_1.value) != Boolean(form.old_no_1.value)) {
                alert("1학년 반과 번호를 모두 입력하거나 비우세요.");
                return;
            }
            if (Boolean(form.old_class_2.value) != Boolean(form.old_no_2.value)) {
                alert("2학년 반과 번호를 모두 입력하거나 비우세요.");
                return;
            }
            if (Boolean(form.old_class_3.value) != Boolean(form.old_no_3.value)) {
                alert("3학년 반과 번호를 모두 입력하거나 비우세요.");
                return;
            }
            if (Boolean(form.birth_month.value) != Boolean(form.birth_day.value)) {
                alert("생년월일의 월과 일을 모두 입력하거나 비우세요.");
                return;
            }
        }
        phase.hidden = true;
        document.querySelector(`[data-phase="${Number(phase.dataset.phase)+1}"]`).hidden = false;
    }
    if (t.name === "user_type") {
        switch (t.value) {
            case "1":
                document.querySelectorAll(".only-type-1").forEach(e => e.hidden = false);
                document.querySelectorAll(".only-type-2").forEach(e => e.hidden = true);
                document.querySelectorAll(".only-type-3").forEach(e => e.hidden = true);
                document.getElementById("verify-1").disabled = false;
                break;
            case "2":
                document.querySelectorAll(".only-type-1").forEach(e => e.hidden = true);
                document.querySelectorAll(".only-type-2").forEach(e => e.hidden = false);
                document.querySelectorAll(".only-type-3").forEach(e => e.hidden = true);
                document.getElementById("verify-1").disabled = true;
                break;
            case "3":
                document.querySelectorAll(".only-type-1").forEach(e => e.hidden = true);
                document.querySelectorAll(".only-type-2").forEach(e => e.hidden = true);
                document.querySelectorAll(".only-type-3").forEach(e => e.hidden = false);
                document.getElementById("verify-1").disabled = true;
                break;
        }
    }
    else if (t.name === "verify_type") {
        switch (t.value) {
            case "1":
                document.getElementById("how-to-verify-1").hidden = false;
                document.getElementById("how-to-verify-2").hidden = true;
                break;
            case "2":
                document.getElementById("how-to-verify-1").hidden = true;
                document.getElementById("how-to-verify-2").hidden = false;
                break;
        }
    }
})
function setOldClassActivate(grade) {
    if (grade == 1) {
        form.old_class_1.value = "";
        form.old_class_1.disabled = true;
        form.old_no_1.value = "";
        form.old_no_1.disabled = true;
    }
    else {
        form.old_class_1.disabled = false;
        form.old_no_1.disabled = false;
    }
    if (grade <= 2) {
        form.old_class_2.value = "";
        form.old_class_2.disabled = true;
        form.old_no_2.value = "";
        form.old_no_2.disabled = true;
    }
    else {
        form.old_class_2.disabled = false;
        form.old_no_2.disabled = false;
    }
}
form.addEventListener("change", e => {
    var t = e.target;
    if (t.name === "agree_collect_privacy_option") {
        if (t.checked && !confirm("이 항목은 선택 동의로, 필수 동의가 아닙니다. 동의하시겠습니까?")) {
            t.checked = false;
        }
    }
    else if (t.name === "user_type") {
        if (t.value != "1") {
            form.old_class_1.disabled = false;
            form.old_class_2.disabled = false;
            form.old_class_3.disabled = false;
            form.old_no_1.disabled = false;
            form.old_no_2.disabled = false;
            form.old_no_3.disabled = false;
        }
        else {
            setOldClassActivate(Number(form.grade.value));
            form.old_class_3.value = "";
            form.old_class_3.disabled = true;
            form.old_no_3.value = "";
            form.old_no_3.disabled = true;
        }
    }
    else if (t.name === "grade") {
        setOldClassActivate(Number(t.value));
    }
})
form.addEventListener("input", e => {
    var t = e.target;
    if (t.name === "id") {
        id_check = false;
        id_result.hidden = true;
    }
})
form.duplicate_id_check.addEventListener("click", () => {
    fetch(`${window.URLS.check_duplicate_id}?${new URLSearchParams({id: form.id.value})}`)
    .then(r => r.text())
    .then(r => {
        id_result.hidden = false;
        switch (r) {
            case "0":
                id_check = true;
                id_result.textContent = "사용 가능한 아이디입니다."
                id_result.style.color = "green";
                break;
            case "1":
                id_result.textContent = "이미 사용중인 아이디입니다."
                id_result.style.color = "red";
                break;
            case "2":
                id_result.textContent = "아이디는 16자 이하의 한글, 영문, 숫자, 언더바(_)로 구성되어야 합니다."
                id_result.style.color = "red";
                break;
            default:
                break;
        }
    })
})