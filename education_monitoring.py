"""Independent, aggregate-only Education Council dashboard routes."""

import hmac
import json
import os
import re
import secrets
import time
import unicodedata
from collections import defaultdict
from datetime import date, datetime

from flask import Blueprint, abort, jsonify, redirect, render_template, request, session, url_for


EDUCATION_DEPARTMENT_CODES = {"SCSHS", "IZEST", "SCSSV", "JBS", "MES", "TCS", "BBA"}
EDUCATION_CARD_CODES = {"SCSHS", "IZEST", "SCSSV", "JBS", "MES", "BBA"}
NON_EDUCATION_CODES = {"SANTHA", "ADMIN", "KVK", "UDYAMITA", "UTKARSH"}
EXAM_LABELS = {
    "ghatak_1": ("घटक चाचणी 1", "ghatak"),
    "ghatak_2": ("घटक चाचणी 2", "ghatak"),
    "ghatak_3": ("घटक चाचणी 3", "ghatak"),
    "ghatak_4": ("घटक चाचणी 4", "ghatak"),
    "first": ("प्रथम सत्र", "first"),
    "second": ("द्वितीय सत्र", "second"),
}
FALLBACK_DEPARTMENT_NAMES = {
    "SCSHS": "श्री छत्रपती शिवाजी हायस्कूल व ज्युनिअर कॉलेज",
    "IZEST": "जुनिअर कॉलेज (iZest)",
    "SCSSV": "राजर्षी श्री छत्रपती शाहू सैनिक विद्यालय",
    "JBS": "श्री छत्रपती शिवाजी जुनियर बेसिक स्कूल",
    "MES": "मिलेनियम स्कूल",
    "TCS": "द कन्सेप्ट स्कूल",
    "BBA": "बीबीए कॉलेज",
}

_login_failures = defaultdict(list)
_LOGIN_LIMIT = 5
_LOGIN_WINDOW_SECONDS = 15 * 60


def normalize_dashboard_subject(raw_name):
    """Merge common spelling/case variants before evaluating a student's result."""
    display = unicodedata.normalize("NFKC", str(raw_name or "")).strip()
    folded = " ".join(display.casefold().split())
    folded = folded.replace("/ ", "/").replace(" /", "/")
    aliases = {
        "marathi": "marathi",
        "marthi": "marathi",
        "मराठी": "marathi",
        "english": "english",
        "इंग्रजी": "english",
        "इंग्लिश": "english",
        "hindi": "hindi",
        "हिंदी": "hindi",
        "math": "mathematics",
        "maths": "mathematics",
        "mathematics": "mathematics",
        "गणित": "mathematics",
        "science": "science",
        "sci": "science",
        "विज्ञान": "science",
        "history": "history",
        "इतिहास": "history",
        "history/geography": "history",
        "history geography": "history",
        "geography": "geography",
        "भूगोल": "geography",
        "sanskrit": "sanskrit",
        "sanskrut": "sanskrit",
        "संस्कृत": "sanskrit",
        "political science": "political_science",
        "politicalscience": "political_science",
        "political sci": "political_science",
        "राज्यशास्त्र": "political_science",
        "राज्य शास्त्र": "political_science",
        "इतिहास व राज्यशात्र": "history_political_science",
        "इतिहास व राज्यशास्त्र": "history_political_science",
        "इतिहास आणि राज्यशास्त्र": "history_political_science",
        "sociology": "sociology",
    }
    return aliases.get(folded, folded)


def classify_education_class(department_code, standard, division):
    """Return the SCSHS school/college/vocational split used by reports."""
    identity = f"{standard or ''} {division or ''}".upper().replace("-", "_")
    grade = int("".join(c for c in str(standard or "") if c.isdigit()) or 0)
    if "HSC_VOCATIONAL" in identity or "HSC VOCATIONAL" in identity or "VOCATIONAL" in identity:
        return "HSC Vocational"
    if department_code == "SCSHS":
        if "COLLEGE" in identity or grade in (11, 12):
            return "Junior College"
        if 5 <= grade <= 10:
            return "High School (5–10)"
    if "COLLEGE" in identity or grade in (11, 12):
        return "College"
    if 1 <= grade <= 10:
        return "School"
    return "Other"


def _school_data_entry_status(reporting_classes, total_classes):
    """Summarize whether any or all classes in a school have exam marks."""
    if reporting_classes <= 0:
        return "Data Entry Pending"
    if reporting_classes < total_classes:
        return "Partially Entered"
    return "Data Entered"


def _education_card_department_names(departments):
    """Use active institution-card names, plus the standalone iZest card."""
    names = {
        department.code: (
            _clean_name(department.marathi_name)
            or _clean_name(department.name)
            or FALLBACK_DEPARTMENT_NAMES.get(department.code, department.code)
        )
        for department in departments
        if department.is_active and department.code in EDUCATION_CARD_CODES
    }
    names["IZEST"] = FALLBACK_DEPARTMENT_NAMES["IZEST"]
    return {code: names[code] for code in sorted(names)}


def _norm_student_name(value):
    return " ".join(unicodedata.normalize("NFKC", str(value or "")).casefold().split())


def _filter_marks_for_roster_names(mark_rows, roster):
    """Keep only mark rows whose student name belongs to this roster (for multi-trade classes)."""
    roster_names = set()
    for student in roster or []:
        for key in ("_report_name", "english_name", "marathi_name", "name", "display_name"):
            norm = _norm_student_name(student.get(key))
            if norm:
                roster_names.add(norm)
    if not roster_names:
        return []
    return [
        row for row in mark_rows
        if _norm_student_name(getattr(row, "name", None)) in roster_names
    ]


def _education_result_row_identity(department_code, class_group, department_name):
    """Partition SCSHS HSC Vocational to its own row and SCSHS Junior College/Arts into iZest."""
    if department_code == "SCSHS" and class_group == "HSC Vocational":
        return "SCSHS_HSC_VOCATIONAL", "HSC Vocational"
    if department_code == "SCSHS" and class_group == "Junior College":
        return "IZEST", FALLBACK_DEPARTMENT_NAMES["IZEST"]
    return department_code, department_name


def _empty_education_result_row(key, code, name, group=""):
    return {
        "key": key,
        "code": code,
        "name": name,
        "group": group,
        "students": 0,
        "classes": 0,
        "classes_reporting": 0,
        "completion_pct": None,
        "passed": 0,
        "failed": 0,
        "present": 0,
        "absent": 0,
        "unentered": 0,
        "pass_pct": None,
        "data_entry_status": "Data Entry Pending",
        "skill_students": 0,
        "vocational_students": 0,
        "teacher_count": 0,
        "class_details": [],
        "teacher_details": [],
    }


def _month_bounds(month_value):
    year, month = (int(part) for part in month_value.split("-"))
    start = datetime(year, month, 1)
    if month == 12:
        end = datetime(year + 1, 1, 1)
    else:
        end = datetime(year, month + 1, 1)
    return start, end


def _academic_year_bounds(year_value):
    if not re.fullmatch(r"\d{4}-\d{2}", str(year_value or "")):
        raise ValueError("invalid_academic_year")
    start_year = int(year_value[:4])
    if int(year_value[5:]) != (start_year + 1) % 100:
        raise ValueError("invalid_academic_year")
    return datetime(start_year, 6, 1), datetime(start_year + 1, 6, 1)


