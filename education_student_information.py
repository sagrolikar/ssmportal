"""Password-gated, read-only student lookup for education administrators."""

import hmac
import json
import os
import re
import threading
import time
import unicodedata
from collections import defaultdict

from flask import Blueprint, jsonify, request, session

from education_teacher_schedule import (
    latest_schedule_upload,
    teacher_assignments_for_class,
)


LOGIN_LIMIT = 5
LOGIN_WINDOW_SECONDS = 15 * 60
AUTH_TTL_SECONDS = 15 * 60
_login_failures = defaultdict(list)
_login_lock = threading.Lock()

SEARCH_FIELDS = (
    "_english_display_name", "_marathi_display_name", "_report_name",
    "english_name", "marathi_name", "name", "student_name", "display_name",
    "first_name", "first_name_english", "first_name_marathi",
    "middle_name", "middle_name_english", "middle_name_marathi",
    "surname", "surname_english", "surname_marathi", "last_name", "father_name",
    "father_name_english", "father_name_marathi", "mother_name",
    "mother_name_english", "mother_name_marathi", "village", "city",
    "taluka", "district", "date_of_birth", "dob", "birth_date", "hostel",
    "hostel_name", "hostel_id", "mobile", "mobile_number", "phone",
    "aadhar", "aadhaar", "aadhar_number", "aadhaar_number", "aadhar_no",
    "aadhaar_no", "gr_no", "admission_number", "roll_no", "roll_number",
    "student_id",
)

PROFILE_FIELDS = (
    ("विद्यार्थ्याचे नाव (इंग्रजी)", ("_english_display_name", "english_name", "name", "student_name")),
    ("विद्यार्थ्याचे नाव (मराठी)", ("_marathi_display_name", "marathi_name")),
    ("विद्यार्थी ID / रोल नंबर", ("student_id", "gr_no", "admission_number", "roll_no", "roll_number")),
    ("रोल नंबर", ("roll_no", "roll_number")),
    ("वर्ग", ("class",)),
    ("प्रवेश क्रमांक", ("gr_no", "admission_number")),
    ("वडिलांचे नाव (इंग्रजी)", ("father_name_english", "father_name")),
    ("वडिलांचे नाव (मराठी)", ("father_name_marathi",)),
    ("आईचे नाव (इंग्रजी)", ("mother_name_english",)),
    ("आईचे नाव (मराठी)", ("mother_name_marathi", "mother_name")),
    ("जन्मतारीख", ("date_of_birth", "dob", "birth_date", "birthdate", "जन्मतारीख")),
    ("लिंग", ("gender", "sex", "लिंग")),
    ("मोबाइल नंबर", ("mobile", "mobile_number", "mobile_no", "phone", "contact_number", "student_mobile", "मोबाइल नंबर", "मोबाईल नंबर")),
    ("ईमेल", ("email_id", "email", "email_address", "ईमेल आयडी", "ईमेल")),
    ("आधार क्रमांक", ("aadhar", "aadhaar", "aadhar_number", "aadhaar_number", "aadhar_no", "aadhaar_no", "आधार नंबर", "आधार क्रमांक")),
    ("पत्ता", ("address", "home_address", "student_address", "पत्ता")),
    ("कायमचा पत्ता", ("permanent_address", "permanentAddress", "कायमचा पत्ता")),
    ("सध्याचा पत्ता", ("current_address", "residential_address", "currentAddress", "सध्याचा पत्ता")),
    ("गाव / शहर", ("village", "city")),
    ("शहर", ("city", "town")),
    ("तालुका", ("taluka",)),
    ("जिल्हा", ("district",)),
    ("पिन कोड", ("pin_code", "pincode", "postal_code", "पिन कोड")),
    ("वसतिगृह", ("hostel", "hostel_name", "hostel_id", "वसतिगृह", "वसतीगृह")),
    ("उंची", ("height", "height_cm", "student_height", "heightCm", "उंची", "उंची सेमी", "उंची (सेमी)")),
    ("वजन", ("weight", "weight_kg", "student_weight", "weightKg", "वजन", "वजन किलो")),
    ("वय", ("age", "student_age", "वय")),
    ("रक्तगट", ("blood_group", "bloodGroup", "bloodgroup", "रक्तगट", "रक्त गट", "ब्लड ग्रुप")),
    ("जन्मस्थान", ("birth_place", "birthplace", "place_of_birth", "birthPlace", "जन्मस्थान")),
    ("राष्ट्रीयत्व", ("nationality", "राष्ट्रीयत्व")),
    ("मातृभाषा", ("mother_tongue", "motherTongue", "मातृभाषा")),
    ("पालकाचे नाव", ("guardian_name", "parent_name", "guardianName", "पालकाचे नाव", "पालकाचे पूर्ण नाव")),
    ("पालकाचा मोबाइल", ("guardian_mobile", "guardian_phone", "parent_mobile", "parent_phone", "guardianMobile", "पालकाचा मोबाइल", "पालकाचा मोबाईल", "पालकांचा मोबाइल")),
    ("वडिलांचा व्यवसाय", ("father_occupation", "fatherOccupation", "वडिलांचा व्यवसाय", "वडिलांचा धंदा")),
    ("आईचा व्यवसाय", ("mother_occupation", "motherOccupation", "आईचा व्यवसाय", "आईचा धंदा")),
    ("दिव्यांगत्व / आरोग्यविषयक नोंद", ("disability", "medical_conditions", "health_notes", "health_condition", "दिव्यांगत्व", "आरोग्यविषयक नोंद")),
    ("जात", ("caste", "जात")),
    ("उपजात", ("sub_caste", "subcaste", "उपजात")),
    ("धर्म", ("religion", "धर्म")),
    ("प्रवर्ग", ("category", "caste_category", "प्रवर्ग", "श्रेणी")),
    ("प्रवेश दिनांक", ("admission_date", "date_of_admission", "प्रवेश दिनांक")),
    ("मागील शाळा", ("previous_school", "last_school", "मागील शाळा", "पूर्वीची शाळा")),
    # FeeDesk is authoritative when its synced value and an older alias both
    # exist; retain the old keys as a fallback for manually uploaded records.
    ("जमा फी", ("fee_paid", "deposit_fee")),
    ("बाकी फी", ("fee_remaining", "balance_fee")),
    ("शैक्षणिक वर्ष", ("academic_year",)),
    ("RTE", ("is_rte", "rte", "आरटीई")),
    ("बँकेचे नाव", ("bank_name",)),
    ("खाते क्रमांक", ("account_no", "account_number", "bank_account_no", "खाते क्रमांक", "खाते नंबर")),
    ("IFSC", ("ifsc", "ifsc_code", "ifscCode", "आयएफएससी")),
    ("टिप्पणी", ("remarks", "comment", "notes", "टिप्पणी")),
)