def _preferred_dashboard_year(current_year, populated_years):
    valid_years = set()
    for value in populated_years:
        year = str(value or "").strip()
        try:
            _academic_year_bounds(year)
        except ValueError:
            continue
        valid_years.add(year)
    current_year = str(current_year)
    if current_year in valid_years:
        return current_year, None
    if valid_years:
        return max(valid_years), current_year
    return current_year, None


def _academic_year_for_date(value):
    if not value:
        return None
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, date):
        parsed = datetime.combine(value, datetime.min.time())
    else:
        text = str(value).strip()
        parsed = None
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%d/%m/%Y"):
            try:
                parsed = datetime.strptime(text[:10], fmt)
                break
            except ValueError:
                continue
        if parsed is None:
            return None
    start_year = parsed.year if parsed.month >= 6 else parsed.year - 1
    return f"{start_year}-{(start_year + 1) % 100:02d}"


def _month_options(selected_month, count=12):
    year, month = (int(part) for part in selected_month.split("-"))
    cursor = datetime(year, month, 1)
    result = []
    for _ in range(count):
        result.append({
            "value": cursor.strftime("%Y-%m"),
            "label": cursor.strftime("%b %Y"),
        })
        if cursor.month == 1:
            cursor = cursor.replace(year=cursor.year - 1, month=12)
        else:
            cursor = cursor.replace(month=cursor.month - 1)
    return result


def _is_absent_status(status):
    return str(status or "").strip().casefold() in {
        "absent", "a", "अनुपस्थित", "गैरहजर"
    }


def _grade_number(standard):
    return int("".join(c for c in str(standard or "") if c.isdigit()) or 0)


def _pass_percentage(passed, present):
    return round(passed * 100 / present, 2) if present else None


def _clean_name(value, fallback=""):
    return str(value or fallback).strip()


def register_education_monitoring_routes(
    app,
    *,
    models,
    helpers,
    fee_app=None,
    fee_db=None,
    fee_receipt_model=None,
    schedule_db=None,
):
    """Register the independent login, dashboard, API, and logout routes."""
    bp = Blueprint("education_monitoring", __name__)
    Department = models["Department"]
    StudentData = models["StudentData"]
    TeacherLogin = models["TeacherLogin"]
    GhatakMarks = models["GhatakMarks"]
    FirstTermMarks = models["FirstTermMarks"]
    SecondTermMarks = models["SecondTermMarks"]
    AkarikSankalitMarks = models["AkarikSankalitMarks"]
    Subject = models["Subject"]
    SkillStudent = models["SkillStudent"]
    SkillTrainer = models["SkillTrainer"]
    SkillClassRecord = models["SkillClassRecord"]
    UdyamitaStudent = models["UdyamitaStudent"]
    UdyamitaBatch = models["UdyamitaBatch"]
    Event = models["Event"]
    SocialMediaPost = models["SocialMediaPost"]
    EducationExamSchedule = models["EducationExamSchedule"]

    def csrf_token():
        token = session.get("education_monitoring_csrf")
        if not token:
            token = secrets.token_urlsafe(32)
            session["education_monitoring_csrf"] = token
        return token

    def valid_csrf():
        supplied = str(
            request.form.get("csrf_token")
            or request.headers.get("X-CSRF-Token")
            or (request.get_json(silent=True) or {}).get("csrf_token")
            or ""
        )
        expected = str(session.get("education_monitoring_csrf") or "")
        return bool(
            supplied and expected and
            hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8"))
        )

    def authorized():
        login_at = session.get("education_monitoring_login_at")
        if not session.get("education_monitoring_authenticated") or not login_at:
            return False
        if time.time() - float(login_at) > 8 * 60 * 60:
            session.pop("education_monitoring_authenticated", None)
            session.pop("education_monitoring_login_at", None)
            return False
        return True

    def too_many_attempts(ip_address):
        now = time.time()
        recent = [stamp for stamp in _login_failures[ip_address]
                  if now - stamp < _LOGIN_WINDOW_SECONDS]
        _login_failures[ip_address] = recent
        return len(recent) >= _LOGIN_LIMIT

    def record_failed_attempt(ip_address):
        now = time.time()
        recent = [stamp for stamp in _login_failures[ip_address]
                  if now - stamp < _LOGIN_WINDOW_SECONDS]
        recent.append(now)
        _login_failures[ip_address] = recent

    @bp.route("/education-monitoring/login", methods=["GET", "POST"])
    def education_monitoring_login():
        error_message = None
        if authorized():
            return redirect(url_for("education_monitoring.education_monitoring_dashboard"))
        if request.method == "POST":
            if not valid_csrf():
                abort(400, description="Login form expired. Refresh and try again.")
            ip_address = request.remote_addr or "unknown"
            expected_password = os.environ.get("EDUCATION_DASHBOARD_PASSWORD", "")
            username = str(request.form.get("username") or "")
            password = str(request.form.get("password") or "")
            if too_many_attempts(ip_address):
                error_message = "अनेक अयशस्वी प्रयत्न झाले. काही वेळाने पुन्हा प्रयत्न करा."
            elif not expected_password:
                error_message = "Education Dashboard password सुरक्षितरीत्या सेट केलेला नाही."
            elif (
                hmac.compare_digest(username.encode("utf-8"), b"education")
                and hmac.compare_digest(
                    password.encode("utf-8"), expected_password.encode("utf-8")
                )
            ):
                _login_failures.pop(ip_address, None)
                session["education_monitoring_authenticated"] = True
                session["education_monitoring_login_at"] = time.time()
                session["education_monitoring_csrf"] = secrets.token_urlsafe(32)
                response = redirect(url_for("education_monitoring.education_monitoring_dashboard"))
                response.headers["Cache-Control"] = "no-store, max-age=0"
                return response
            else:
                record_failed_attempt(ip_address)
                error_message = "Username किंवा password योग्य नाही."

        response = app.make_response(render_template(
            "education_monitoring/login.html",
            csrf_token=csrf_token(),
            error_message=error_message,
        ))
        response.headers["Cache-Control"] = "no-store, max-age=0"
        return response

    @bp.route("/education-monitoring")
    def education_monitoring_dashboard():
        if not authorized():
            return redirect(url_for("education_monitoring.education_monitoring_login"))
        current_year = str(helpers["cur_report_year"]())
        default_year = current_year
        fallback_from_year = None
        try:
            populated_years = [
                year for (year,) in StudentData.query.execution_options(
                    include_all_years=True
                ).with_entities(StudentData.academic_year).filter(
                    StudentData.department.in_(sorted(EDUCATION_DEPARTMENT_CODES)),
                    StudentData.is_active.is_(True),
                    StudentData.total_students > 0,
                ).distinct().all()
            ]
            default_year, fallback_from_year = _preferred_dashboard_year(
                current_year, populated_years
            )
        except Exception as exc:
            from flask import current_app
            current_app.logger.warning(
                "Education dashboard default year unavailable: %s",
                type(exc).__name__,
            )
        response = app.make_response(render_template(
            "education_monitoring/dashboard.html",
            csrf_token=csrf_token(),
            default_year=default_year,
            fallback_from_year=fallback_from_year,
            default_month=datetime.now().strftime("%Y-%m"),
        ))
        response.headers["Cache-Control"] = "no-store, max-age=0"
        return response

    @bp.route("/education-monitoring/logout", methods=["POST"])
    def education_monitoring_logout():
        if not valid_csrf():
            abort(400, description="Logout form expired. Refresh and try again.")
        session.pop("education_monitoring_authenticated", None)
        session.pop("education_monitoring_login_at", None)
        session.pop("education_monitoring_csrf", None)
        return redirect(url_for("education_monitoring.education_monitoring_login"))

    def _schedule_payload(record, department_names):
        return {
            "id": record.id,
            "department_code": record.department_code,
            "department_name": department_names.get(
                record.department_code, FALLBACK_DEPARTMENT_NAMES.get(
                    record.department_code, record.department_code
                )
            ),
            "academic_year": record.academic_year,
            "exam_name": record.exam_name,
            "exam_type": record.exam_type,
            "standard": record.standard,
            "subject": record.subject,
            "exam_date": record.exam_date.isoformat() if record.exam_date else "",
            "start_time": record.start_time,
            "max_marks": record.max_marks,
            "venue": record.venue,
            "notes": record.notes or "",
        }

    def _validate_schedule_input(data):
        data = data if isinstance(data, dict) else {}
        department_code = str(data.get("department_code") or "").strip().upper()
        academic_year = str(data.get("academic_year") or "").strip()
        exam_name = str(data.get("exam_name") or "").strip()
        exam_type = str(data.get("exam_type") or "other").strip()
        standard = str(data.get("standard") or "").strip()
        subject = str(data.get("subject") or "").strip()
        exam_date_text = str(data.get("exam_date") or "").strip()
        start_time = str(data.get("start_time") or "").strip()
        venue = str(data.get("venue") or "").strip()
        notes = str(data.get("notes") or "").strip()
        if department_code not in EDUCATION_DEPARTMENT_CODES:
            return None, "वैध शैक्षणिक विभाग निवडा."
        try:
            _academic_year_bounds(academic_year)
        except ValueError:
            return None, "वैध शैक्षणिक वर्ष निवडा."
        try:
            exam_date = date.fromisoformat(exam_date_text)
        except ValueError:
            return None, "परीक्षेची वैध तारीख भरा."
        if not exam_name or len(exam_name) > 200:
            return None, "परीक्षेचे नाव आवश्यक आहे (कमाल 200 अक्षरे)."
        if exam_type not in {"ghatak", "first", "second", "other"}:
            return None, "परीक्षेचा प्रकार वैध नाही."
        if len(standard) > 30 or len(subject) > 100 or len(start_time) > 20:
            return None, "वर्ग, विषय किंवा वेळेची माहिती खूप मोठी आहे."
        max_marks = data.get("max_marks")
        if max_marks in (None, ""):
            max_marks = None
        else:
            try:
                max_marks = int(max_marks)
            except (TypeError, ValueError):
                return None, "कमाल गुण पूर्णांकात द्या."
            if not 0 <= max_marks <= 1000:
                return None, "कमाल गुण 0 ते 1000 दरम्यान द्या."
        return {
            "department_code": department_code,
            "academic_year": academic_year,
            "exam_name": exam_name,
            "exam_type": exam_type,
            "standard": standard,
            "subject": subject,
            "exam_date": exam_date,
            "start_time": start_time,
            "max_marks": max_marks,
            "venue": venue[:200],
            "notes": notes,
        }, None

    @bp.route("/api/education-monitoring/exam-schedule", methods=["POST"])
    @bp.route("/api/education-monitoring/exam-schedule/<int:schedule_id>", methods=["PUT", "DELETE"])
    def education_exam_schedule(schedule_id=None):
        if not authorized():
            return jsonify({"error": "authentication_required"}), 401
        if not valid_csrf():
            return jsonify({"error": "invalid_csrf"}), 400
        payload = None
        if request.method != "DELETE":
            payload, error = _validate_schedule_input(request.get_json(silent=True))
            if error:
                return jsonify({"error": error}), 400
        if schedule_db is None:
            return jsonify({"error": "schedule_store_unavailable"}), 503
        record = None
        if schedule_id is not None:
            record = EducationExamSchedule.query.get(schedule_id)
            if not record or not record.is_active:
                return jsonify({"error": "schedule_not_found"}), 404
        if request.method == "DELETE":
            record.is_active = False
            try:
                schedule_db.session.commit()
            except Exception:
                schedule_db.session.rollback()
                return jsonify({"error": "schedule_save_failed"}), 500
            return jsonify({"success": True})
        if record is None:
            record = EducationExamSchedule(is_active=True)
            schedule_db.session.add(record)
        for key, value in payload.items():
            setattr(record, key, value)
        try:
            schedule_db.session.commit()
        except Exception:
            schedule_db.session.rollback()
            return jsonify({"error": "schedule_save_failed"}), 500
        return jsonify({"success": True, "id": record.id})

    @bp.route(
        "/api/education-monitoring/vocational-batches/<int:batch_id>/scope",
        methods=["PATCH"],
    )
    def education_vocational_batch_scope(batch_id):
        if not authorized():
            return jsonify({"error": "authentication_required"}), 401
        if not valid_csrf():
            return jsonify({"error": "invalid_csrf"}), 400
        if schedule_db is None:
            return jsonify({"error": "schedule_store_unavailable"}), 503
        batch = UdyamitaBatch.query.get(batch_id)
        if not batch:
            return jsonify({"error": "batch_not_found"}), 404
        data = request.get_json(silent=True) or {}
        department_code = str(data.get("department_code") or "").strip().upper()
        academic_year = str(data.get("academic_year") or "").strip()
        if department_code not in EDUCATION_DEPARTMENT_CODES:
            return jsonify({"error": "वैध शैक्षणिक विभाग निवडा."}), 400
        try:
            _academic_year_bounds(academic_year)
        except ValueError:
            return jsonify({"error": "वैध शैक्षणिक वर्ष निवडा."}), 400
        batch.department_code = department_code
        batch.academic_year = academic_year
        try:
            schedule_db.session.commit()
        except Exception:
            schedule_db.session.rollback()
            return jsonify({"error": "batch_scope_save_failed"}), 500
        return jsonify({"success": True})

    def _source_warning(warnings, label, exc):
        warnings.append(f"{label} सध्या उपलब्ध नाही. (डेटाबेस स्रोत: {type(exc).__name__})")

    def _fee_summary(month_start, month_end, warnings):
        scope_note = (
            "फीच्या नोंदींमध्ये शाळा/विभागाची खात्रीशीर जोडणी नाही; ही रक्कम "
            "संपूर्ण संस्थेची आहे, विभागनिहाय नाही. विभागनिहाय लक्ष्य/बाकी रक्कम स्रोतामध्ये उपलब्ध नाही."
        )
        if not (fee_app and fee_db and fee_receipt_model):
            return {
                "available": False, "amount": None, "receipt_count": None,
                "scope_note": "फी स्रोत उपलब्ध नाही.",
                "target": None, "pending": None,
            }
        try:
            from sqlalchemy import func
            with fee_app.app_context():
                amount, receipt_count = fee_db.session.query(
                    func.coalesce(func.sum(fee_receipt_model.total_amount), 0),
                    func.count(fee_receipt_model.id),
                ).filter(
                    fee_receipt_model.payment_date >= month_start,
                    fee_receipt_model.payment_date < month_end,
                ).one()
            return {
                "available": True,
                "amount": round(float(amount or 0), 2),
                "receipt_count": int(receipt_count or 0),
                "scope_note": scope_note,
                "target": None,
                "pending": None,
            }
        except Exception as exc:
            try:
                fee_db.session.rollback()
            except Exception:
                pass
            _source_warning(warnings, "फी संकलन", exc)
            return {
                "available": False, "amount": None, "receipt_count": None,
                "scope_note": "फीची नोंद वाचता आली नाही.",
                "target": None, "pending": None,
            }

    def _row_has_recorded_entry(row):
        from report_summary_utils import subject_attempt
        if isinstance(row, AkarikSankalitMarks):
            value = (
                row.sankalit_total2
                if row.sankalit_total2 is not None
                else (row.akarik_total or 0) + (row.sankalit_total1 or 0)
            )
        else:
            value = getattr(row, "marks", None)
        status = (getattr(row, "status", "") or "").strip().lower()
        if _is_absent_status(status):
            return True
        state, _ = subject_attempt([{"value": value}])
        return state in ("present", "absent")

    def _exam_rows(department_code, year, exam_key, subjects_by_class=None):
        _, exam_type = EXAM_LABELS[exam_key]
        if exam_type == "ghatak":
            return GhatakMarks.query.execution_options(
                include_all_years=True
            ).filter_by(
                department=department_code,
                academic_year=year,
                test_no=f"चाचणी {exam_key[-1]}",
            ).all()
        mark_model = FirstTermMarks if exam_type == "first" else SecondTermMarks
        term_rows = mark_model.query.execution_options(
            include_all_years=True
        ).filter_by(department=department_code, academic_year=year).all()
        akarik_rows = AkarikSankalitMarks.query.execution_options(
            include_all_years=True
        ).filter_by(
            department=department_code,
            academic_year=year,
            term=exam_type,
        ).all()
        exam_by_class = defaultdict(list)
        for row in term_rows:
            exam_by_class[(row.standard, row.division)].append(row)
        akarik_by_class = defaultdict(list)
        for row in akarik_rows:
            akarik_by_class[(row.standard, row.division)].append(row)
        term_exam_types = (
            {"प्रथम सत्र", "प्रथम सत्र परीक्षा"} if exam_type == "first"
            else {"द्वितीय सत्र", "द्वितीय सत्र परीक्षा"}
        )
        term_akarik_type = (
            "अकारिक व संकलित - प्रथम सत्र" if exam_type == "first"
            else "अकारिक व संकलित - द्वितीय सत्र"
        )
        selected_rows = []
        for cls_key in set(exam_by_class) | set(akarik_by_class):
            e_rows = exam_by_class.get(cls_key, [])
            a_rows = akarik_by_class.get(cls_key, [])
            e_rec = sum(1 for r in e_rows if _row_has_recorded_entry(r))
            a_rec = sum(1 for r in a_rows if _row_has_recorded_entry(r))
            if e_rec and not a_rec:
                selected_rows.extend(e_rows)
            elif a_rec and not e_rec:
                selected_rows.extend(a_rows)
            elif e_rec and a_rec:
                cls_subjs = (subjects_by_class or {}).get(
                    (department_code, cls_key[0], cls_key[1]), []
                )
                has_exam_cfg = any(
                    str(getattr(s, "exam_type", "") or "").strip() in term_exam_types
                    for s in cls_subjs
                )
                has_akarik_cfg = any(
                    str(getattr(s, "exam_type", "") or "").strip() == term_akarik_type
                    for s in cls_subjs
                )
                if has_exam_cfg and not has_akarik_cfg:
                    selected_rows.extend(e_rows)
                elif has_akarik_cfg and not has_exam_cfg:
                    selected_rows.extend(a_rows)
                elif e_rec >= a_rec:
                    selected_rows.extend(e_rows)
                else:
                    selected_rows.extend(a_rows)
            elif a_rows and not e_rows:
                selected_rows.extend(a_rows)
            else:
                selected_rows.extend(e_rows)
        return selected_rows

    def _build_class_metrics(
        department_code, year, exam_key, class_key, candidates,
        assignments, teacher_names, warnings,
    ):
        from report_summary_utils import choose_roster

        standard, division = class_key
        try:
            roster_record = choose_roster(candidates, assignments)
        except (TypeError, ValueError):
            warnings.append(
                f"{department_code} — {standard} {division}: चालू वर्गशिक्षकाची "
                "एकच विद्यार्थी यादी निश्चित नसल्याने वर्गगणना वगळली."
            )
            return None

        try:
            raw_roster = json.loads(roster_record.student_json_data or "[]")
            roster = helpers["_canonical_report_roster"](raw_roster, department_code)
        except (TypeError, ValueError, json.JSONDecodeError):
            warnings.append(
                f"{department_code} — {standard} {division}: विद्यार्थी यादी वाचता आली नाही."
            )
            return None

        classes = {
            "standard": standard,
            "division": division,
            "students": roster,
            "mark_rows": [],
            "marks": defaultdict(lambda: defaultdict(list)),
            "roster_record": roster_record,
        }
        return classes

    def _score_class(department_code, year, exam_key, group, mark_rows, teacher_names):
        from report_summary_utils import (
            combine_term_subject_marks, subject_attempt, overall_attempt,
            report_subject_maximum,
        )

        standard = group["standard"]
        division = group["division"]
        _, exam_type = EXAM_LABELS[exam_key]
        grade_num = _grade_number(standard)
        is_college = (
            "COLLEGE" in f"{standard or ''} {division or ''}".upper()
            or grade_num in (11, 12)
        )
        uses_akarik = any(isinstance(r, AkarikSankalitMarks) for r in mark_rows)
        resolved_rows, resolved_info = helpers["_resolve_marks_entries_to_roster"](
            mark_rows, group["students"]
        )
        for row in resolved_rows:
            info = resolved_info.get(str(row.roll_no), {})
            roster_key = info.get("roster_key")
            if not roster_key:
                continue
            if isinstance(row, AkarikSankalitMarks):
                value = (
                    row.sankalit_total2
                    if row.sankalit_total2 is not None
                    else (row.akarik_total or 0) + (row.sankalit_total1 or 0)
                )
            else:
                value = row.marks
            status = (getattr(row, "status", "") or "").strip().lower()
            if _is_absent_status(status):
                value = -1
            group["marks"][roster_key][row.subject].append({
                "value": value,
                "status": status,
            })

        all_class_subjects = Subject.query.execution_options(
            include_all_years=True
        ).filter_by(
            standard=standard,
            division=division,
            department=department_code,
            academic_year=year,
            is_active=True,
        ).all()
        if exam_type == "ghatak":
            exact_ghatak = f"घटक चाचणी {exam_key[-1]}"
            exact_matches = [
                s for s in all_class_subjects
                if str(getattr(s, "exam_type", "") or "").strip() == exact_ghatak
            ]
            generic_matches = [
                s for s in all_class_subjects
                if str(getattr(s, "exam_type", "") or "").strip() in {"घटक चाचणी", ""}
            ]
            configured_subjects = exact_matches or generic_matches
        elif exam_type in ("first", "second"):
            term_exam_types = (
                {"प्रथम सत्र", "प्रथम सत्र परीक्षा"} if exam_type == "first"
                else {"द्वितीय सत्र", "द्वितीय सत्र परीक्षा"}
            )
            term_akarik_type = (
                "अकारिक व संकलित - प्रथम सत्र" if exam_type == "first"
                else "अकारिक व संकलित - द्वितीय सत्र"
            )
            exam_subjs = [
                s for s in all_class_subjects
                if str(getattr(s, "exam_type", "") or "").strip() in term_exam_types
            ]
            akarik_subjs = [
                s for s in all_class_subjects
                if str(getattr(s, "exam_type", "") or "").strip() == term_akarik_type
            ]
            untyped_subjs = [
                s for s in all_class_subjects
                if not str(getattr(s, "exam_type", "") or "").strip()
            ]
            if uses_akarik and akarik_subjs:
                configured_subjects = akarik_subjs
            elif not uses_akarik and exam_subjs:
                configured_subjects = exam_subjs
            else:
                configured_subjects = exam_subjs or akarik_subjs or untyped_subjs
        else:
            configured_subjects = all_class_subjects

        default_max = 20 if exam_type == "ghatak" else (50 if is_college else 100)
        configured_subject_keys = set()
        max_by_subject = {}
        report_group = classify_education_class(
            department_code, standard, division
        )
        configured_names = [subject.name for subject in configured_subjects]
        for subject in configured_subjects:
            skey = normalize_dashboard_subject(subject.name)
            smax = report_subject_maximum(
                exam_type, getattr(subject, "max_marks", None), default_max
            )
            max_by_subject[skey] = max(max_by_subject.get(skey, 0), smax or 0)
        if exam_type in ("first", "second") and configured_names:
            configured_combined = combine_term_subject_marks(
                {name: [] for name in configured_names},
                standard=standard,
                division=division,
                department=department_code,
            )
            configured_names = list(configured_combined.keys())
        for subject_name in configured_names:
            key = normalize_dashboard_subject(subject_name)
            if (
                department_code == "SCSHS"
                and report_group == "High School (5–10)"
                and key in {
                    "political_science", "history_political_science", "sociology"
                }
            ):
                continue
            configured_subject_keys.add(key)

        college_only_subjects = {
            "political_science", "history_political_science", "sociology"
        }
        totals = {
            "students": len(group["students"]),
            "marked_students": 0,
            "present": 0,
            "absent": 0,
            "unentered": 0,
            "passed": 0,
            "failed": 0,
        }
        subject_totals = defaultdict(lambda: {
            "present": 0, "absent": 0, "passed": 0, "failed": 0,
        })
        for student in group["students"]:
            roster_key = (
                f"{student.get('roll_no', '')}::"
                f"{student.get('_storage_index', '')}"
            )
            raw_marks = group["marks"].get(roster_key, {})
            if exam_type in ("first", "second"):
                effective_marks = combine_term_subject_marks(
                    raw_marks,
                    standard=standard,
                    division=division,
                    department=department_code,
                )
            else:
                effective_marks = raw_marks
            by_subject = defaultdict(list)
            for raw_name, attempts in effective_marks.items():
                subject_key = normalize_dashboard_subject(raw_name)
                if (
                    department_code == "SCSHS"
                    and report_group == "High School (5–10)"
                    and subject_key in college_only_subjects
                ):
                    continue
                by_subject[subject_key].extend(attempts)
            for subject_key in configured_subject_keys:
                by_subject.setdefault(subject_key, [])

            student_attempts = []
            for subject_key, values in by_subject.items():
                state, value = subject_attempt(values)
                subj_max = max_by_subject.get(subject_key) or default_max
                threshold = subj_max * 0.35
                student_attempts.append({
                    "state": state,
                    "value": value,
                    "threshold": threshold,
                })
                subject_total = subject_totals[subject_key]
                if state == "absent":
                    subject_total["absent"] += 1
                elif state == "present":
                    subject_total["present"] += 1
                    subject_total["passed" if value >= threshold else "failed"] += 1
            outcome = overall_attempt(student_attempts)
            if outcome != "unentered":
                totals["marked_students"] += 1
            if outcome in ("passed", "failed"):
                totals["present"] += 1
                totals[outcome] += 1
            elif outcome == "absent":
                totals["absent"] += 1
            else:
                totals["unentered"] += 1

        record = group["roster_record"]
        teacher_name = teacher_names.get(record.teacher_username)
        subject_details = []
        for subject_key, subject in subject_totals.items():
            subject_details.append({
                "subject": subject_key.replace("_", " ").title(),
                "students": totals["students"],
                "present": subject["present"],
                "absent": subject["absent"],
                "unentered": max(
                    0, totals["students"] - subject["present"] - subject["absent"]
                ),
                "passed": subject["passed"],
                "failed": subject["failed"],
                "pass_pct": _pass_percentage(subject["passed"], subject["present"]),
            })
        subject_details.sort(key=lambda item: item["subject"].casefold())
        return {
            "class_name": str(record.class_name or f"{standard} {division}"),
            "group": report_group,
            "teacher_name": teacher_name,
            "teacher_key": record.teacher_username if teacher_name else None,
            "students": totals["students"],
            "marked_students": totals["marked_students"],
            "present": totals["present"],
            "absent": totals["absent"],
            "unentered": totals["unentered"],
            "passed": totals["passed"],
            "failed": totals["failed"],
            "pass_pct": _pass_percentage(totals["passed"], totals["present"]),
            "subject_details": subject_details,
        }

    def _build_department_rows(year, exam_key, department_names, warnings):
        code_list = sorted(department_names)
        if not code_list:
            return []

        roster_rows = StudentData.query.execution_options(
            include_all_years=True
        ).filter(
            StudentData.department.in_(code_list),
            StudentData.academic_year == year,
            StudentData.is_active.is_(True),
        ).order_by(StudentData.standard, StudentData.division).all()
        roster_candidates = defaultdict(list)
        for row in roster_rows:
            roster_candidates[(row.department, row.standard, row.division)].append(row)

        teacher_rows = TeacherLogin.query.filter(
            TeacherLogin.department.in_(code_list),
            TeacherLogin.is_active.is_(True),
        ).all()
        assignments = {
            (teacher.username, teacher.class_assigned) for teacher in teacher_rows
        }
        teacher_names = {
            teacher.username: teacher.name for teacher in teacher_rows
        }

        rows_by_department = {}
        for code in code_list:
            rows_by_department[code] = _empty_education_result_row(
                code, code, department_names[code]
            )
        if "SCSHS" in rows_by_department:
            rows_by_department["SCSHS_HSC_VOCATIONAL"] = _empty_education_result_row(
                "SCSHS_HSC_VOCATIONAL", "SCSHS", "HSC Vocational", "HSC Vocational"
            )

        all_subjects = Subject.query.execution_options(
            include_all_years=True
        ).filter(
            Subject.department.in_(code_list),
            Subject.academic_year == year,
            Subject.is_active.is_(True),
        ).all()
        subjects_by_class = defaultdict(list)
        for subj in all_subjects:
            subjects_by_class[(subj.department, subj.standard, subj.division)].append(subj)

        mark_rows_by_department = {}
        for code in code_list:
            mark_rows_by_department[code] = _exam_rows(
                code, year, exam_key, subjects_by_class=subjects_by_class
            )

        class_marks = defaultdict(list)
        for row in (row for dept_rows in mark_rows_by_department.values() for row in dept_rows):
            class_marks[(row.department, row.standard, row.division)].append(row)

        unmatched_classes = set(class_marks) - set(roster_candidates)
        if unmatched_classes:
            warnings.append(
                f"{len(unmatched_classes)} वर्गांच्या गुणनोंदींना या शैक्षणिक वर्षाची "
                "निश्चित विद्यार्थी यादी मिळाली नाही; त्या गणनेत घेतलेल्या नाहीत."
            )

        for (code, standard, division), candidates in roster_candidates.items():
            raw_class_marks = class_marks.get((code, standard, division), [])
            is_vocational = (
                classify_education_class(code, standard, division) == "HSC Vocational"
            )
            trade_batches = None
            if is_vocational:
                by_teacher = defaultdict(list)
                for cand in candidates:
                    if (cand.teacher_username, cand.class_name) in assignments:
                        by_teacher[cand.teacher_username].append(cand)
                if len(by_teacher) > 1:
                    trade_batches = list(by_teacher.values())

            batch_list = trade_batches if trade_batches is not None else [candidates]
            for batch in batch_list:
                group = _build_class_metrics(
                    code, year, exam_key, (standard, division), batch,
                    assignments, teacher_names, warnings,
                )
                if group is None:
                    continue
                scoped_marks = (
                    _filter_marks_for_roster_names(raw_class_marks, group["students"])
                    if trade_batches is not None
                    else raw_class_marks
                )
                detail = _score_class(
                    code, year, exam_key, group,
                    scoped_marks,
                    teacher_names,
                )
                unit_key, unit_name = _education_result_row_identity(
                    code, detail["group"], department_names[code]
                )
                if unit_key not in rows_by_department:
                    rows_by_department[unit_key] = _empty_education_result_row(
                        unit_key,
                        code,
                        unit_name,
                        "HSC Vocational"
                        if unit_key == "SCSHS_HSC_VOCATIONAL" else "",
                    )
                row = rows_by_department[unit_key]
                row["class_details"].append(detail)
                row["classes"] += 1
                row["students"] += detail["students"]
                row["classes_reporting"] += int(detail["marked_students"] > 0)
                for metric in ("present", "absent", "unentered", "passed", "failed"):
                    row[metric] += detail[metric]

        for row in rows_by_department.values():
            row["unentered"] = max(
                0, row["students"] - row["present"] - row["absent"]
            )
            if row["classes"]:
                row["completion_pct"] = round(
                    row["classes_reporting"] * 100 / row["classes"], 2
                )
            row["pass_pct"] = _pass_percentage(row["passed"], row["present"])
            row["data_entry_status"] = _school_data_entry_status(
                row["classes_reporting"], row["classes"]
            )
            row["teacher_count"] = len({
                detail["teacher_key"] for detail in row["class_details"]
                if detail.get("teacher_key")
            })
            teachers = {}
            for detail in row["class_details"]:
                teacher_key = detail.get("teacher_key")
                if not teacher_key:
                    continue
                teacher = teachers.setdefault(teacher_key, {
                    "name": detail["teacher_name"],
                    "class_names": [],
                    "classes": 0, "students": 0, "present": 0,
                    "passed": 0, "failed": 0, "unentered": 0,
                })
                class_label = str(detail.get("class_name") or "").strip()
                if class_label and class_label not in teacher["class_names"]:
                    teacher["class_names"].append(class_label)
                teacher["classes"] += 1
                for metric in ("students", "present", "passed", "failed", "unentered"):
                    teacher[metric] += detail[metric]
            row["teacher_details"] = sorted(
                [{
                    **{k: v for k, v in teacher.items() if k != "class_names"},
                    "class_name": ", ".join(sorted(
                        teacher["class_names"],
                        key=lambda label: (
                            int("".join(c for c in label if c.isdigit()) or 0),
                            label.casefold(),
                        ),
                    )),
                    "pass_pct": _pass_percentage(teacher["passed"], teacher["present"]),
                } for teacher in teachers.values()],
                key=lambda item: (
                    item["pass_pct"] is None,
                    -(item["pass_pct"] if item["pass_pct"] is not None else 0),
                    item["name"].casefold(),
                ),
            )
            for detail in row["class_details"]:
                detail.pop("teacher_key", None)
            row["class_details"].sort(key=lambda item: (
                int("".join(c for c in item["class_name"] if c.isdigit()) or 0),
                item["class_name"].casefold(),
            ))
        department_order = {code: index for index, code in enumerate(code_list)}
        return sorted(
            rows_by_department.values(),
            key=lambda row: (
                department_order.get(row["code"], len(department_order)),
                1 if row["key"] == "SCSHS_HSC_VOCATIONAL" else 0,
                row["name"].casefold(),
            ),
        )

    def _education_units(year, warnings):
        return _education_card_department_names(Department.query.all())

    def _program_department_from_name(value, department_names):
        normalized = " ".join(str(value or "").casefold().split())
        if not normalized:
            return None
        for code, name in department_names.items():
            if normalized in {
                code.casefold(),
                " ".join(str(name or "").casefold().split()),
            }:
                return code
        return None

    def _program_summaries(year, department_names, warnings):
        start, end = _academic_year_bounds(year)
        codes = sorted(department_names)
        program_rows = {}

        def ensure_row(code, category, name):
            key = (code, category)
            if key not in program_rows:
                program_rows[key] = {
                    "department_code": code,
                    "department_name": department_names.get(
                        code, "विभाग जोडलेला नाही"
                    ),
                    "name": name,
                    "student_count": 0,
                    "activity_count": 0,
                    "category": category,
                    "details": [],
                }
            return program_rows[key]

        # कौशल्य नोंदणीचा वर्षनिर्धार नोंदणीच्या created_at तारखेवर होतो;
        # अभ्यासक्रमाच्या कृतींचा वर्षनिर्धार record_date वर होतो.
        skill_counts = defaultdict(int)
        skill_groups = defaultdict(lambda: {"students": 0, "activities": 0})
        try:
            if codes:
                skill_students = SkillStudent.query.filter(
                    SkillStudent.department.in_(codes),
                    SkillStudent.created_at >= start,
                    SkillStudent.created_at < end,
                ).all()
                for student in skill_students:
                    code = student.department
                    label = " · ".join(
                        part for part in (
                            str(student.student_class or "").strip(),
                            str(student.division or "").strip(),
                            str(student.skill or "").strip(),
                        ) if part
                    ) or "कौशल्य नोंद"
                    skill_counts[code] += 1
                    skill_groups[(code, label)]["students"] += 1

                records = SkillClassRecord.query.filter(
                    SkillClassRecord.department.in_(codes),
                    SkillClassRecord.record_date >= start.strftime("%Y-%m-%d"),
                    SkillClassRecord.record_date < end.strftime("%Y-%m-%d"),
                ).all()
                for record in records:
                    code = record.department
                    label = str(record.skill or "कौशल्य उपक्रम").strip()
                    skill_groups[(code, label)]["activities"] += 1

            for code in codes:
                row = ensure_row(code, "कौशल्य विकास", "कौशल्य विकास")
                row["student_count"] = skill_counts[code]
                row["activity_count"] = sum(
                    values["activities"]
                    for (group_code, _), values in skill_groups.items()
                    if group_code == code
                )
                row["details"] = [{
                    "label": label,
                    "student_count": values["students"],
                    "activity_count": values["activities"],
                } for (group_code, label), values in sorted(skill_groups.items())
                    if group_code == code]
                row["scope_note"] = (
                    "विद्यार्थी नोंदणी शैक्षणिक वर्षासाठी created_at तारखेवर, "
                    "कृती record_date वर विभागली आहे."
                )
        except Exception as exc:
            from flask import current_app
            current_app.logger.warning(
                "Education skill summary unavailable: %s", type(exc).__name__
            )
            try:
                Department.query.session.rollback()
            except Exception:
                pass
            warnings.append("कौशल्य विकास नोंदी सध्या उपलब्ध नाहीत.")

        # Vocational विद्यार्थी नावे/संपर्क माहिती न वाचता फक्त बॅचनिहाय count.
        try:
            from sqlalchemy import func
            student_counts = dict(
                UdyamitaStudent.query.with_entities(
                    UdyamitaStudent.batch, func.count(UdyamitaStudent.id)
                ).group_by(UdyamitaStudent.batch).all()
            )
            batches = UdyamitaBatch.query.all()
            for batch in batches:
                batch_year = (
                    str(getattr(batch, "academic_year", "") or "").strip()
                    or _academic_year_for_date(batch.start_date)
                    or _academic_year_for_date(batch.created_at)
                )
                if batch_year != year:
                    continue
                code = (
                    getattr(batch, "department_code", None)
                    or _program_department_from_name(
                        batch.department_name, department_names
                    )
                    or "__unassigned__"
                )
                if code != "__unassigned__" and code not in department_names:
                    code = "__unassigned__"
                stored_batch_label = f"{batch.serial_no or ''} - {batch.training_name or ''}"
                batch_label = stored_batch_label.strip(" -")
                enrolled = int(student_counts.get(stored_batch_label, 0))
                row = ensure_row(
                    code, "व्यावसायिक प्रशिक्षण",
                    "उद्यमिता / व्यावसायिक प्रशिक्षण",
                )
                row["student_count"] += enrolled
                row["activity_count"] += 1
                row["details"].append({
                    "id": batch.id if code == "__unassigned__" else None,
                    "label": batch_label or "नोंदवलेली बॅच",
                    "student_count": enrolled,
                    "activity_count": 1,
                    "academic_year": batch_year,
                    "needs_scope": code == "__unassigned__",
                })
            if "__unassigned__" in {key[0] for key in program_rows}:
                program_rows[("__unassigned__", "व्यावसायिक प्रशिक्षण")][
                    "scope_note"
                ] = "जुन्या बॅचचा शैक्षणिक विभाग जुळत नसल्यास तो स्वतंत्र दाखवला आहे; योग्य विभाग dashboardमधील बॅच नकाशीकरणातून निवडा."
        except Exception as exc:
            from flask import current_app
            current_app.logger.warning(
                "Education vocational summary unavailable: %s", type(exc).__name__
            )
            try:
                Department.query.session.rollback()
            except Exception:
                pass
            warnings.append("व्यावसायिक प्रशिक्षण नोंदी सध्या उपलब्ध नाहीत.")

        return sorted(
            program_rows.values(),
            key=lambda item: (
                item["department_name"].casefold(),
                item["category"].casefold(),
            ),
        )

    def _activity_feed(month_start, month_end, education_codes, dept_names, warnings):
        activities = []
        if not education_codes:
            return activities
        try:
            records = SkillClassRecord.query.filter(
                SkillClassRecord.department.in_(sorted(education_codes)),
                SkillClassRecord.department.in_(sorted(education_codes)),
                SkillClassRecord.record_date >= month_start.strftime("%Y-%m-%d"),
                SkillClassRecord.record_date < month_end.strftime("%Y-%m-%d"),
            ).order_by(SkillClassRecord.record_date.desc()).limit(20).all()
            activities.extend({
                "title": record.title,
                "department_name": dept_names.get(record.department, record.department),
                "activity_type": record.record_type or "कौशल्य उपक्रम",
                "date": record.record_date or "",
                "status": None,
            } for record in records)
        except Exception as exc:
            from flask import current_app
            current_app.logger.warning("Education skill activity feed unavailable: %s", type(exc).__name__)
            try:
                Department.query.session.rollback()
            except Exception:
                pass
            warnings.append("कौशल्य उपक्रमांची मासिक यादी उपलब्ध नाही.")
        try:
            posts = SocialMediaPost.query.filter(
                SocialMediaPost.department_code.in_(sorted(education_codes)),
                SocialMediaPost.submission_date >= month_start,
                SocialMediaPost.submission_date < month_end,
            ).order_by(SocialMediaPost.submission_date.desc()).limit(20).all()
            activities.extend({
                "title": post.title,
                "department_name": dept_names.get(post.department_code, post.department_name),
                "activity_type": post.category or "शैक्षणिक उपक्रम",
                "date": post.submission_date.strftime("%Y-%m-%d") if post.submission_date else "",
                "status": post.status,
            } for post in posts)
        except Exception as exc:
            from flask import current_app
            current_app.logger.warning("Education activity feed unavailable: %s", type(exc).__name__)
            try:
                Department.query.session.rollback()
            except Exception:
                pass
            warnings.append("शैक्षणिक उपक्रमांची मासिक यादी उपलब्ध नाही.")
        activities.sort(key=lambda item: item["date"], reverse=True)
        return activities[:20]

    def _event_summary(month_start, month_end, education_codes, dept_names, warnings):
        if not education_codes:
            return [], 0
        try:
            month_events = Event.query.filter(
                Event.department_code.in_(sorted(education_codes)),
                Event.is_active.is_(True),
                Event.event_date >= month_start,
                Event.event_date < month_end,
            ).count()
            upcoming_rows = Event.query.filter(
                Event.department_code.in_(sorted(education_codes)),
                Event.is_active.is_(True),
                Event.event_date >= datetime.now(),
            ).order_by(Event.event_date.asc()).limit(10).all()
            upcoming = [{
                "title": event.title,
                "department_name": dept_names.get(event.department_code, event.department_code),
                "event_date": event.event_date.strftime("%Y-%m-%d %H:%M") if event.event_date else "",
                "venue": event.venue,
                "description": event.description,
            } for event in upcoming_rows]
            return upcoming, int(month_events)
        except Exception as exc:
            from flask import current_app
            current_app.logger.warning("Education event summary unavailable: %s", type(exc).__name__)
            try:
                Department.query.session.rollback()
            except Exception:
                pass
            warnings.append("कार्यक्रम/कार्यक्रम दिनदर्शिका उपलब्ध नाही.")
            return [], 0

    @bp.route("/api/education-monitoring/overview")
    def education_monitoring_overview():
        if not authorized():
            return jsonify({"error": "authentication_required"}), 401

        current_year = str(helpers["cur_report_year"]())
        requested_year = request.args.get("year", current_year).strip()
        if not re.fullmatch(r"\d{4}-\d{2}", requested_year):
            return jsonify({"error": "invalid_academic_year"}), 400
        exam_key = request.args.get("exam", "ghatak_1")
        if exam_key not in EXAM_LABELS:
            return jsonify({"error": "invalid_exam"}), 400
        month_value = request.args.get("month", datetime.now().strftime("%Y-%m"))
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month_value):
            return jsonify({"error": "invalid_month"}), 400

        warnings = []
        try:
            month_start, month_end = _month_bounds(month_value)
            department_names = _education_units(requested_year, warnings)
            department_rows = _build_department_rows(
                requested_year, exam_key, department_names, warnings
            )
            term_rows = {}
            for term_key in ("first", "second"):
                if exam_key == term_key:
                    term_rows[term_key] = department_rows
                else:
                    term_rows[term_key] = _build_department_rows(
                        requested_year, term_key, department_names, warnings
                    )
        except Exception as exc:
            from flask import current_app
            current_app.logger.exception(
                "Education monitoring overview failed (%s)", type(exc).__name__
            )
            return jsonify({
                "error": "overview_unavailable",
                "message": "शैक्षणिक अहवालाचा डेटा सध्या वाचता आला नाही.",
            }), 500

        first_by_key = {row["key"]: row for row in term_rows["first"]}
        second_by_key = {row["key"]: row for row in term_rows["second"]}
        for dept_row in department_rows:
            other_exams = []
            if exam_key != "first":
                f_row = first_by_key.get(dept_row["key"])
                if f_row and f_row.get("classes_reporting", 0) > 0:
                    other_exams.append({"key": "first", "label": EXAM_LABELS["first"][0]})
            if exam_key != "second":
                s_row = second_by_key.get(dept_row["key"])
                if s_row and s_row.get("classes_reporting", 0) > 0:
                    other_exams.append({"key": "second", "label": EXAM_LABELS["second"][0]})
            dept_row["other_entered_exams"] = other_exams
        term_comparison = []
        for key in sorted(set(first_by_key) | set(second_by_key)):
            first = first_by_key.get(key)
            second = second_by_key.get(key)
            source = first or second
            first_pct = first["pass_pct"] if first else None
            second_pct = second["pass_pct"] if second else None
            term_comparison.append({
                "key": key,
                "code": source["code"],
                "name": source["name"],
                "group": source["group"],
                "first_pass_pct": first_pct,
                "second_pass_pct": second_pct,
                "first_passed": first["passed"] if first else 0,
                "first_present": first["present"] if first else 0,
                "second_passed": second["passed"] if second else 0,
                "second_present": second["present"] if second else 0,
                "progress_pp": (
                    round(second_pct - first_pct, 2)
                    if first_pct is not None and second_pct is not None
                    else None
                ),
            })

        try:
            program_rows = _program_summaries(
                requested_year, department_names, warnings
            )
        except Exception:
            program_rows = []
        skill_students = sum(
            int(item.get("student_count") or 0)
            for item in program_rows
            if "कौशल्य" in str(item.get("category") or "")
        )
        vocational_students = sum(
            int(item.get("student_count") or 0)
            for item in program_rows
            if "व्यावसायिक" in str(item.get("category") or "")
        )
        fee = _fee_summary(month_start, month_end, warnings)
        try:
            scheduled_exams = [
                _schedule_payload(record, department_names)
                for record in EducationExamSchedule.query.filter(
                    EducationExamSchedule.department_code.in_(
                        sorted(department_names)
                    ),
                    EducationExamSchedule.academic_year == requested_year,
                    EducationExamSchedule.is_active.is_(True),
                ).order_by(
                    EducationExamSchedule.exam_date.asc(),
                    EducationExamSchedule.start_time.asc(),
                ).all()
            ] if department_names else []
        except Exception as exc:
            scheduled_exams = []
            warnings.append("परीक्षा वेळापत्रक वाचता आले नाही.")
            from flask import current_app
            current_app.logger.warning(
                "Education exam schedule unavailable: %s", type(exc).__name__
            )
        upcoming_events, month_events = _event_summary(
            month_start, month_end, set(department_names),
            department_names, warnings,
        )
        activities = _activity_feed(
            month_start, month_end, set(department_names),
            department_names, warnings,
        )

        if not any(row["students"] for row in department_rows):
            warnings.append(
                f"{requested_year} या शैक्षणिक वर्षासाठी विद्यार्थी यादी उपलब्ध नाही. "
                "डेटा असलेले वर्ष फिल्टरमधून निवडा."
            )
        warnings[:] = list(dict.fromkeys(warnings))

        totals = {
            key: sum(row[key] for row in department_rows)
            for key in (
                "students", "passed", "failed", "present", "absent",
                "unentered", "classes", "classes_reporting",
            )
        }
        totals["unentered"] = max(
            0, totals["students"] - totals["present"] - totals["absent"]
        )
        summary = {
            "department_count": len(department_names),
            "total_students": totals["students"],
            "pass_pct": _pass_percentage(totals["passed"], totals["present"]),
            "passed_students": totals["passed"],
            "present_students": totals["present"],
            "absent_students": totals["absent"],
            "unentered_students": totals["unentered"],
            "class_reporting_pct": (
                round(totals["classes_reporting"] * 100 / totals["classes"], 2)
                if totals["classes"] else None
            ),
            "fee_collected": fee["amount"],
            "fee_receipt_count": fee["receipt_count"],
            "skill_students": skill_students,
            "vocational_students": vocational_students,
            "month_events": month_events,
        }

        alerts = []
        for row in department_rows:
            if row["pass_pct"] is not None and row["pass_pct"] < 70:
                alerts.append({
                    "severity": "warning",
                    "department_code": row["code"],
                    "department_name": row["name"],
                    "message": f"{row['name']}: निवडलेल्या परीक्षेतील उत्तीर्णता 70% पेक्षा कमी आहे.",
                })
            if row["classes"] and row["classes_reporting"] < row["classes"]:
                missing = row["classes"] - row["classes_reporting"]
                alerts.append({
                    "severity": "info",
                    "department_code": row["code"],
                    "department_name": row["name"],
                    "message": f"{row['name']}: {missing} वर्गांची गुणनोंद अद्याप उपलब्ध नाही.",
                })
        if warnings:
            alerts.append({
                "severity": "info",
                "department_code": None,
                "department_name": "डेटा सूचना",
                "message": "काही ऐच्छिक डेटा स्रोत उपलब्ध नाहीत; तपशीलासाठी सूचना तपासा.",
            })

        try:
            year_values = {
                value for (value,) in StudentData.query.execution_options(
                    include_all_years=True
                ).with_entities(StudentData.academic_year).distinct().all()
                if value and re.fullmatch(r"\d{4}-\d{2}", str(value))
            }
            program_dates = []
            program_dates.extend(
                value for (value,) in SkillStudent.query.with_entities(
                    SkillStudent.created_at
                ).filter(
                    SkillStudent.department.in_(sorted(department_names))
                ).all()
            )
            program_dates.extend(
                value for (value,) in SkillClassRecord.query.with_entities(
                    SkillClassRecord.record_date
                ).filter(
                    SkillClassRecord.department.in_(sorted(department_names))
                ).all()
            )
            for value in program_dates:
                program_year = _academic_year_for_date(value)
                if program_year:
                    year_values.add(program_year)
            for batch in UdyamitaBatch.query.all():
                batch_year = (
                    str(getattr(batch, "academic_year", "") or "").strip()
                    or _academic_year_for_date(batch.start_date)
                    or _academic_year_for_date(batch.created_at)
                )
                if batch_year:
                    year_values.add(batch_year)
            for (value,) in EducationExamSchedule.query.with_entities(
                EducationExamSchedule.academic_year
            ).distinct().all():
                if value and re.fullmatch(r"\d{4}-\d{2}", str(value)):
                    year_values.add(value)
        except Exception as exc:
            year_values = set()
            warnings.append("शैक्षणिक वर्षांची यादी वाचता आली नाही.")
            from flask import current_app
            current_app.logger.warning("Education year list unavailable: %s", type(exc).__name__)
        year_values.update({current_year, requested_year})

        payload = {
            "academic_year": requested_year,
            "exam": exam_key,
            "exam_label": EXAM_LABELS[exam_key][0],
            "month": month_value,
            "years": sorted(year_values, reverse=True),
            "exams": [
                {"value": key, "label": value[0]} for key, value in EXAM_LABELS.items()
            ],
            "months": _month_options(month_value),
            "summary": summary,
            "fee": fee,
            "departments": department_rows,
            "term_comparison": term_comparison,
            "events": upcoming_events,
            "activities": activities,
            "scheduled_exams": scheduled_exams,
            "alerts": alerts,
            "programs": program_rows,
            "data_warnings": warnings,
        }
        response = jsonify(payload)
        response.headers["Cache-Control"] = "no-store, max-age=0"
        return response

    app.register_blueprint(bp)