def _normalize(value):
    value = unicodedata.normalize("NFKC", str(value or "")).casefold()
    return " ".join(re.sub(r"[^\w\u0900-\u097f]+", " ", value).split())


def _normalize_field_key(value):
    """Treat camelCase, snake_case, and punctuation variants as the same key."""
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", str(value or ""))
    return _normalize(value)


def _one_edit_apart(left, right):
    """Small spelling suggestions only; never change the student's identity."""
    if abs(len(left) - len(right)) > 1:
        return False
    if len(left) == len(right):
        return sum(a != b for a, b in zip(left, right)) <= 1
    shorter, longer = sorted((left, right), key=len)
    for index, (a, b) in enumerate(zip(shorter, longer)):
        if a != b:
            return shorter[index:] == longer[index + 1:]
    return True


def student_query_match(student, query, search_text):
    """Order-independent words; conservative Latin name spelling suggestions."""
    terms = _normalize(query).split()
    if terms and all(term in search_text for term in terms):
        return "exact"
    if len(terms) < 2 or not all(
            term.isascii() and term.isalpha() and len(term) >= 3
            for term in terms):
        return None
    name_fields = [
        field for field in SEARCH_FIELDS
        if "name" in field and field not in ("hostel_name",)
    ]
    name_tokens = set(
        token
        for field in name_fields
        for token in _normalize(student.get(field)).split()
    )
    # At least one complete name word must match exactly. Numeric identifiers,
    # contact details, and addresses are never fuzzy-matched.
    if not any(term in name_tokens for term in terms):
        return None
    if all(any(
            term == token or (
                len(token) >= 3 and token.isascii() and token.isalpha()
                and _one_edit_apart(term, token)
            ) for token in name_tokens) for term in terms):
        return "similar_name"
    return None


def register_education_student_information_routes(app, models, helpers):
    """Register password-gated reads, with an explicit academic-year filter."""
    bp = Blueprint("education_student_information", __name__)
    StudentData = models["StudentData"]
    TeacherLogin = models["TeacherLogin"]
    Department = models.get("Department")
    GhatakMarks = models.get("GhatakMarks")
    FirstTermMarks = models.get("FirstTermMarks")
    SecondTermMarks = models.get("SecondTermMarks")
    AkarikSankalitMarks = models.get("AkarikSankalitMarks")
    Subject = models.get("Subject")
    TeacherScheduleUpload = models.get("TeacherScheduleUpload")
    cur_report_year = helpers["cur_report_year"]
    canonical_roster = helpers["_canonical_report_roster"]
    choose_roster = helpers["choose_roster"]
    report_years = tuple(helpers.get("report_years", (
        "2025-26", "2026-27", "2027-28", "2028-29", "2029-30",
    )))

    def clear_access():
        for key in (
            "education_student_info_department",
            "education_student_info_year",
            "education_student_info_login_at",
        ):
            session.pop(key, None)

    def authorized():
        year = str(cur_report_year())
        login_at = session.get("education_student_info_login_at")
        try:
            valid_age = login_at is not None and 0 <= time.time() - float(login_at) <= AUTH_TTL_SECONDS
        except (TypeError, ValueError):
            valid_age = False
        valid = bool(
            valid_age and session.get("education_student_info_year") == year
        )
        if not valid:
            clear_access()
        return year, valid

    def no_store(response):
        if isinstance(response, tuple):
            response = (no_store(response[0]), *response[1:])
            return response
        response.headers["Cache-Control"] = "no-store, max-age=0"
        response.headers["Pragma"] = "no-cache"
        return response

    def limited(ip_address):
        now = time.time()
        with _login_lock:
            recent = [stamp for stamp in _login_failures[ip_address]
                      if now - stamp < LOGIN_WINDOW_SECONDS]
            _login_failures[ip_address] = recent
            return len(recent) >= LOGIN_LIMIT

    def failed_attempt(ip_address):
        now = time.time()
        with _login_lock:
            recent = [stamp for stamp in _login_failures[ip_address]
                      if now - stamp < LOGIN_WINDOW_SECONDS]
            recent.append(now)
            _login_failures[ip_address] = recent

    def department_names():
        if Department is None:
            return {}
        return {
            str(item.code or "").upper(): str(item.marathi_name or item.name or item.code)
            for item in Department.query.filter_by(is_active=True).all()
            if item.code
        }

    def authorized_rosters(year):
        filters = {"is_active": True}
        if year:
            filters["academic_year"] = year
        # The application normally injects its dashboard year into every ORM
        # read. This gated directory has its own explicit year selector.
        rows = StudentData.query.execution_options(
            include_all_years=True
        ).filter_by(**filters).all()
        teachers = TeacherLogin.query.filter_by(is_active=True).all()
        assignments_by_department = defaultdict(set)
        teacher_names_by_department = defaultdict(dict)
        for teacher in teachers:
            dept_code = str(teacher.department or "").upper()
            assignments_by_department[dept_code].add(
                (teacher.username, teacher.class_assigned)
            )
            teacher_names_by_department[dept_code][teacher.username] = teacher.name

        names_by_department = department_names()
        grouped = defaultdict(list)
        for row in rows:
            dept_code = str(row.department or "").upper()
            grouped[(dept_code, row.academic_year, row.standard, row.division)].append(row)
        rosters = []
        warnings = set()
        for (dept_code, roster_year, standard, division), candidates in grouped.items():
            class_label = f"{standard or ''} {division or ''} ({roster_year})".strip()
            dept_label = names_by_department.get(dept_code) or dept_code or "विभाग उपलब्ध नाही"
            try:
                selected = choose_roster(
                    candidates, assignments_by_department[dept_code]
                )
                try:
                    students = json.loads(selected.student_json_data or "[]")
                    if not isinstance(students, list):
                        raise ValueError("invalid_roster")
                    roster = canonical_roster(students, dept_code)
                    rosters.append((
                        selected, roster,
                        teacher_names_by_department[dept_code].get(
                            selected.teacher_username, ""),
                        False, dept_label,
                    ))
                    continue
                except (TypeError, ValueError, json.JSONDecodeError):
                    warnings.add(f"{dept_label} — {class_label}: roster वाचता आली नाही")
            except (TypeError, ValueError, json.JSONDecodeError):
                warnings.add(f"{dept_label} — {class_label}: एकापेक्षा जास्त roster याद्या")

            # An unresolved duplicate must not hide a student. Search each
            # readable copy separately, marking the source as conflicting.
            for candidate in candidates:
                try:
                    students = json.loads(candidate.student_json_data or "[]")
                    if not isinstance(students, list):
                        raise ValueError("invalid_roster")
                    roster = canonical_roster(students, dept_code)
                    rosters.append((
                        candidate, roster,
                        teacher_names_by_department[dept_code].get(
                            candidate.teacher_username, ""),
                        True, dept_label,
                    ))
                except (TypeError, ValueError, json.JSONDecodeError):
                    warnings.add(f"{dept_label} — {class_label}: roster वाचता आली नाही")
        return rosters, sorted(warnings)

    def student_search_text(student):
        values = [student.get(field) for field in SEARCH_FIELDS]
        custom = student.get("custom_fields")
        if isinstance(custom, dict):
            values.extend(custom.values())
        return " ".join(_normalize(value) for value in values if value is not None)

    def first_value(student, candidates):
        for key in candidates:
            value = student.get(key)
            if value is not None and str(value).strip():
                if isinstance(value, (dict, list)):
                    return json.dumps(value, ensure_ascii=False)
                return str(value).strip()
        normalized_values = {}
        for key, value in student.items():
            normalized_key = _normalize_field_key(key)
            if normalized_key and value is not None and str(value).strip():
                normalized_values.setdefault(normalized_key, value)
        for key in candidates:
            value = normalized_values.get(_normalize_field_key(key))
            if value is not None and str(value).strip():
                if isinstance(value, (dict, list)):
                    return json.dumps(value, ensure_ascii=False)
                return str(value).strip()
        return ""

    def _student_name_keys(student):
        keys = set()
        for key in (
            "_report_name", "_english_display_name", "_marathi_display_name",
            "english_name", "marathi_name", "name", "student_name",
            "display_name",
        ):
            normalized = _normalize(student.get(key))
            if normalized:
                keys.add(normalized)
        return keys

    def _student_assessment_report(record, students, student):
        """Read saved exam marks for this one roster identity, year, and class."""
        if not all((GhatakMarks, FirstTermMarks, SecondTermMarks)):
            return []

        grade_match = re.search(r"\d+", str(record.standard or ""))
        grade = int(grade_match.group()) if grade_match else 0
        is_college = grade in (11, 12) or "COLLEGE" in (
            f"{record.standard or ''} {record.division or ''}".upper()
        )
        target_roll = str(student.get("roll_no") or student.get("roll_number") or "")
        target_names = _student_name_keys(student)
        if not target_roll and not target_names:
            return []
        name_counts = defaultdict(int)
        for roster_student in students:
            for name_key in _student_name_keys(roster_student):
                name_counts[name_key] += 1
        unique_target_names = {
            name_key for name_key in target_names if name_counts[name_key] == 1
        }

        same_roll_count = sum(
            1 for roster_student in students
            if str(roster_student.get("roll_no") or roster_student.get("roll_number") or "")
            == target_roll
        ) if target_roll else 0

        def matches_student(mark):
            mark_roll = str(getattr(mark, "roll_no", "") or "")
            mark_name = _normalize(getattr(mark, "name", ""))
            if mark_name:
                # A matching full name is safe even if a historical roll number
                # was reused. A different non-empty name must never be attached
                # by roll number alone.
                return mark_name in unique_target_names
            return bool(target_roll and same_roll_count == 1 and mark_roll == target_roll)

        def scoped_rows(model):
            if model is None:
                return []
            query = model.query.execution_options(include_all_years=True)
            rows = query.filter_by(
                department=record.department,
                academic_year=record.academic_year,
                standard=record.standard,
                division=record.division,
            ).all()
            return [row for row in rows if matches_student(row)]

        def mark_value(raw):
            if raw is None:
                return None
            try:
                number = float(raw)
            except (TypeError, ValueError):
                return str(raw).strip() or None
            return int(number) if number.is_integer() else number

        exams = {}

        def add_exam(key, title, exam_type, rows, value_getter):
            if not rows:
                return
            by_subject = {}

            def saved_at_rank(value):
                if value is None:
                    return 0.0
                if hasattr(value, "timestamp"):
                    try:
                        return value.timestamp()
                    except (OverflowError, OSError, ValueError):
                        return 0.0
                try:
                    return float(value)
                except (TypeError, ValueError):
                    return 0.0

            for mark in rows:
                subject = str(getattr(mark, "subject", "") or "").strip()
                if not subject:
                    continue
                value = mark_value(value_getter(mark))
                if value is None:
                    continue
                # The mark tables are unique by year/class/subject. If old
                # duplicates exist, retain the most recently saved entry.
                existing = by_subject.get(subject)
                if existing is None or (
                    saved_at_rank(getattr(mark, "saved_at", None))
                    >= saved_at_rank(existing[0])
                ):
                    by_subject[subject] = (
                        getattr(mark, "saved_at", None),
                        value,
                    )
            if not by_subject:
                return
            max_by_subject = {}
            if Subject is not None:
                subject_rows = Subject.query.filter_by(
                    department=record.department,
                    standard=record.standard,
                    division=record.division,
                    is_active=True,
                ).all()
                expected_exam = (
                    "घटक चाचणी" if exam_type == "ghatak"
                    else "प्रथम सत्र" if key == "first_term"
                    else "द्वितीय सत्र"
                )
                for subject_row in subject_rows:
                    if _normalize(subject_row.exam_type) != _normalize(expected_exam):
                        continue
                    try:
                        maximum = float(subject_row.max_marks or 0)
                    except (TypeError, ValueError):
                        continue
                    if maximum > 0:
                        max_by_subject[_normalize(subject_row.name)] = maximum
            subjects = []
            values = []
            total_marks = 0
            maximum_total = 0
            all_maxima_known = True
            for subject in sorted(by_subject, key=lambda value: value.casefold()):
                value = by_subject[subject][1]
                values.append(value)
                if isinstance(value, (int, float)) and value > 0:
                    total_marks += value
                maximum = max_by_subject.get(_normalize(subject))
                if maximum is None:
                    all_maxima_known = False
                else:
                    maximum_total += maximum
                if isinstance(value, (int, float)) and value > 0:
                    status = "गुण नोंदले"
                elif (isinstance(value, (int, float)) and value < 0) or (
                    isinstance(value, str) and value.upper() == "A"
                ):
                    status = "अनुपस्थित"
                else:
                    status = "गुण नोंद नाही"
                subjects.append({
                    "subject": subject,
                    "marks": value,
                    "status": status,
                })
            try:
                from report_summary_utils import teacher_report_attempt
                result_state = teacher_report_attempt(
                    values, exam_type, is_college=is_college
                )
            except Exception:
                result_state = "unentered"
            result_labels = {
                "passed": "उत्तीर्ण",
                "failed": "अनुत्तीर्ण",
                "absent": "अनुपस्थित",
                "unentered": "गुण नोंद नाही",
            }
            exams[key] = {
                "key": key,
                "title": title,
                "subjects": subjects,
                "total_marks": total_marks,
                "maximum_marks": (
                    maximum_total
                    if all_maxima_known and maximum_total > 0 else None
                ),
                "percentage": (
                    round(total_marks * 100 / maximum_total, 2)
                    if all_maxima_known and maximum_total > 0 else None
                ),
                "result": result_labels.get(result_state, "गुण नोंद नाही"),
            }

        ghatak_rows = scoped_rows(GhatakMarks)
        test_numbers = sorted(
            {str(row.test_no or "").strip() for row in ghatak_rows if row.test_no},
            key=lambda value: (
                int(re.search(r"\d+", value).group())
                if re.search(r"\d+", value) else 999,
                value.casefold(),
            ),
        )
        for index, test_no in enumerate(test_numbers, 1):
            test_rows = [
                row for row in ghatak_rows
                if str(row.test_no or "").strip() == test_no
            ]
            test_match = re.search(r"\d+", test_no)
            test_number = int(test_match.group()) if test_match else index
            add_exam(
                f"ghatak_{test_number}",
                f"घटक चाचणी {test_number}",
                "ghatak",
                test_rows,
                lambda row: row.marks,
            )

        if grade <= 8 and AkarikSankalitMarks is not None:
            akarik_rows = scoped_rows(AkarikSankalitMarks)
            for term, title in (("first", "प्रथम सत्र"), ("second", "द्वितीय सत्र")):
                add_exam(
                    f"{term}_term",
                    title,
                    "term",
                    [row for row in akarik_rows if str(row.term or "").lower() == term],
                    lambda row: (
                        row.sankalit_total2
                        if row.sankalit_total2 is not None else row.akarik_total
                    ),
                )
        else:
            add_exam(
                "first_term",
                "प्रथम सत्र",
                "term",
                scoped_rows(FirstTermMarks),
                lambda row: row.marks,
            )
            add_exam(
                "second_term",
                "द्वितीय सत्र",
                "term",
                scoped_rows(SecondTermMarks),
                lambda row: row.marks,
            )

        ordered = []
        for index in range(1, 5):
            exam = exams.get(f"ghatak_{index}")
            if exam:
                ordered.append(exam)
        for key in ("first_term", "second_term"):
            if key in exams:
                ordered.append(exams[key])
        ordered.extend(
            exam for key, exam in sorted(exams.items())
            if key not in {
                "first_term", "second_term",
                "ghatak_1", "ghatak_2", "ghatak_3", "ghatak_4",
            }
        )
        return ordered

    def _student_teacher_assignments(record):
        if TeacherScheduleUpload is None:
            return []
        upload = latest_schedule_upload(
            TeacherScheduleUpload,
            str(record.department or "").upper(),
            str(record.academic_year or ""),
        )
        if upload is None:
            return []
        try:
            rows = json.loads(upload.rows_json or "[]")
        except (TypeError, ValueError, json.JSONDecodeError):
            return []
        if not isinstance(rows, list):
            return []
        return teacher_assignments_for_class(
            rows, record.standard, record.division
        )

    @bp.get("/api/education-student-info/auth")
    def student_info_auth_status():
        _year, is_authorized = authorized()
        return no_store(jsonify({"authenticated": is_authorized}))

    @bp.post("/api/education-student-info/auth")
    def student_info_authenticate():
        expected = os.environ.get("EDUCATION_STUDENT_INFO_PASSWORD", "")
        if not expected:
            return no_store((jsonify({
                "error": "Student Information पासवर्ड सुरक्षितरीत्या सेट केलेला नाही."
            }), 503))
        ip_address = request.remote_addr or "unknown"
        if limited(ip_address):
            return no_store((jsonify({
                "error": "अनेक अयशस्वी प्रयत्न झाले. 15 मिनिटांनी पुन्हा प्रयत्न करा."
            }), 429))
        supplied = str((request.get_json(silent=True) or {}).get("password") or "")
        if not supplied or not hmac.compare_digest(
                supplied.encode("utf-8"), expected.encode("utf-8")):
            failed_attempt(ip_address)
            return no_store((jsonify({"error": "पासवर्ड योग्य नाही."}), 401))
        with _login_lock:
            _login_failures.pop(ip_address, None)
        session.pop("education_student_info_department", None)
        session["education_student_info_year"] = str(cur_report_year())
        session["education_student_info_login_at"] = time.time()
        return no_store(jsonify({"authenticated": True}))

    @bp.post("/api/education-student-info/logout")
    def student_info_logout():
        clear_access()
        return no_store(jsonify({"success": True}))

    @bp.post("/api/education-student-info/search")
    def student_info_search():
        _year, is_authorized = authorized()
        if not is_authorized:
            return no_store((jsonify({"error": "पुन्हा Student Information पासवर्ड टाका."}), 401))
        payload = request.get_json(silent=True) or {}
        query = str(payload.get("query") or "").strip()
        selected_year = str(payload.get("academic_year") or "ALL")
        if selected_year != "ALL" and selected_year not in report_years:
            return no_store((jsonify({"error": "योग्य शैक्षणिक वर्ष निवडा."}), 400))
        needle = _normalize(query)
        if len(needle) < 2 or len(query) > 120:
            return no_store((jsonify({"error": "किमान 2 अक्षरे टाका."}), 400))
        try:
            rosters, warnings = authorized_rosters(
                None if selected_year == "ALL" else selected_year
            )
            matches = []
            for record, students, teacher_name, roster_conflict, dept_label in rosters:
                for student in students:
                    if not isinstance(student, dict):
                        continue
                    match_type = student_query_match(
                        student, query, student_search_text(student)
                    )
                    if not match_type:
                        continue
                    display_name = (
                        student.get("_english_display_name")
                        or student.get("_marathi_display_name")
                        or student.get("_report_name")
                        or first_value(student, ("english_name", "marathi_name", "name", "student_name"))
                        or "नाव उपलब्ध नाही"
                    )
                    matches.append({
                        "record_id": record.id,
                        "storage_index": student.get("_storage_index"),
                        "name": str(display_name),
                        "marathi_name": str(student.get("_marathi_display_name") or ""),
                        "standard": str(record.standard or ""),
                        "division": str(record.division or ""),
                        "department_code": str(record.department or ""),
                        "department_name": dept_label,
                        "academic_year": str(record.academic_year or ""),
                        "match_type": match_type,
                        "student_id": first_value(student, (
                            "student_id", "gr_no", "admission_number", "roll_no", "roll_number"
                        )),
                        "head_teacher": teacher_name,
                        "roster_conflict": roster_conflict,
                    })
            matches.sort(key=lambda item: (
                item["match_type"] != "exact", _normalize(item["name"]),
                -int(item["academic_year"][:4]) if item["academic_year"][:4].isdigit() else 0,
                item["department_code"], item["standard"], item["division"],
            ))
            return no_store(jsonify({
                "students": matches[:50],
                "limited": len(matches) > 50,
                "ambiguous_classes": warnings,
                "academic_year": selected_year,
                "department": "ALL",
            }))
        except Exception:
            return no_store((jsonify({"error": "विद्यार्थी शोधताना त्रुटी आली."}), 500))

    @bp.post("/api/education-student-info/detail")
    def student_info_detail():
        _year, is_authorized = authorized()
        if not is_authorized:
            return no_store((jsonify({"error": "पुन्हा Student Information पासवर्ड टाका."}), 401))
        data = request.get_json(silent=True) or {}
        try:
            record_id = int(data.get("record_id"))
            storage_index = int(data.get("storage_index"))
        except (TypeError, ValueError):
            return no_store((jsonify({"error": "विद्यार्थी निवड अवैध आहे."}), 400))
        try:
            rosters, _warnings = authorized_rosters(None)
            selected = next(
                (item for item in rosters if item[0].id == record_id),
                None,
            )
            if not selected:
                return no_store((jsonify({"error": "विद्यार्थी सापडला नाही."}), 404))
            record, students, teacher_name, roster_conflict, dept_label = selected
            student = next(
                (item for item in students
                 if isinstance(item, dict)
                 and item.get("_storage_index") == storage_index),
                None,
            )
            if student is None:
                return no_store((jsonify({"error": "विद्यार्थी सापडला नाही."}), 404))
            custom = student.get("custom_fields")
            custom_values = custom if isinstance(custom, dict) else {}
            fields = {
                label: first_value(student, keys) or first_value(custom_values, (label, *keys))
                for label, keys in PROFILE_FIELDS
            }
            fields["वर्ग"] = f"{record.standard or ''} {record.division or ''}".strip()
            fields["विभाग"] = dept_label
            fields["शैक्षणिक वर्ष"] = str(record.academic_year or "")
            custom_fields = []
            if isinstance(custom, dict):
                custom_fields = [
                    {"label": str(key), "value": (
                        json.dumps(value, ensure_ascii=False)
                        if isinstance(value, (dict, list)) else str(value)
                    )}
                    for key, value in custom.items()
                    if str(key).strip() and value is not None
                ]
            profile = {
                "name": fields.get("विद्यार्थ्याचे नाव (इंग्रजी)")
                        or fields.get("विद्यार्थ्याचे नाव (मराठी)") or "",
                "student_id": fields.get("विद्यार्थी ID / रोल नंबर", ""),
                "head_teacher": teacher_name,
                "academic_year": str(record.academic_year or ""),
                "department_code": str(record.department or ""),
                "department_name": dept_label,
                "standard": str(record.standard or ""),
                "division": str(record.division or ""),
                "roster_conflict": roster_conflict,
                "fields": [
                    {"label": label, "value": value}
                    for label, value in fields.items()
                ],
                "custom_fields": custom_fields,
                "academic_progress": _student_assessment_report(
                    record, students, student
                ),
                "teacher_assignments": _student_teacher_assignments(record),
            }
            return no_store(jsonify({"student": profile}))
        except Exception:
            return no_store((jsonify({"error": "विद्यार्थ्याची माहिती वाचता आली नाही."}), 500))

    app.register_blueprint(bp)
