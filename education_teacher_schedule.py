"""Department- and year-scoped teacher assignment schedule uploads."""

import json
import os
import re
import unicodedata
from datetime import date, datetime, timedelta
from io import BytesIO
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from flask import Blueprint, jsonify, request, send_file
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.comments import Comment
from werkzeug.utils import secure_filename


EDUCATION_DEPARTMENTS = frozenset({
    "SCSHS", "IZEST", "SCSSV", "JBS", "MES", "TCS", "BBA",
})
PLANNER_ACADEMIC_YEARS = tuple(
    f"{year}-{(year + 1) % 100:02d}" for year in range(2026, 2042)
)
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_SCHEDULE_ROWS = 5000

SCHEDULE_COLUMNS = (
    ("no", "No."),
    ("teacher_name", "Teacher Name"),
    ("mobile_number", "Mobile Number"),
    ("total_classes", "Total Classes"),
    ("class_name", "Class Name"),
    ("division", "Division"),
    ("subject", "Subject"),
    ("class_timing", "Class Timing"),
    ("other_activity", "Other Activity"),
    ("extra_classes", "Extra Classes"),
)

WEEKDAY_COLUMNS = (
    ("monday", "Monday"),
    ("tuesday", "Tuesday"),
    ("wednesday", "Wednesday"),
    ("thursday", "Thursday"),
    ("friday", "Friday"),
    ("saturday", "Saturday"),
)

WEEKDAY_DISPLAY_NAMES = {
    "monday": "सोमवार",
    "tuesday": "मंगळवार",
    "wednesday": "बुधवार",
    "thursday": "गुरुवार",
    "friday": "शुक्रवार",
    "saturday": "शनिवार",
}

_COLUMN_ALIASES = {
    "no": {"no", "number", "क्रमांक", "क्र"},
    "teacher_name": {"teacher name", "teacher", "शिक्षकाचे नाव", "शिक्षक नाव"},
    "mobile_number": {"mobile number", "mobile", "phone", "मोबाइल नंबर", "मोबाईल नंबर"},
    "total_classes": {"total classes", "classes", "एकूण वर्ग", "एकूण तासिका"},
    "class_name": {"class name", "class", "वर्गाचे नाव", "वर्ग"},
    "division": {"division", "section", "तुकडी", "विभाग"},
    "subject": {"subject", "विषय"},
    "class_timing": {"class timing", "classroom timing", "class room timing", "timing", "time", "class time", "वर्ग वेळ", "तासिका वेळ", "वेळ"},
    "other_activity": {"other activity", "activity", "इतर उपक्रम", "इतर काम"},
    "extra_classes": {"extra classes", "additional classes", "अतिरिक्त वर्ग", "अतिरिक्त तासिका"},
    "monday": {"monday", "mon", "सोमवार"},
    "tuesday": {"tuesday", "tue", "tues", "मंगळवार"},
    "wednesday": {"wednesday", "wed", "बुधवार"},
    "thursday": {"thursday", "thu", "thur", "गुरुवार"},
    "friday": {"friday", "fri", "शुक्रवार"},
    "saturday": {"saturday", "sat", "शनिवार"},
}


def education_schedule_department_for_user(
    user, admin_target=None, session_department=None
):
    """Resolve an authenticated user or signed department-session context."""
    if user and getattr(user, "is_authenticated", False):
        role = str(getattr(user, "role", "") or "").lower()
        username = str(getattr(user, "username", "") or "")
        user_department = str(getattr(user, "department", "") or "").upper()
        target = str(admin_target or "").upper()
        if role in ("admin", "master_admin") or user_department in ("ADMIN", "MASTER_ADMIN"):
            if target in EDUCATION_DEPARTMENTS:
                return target
            if user_department in EDUCATION_DEPARTMENTS:
                return user_department
            return None
        if role == "teacher" and username != "2554":
            return None
        return user_department if user_department in EDUCATION_DEPARTMENTS else None

    # Department dashboards intentionally use a signed Flask session instead
    # of Flask-Login. Honor only their explicit, allowlisted department scope.
    direct_department = str(session_department or "").upper()
    return (
        direct_department
        if direct_department in EDUCATION_DEPARTMENTS
        else None
    )


def _normalize(value):
    return " ".join(
        re.sub(r"[^\w\u0900-\u097f]+", " ",
               unicodedata.normalize("NFKC", str(value or "")).casefold()).split()
    )


def _cell_text(value):
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _normalize_period_list(value, row_number, day_label):
    """Validate and normalize a day cell containing period numbers 1 through 8."""
    text = _cell_text(value)
    if not text:
        return ""
    periods = []
    for token in re.split(r"[,;、\s]+", text):
        token = token.strip()
        if not token:
            continue
        token = re.sub(r"^[Pp]", "", token)
        if not re.fullmatch(r"\d+", token):
            raise ValueError(
                f"Excel row {row_number}: {day_label} मध्ये 1 ते 8 तासिका क्रमांक comma ने वेगळे लिहा."
            )
        period = int(token)
        if period < 1 or period > 8:
            raise ValueError(
                f"Excel row {row_number}: {day_label} मधील तासिका 1 ते 8 दरम्यान असावी."
            )
        if period in periods:
            raise ValueError(
                f"Excel row {row_number}: {day_label} मध्ये तासिका {period} पुन्हा आली आहे."
            )
        periods.append(period)
    return ", ".join(str(period) for period in periods)


def build_teacher_schedule_template():
    """Create the blank, bilingual-friendly teacher-assignment workbook."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Teacher Schedule"
    headers = [label for _key, label in SCHEDULE_COLUMNS + WEEKDAY_COLUMNS]
    sheet.append(headers)
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="176B55")
    widths = (10, 28, 20, 16, 20, 14, 24, 52, 26, 20, 16, 16, 16, 16, 16, 16)
    for column_index, width in enumerate(widths, 1):
        sheet.column_dimensions[
            sheet.cell(row=1, column=column_index).column_letter
        ].width = width
    sheet.freeze_panes = "C2"
    sheet.auto_filter.ref = f"A1:P{MAX_SCHEDULE_ROWS + 1}"
    sheet.row_dimensions[1].height = 32
    # Preserve phone numbers, period-wise times, and day period lists as text.
    for row in range(2, MAX_SCHEDULE_ROWS + 2):
        sheet.cell(row=row, column=3).number_format = "@"
        sheet.cell(row=row, column=8).number_format = "@"
        sheet.cell(row=row, column=8).alignment = Alignment(wrap_text=True, vertical="top")
        for column in range(11, 17):
            sheet.cell(row=row, column=column).number_format = "@"
            sheet.cell(row=row, column=column).alignment = Alignment(horizontal="center")
    sheet.cell(row=1, column=8).comment = Comment(
        "प्रत्येक तासिकेची वेळ period क्रमांकासह लिहा. उदाहरण: P1: 2:30 PM - 3:00 PM; P4: 3:30 PM - 4:00 PM; P5: 4:00 PM - 4:30 PM.",
        "Replit Agent",
    )
    for column in range(11, 17):
        sheet.cell(row=1, column=column).comment = Comment(
            "त्या दिवसाच्या तासिका क्रमांक comma ने वेगळे लिहा. उदाहरण: 1, 4, 5. रिकामे ठेवल्यास त्या दिवशी तासिका नाही.",
            "Replit Agent",
        )
    sheet.sheet_view.showGridLines = False

    notes = workbook.create_sheet("Instructions")
    notes.append(["Teacher schedule upload / शिक्षक वेळापत्रक अपलोड"])
    notes.append(["Fill one row per teacher, class, division, and subject assignment. / प्रत्येक शिक्षक-वर्ग-तुकडी-विषयासाठी एक ओळ भरा."])
    notes.append(["Teacher Name, Class Name, Division, and Subject are required for subject assignments."])
    notes.append(["Enter period-wise times in Class Timing. Example: P1: 2:30 PM - 3:00 PM; P4: 3:30 PM - 4:00 PM; P5: 4:00 PM - 4:30 PM."])
    notes.append(["In Monday to Saturday, enter only that day's period numbers, separated by commas. Example: 1, 4, 5. Valid periods are 1 to 8. / प्रत्येक दिवसात त्या दिवशीचे तासिका क्रमांक comma ने लिहा. उदाहरण: 1, 4, 5."])
    notes.append(["Keep Mobile Number as text to preserve any leading zeroes. / सुरुवातीचा 0 जपण्यासाठी mobile number text म्हणून भरा."])
    notes.append(["Do not rename or remove columns from the Teacher Schedule sheet. / Teacher Schedule sheet मधील columns चे नाव बदलू किंवा काढू नका."])
    notes.column_dimensions["A"].width = 140
    notes["A1"].font = Font(bold=True, size=14, color="176B55")
    for row in range(1, notes.max_row + 1):
        notes.cell(row=row, column=1).alignment = Alignment(wrap_text=True, vertical="top")
        notes.row_dimensions[row].height = 34
    notes.sheet_view.showGridLines = False
    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    return output


def parse_teacher_schedule_workbook(stream, allow_nonclass_rows=False):
    """Validate the upload and return normalized assignment rows."""
    try:
        workbook = load_workbook(stream, read_only=True, data_only=True)
    except Exception as exc:
        raise ValueError("वैध .xlsx वेळापत्रक फाइल उघडता आली नाही.") from exc

    sheet = workbook["Teacher Schedule"] if "Teacher Schedule" in workbook.sheetnames else workbook.active
    iterator = sheet.iter_rows(values_only=True)
    header_row = next(iterator, None)
    if not header_row:
        raise ValueError("Excel शीटमध्ये columns सापडले नाहीत.")

    aliases = {
        alias: key for key, names in _COLUMN_ALIASES.items()
        for alias in (_normalize(name) for name in names)
    }
    column_labels = dict(SCHEDULE_COLUMNS + WEEKDAY_COLUMNS)
    column_indexes = {}
    for index, label in enumerate(header_row):
        key = aliases.get(_normalize(label))
        if key:
            if key in column_indexes:
                raise ValueError(f"'{column_labels.get(key, key)}' column दोनदा आहे.")
            column_indexes[key] = index
    missing = [label for key, label in SCHEDULE_COLUMNS if key not in column_indexes]
    if missing:
        raise ValueError("आवश्यक columns नाहीत: " + ", ".join(missing))

    records = []
    for row_number, row in enumerate(iterator, start=2):
        values = [_cell_text(value) for value in row]
        if not any(values):
            continue
        if len(records) >= MAX_SCHEDULE_ROWS:
            raise ValueError(f"एका upload मध्ये जास्तीत जास्त {MAX_SCHEDULE_ROWS} नोंदी मान्य आहेत.")
        record = {
            key: values[column_indexes[key]] if key in column_indexes and column_indexes[key] < len(values) else ""
            for key, _label in SCHEDULE_COLUMNS + WEEKDAY_COLUMNS
        }
        for key, label in WEEKDAY_COLUMNS:
            record[key] = _normalize_period_list(record[key], row_number, label)
        assignment_fields = (
            "class_name", "division", "subject", "class_timing",
            "other_activity", "extra_classes",
            *(key for key, _label in WEEKDAY_COLUMNS),
        )
        if not any(record.get(key) for key in assignment_fields):
            continue
        if not record.get("teacher_name"):
            raise ValueError(f"Excel row {row_number}: teacher name रिकामे आहे.")
        has_class = bool(record.get("class_name"))
        has_division = bool(record.get("division"))
        if not allow_nonclass_rows or (has_class != has_division and not (
            record.get("other_activity") or record.get("extra_classes")
        )):
            for required in ("class_name", "division"):
                if not record.get(required):
                    raise ValueError(
                        f"Excel row {row_number}: {required.replace('_', ' ')} रिकामे आहे."
                    )
        if not (record.get("subject") or record.get("other_activity") or record.get("extra_classes")):
            raise ValueError(f"Excel row {row_number}: Subject किंवा activity तपशील द्या.")
        if not record.get("no"):
            record["no"] = str(len(records) + 1)
        records.append(record)
    workbook.close()
    if not records:
        raise ValueError("Excel शीटमध्ये अपलोड करण्यासाठी नोंदी नाहीत.")
    return records


def _class_key(value):
    normalized = _normalize(value)
    digits = re.search(r"\d+", normalized)
    if digits:
        return f"grade:{int(digits.group())}"
    return f"text:{normalized}"


def _division_key(value):
    normalized = _normalize(value).replace(" ", "")
    marathi_divisions = {
        "अ": "a", "ब": "b", "क": "c", "ड": "d", "ई": "e",
        "फ": "f", "ग": "g",
    }
    return marathi_divisions.get(normalized, normalized)


def teacher_assignments_for_class(rows, standard, division):
    """Return safe, display-ready subject assignments for one roster class."""
    class_key = _class_key(standard)
    division_key = _division_key(division)
    assignments = {}
    for row in rows or []:
        if not _cell_text(row.get("class_name")) or not _cell_text(row.get("division")):
            continue
        if _class_key(row.get("class_name")) != class_key:
            continue
        if _division_key(row.get("division")) != division_key:
            continue
        subject = _cell_text(row.get("subject"))
        teacher = _cell_text(row.get("teacher_name"))
        if not subject or not teacher:
            continue
        mobile = _cell_text(row.get("mobile_number"))
        class_timing = _cell_text(row.get("class_timing"))
        identity = (_normalize(subject), _normalize(teacher), mobile, _normalize(class_timing))
        if identity not in assignments:
            assignments[identity] = {
                "teacher_name": teacher,
                "subject": subject,
                "class_timing": class_timing,
                "mobile_number": mobile,
                "_periods_by_day": {key: set() for key, _label in WEEKDAY_COLUMNS},
            }
        assignment = assignments[identity]
        for key, _label in WEEKDAY_COLUMNS:
            raw_periods = _cell_text(row.get(key))
            if not raw_periods:
                continue
            try:
                normalized_periods = _normalize_period_list(
                    raw_periods, "saved schedule", _label
                )
            except ValueError:
                continue
            assignment["_periods_by_day"][key].update(
                normalized_periods.split(", ")
            )
    display_assignments = []
    for assignment in assignments.values():
        periods_by_day = assignment.pop("_periods_by_day")
        assignment["weekly_schedule"] = [
            {
                "day": WEEKDAY_DISPLAY_NAMES[key],
                "periods": ", ".join(
                    sorted(periods_by_day[key], key=int)
                ),
            }
            for key, _label in WEEKDAY_COLUMNS
            if periods_by_day[key]
        ]
        display_assignments.append(assignment)
    return sorted(
        display_assignments,
        key=lambda item: (
            _normalize(item["subject"]),
            _normalize(item["teacher_name"]),
            item["class_timing"],
            item["mobile_number"],
        ),
    )


def latest_schedule_upload(model, department, academic_year):
    if model is None:
        return None
    return (
        model.query.execution_options(include_all_years=True)
        .filter_by(department=department, academic_year=academic_year)
        .order_by(model.version.desc(), model.id.desc())
        .first()
    )


_TIMING_SLOT_RE = re.compile(
    r"P\s*(\d+)\s*[-:]\s*(\d{1,2})[.:](\d{2})\s*(AM|PM)\s*(?:To|-|–)\s*(\d{1,2})[.:](\d{2})\s*(AM|PM)",
    re.IGNORECASE,
)
_WEEKDAY_KEYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday")


def _slot_clock_minutes(hour, minute, meridiem):
    hour = int(hour) % 12
    if str(meridiem).upper() == "PM":
        hour += 12
    return hour * 60 + int(minute)


def parse_class_timing_slots(text):
    """Return ({period: (start_min, end_min)} for Mon-Fri, same for Saturday)."""
    weekday, saturday = {}, {}
    for part in str(text or "").split("|"):
        target = saturday if part.strip().lower().startswith("sat") else weekday
        for match in _TIMING_SLOT_RE.finditer(part):
            target[int(match.group(1))] = (
                _slot_clock_minutes(match.group(2), match.group(3), match.group(4)),
                _slot_clock_minutes(match.group(5), match.group(6), match.group(7)),
            )
    return weekday, saturday


def teacher_day_sessions_from_row(row, weekday_index):
    """Return timetable sessions of one upload row for weekday_index (0=Mon..5=Sat)."""
    if not 0 <= weekday_index < len(_WEEKDAY_KEYS):
        return []
    weekday_times, saturday_times = parse_class_timing_slots(row.get("class_timing"))
    times = saturday_times if weekday_index == 5 else weekday_times
    sessions = []
    for period_str in re.findall(r"\d+", str(row.get(_WEEKDAY_KEYS[weekday_index]) or "")):
        period = int(period_str)
        slot = times.get(period)
        if slot and (slot[0] >= 19 * 60 or slot[1] > 19 * 60):
            continue
        sessions.append({
            "period": period,
            "start": "%d:%02d" % divmod(slot[0], 60) if slot else "",
            "end": "%d:%02d" % divmod(slot[1], 60) if slot else "",
            "start_minutes": slot[0] if slot else None,
            "end_minutes": slot[1] if slot else None,
            "class_name": str(row.get("class_name") or "").strip(),
            "division": str(row.get("division") or "").strip(),
            "subject": str(row.get("subject") or "").strip(),
        })
    return sessions


def _sessions_conflict(session_a, session_b):
    """Return True if two sessions overlap in time or share the same period number."""
    sa, ea = session_a.get("start_minutes"), session_a.get("end_minutes")
    sb, eb = session_b.get("start_minutes"), session_b.get("end_minutes")
    if sa is not None and ea is not None and sb is not None and eb is not None:
        return sa < eb and sb < ea
    return session_a.get("period") == session_b.get("period")


PLANNING_CUTOFF_HOUR_IST = 16  # 4:00 PM IST (school closes at 5:00 PM)
CANCEL_CUTOFF_HOUR_IST = 10  # 10:00 AM IST on the leave date


def _school_now():
    return datetime.now(ZoneInfo("Asia/Kolkata"))


def can_cancel_substitution(sub, now_ist=None):
    """Allow cancellation only before 10:00 AM IST on the leave start_date."""
    current = now_ist or _school_now()
    today = current.date()
    if sub.start_date < today:
        return False
    if sub.start_date == today and current.hour >= CANCEL_CUTOFF_HOUR_IST:
        return False
    return True


def cancel_block_message(sub, now_ist=None):
    if can_cancel_substitution(sub, now_ist=now_ist):
        return None
    return (
        f"दिनांक {_format_ddmmyyyy(sub.start_date)} च्या रजेची नोंद त्या दिवशी सकाळी 10:00 नंतर रद्द करता येत नाही."
    )


def _school_today():
    return _school_now().date()


def planning_date_window(now_ist=None):
    """Return today, cutoff status (>= 4:00 PM IST), min_date, and default_date."""
    current = now_ist or _school_now()
    today = current.date()
    after_cutoff = current.hour >= PLANNING_CUTOFF_HOUR_IST
    min_date = today + timedelta(days=1) if after_cutoff else today
    default_date = min_date
    if default_date.weekday() == 6:  # Sunday -> advance default to Monday
        default_date = default_date + timedelta(days=1)
    return {
        "today": today,
        "after_cutoff": after_cutoff,
        "min_date": min_date,
        "default_date": default_date,
        "cutoff_hour": PLANNING_CUTOFF_HOUR_IST,
        "current_time_ist": current.strftime("%I:%M %p"),
    }


def validate_planning_date(start_dt, now_ist=None):
    """Block past dates always, and block today's date at or after 4:00 PM IST."""
    window = planning_date_window(now_ist=now_ist)
    today = window["today"]
    if start_dt < today:
        return (
            f"मागील तारखेचे ({_format_ddmmyyyy(start_dt)}) रजेचे नियोजन करता येत नाही. "
            f"कृपया {_format_ddmmyyyy(window['min_date'])} किंवा पुढील तारीख निवडा."
        )
    if window["after_cutoff"] and start_dt == today:
        return (
            f"दुपारी 4:00 नंतर आजच्या ({_format_ddmmyyyy(today)}) तारखेचे रजेचे नियोजन करता येत नाही "
            f"(शाळा 5:00 वाजता बंद होते). कृपया उद्याची ({_format_ddmmyyyy(window['min_date'])}) किंवा पुढील तारीख निवडा."
        )
    return None


def _parse_iso_date(value):
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def _iter_dates(start_date, end_date):
    days = []
    current = start_date
    while current <= end_date:
        days.append(current)
        current += timedelta(days=1)
    return days


def _load_upload_rows(upload):
    if upload is None:
        return []
    try:
        rows = json.loads(upload.rows_json or "[]")
    except (TypeError, ValueError, json.JSONDecodeError):
        return []
    return [row for row in rows if isinstance(row, dict)]


def _rows_by_teacher(rows):
    by_teacher = {}
    display_by_key = {}
    for row in rows:
        name = _cell_text(row.get("teacher_name"))
        key = _normalize(name)
        if not name or not key:
            continue
        display_by_key.setdefault(key, name)
        by_teacher.setdefault(key, []).append(row)
    return by_teacher, display_by_key


def _is_full_free_teacher(rows, teacher_name):
    teacher_key = _normalize(teacher_name)
    if not teacher_key:
        return False
    for row in rows:
        if _normalize(row.get("teacher_name")) != teacher_key:
            continue
        if row.get("is_full_free_teacher") or _normalize(
            row.get("other_activity")
        ) == _normalize("पूर्णपणे मोकळा शिक्षक (Demo)"):
            return True
    return False


def _full_free_teacher_names(rows):
    names = []
    seen = set()
    for row in rows:
        name = _cell_text(row.get("teacher_name"))
        key = _normalize(name)
        if key and key not in seen and _is_full_free_teacher(rows, name):
            seen.add(key)
            names.append(name)
    return names


def compute_available_substitutes(
    rows,
    leave_teacher_name,
    start_date,
    end_date,
    existing_substitutions=None,
    exclude_teachers=None,
):
    """Find teachers free during the leave teacher's scheduled periods across start..end."""
    by_teacher, display_by_key = _rows_by_teacher(rows)
    leave_key = _normalize(leave_teacher_name)
    if leave_key not in by_teacher:
        return {
            "found": False,
            "leave_periods": [],
            "unique_periods": [],
            "free_teachers_all": [],
            "period_free_teachers": {},
            "sunday_only": False,
        }

    excluded_keys = {leave_key}
    for name in exclude_teachers or ():
        k = _normalize(name)
        if k:
            excluded_keys.add(k)

    active_subs = [
        sub for sub in (existing_substitutions or ())
        if getattr(sub, "is_active", True)
        and sub.start_date <= end_date
        and sub.end_date >= start_date
    ]
    for sub in active_subs:
        excluded_keys.add(_normalize(sub.leave_teacher_name))

    all_dates = _iter_dates(start_date, end_date)
    school_dates = [d for d in all_dates if d.weekday() < 6]
    if not school_dates:
        return {
            "found": True,
            "leave_periods": [],
            "unique_periods": [],
            "free_teachers_all": [],
            "period_free_teachers": {},
            "sunday_only": True,
        }

    # Build leave teacher's scheduled sessions per date.
    leave_sessions_by_date = {}
    leave_periods = []
    unique_periods_map = {}
    for target_date in school_dates:
        weekday_idx = target_date.weekday()
        day_sessions = [
            session
            for row in by_teacher[leave_key]
            for session in teacher_day_sessions_from_row(row, weekday_idx)
        ]
        day_sessions.sort(key=lambda s: (s.get("start_minutes") or 0, s["period"]))
        leave_sessions_by_date[target_date] = day_sessions
        day_label = WEEKDAY_DISPLAY_NAMES[_WEEKDAY_KEYS[weekday_idx]]
        for s in day_sessions:
            leave_periods.append({
                "date": target_date.isoformat(),
                "day": day_label,
                "period": s["period"],
                "start": s["start"],
                "end": s["end"],
                "class_name": s["class_name"],
                "division": s["division"],
                "subject": s["subject"],
            })
            if s["period"] not in unique_periods_map:
                unique_periods_map[s["period"]] = {
                    "period": s["period"],
                    "start": s["start"],
                    "end": s["end"],
                    "class_name": s["class_name"],
                    "division": s["division"],
                    "subject": s["subject"],
                }

    # Helper to compute all busy sessions for a candidate teacher on a given date,
    # including their own timetable AND any active substitution they already took.
    def candidate_busy_sessions(candidate_key, target_date):
        weekday_idx = target_date.weekday()
        busy = [
            session
            for row in by_teacher.get(candidate_key, [])
            for session in teacher_day_sessions_from_row(row, weekday_idx)
        ]
        for sub in active_subs:
            if not (sub.start_date <= target_date <= sub.end_date):
                continue
            if _normalize(sub.substitute_teacher_name) != candidate_key:
                continue
            other_leave_key = _normalize(sub.leave_teacher_name)
            for row in by_teacher.get(other_leave_key, []):
                for session in teacher_day_sessions_from_row(row, weekday_idx):
                    if sub.period_number is None or session["period"] == int(sub.period_number):
                        busy.append(session)
        return busy

    candidate_keys = sorted(
        (key for key in by_teacher if key not in excluded_keys),
        key=lambda k: display_by_key[k],
    )

    free_teachers_all = []
    period_free_teachers = {str(p): [] for p in sorted(unique_periods_map)}

    for candidate_key in candidate_keys:
        candidate_name = display_by_key[candidate_key]
        busy_by_date = {
            d: candidate_busy_sessions(candidate_key, d)
            for d in school_dates
            if leave_sessions_by_date[d]
        }

        free_for_all = True
        for d, l_sessions in leave_sessions_by_date.items():
            if not l_sessions:
                continue
            c_busy = busy_by_date[d]
            if any(_sessions_conflict(ls, cs) for ls in l_sessions for cs in c_busy):
                free_for_all = False
                break
        if free_for_all:
            free_teachers_all.append(candidate_name)

        for p_num in unique_periods_map:
            free_for_period = True
            for d, l_sessions in leave_sessions_by_date.items():
                p_sessions = [ls for ls in l_sessions if ls["period"] == p_num]
                if not p_sessions:
                    continue
                c_busy = busy_by_date[d]
                if any(_sessions_conflict(ls, cs) for ls in p_sessions for cs in c_busy):
                    free_for_period = False
                    break
            if free_for_period:
                period_free_teachers[str(p_num)].append(candidate_name)

    return {
        "found": True,
        "leave_periods": leave_periods,
        "unique_periods": [unique_periods_map[p] for p in sorted(unique_periods_map)],
        "free_teachers_all": free_teachers_all,
        "period_free_teachers": period_free_teachers,
        "sunday_only": False,
    }


def _format_ddmmyyyy(d):
    return d.strftime("%d/%m/%Y")


def _normalize_sms_phone(value):
    digits = re.sub(r"\D", "", _cell_text(value))
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10:
        return "91" + digits
    if 11 <= len(digits) <= 15:
        return digits
    return ""


def send_bulk_smsplans_sms(mobile, message):
    """Send one SMS through BulkSMSPlans without logging credentials or URL."""
    if os.environ.get("REPLIT_DEPLOYMENT") != "1":
        return {"ok": False, "reason": "deployment_required"}

    config = {
        "api_id": os.environ.get("BULKSMSPLANS_API_ID", "").strip(),
        "api_password": os.environ.get("BULKSMSPLANS_API_PASSWORD", "").strip(),
        "sms_type": os.environ.get("BULKSMSPLANS_SMS_TYPE", "Transactional").strip(),
        "sms_encoding": os.environ.get("BULKSMSPLANS_SMS_ENCODING", "Unicode").strip(),
        "sender": os.environ.get("BULKSMSPLANS_SENDER_ID", "").strip(),
    }
    if not all(config.values()) or not mobile or not message:
        return {"ok": False, "reason": "not_configured"}

    params = {
        **config,
        "number": mobile,
        "message": message,
    }
    url = "https://www.bulksmsplans.com/api/send_sms?" + urlencode(params)
    req = Request(url, headers={"Accept": "application/json, text/plain"})
    try:
        with urlopen(req, timeout=15) as response:
            body = response.read(2048).decode("utf-8", errors="replace").strip()
            if not 200 <= response.status < 300:
                return {"ok": False, "reason": "provider_rejected"}
    except (HTTPError, URLError, TimeoutError, OSError):
        return {"ok": False, "reason": "provider_unavailable"}
    except Exception:
        return {"ok": False, "reason": "provider_error"}

    # The published API example does not specify a response schema. Detect
    # explicit rejection text, but never return or log the provider response.
    lowered = body.casefold()
    try:
        decoded = json.loads(body)
    except (TypeError, ValueError):
        decoded = None
    if isinstance(decoded, dict):
        if decoded.get("success") is False or decoded.get("ok") is False:
            return {"ok": False, "reason": "provider_rejected"}
        if decoded.get("error"):
            return {"ok": False, "reason": "provider_rejected"}
        status_value = str(decoded.get("status") or "").casefold()
        if status_value in {"error", "failed", "failure", "rejected"}:
            return {"ok": False, "reason": "provider_rejected"}
    if (
        re.search(r"\b(invalid|unauthorized|insufficient balance|error)\b", lowered)
        or re.match(r"^\s*(fail|failed|failure)\b", lowered)
    ):
        return {"ok": False, "reason": "provider_rejected"}
    return {"ok": True}


def _dlt_var(value, fallback="-", max_len=30):
    cleaned = re.sub(r"\s+", " ", _cell_text(value)).strip()
    if not cleaned:
        return fallback
    if len(cleaned) > max_len:
        return cleaned[:max_len].rstrip() or fallback
    return cleaned


def build_substitution_sms_notifications(
    parsed_entries, schedule_rows, today, department="SCSHS"
):
    """Build Marathi SMS notifications for substitute teacher assignments."""
    by_teacher, _display = _rows_by_teacher(schedule_rows)
    grouped = {}
    skipped = 0

    for entry in parsed_entries:
        leave_rows = by_teacher.get(entry["leave_key"], [])
        teacher_rows = by_teacher.get(entry["sub_key"], [])
        phones = {
            _normalize_sms_phone(row.get("mobile_number"))
            for row in teacher_rows
            if _normalize_sms_phone(row.get("mobile_number"))
        }
        phone = next(iter(phones)) if len(phones) == 1 else ""

        for target_date in _school_dates_between(entry["start_dt"], entry["end_dt"]):
            sessions = [
                session
                for row in leave_rows
                for session in teacher_day_sessions_from_row(row, target_date.weekday())
                if entry["period_num"] is None
                or session["period"] == entry["period_num"]
            ]
            if entry["period_num"] is not None and not sessions:
                sessions = [{
                    "period": entry["period_num"],
                    "start": "",
                    "end": "",
                    "class_name": entry["class_name"],
                    "division": entry["division"],
                    "subject": entry["subject"],
                }]
            if not sessions:
                skipped += 1
                continue

            key = (entry["sub_key"], target_date)
            group = grouped.setdefault(key, {
                "mobile": phone,
                "assignments": [],
            })
            if group["mobile"] != phone:
                group["mobile"] = ""
            for session in sessions:
                assignment = {
                    "leave_name": entry["leave_name"],
                    "class_name": entry["class_name"] or session.get("class_name", ""),
                    "division": entry["division"] or session.get("division", ""),
                    "subject": entry["subject"] or session.get("subject", ""),
                    "period": session["period"],
                    "start": session.get("start", ""),
                    "end": session.get("end", ""),
                }
                if assignment not in group["assignments"]:
                    group["assignments"].append(assignment)

    notifications = []
    for (_sub_key, target_date), group in grouped.items():
        if not group["mobile"]:
            skipped += 1
            continue
        if str(department or "").strip().upper() == "SCSHS":
            date_str = _format_ddmmyyyy(target_date)
            ordered = sorted(
                group["assignments"],
                key=lambda a: (
                    a["period"],
                    a["leave_name"],
                    a["class_name"],
                    a["division"],
                    a["subject"],
                ),
            )
            for assignment in ordered:
                leave_label = _dlt_var(assignment["leave_name"])
                class_label = _dlt_var(" ".join(
                    part for part in (assignment["class_name"], assignment["division"]) if part
                ))
                time_label = ""
                if assignment["start"] and assignment["end"]:
                    time_label = f" ({assignment['start']}-{assignment['end']})"
                period_label = _dlt_var(f"P{assignment['period']}{time_label}")
                subject_label = _dlt_var(assignment["subject"])
                message = (
                    f"नमस्कार सर, दि. {date_str} रोजी {leave_label} रजेवर असल्यामुळे "
                    f"त्यांचा वर्ग {class_label}, तासिका {period_label}, विषय {subject_label} "
                    "हा पर्यायी तास आपल्याला देण्यात आला आहे. धन्यवाद. SCSHSS"
                )
                notifications.append({"mobile": group["mobile"], "message": message})
            continue

        by_leave_teacher = {}
        for assignment in group["assignments"]:
            by_leave_teacher.setdefault(assignment["leave_name"], []).append(assignment)
        date_label = "आज" if target_date == today else f"दि. {_format_ddmmyyyy(target_date)} रोजी"
        details = []
        for leave_name, assignments in by_leave_teacher.items():
            if not leave_name.startswith("श्री"):
                leave_name = f"श्री {leave_name}"
            periods = []
            for assignment in assignments:
                class_label = " ".join(
                    part for part in (assignment["class_name"], assignment["division"]) if part
                )
                time_label = ""
                if assignment["start"] and assignment["end"]:
                    time_label = f" ({assignment['start']}–{assignment['end']})"
                subject_label = f" {assignment['subject']}" if assignment["subject"] else ""
                periods.append(
                    f"{class_label} तासिका P{assignment['period']}{time_label}{subject_label}".strip()
                )
            details.append(
                f"{leave_name} सर रजेवर असल्यामुळे {'; '.join(periods)} "
                "आपल्याला देण्यात आल्या आहेत"
            )
        message = f"नमस्कार सर, {date_label} {'; '.join(details)}. धन्यवाद."
        notifications.append({"mobile": group["mobile"], "message": message})
    return notifications, skipped


def _school_dates_between(start_date, end_date):
    return [d for d in _iter_dates(start_date, end_date) if d.weekday() < 6]


def validate_teacher_leave_conflicts(
    leave_teacher_name,
    start_date,
    end_date,
    existing_substitutions,
    pending_entries=None,
):
    """Return a Marathi error message if teacher already has leave or is substituting on any date."""
    leave_key = _normalize(leave_teacher_name)
    requested_dates = set(_iter_dates(start_date, end_date))
    active_subs = [
        sub for sub in (existing_substitutions or ())
        if getattr(sub, "is_active", True)
        and sub.start_date <= end_date
        and sub.end_date >= start_date
    ]

    # 1. Already on leave on overlapping date(s) in saved records
    already_leave_dates = set()
    for sub in active_subs:
        if _normalize(sub.leave_teacher_name) == leave_key:
            for d in _iter_dates(sub.start_date, sub.end_date):
                if d in requested_dates:
                    already_leave_dates.add(d)
    if already_leave_dates:
        date_list = ", ".join(_format_ddmmyyyy(d) for d in sorted(already_leave_dates))
        return (
            f"{leave_teacher_name} यांना {date_list} रोजी आधीच रजा दिली आहे. "
            f"एकाच शिक्षकाला त्याच तारखेला पुन्हा रजा देता येणार नाही."
        )

    # 2. Already assigned as substitute for another teacher on overlapping date(s) in saved records
    sub_conflicts = []
    for sub in active_subs:
        if _normalize(sub.substitute_teacher_name) == leave_key:
            overlap = sorted(
                d for d in _iter_dates(sub.start_date, sub.end_date)
                if d in requested_dates
            )
            if overlap:
                period_txt = f"तासिका {sub.period_number}" if sub.period_number else "सर्व तासिका"
                sub_conflicts.append(
                    f"{_format_ddmmyyyy(overlap[0])} रोजी {sub.leave_teacher_name} यांच्या जागी पर्यायी तास ({period_txt})"
                )
    if sub_conflicts:
        return (
            f"{leave_teacher_name} यांना {sub_conflicts[0]} दिला आहे. "
            f"त्यांना रजा देण्यापूर्वी आधी तो पर्यायी तास रद्द करा."
        )

    # 3. Also check unsaved pending rows passed from UI
    for entry in (pending_entries or ()):
        if not isinstance(entry, dict):
            continue
        p_start = _parse_iso_date(entry.get("start_date"))
        p_end = _parse_iso_date(entry.get("end_date") or entry.get("start_date"))
        if p_start is None or p_end is None:
            continue
        overlap = sorted(
            d for d in _iter_dates(p_start, p_end) if d in requested_dates
        )
        if not overlap:
            continue
        p_leave = _cell_text(entry.get("leave_teacher_name"))
        p_sub = _cell_text(entry.get("substitute_teacher_name"))
        if p_leave and _normalize(p_leave) == leave_key:
            return (
                f"{leave_teacher_name} यांची {_format_ddmmyyyy(overlap[0])} रोजीची रजा "
                f"वरच्या ओळीत आधीच निवडलेली आहे. एकाच तारखेला पुन्हा रजा देता येणार नाही."
            )
        if p_sub and _normalize(p_sub) == leave_key:
            for_whom = f" ({p_leave} यांच्या जागी)" if p_leave else ""
            return (
                f"{leave_teacher_name} यांना {_format_ddmmyyyy(overlap[0])} रोजी वरच्या ओळीत "
                f"पर्यायी तास{for_whom} दिला आहे. त्यांना रजा देण्यापूर्वी आधी तो पर्यायी तास काढा किंवा बदला."
            )
    return None


def _distinct_leave_dates_for_teacher(teacher_name, substitutions):
    """Distinct school dates (Mon-Sat) on which teacher_name is on leave."""
    key = _normalize(teacher_name)
    dates = set()
    for sub in (substitutions or ()):
        if not getattr(sub, "is_active", True):
            continue
        if _normalize(sub.leave_teacher_name) != key:
            continue
        for d in _school_dates_between(sub.start_date, sub.end_date):
            dates.add(d)
    return dates


def validate_daily_teacher_leave_cap(
    leave_teacher_name,
    start_date,
    end_date,
    existing_substitutions,
    limit_setting,
    pending_entries=None,
):
    """Enforce optional cap on total distinct teachers on leave on any single date."""
    if limit_setting is None:
        return None
    max_per_day = getattr(limit_setting, "max_teachers_per_day", None) or 0
    if max_per_day <= 0:
        return None

    leave_key = _normalize(leave_teacher_name)
    for d in _school_dates_between(start_date, end_date):
        teachers_on_day = set()
        for sub in (existing_substitutions or ()):
            if not getattr(sub, "is_active", True):
                continue
            if sub.start_date <= d <= sub.end_date:
                k = _normalize(sub.leave_teacher_name)
                if k:
                    teachers_on_day.add(k)
        for entry in (pending_entries or ()):
            if not isinstance(entry, dict):
                continue
            p_start = _parse_iso_date(entry.get("start_date"))
            p_end = _parse_iso_date(entry.get("end_date") or entry.get("start_date"))
            if p_start is None or p_end is None or not (p_start <= d <= p_end):
                continue
            k = _normalize(entry.get("leave_teacher_name"))
            if k:
                teachers_on_day.add(k)
        if leave_key not in teachers_on_day and len(teachers_on_day) >= max_per_day:
            return (
                f"दिनांक {_format_ddmmyyyy(d)} रोजी एका दिवशी कमाल {max_per_day} शिक्षकांनाच रजा देण्याची मर्यादा आहे "
                f"(आधीच {len(teachers_on_day)} शिक्षक रजेवर आहेत). त्यापेक्षा जास्त शिक्षकांना त्या दिवशी रजा देता येणार नाही."
            )
    return None


def validate_teacher_leave_limits(
    leave_teacher_name,
    start_date,
    end_date,
    existing_substitutions,
    limit_setting,
):
    """Enforce optional weekly, monthly, and yearly distinct leave-day caps."""
    if limit_setting is None:
        return None
    max_week = getattr(limit_setting, "max_per_week", None) or 0
    max_month = getattr(limit_setting, "max_per_month", None) or 0
    max_year = getattr(limit_setting, "max_per_year", None) or 0
    if not (max_week or max_month or max_year):
        return None

    existing_dates = _distinct_leave_dates_for_teacher(
        leave_teacher_name, existing_substitutions
    )
    new_dates = set(_school_dates_between(start_date, end_date))
    combined = existing_dates | new_dates

    if max_week > 0:
        for d in sorted(new_dates):
            iso_key = d.isocalendar()[:2]
            week_existing = sum(1 for x in existing_dates if x.isocalendar()[:2] == iso_key)
            week_total = sum(1 for x in combined if x.isocalendar()[:2] == iso_key)
            if week_total > max_week:
                return (
                    f"{leave_teacher_name} यांची आठवड्याची रजा मर्यादा ({max_week} दिवस) "
                    f"ओलांडली जात आहे (या आठवड्यात आधीच्या रजा: {week_existing} दिवस)."
                )

    if max_month > 0:
        for d in sorted(new_dates):
            month_key = (d.year, d.month)
            month_existing = sum(1 for x in existing_dates if (x.year, x.month) == month_key)
            month_total = sum(1 for x in combined if (x.year, x.month) == month_key)
            if month_total > max_month:
                return (
                    f"{leave_teacher_name} यांची महिन्याची रजा मर्यादा ({max_month} दिवस) "
                    f"ओलांडली जात आहे (या महिन्यात आधीच्या रजा: {month_existing} दिवस)."
                )

    if max_year > 0 and len(combined) > max_year:
        return (
            f"{leave_teacher_name} यांची वार्षिक रजा मर्यादा ({max_year} दिवस) "
            f"ओलांडली जात आहे (आतापर्यंतच्या रजा: {len(existing_dates)} दिवस)."
        )
    return None


def build_daily_substitution_report(rows, target_date, substitutions):
    """Build A4-ready daily substitution rows with P1/P2, timing, class & division."""
    by_teacher, _display = _rows_by_teacher(rows)
    weekday_idx = target_date.weekday()
    report_rows = []
    for sub in (substitutions or ()):
        if not getattr(sub, "is_active", True):
            continue
        if not (sub.start_date <= target_date <= sub.end_date):
            continue
        leave_key = _normalize(sub.leave_teacher_name)
        teacher_sessions = []
        if weekday_idx < 6:
            teacher_sessions = [
                s for row in by_teacher.get(leave_key, [])
                for s in teacher_day_sessions_from_row(row, weekday_idx)
            ]
            teacher_sessions.sort(key=lambda s: (s.get("start_minutes") or 0, s["period"]))

        if not _cell_text(sub.substitute_teacher_name):
            report_rows.append({
                "leave_teacher_name": sub.leave_teacher_name,
                "substitute_teacher_name": "",
                "class_name": "",
                "division": "",
                "subject": "",
                "period": "फक्त रजेची नोंद",
                "period_number": 0,
                "timing": "",
                "date": _format_ddmmyyyy(target_date),
            })
            continue

        if sub.period_number is not None:
            matched = [s for s in teacher_sessions if s["period"] == int(sub.period_number)]
            if matched:
                for s in matched:
                    report_rows.append({
                        "leave_teacher_name": sub.leave_teacher_name,
                        "substitute_teacher_name": sub.substitute_teacher_name,
                        "class_name": s["class_name"] or sub.class_name or "",
                        "division": s["division"] or sub.division or "",
                        "subject": s["subject"] or sub.subject or "",
                        "period": f"P{s['period']}",
                        "period_number": s["period"],
                        "timing": f"{s['start']} - {s['end']}" if s["start"] and s["end"] else "",
                        "date": _format_ddmmyyyy(target_date),
                    })
            else:
                report_rows.append({
                    "leave_teacher_name": sub.leave_teacher_name,
                    "substitute_teacher_name": sub.substitute_teacher_name,
                    "class_name": sub.class_name or "",
                    "division": sub.division or "",
                    "subject": sub.subject or "",
                    "period": f"P{sub.period_number}",
                    "period_number": int(sub.period_number),
                    "timing": "",
                    "date": _format_ddmmyyyy(target_date),
                })
        else:
            if teacher_sessions:
                for s in teacher_sessions:
                    report_rows.append({
                        "leave_teacher_name": sub.leave_teacher_name,
                        "substitute_teacher_name": sub.substitute_teacher_name,
                        "class_name": s["class_name"],
                        "division": s["division"],
                        "subject": s["subject"],
                        "period": f"P{s['period']}",
                        "period_number": s["period"],
                        "timing": f"{s['start']} - {s['end']}" if s["start"] and s["end"] else "",
                        "date": _format_ddmmyyyy(target_date),
                    })
            else:
                report_rows.append({
                    "leave_teacher_name": sub.leave_teacher_name,
                    "substitute_teacher_name": sub.substitute_teacher_name,
                    "class_name": sub.class_name or "",
                    "division": sub.division or "",
                    "subject": sub.subject or "",
                    "period": "सर्व तासिका",
                    "period_number": 0,
                    "timing": "",
                    "date": _format_ddmmyyyy(target_date),
                })

    report_rows.sort(key=lambda r: (r["leave_teacher_name"], r["period_number"]))
    return report_rows


def build_teacher_leave_report(teacher_name, substitutions, today, limit_setting=None):
    """Build date-by-date leave history and week/month/year totals for one teacher."""
    key = _normalize(teacher_name)
    by_date = {}
    for sub in (substitutions or ()):
        if not getattr(sub, "is_active", True):
            continue
        if _normalize(sub.leave_teacher_name) != key:
            continue
        for d in _school_dates_between(sub.start_date, sub.end_date):
            entry = by_date.setdefault(d, {"substitutes": [], "details": []})
            if sub.substitute_teacher_name and sub.substitute_teacher_name not in entry["substitutes"]:
                entry["substitutes"].append(sub.substitute_teacher_name)
            if not sub.substitute_teacher_name:
                detail = "फक्त रजेची नोंद (पर्यायी तास नाही)"
                if detail not in entry["details"]:
                    entry["details"].append(detail)
                continue
            p_label = f"P{sub.period_number}" if sub.period_number else "सर्व तासिका"
            cls = " ".join(x for x in (sub.class_name, sub.division) if x)
            detail = f"{p_label} → {sub.substitute_teacher_name}" + (f" ({cls})" if cls else "")
            if detail not in entry["details"]:
                entry["details"].append(detail)

    all_dates = sorted(by_date.keys(), reverse=True)
    records = []
    for d in all_dates:
        day_label = WEEKDAY_DISPLAY_NAMES[_WEEKDAY_KEYS[d.weekday()]]
        status = "पूर्ण झाले" if d < today else ("सक्रिय" if d == today else "आगामी")
        records.append({
            "date": _format_ddmmyyyy(d),
            "iso_date": d.isoformat(),
            "day": day_label,
            "substitutes": ", ".join(by_date[d]["substitutes"]),
            "details": "; ".join(by_date[d]["details"]),
            "status": status,
        })

    iso_now = today.isocalendar()[:2]
    month_now = (today.year, today.month)
    return {
        "teacher_name": teacher_name,
        "records": records,
        "counts": {
            "this_week": sum(1 for d in by_date if d.isocalendar()[:2] == iso_now),
            "this_month": sum(1 for d in by_date if (d.year, d.month) == month_now),
            "this_year": len(by_date),
        },
        "limits": {
            "max_per_week": getattr(limit_setting, "max_per_week", None) if limit_setting else None,
            "max_per_month": getattr(limit_setting, "max_per_month", None) if limit_setting else None,
            "max_per_year": getattr(limit_setting, "max_per_year", None) if limit_setting else None,
        },
    }


def register_education_teacher_schedule_routes(
    app, db, upload_model, helpers, substitution_model=None, leave_limit_model=None,
    exclusion_model=None,
):
    """Register authenticated template/upload/status endpoints."""
    bp = Blueprint("education_teacher_schedule", __name__)
    caller_department = helpers["caller_department"]
    cur_report_year = helpers["cur_report_year"]
    report_years = tuple(helpers["report_years"])
    planner_years = tuple(dict.fromkeys(PLANNER_ACADEMIC_YEARS + report_years))
    sms_sender = helpers.get("sms_sender")

    def authorize():
        department = caller_department()
        if department not in EDUCATION_DEPARTMENTS:
            return None, (
                jsonify({"success": False, "message": "शैक्षणिक विभागाच्या admin login मधून प्रवेश करा."}),
                403,
            )
        return department, None

    @bp.get("/api/education-teacher-schedule/template")
    def teacher_schedule_template():
        _department, error = authorize()
        if error:
            return error
        return send_file(
            build_teacher_schedule_template(),
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name="Teacher_Schedule_Template.xlsx",
        )

    @bp.get("/api/education-teacher-schedule/current")
    def current_teacher_schedule():
        department, error = authorize()
        if error:
            return error
        year = str(request.args.get("academic_year") or cur_report_year())
        if year not in report_years:
            return jsonify({"success": False, "message": "योग्य शैक्षणिक वर्ष निवडा."}), 400
        upload = latest_schedule_upload(upload_model, department, year)
        if upload is None:
            return jsonify({
                "success": True,
                "uploaded": False,
                "department": department,
                "academic_year": year,
            })
        return jsonify({
            "success": True,
            "uploaded": True,
            "department": department,
            "academic_year": year,
            "version": upload.version,
            "filename": upload.filename,
            "row_count": upload.row_count,
            "uploaded_at": upload.created_at.isoformat() if upload.created_at else "",
        })

    @bp.post("/api/education-teacher-schedule/upload")
    def upload_teacher_schedule():
        department, error = authorize()
        if error:
            return error
        file = request.files.get("file")
        if file is None or not file.filename:
            return jsonify({"success": False, "message": "Excel फाइल निवडा."}), 400
        if not file.filename.lower().endswith(".xlsx"):
            return jsonify({"success": False, "message": "फक्त .xlsx template फाइल मान्य आहे."}), 400
        year = str(request.form.get("academic_year") or cur_report_year())
        if year not in report_years:
            return jsonify({"success": False, "message": "योग्य शैक्षणिक वर्ष निवडा."}), 400
        content = file.read(MAX_UPLOAD_BYTES + 1)
        if len(content) > MAX_UPLOAD_BYTES:
            return jsonify({"success": False, "message": "फाइल 5 MB पेक्षा लहान असावी."}), 413
        try:
            rows = parse_teacher_schedule_workbook(
                BytesIO(content), allow_nonclass_rows=(department == "SCSHS")
            )
        except ValueError as exc:
            return jsonify({"success": False, "message": str(exc)}), 400

        try:
            versions = (
                upload_model.query.execution_options(include_all_years=True)
                .filter_by(department=department, academic_year=year)
                .with_for_update()
                .all()
            )
            version = max((row.version for row in versions), default=0) + 1
            upload = upload_model(
                department=department,
                academic_year=year,
                version=version,
                filename=secure_filename(file.filename)[:200] or "Teacher_Schedule.xlsx",
                rows_json=json.dumps(rows, ensure_ascii=False),
                row_count=len(rows),
                uploaded_by=str(helpers.get("uploader_name", lambda: "")() or "")[:120],
            )
            db.session.add(upload)
            db.session.commit()
        except Exception:
            db.session.rollback()
            app.logger.exception("Teacher schedule upload save failed")
            return jsonify({"success": False, "message": "वेळापत्रक जतन करता आले नाही; आधीची आवृत्ती सुरक्षित आहे."}), 500

        return jsonify({
            "success": True,
            "message": "नवीन वेळापत्रक सक्रिय झाले; आधीची आवृत्ती सुरक्षित संग्रहात आहे.",
            "department": department,
            "academic_year": year,
            "version": version,
            "row_count": len(rows),
            "rows_without_complete_class": sum(
                1 for row in rows
                if not row.get("class_name") or not row.get("division")
            ),
        })

    @bp.post("/api/education-teacher-schedule/free-teacher")
    def add_free_teacher_to_schedule():
        department, error = authorize()
        if error:
            return error
        if department != "SCSHS":
            return jsonify({
                "success": False,
                "message": "पूर्ण मोकळा शिक्षक जोडण्याची सुविधा सध्या SCSHS साठीच आहे.",
            }), 403

        payload = request.get_json(silent=True) or {}
        year = str(payload.get("academic_year") or cur_report_year())
        if year not in report_years:
            return jsonify({"success": False, "message": "योग्य शैक्षणिक वर्ष निवडा."}), 400

        teacher_name = _cell_text(payload.get("teacher_name"))[:120]
        raw_mobile = _cell_text(payload.get("mobile_number"))
        mobile_digits = re.sub(r"\D", "", raw_mobile)
        valid_indian_mobile = (
            len(mobile_digits) == 10
            and mobile_digits[0] in "6789"
        ) or (
            len(mobile_digits) == 12
            and mobile_digits.startswith("91")
            and mobile_digits[2] in "6789"
        )
        if not teacher_name:
            return jsonify({"success": False, "message": "शिक्षकाचे नाव लिहा."}), 400
        if not valid_indian_mobile:
            return jsonify({
                "success": False,
                "message": "वैध 10 अंकी भारतीय मोबाइल क्रमांक लिहा.",
            }), 400

        try:
            versions = (
                upload_model.query.execution_options(include_all_years=True)
                .filter_by(department=department, academic_year=year)
                .with_for_update()
                .all()
            )
        except Exception:
            return jsonify({
                "success": False,
                "message": "वेळापत्रक आवृत्ती तपासता आली नाही; कोणताही बदल केला नाही.",
            }), 500
        upload = max(versions, key=lambda item: (item.version, item.id), default=None)
        if upload is None:
            return jsonify({
                "success": False,
                "message": "या शैक्षणिक वर्षाचे वेळापत्रक अपलोड केलेले नाही.",
            }), 400
        try:
            rows = json.loads(upload.rows_json or "[]")
        except (TypeError, ValueError, json.JSONDecodeError):
            return jsonify({
                "success": False,
                "message": "सध्याच्या वेळापत्रकातील माहिती वाचता आली नाही; कोणताही बदल केला नाही.",
            }), 409
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            return jsonify({
                "success": False,
                "message": "सध्याच्या वेळापत्रकातील माहिती तपासणे आवश्यक आहे; कोणताही बदल केला नाही.",
            }), 409

        name_key = _normalize(teacher_name)
        for existing_row in rows:
            if _normalize(existing_row.get("teacher_name")) != name_key:
                continue
            existing_mobile = _normalize_sms_phone(existing_row.get("mobile_number"))
            requested_mobile = _normalize_sms_phone(mobile_digits)
            if existing_mobile and existing_mobile == requested_mobile:
                return jsonify({
                    "success": True,
                    "already_exists": True,
                    "message": "हे नाव आणि मोबाइल क्रमांक आधीपासून वेळापत्रकात आहेत.",
                    "row_count": upload.row_count,
                    "version": upload.version,
                })
            return jsonify({
                "success": False,
                "message": "हे नाव आधीपासून वेळापत्रकात आहे; duplicate entry टाळण्यासाठी आधीची नोंद तपासा.",
            }), 409

        rows.append({
            "no": str(len(rows) + 1),
            "teacher_name": teacher_name,
            "mobile_number": mobile_digits,
            "total_classes": "",
            "class_name": "",
            "division": "",
            "subject": "",
            "class_timing": "",
            "other_activity": "पूर्णपणे मोकळा शिक्षक (Demo)",
            "is_full_free_teacher": True,
            "extra_classes": "",
            **{key: "" for key, _label in WEEKDAY_COLUMNS},
        })

        try:
            version = max((item.version for item in versions), default=0) + 1
            new_upload = upload_model(
                department=department,
                academic_year=year,
                version=version,
                filename="Free_Teacher_Addition",
                rows_json=json.dumps(rows, ensure_ascii=False),
                row_count=len(rows),
                uploaded_by=str(helpers.get("uploader_name", lambda: "")() or "")[:120],
            )
            db.session.add(new_upload)
            db.session.commit()
        except Exception:
            db.session.rollback()
            app.logger.exception("Free teacher schedule addition failed")
            return jsonify({
                "success": False,
                "message": "नवीन आवृत्ती जतन करता आली नाही; आधीचे वेळापत्रक सुरक्षित आहे.",
            }), 500

        return jsonify({
            "success": True,
            "already_exists": False,
            "message": "मोकळा शिक्षक जोडला. आधीची वेळापत्रक आवृत्ती सुरक्षित संग्रहात ठेवली आहे.",
            "row_count": len(rows),
            "version": version,
            "free_teachers": _full_free_teacher_names(rows),
        })

    @bp.delete("/api/education-teacher-schedule/free-teacher")
    def remove_free_teacher_from_schedule():
        department, error = authorize()
        if error:
            return error
        if department != "SCSHS":
            return jsonify({
                "success": False,
                "message": "पूर्ण मोकळा शिक्षक काढण्याची सुविधा सध्या SCSHS साठीच आहे.",
            }), 403
        payload = request.get_json(silent=True) or {}
        year = str(payload.get("academic_year") or cur_report_year())
        if year not in report_years:
            return jsonify({"success": False, "message": "योग्य शैक्षणिक वर्ष निवडा."}), 400
        teacher_name = _cell_text(payload.get("teacher_name"))
        teacher_key = _normalize(teacher_name)
        if not teacher_key:
            return jsonify({"success": False, "message": "शिक्षक निवडा."}), 400

        try:
            versions = (
                upload_model.query.execution_options(include_all_years=True)
                .filter_by(department=department, academic_year=year)
                .with_for_update()
                .all()
            )
        except Exception:
            return jsonify({
                "success": False,
                "message": "वेळापत्रक आवृत्ती तपासता आली नाही; कोणताही बदल केला नाही.",
            }), 500
        upload = max(versions, key=lambda item: (item.version, item.id), default=None)
        if upload is None:
            return jsonify({"success": False, "message": "या शैक्षणिक वर्षाचे वेळापत्रक अपलोड केलेले नाही."}), 400
        try:
            rows = json.loads(upload.rows_json or "[]")
        except (TypeError, ValueError, json.JSONDecodeError):
            return jsonify({
                "success": False,
                "message": "सध्याच्या वेळापत्रकातील माहिती वाचता आली नाही; कोणताही बदल केला नाही.",
            }), 409
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            return jsonify({
                "success": False,
                "message": "सध्याच्या वेळापत्रकातील माहिती तपासणे आवश्यक आहे; कोणताही बदल केला नाही.",
            }), 409

        matches = [
            row for row in rows
            if _normalize(row.get("teacher_name")) == teacher_key
            and (
                row.get("is_full_free_teacher")
                or _normalize(row.get("other_activity"))
                == _normalize("पूर्णपणे मोकळा शिक्षक (Demo)")
            )
        ]
        if not matches:
            return jsonify({
                "success": False,
                "message": "हा पूर्ण मोकळा शिक्षक वेळापत्रकात सापडला नाही.",
            }), 404
        new_rows = [
            row for row in rows
            if not (
                _normalize(row.get("teacher_name")) == teacher_key
                and (
                    row.get("is_full_free_teacher")
                    or _normalize(row.get("other_activity"))
                    == _normalize("पूर्णपणे मोकळा शिक्षक (Demo)")
                )
            )
        ]
        try:
            version = max((item.version for item in versions), default=0) + 1
            new_upload = upload_model(
                department=department,
                academic_year=year,
                version=version,
                filename="Free_Teacher_Removal",
                rows_json=json.dumps(new_rows, ensure_ascii=False),
                row_count=len(new_rows),
                uploaded_by=str(helpers.get("uploader_name", lambda: "")() or "")[:120],
            )
            db.session.add(new_upload)
            db.session.commit()
        except Exception:
            db.session.rollback()
            app.logger.exception("Free teacher schedule removal failed")
            return jsonify({
                "success": False,
                "message": "नवीन आवृत्ती जतन करता आली नाही; आधीचे वेळापत्रक सुरक्षित आहे.",
            }), 500
        return jsonify({
            "success": True,
            "message": "पूर्ण मोकळा शिक्षक चालू वेळापत्रकातून काढला. आधीची आवृत्ती सुरक्षित संग्रहात आहे.",
            "row_count": len(new_rows),
            "version": version,
            "free_teachers": _full_free_teacher_names(new_rows),
        })

    if substitution_model is not None:
        def ensure_substitution_table():
            from sqlalchemy import inspect as sa_inspect, text as sa_text

            for model in (substitution_model, leave_limit_model, exclusion_model):
                if model is None:
                    continue
                try:
                    table = getattr(model, "__table__", None)
                    engine = getattr(db, "engine", None)
                    if table is not None and engine is not None:
                        table.create(bind=engine, checkfirst=True)
                except Exception:
                    pass
            if leave_limit_model is not None:
                try:
                    engine = getattr(db, "engine", None)
                    if engine is not None:
                        cols = {
                            c["name"]
                            for c in sa_inspect(engine).get_columns("teacher_leave_limit_settings")
                        }
                        if "max_teachers_per_day" not in cols:
                            with engine.begin() as conn:
                                conn.execute(sa_text(
                                    "ALTER TABLE teacher_leave_limit_settings ADD COLUMN max_teachers_per_day INTEGER"
                                ))
                except Exception:
                    pass

        def get_leave_limit(department, year):
            if leave_limit_model is None:
                return None
            return leave_limit_model.query.filter_by(
                department=department, academic_year=year
            ).first()

        def serialize_limits(setting):
            return {
                "max_per_week": setting.max_per_week if setting else None,
                "max_per_month": setting.max_per_month if setting else None,
                "max_per_year": setting.max_per_year if setting else None,
                "max_teachers_per_day": getattr(setting, "max_teachers_per_day", None) if setting else None,
            }

        def get_excluded_teacher_records(department, year):
            if exclusion_model is None:
                return []
            return exclusion_model.query.filter_by(
                department=department, academic_year=year
            ).all()

        def serialize_exclusions(records):
            return [
                {"id": record.id, "teacher_name": record.teacher_name}
                for record in records
            ]

        def get_department_display_name(department):
            dept_name = department
            dept_model = helpers.get("department_model")
            if dept_model is not None:
                try:
                    dept_obj = dept_model.query.filter_by(code=department).first()
                    if dept_obj:
                        dept_name = dept_obj.marathi_name or dept_obj.name or department
                except Exception:
                    pass
            return dept_name

        def serialize_substitution(sub, today, now_ist=None):
            if sub.end_date < today:
                status = "completed"
            elif sub.start_date > today:
                status = "upcoming"
            else:
                status = "active"
            return {
                "id": sub.id,
                "department": sub.department,
                "academic_year": sub.academic_year,
                "leave_teacher_name": sub.leave_teacher_name,
                "substitute_teacher_name": sub.substitute_teacher_name,
                "leave_only": (
                    not _cell_text(sub.substitute_teacher_name)
                    and sub.period_number is None
                ),
                "start_date": sub.start_date.isoformat(),
                "end_date": sub.end_date.isoformat(),
                "period_number": sub.period_number,
                "class_name": sub.class_name or "",
                "division": sub.division or "",
                "subject": sub.subject or "",
                "status": status,
                "can_cancel": can_cancel_substitution(sub, now_ist=now_ist),
                "created_at": sub.created_at.isoformat() if sub.created_at else "",
            }

        @bp.get("/api/teacher-substitutions/bootstrap")
        def teacher_substitutions_bootstrap():
            department, error = authorize()
            if error:
                return error
            ensure_substitution_table()
            year = str(request.args.get("academic_year") or cur_report_year())
            if year not in planner_years:
                return jsonify({"success": False, "message": "योग्य शैक्षणिक वर्ष निवडा."}), 400
            upload = latest_schedule_upload(upload_model, department, year)
            rows = _load_upload_rows(upload)
            _by_teacher, display_by_key = _rows_by_teacher(rows)
            teachers = sorted(display_by_key.values())
            now_ist = _school_now()
            today = now_ist.date()
            date_window = planning_date_window(now_ist=now_ist)
            saved_rows = (
                substitution_model.query
                .filter_by(department=department, academic_year=year, is_active=True)
                .order_by(substitution_model.start_date.desc(), substitution_model.id.desc())
                .all()
            )
            front_page_rows = [sub for sub in saved_rows if sub.end_date >= today]
            limit_setting = get_leave_limit(department, year)
            exclusions = get_excluded_teacher_records(department, year)
            return jsonify({
                "success": True,
                "department": department,
                "department_name": get_department_display_name(department),
                "academic_year": year,
                "today": today.isoformat(),
                "min_date": date_window["min_date"].isoformat(),
                "default_date": date_window["default_date"].isoformat(),
                "after_cutoff": date_window["after_cutoff"],
                "cutoff_hour": date_window["cutoff_hour"],
                "current_time_ist": date_window["current_time_ist"],
                "uploaded": upload is not None,
                "teachers": teachers,
                "free_teachers": _full_free_teacher_names(rows),
                "saved": [serialize_substitution(sub, today, now_ist=now_ist) for sub in front_page_rows],
                "leave_limits": serialize_limits(limit_setting),
                "exclusions": serialize_exclusions(exclusions),
            })

        @bp.post("/api/teacher-substitutions/exclusions")
        def teacher_substitutions_add_exclusion():
            department, error = authorize()
            if error:
                return error
            ensure_substitution_table()
            if exclusion_model is None:
                return jsonify({"success": False, "message": "ही सुविधा उपलब्ध नाही."}), 503
            payload = request.get_json(silent=True) or {}
            year = str(payload.get("academic_year") or cur_report_year())
            if year not in planner_years:
                return jsonify({"success": False, "message": "योग्य शैक्षणिक वर्ष निवडा."}), 400
            requested_name = _cell_text(payload.get("teacher_name"))
            if not requested_name:
                return jsonify({"success": False, "message": "शिक्षक निवडा."}), 400
            upload = latest_schedule_upload(upload_model, department, year)
            if upload is None:
                return jsonify({"success": False, "message": "या विभागाचे वेळापत्रक अपलोड केलेले नाही."}), 400
            _by_teacher, display_by_key = _rows_by_teacher(_load_upload_rows(upload))
            teacher_key = _normalize(requested_name)
            canonical_name = display_by_key.get(teacher_key)
            if not canonical_name:
                return jsonify({"success": False, "message": "शिक्षक अपलोड केलेल्या वेळापत्रकात सापडला नाही."}), 404

            records = get_excluded_teacher_records(department, year)
            if any(_normalize(record.teacher_name) == teacher_key for record in records):
                return jsonify({
                    "success": True,
                    "already_exists": True,
                    "message": "हा शिक्षक आधीपासून अतिरिक्त तासांच्या यादीतून वगळला आहे.",
                    "exclusions": serialize_exclusions(records),
                })

            record = exclusion_model(
                department=department,
                academic_year=year,
                teacher_name=canonical_name,
                created_by=str(helpers.get("uploader_name", lambda: "")() or "")[:120],
            )
            try:
                db.session.add(record)
                db.session.commit()
            except Exception:
                db.session.rollback()
                app.logger.exception("Teacher substitution exclusion save failed")
                return jsonify({
                    "success": False,
                    "message": "शिक्षकाची नोंद जतन करता आली नाही.",
                }), 500
            records = get_excluded_teacher_records(department, year)
            return jsonify({
                "success": True,
                "already_exists": False,
                "message": "शिक्षक अतिरिक्त तासांच्या पर्यायांतून वगळला.",
                "exclusions": serialize_exclusions(records),
            })

        @bp.delete("/api/teacher-substitutions/exclusions/<int:exclusion_id>")
        def teacher_substitutions_remove_exclusion(exclusion_id):
            department, error = authorize()
            if error:
                return error
            ensure_substitution_table()
            if exclusion_model is None:
                return jsonify({"success": False, "message": "ही सुविधा उपलब्ध नाही."}), 503
            year = str(request.args.get("academic_year") or cur_report_year())
            if year not in planner_years:
                return jsonify({"success": False, "message": "योग्य शैक्षणिक वर्ष निवडा."}), 400
            record = exclusion_model.query.filter_by(
                id=exclusion_id, department=department, academic_year=year
            ).first()
            if record is None:
                return jsonify({"success": False, "message": "ही नोंद सापडली नाही."}), 404
            try:
                db.session.delete(record)
                db.session.commit()
            except Exception:
                db.session.rollback()
                app.logger.exception("Teacher substitution exclusion removal failed")
                return jsonify({"success": False, "message": "शिक्षकाची नोंद काढता आली नाही."}), 500
            records = get_excluded_teacher_records(department, year)
            return jsonify({
                "success": True,
                "message": "शिक्षक पुन्हा मोकळ्या पर्यायांच्या यादीत दिसेल.",
                "exclusions": serialize_exclusions(records),
            })

        @bp.post("/api/teacher-substitutions/available")
        def teacher_substitutions_available():
            department, error = authorize()
            if error:
                return error
            ensure_substitution_table()
            payload = request.get_json(silent=True) or {}
            year = str(payload.get("academic_year") or cur_report_year())
            if year not in planner_years:
                return jsonify({"success": False, "message": "योग्य शैक्षणिक वर्ष निवडा."}), 400
            leave_teacher = _cell_text(payload.get("leave_teacher_name"))
            start_dt = _parse_iso_date(payload.get("start_date"))
            end_dt = _parse_iso_date(payload.get("end_date") or payload.get("start_date"))
            if not leave_teacher or start_dt is None or end_dt is None:
                return jsonify({"success": False, "message": "रजेवरील शिक्षक व दिनांक निवडा."}), 400
            if end_dt < start_dt:
                return jsonify({"success": False, "message": "शेवटची तारीख सुरुवातीच्या तारखेपेक्षा आधी असू शकत नाही."}), 400
            if (end_dt - start_dt).days > 31:
                return jsonify({"success": False, "message": "एकावेळी जास्तीत जास्त 31 दिवसांचा कालावधी निवडता येतो."}), 400
            date_err = validate_planning_date(start_dt)
            if date_err:
                return jsonify({"success": False, "blocked": True, "message": date_err}), 409

            upload = latest_schedule_upload(upload_model, department, year)
            if upload is None:
                return jsonify({"success": False, "message": "या विभागाचे वेळापत्रक अपलोड केलेले नाही."}), 400
            rows = _load_upload_rows(upload)
            existing = (
                substitution_model.query
                .filter_by(department=department, academic_year=year, is_active=True)
                .all()
            )
            pending_entries = payload.get("pending_entries") or []
            conflict_msg = validate_teacher_leave_conflicts(
                leave_teacher, start_dt, end_dt, existing, pending_entries=pending_entries
            )
            if conflict_msg:
                return jsonify({
                    "success": False,
                    "blocked": True,
                    "message": conflict_msg,
                }), 409

            limit_setting = get_leave_limit(department, year)
            limit_msg = validate_teacher_leave_limits(
                leave_teacher, start_dt, end_dt, existing, limit_setting
            )
            if limit_msg:
                return jsonify({
                    "success": False,
                    "blocked": True,
                    "message": limit_msg,
                }), 409

            daily_cap_msg = validate_daily_teacher_leave_cap(
                leave_teacher, start_dt, end_dt, existing, limit_setting,
                pending_entries=pending_entries,
            )
            if daily_cap_msg:
                return jsonify({
                    "success": False,
                    "blocked": True,
                    "message": daily_cap_msg,
                }), 409

            exclude_teachers = payload.get("exclude_teachers") or []
            exclude_teachers.extend(
                record.teacher_name
                for record in get_excluded_teacher_records(department, year)
            )
            result = compute_available_substitutes(
                rows,
                leave_teacher,
                start_dt,
                end_dt,
                existing_substitutions=existing,
                exclude_teachers=exclude_teachers,
            )
            if not result["found"]:
                return jsonify({"success": False, "message": "निवडलेला शिक्षक अपलोड केलेल्या वेळापत्रकात सापडला नाही."}), 404
            result["leave_only_allowed"] = (
                not result["unique_periods"]
                and not result["sunday_only"]
                and _is_full_free_teacher(rows, leave_teacher)
            )
            return jsonify({"success": True, **result})

        @bp.post("/api/teacher-substitutions/save")
        def teacher_substitutions_save():
            department, error = authorize()
            if error:
                return error
            ensure_substitution_table()
            payload = request.get_json(silent=True) or {}
            year = str(payload.get("academic_year") or cur_report_year())
            if year not in planner_years:
                return jsonify({"success": False, "message": "योग्य शैक्षणिक वर्ष निवडा."}), 400
            entries = payload.get("entries")
            if not isinstance(entries, list) or not entries:
                return jsonify({"success": False, "message": "जतन करण्यासाठी किमान एक नोंद निवडा."}), 400

            upload = latest_schedule_upload(upload_model, department, year)
            if upload is None:
                return jsonify({"success": False, "message": "या विभागाचे वेळापत्रक अपलोड केलेले नाही."}), 400
            rows = _load_upload_rows(upload)
            _by_teacher, display_by_key = _rows_by_teacher(rows)

            existing = (
                substitution_model.query
                .filter_by(department=department, academic_year=year, is_active=True)
                .all()
            )
            limit_setting = get_leave_limit(department, year)
            working_subs = list(existing)
            excluded_teacher_keys = {
                _normalize(record.teacher_name)
                for record in get_excluded_teacher_records(department, year)
            }
            created_records = []
            creator = str(helpers.get("uploader_name", lambda: "")() or "")[:120]

            # Track per-batch leave groups so per-period splits for ONE teacher
            # on the same date range are allowed, while duplicate teacher/date
            # rows or substitute-on-leave conflicts are strictly rejected.
            parsed_entries = []
            for index, item in enumerate(entries, start=1):
                if not isinstance(item, dict):
                    return jsonify({"success": False, "message": f"नोंद {index} अवैध आहे."}), 400
                leave_name = _cell_text(item.get("leave_teacher_name"))
                sub_name = _cell_text(item.get("substitute_teacher_name"))
                leave_only = item.get("leave_only") is True
                start_dt = _parse_iso_date(item.get("start_date"))
                end_dt = _parse_iso_date(item.get("end_date") or item.get("start_date"))
                raw_period = item.get("period_number")
                period_num = None
                if raw_period not in (None, "", "all"):
                    try:
                        period_num = int(raw_period)
                    except (TypeError, ValueError):
                        return jsonify({"success": False, "message": f"नोंद {index}: तासिका क्रमांक अवैध आहे."}), 400
                    if not (1 <= period_num <= 8):
                        return jsonify({"success": False, "message": f"नोंद {index}: तासिका क्रमांक 1 ते 8 दरम्यान असावा."}), 400

                if (
                    not leave_name
                    or (not sub_name and not leave_only)
                    or start_dt is None
                    or end_dt is None
                ):
                    return jsonify({"success": False, "message": f"नोंद {index}: रजेवरील शिक्षक, तारीख आणि पर्यायी शिक्षक सर्व निवडा."}), 400
                if leave_only and (sub_name or period_num is not None):
                    return jsonify({"success": False, "message": f"नोंद {index}: फक्त मोकळ्या शिक्षकाची तासिकाविरहित रजा नोंद करता येते."}), 400
                if end_dt < start_dt:
                    return jsonify({"success": False, "message": f"नोंद {index}: शेवटची तारीख सुरुवातीच्या तारखेपेक्षा आधी असू शकत नाही."}), 400
                if (end_dt - start_dt).days > 31:
                    return jsonify({"success": False, "message": f"नोंद {index}: जास्तीत जास्त 31 दिवसांचा कालावधी निवडा."}), 400
                date_err = validate_planning_date(start_dt)
                if date_err:
                    return jsonify({"success": False, "blocked": True, "message": f"नोंद {index}: {date_err}"}), 409

                leave_key = _normalize(leave_name)
                sub_key = _normalize(sub_name)
                if leave_key not in display_by_key or (
                    not leave_only and sub_key not in display_by_key
                ):
                    return jsonify({"success": False, "message": f"नोंद {index}: शिक्षक अपलोड केलेल्या वेळापत्रकात सापडले नाहीत."}), 400
                if leave_only and not _is_full_free_teacher(rows, leave_name):
                    return jsonify({
                        "success": False,
                        "message": f"नोंद {index}: फक्त पूर्ण मोकळ्या शिक्षकाची तासिकाविरहित रजा नोंद करता येते.",
                    }), 400
                if leave_only and not _school_dates_between(start_dt, end_dt):
                    return jsonify({
                        "success": False,
                        "message": f"नोंद {index}: रविवारसाठी रजेची नोंद करता येत नाही.",
                    }), 400
                if not leave_only and leave_key == sub_key:
                    return jsonify({"success": False, "message": f"नोंद {index}: रजेवरील आणि पर्यायी शिक्षक एकच असू शकत नाहीत."}), 400
                if not leave_only and sub_key in excluded_teacher_keys:
                    return jsonify({
                        "success": False,
                        "message": f"नोंद {index}: {display_by_key[sub_key]} यांना अतिरिक्त तास देण्यास मनाई आहे.",
                    }), 400

                parsed_entries.append({
                    "index": index,
                    "leave_key": leave_key,
                    "leave_name": display_by_key[leave_key],
                    "sub_key": sub_key,
                    "sub_name": display_by_key.get(sub_key, ""),
                    "leave_only": leave_only,
                    "start_dt": start_dt,
                    "end_dt": end_dt,
                    "period_num": period_num,
                    "class_name": _cell_text(item.get("class_name"))[:50],
                    "division": _cell_text(item.get("division"))[:20],
                    "subject": _cell_text(item.get("subject"))[:120],
                })

            # 1. Validate conflicts against saved records and across batch rows
            seen_leave_period = {}
            seen_leave_all = set()
            leave_dates_by_teacher = {}
            for pe in parsed_entries:
                conflict_msg = validate_teacher_leave_conflicts(
                    pe["leave_name"], pe["start_dt"], pe["end_dt"], existing
                )
                if conflict_msg:
                    return jsonify({"success": False, "message": conflict_msg}), 409

                for d in _iter_dates(pe["start_dt"], pe["end_dt"]):
                    leave_dates_by_teacher.setdefault(pe["leave_key"], set()).add(d)
                    if pe["period_num"] is None:
                        if (pe["leave_key"], d) in seen_leave_all or any(
                            k[0] == pe["leave_key"] and k[1] == d for k in seen_leave_period
                        ):
                            return jsonify({
                                "success": False,
                                "message": f"{pe['leave_name']} यांना {_format_ddmmyyyy(d)} रोजी आधीच रजा निवडलेली आहे. एकाच तारखेला पुन्हा रजा देता येणार नाही.",
                            }), 409
                        seen_leave_all.add((pe["leave_key"], d))
                    else:
                        if (pe["leave_key"], d) in seen_leave_all or (pe["leave_key"], d, pe["period_num"]) in seen_leave_period:
                            return jsonify({
                                "success": False,
                                "message": f"{pe['leave_name']} यांची {_format_ddmmyyyy(d)} रोजीची तासिका {pe['period_num']} आधीच निवडलेली आहे.",
                            }), 409
                        seen_leave_period[(pe["leave_key"], d, pe["period_num"])] = True

            # Check if anyone assigned as substitute in this batch is also taking leave on an overlapping date
            for pe in parsed_entries:
                if pe["leave_only"]:
                    continue
                sub_leave_dates = leave_dates_by_teacher.get(pe["sub_key"], set())
                for d in _iter_dates(pe["start_dt"], pe["end_dt"]):
                    if d in sub_leave_dates:
                        return jsonify({
                            "success": False,
                            "message": f"{pe['sub_name']} यांना {_format_ddmmyyyy(d)} रोजी {pe['leave_name']} यांच्या जागी पर्यायी तास दिला आहे, त्यामुळे त्यांना त्याच तारखेला रजा देता येणार नाही.",
                        }), 409

            # 2. Enforce weekly / monthly / yearly leave limits per teacher + daily max teachers cap
            batch_pending = []
            for leave_key, new_dates in leave_dates_by_teacher.items():
                if not new_dates:
                    continue
                teacher_display = display_by_key[leave_key]
                limit_msg = validate_teacher_leave_limits(
                    teacher_display,
                    min(new_dates),
                    max(new_dates),
                    existing,
                    limit_setting,
                )
                if limit_msg:
                    return jsonify({"success": False, "message": limit_msg}), 409
                for d in sorted(new_dates):
                    cap_msg = validate_daily_teacher_leave_cap(
                        teacher_display, d, d, existing, limit_setting,
                        pending_entries=batch_pending,
                    )
                    if cap_msg:
                        return jsonify({"success": False, "message": cap_msg}), 409
                    batch_pending.append({
                        "leave_teacher_name": teacher_display,
                        "start_date": d.isoformat(),
                        "end_date": d.isoformat(),
                    })

            # 3. Verify each substitute teacher is genuinely free and create records
            for pe in parsed_entries:
                if pe["leave_only"]:
                    availability = compute_available_substitutes(
                        rows,
                        pe["leave_name"],
                        pe["start_dt"],
                        pe["end_dt"],
                        existing_substitutions=working_subs,
                    )
                    if availability["unique_periods"] or not _is_full_free_teacher(rows, pe["leave_name"]):
                        return jsonify({
                            "success": False,
                            "message": f"नोंद {pe['index']}: पूर्ण मोकळ्या शिक्षकासाठीच पर्यायी तासाशिवाय रजा नोंद करता येते.",
                        }), 400
                    record = substitution_model(
                        department=department,
                        academic_year=year,
                        leave_teacher_name=pe["leave_name"],
                        substitute_teacher_name="",
                        start_date=pe["start_dt"],
                        end_date=pe["end_dt"],
                        period_number=None,
                        class_name="",
                        division="",
                        subject="",
                        is_active=True,
                        created_by=creator,
                    )
                    created_records.append(record)
                    working_subs.append(record)
                    continue
                availability = compute_available_substitutes(
                    rows,
                    pe["leave_name"],
                    pe["start_dt"],
                    pe["end_dt"],
                    existing_substitutions=working_subs,
                    exclude_teachers=[
                        record.teacher_name
                        for record in get_excluded_teacher_records(department, year)
                    ],
                )
                if pe["period_num"] is None:
                    if pe["sub_name"] not in availability["free_teachers_all"]:
                        return jsonify({
                            "success": False,
                            "message": f"नोंद {pe['index']}: {pe['sub_name']} या कालावधीत सर्व तासिकांसाठी मोकळे नाहीत.",
                        }), 400
                else:
                    if pe["sub_name"] not in availability["period_free_teachers"].get(str(pe["period_num"]), []):
                        return jsonify({
                            "success": False,
                            "message": f"नोंद {pe['index']}: {pe['sub_name']} तासिका {pe['period_num']} साठी मोकळे नाहीत.",
                        }), 400

                record = substitution_model(
                    department=department,
                    academic_year=year,
                    leave_teacher_name=pe["leave_name"],
                    substitute_teacher_name=pe["sub_name"],
                    start_date=pe["start_dt"],
                    end_date=pe["end_dt"],
                    period_number=pe["period_num"],
                    class_name=pe["class_name"],
                    division=pe["division"],
                    subject=pe["subject"],
                    is_active=True,
                    created_by=creator,
                )
                created_records.append(record)
                working_subs.append(record)

            try:
                for record in created_records:
                    db.session.add(record)
                db.session.commit()
            except Exception:
                db.session.rollback()
                app.logger.exception("Teacher substitution save failed")
                return jsonify({"success": False, "message": "पर्यायी नियोजन जतन करता आले नाही."}), 500

            now_ist = _school_now()
            today = now_ist.date()
            sms_notifications, sms_skipped = build_substitution_sms_notifications(
                [entry for entry in parsed_entries if not entry["leave_only"]],
                rows,
                today,
                department=department,
            )
            sms_summary = {
                "status": "not_needed",
                "sent": 0,
                "failed": 0,
                "pending": 0,
                "skipped": sms_skipped,
                "deployment_required": False,
            }
            if sms_notifications:
                if not callable(sms_sender):
                    sms_summary["status"] = "not_configured"
                    sms_summary["pending"] = len(sms_notifications)
                else:
                    for notification in sms_notifications:
                        try:
                            result = sms_sender(
                                notification["mobile"], notification["message"]
                            )
                        except Exception:
                            result = {"ok": False, "reason": "provider_error"}
                        if result is True or (
                            isinstance(result, dict) and result.get("ok")
                        ):
                            sms_summary["sent"] += 1
                        elif (
                            isinstance(result, dict)
                            and result.get("reason") in (
                                "not_configured", "deployment_required",
                            )
                        ):
                            sms_summary["pending"] += 1
                            if result.get("reason") == "deployment_required":
                                sms_summary["deployment_required"] = True
                        else:
                            sms_summary["failed"] += 1
                    if sms_summary["pending"]:
                        sms_summary["status"] = (
                            "deployment_required"
                            if sms_summary["deployment_required"]
                            else "not_configured"
                        )
                    elif sms_summary["failed"] or sms_summary["skipped"]:
                        sms_summary["status"] = "partial"
                    else:
                        sms_summary["status"] = "sent"

            saved_rows = (
                substitution_model.query
                .filter_by(department=department, academic_year=year, is_active=True)
                .order_by(substitution_model.start_date.desc(), substitution_model.id.desc())
                .all()
            )
            front_page_rows = [sub for sub in saved_rows if sub.end_date >= today]
            leave_only_count = sum(1 for entry in parsed_entries if entry["leave_only"])
            if leave_only_count == len(parsed_entries):
                message = (
                    f"{leave_only_count} पूर्ण मोकळ्या शिक्षकांची फक्त रजेची नोंद जतन झाली. "
                    "पर्यायी तास किंवा SMS दिला नाही."
                )
            else:
                message = (
                    f"{len(created_records)} पर्यायी नियोजन नोंद(ी) जतन झाल्या. "
                    "निवडलेल्या तारखांपुरतेच SSM HELLO मध्ये आपोआप अद्यतन होईल."
                )
                if leave_only_count:
                    message += f" {leave_only_count} मोकळ्या शिक्षकांची रजा नोंदली; त्यांना पर्यायी तास/SMS दिला नाही."
            if sms_summary["sent"]:
                message += f" {sms_summary['sent']} SMS पाठवले."
            if sms_summary["pending"]:
                if sms_summary["deployment_required"]:
                    message += " Preview मध्ये live SMS पाठवले नाहीत; publish झाल्यावर SMS सक्रिय होतील."
                else:
                    message += " SMS API सेटिंग पूर्ण नसल्यामुळे SMS पाठवले नाहीत."
            if sms_summary["failed"]:
                message += " काही SMS पाठवता आले नाहीत; नियोजन मात्र जतन झाले."
            if sms_summary["skipped"]:
                message += " काही SMS साठी वेळापत्रकात मोबाइल/तासिका माहिती उपलब्ध नव्हती."
            return jsonify({
                "success": True,
                "message": message,
                "sms": sms_summary,
                "saved": [serialize_substitution(sub, today, now_ist=now_ist) for sub in front_page_rows],
            })

        @bp.delete("/api/teacher-substitutions/<int:sub_id>")
        def teacher_substitutions_delete(sub_id):
            department, error = authorize()
            if error:
                return error
            ensure_substitution_table()
            record = substitution_model.query.filter_by(
                id=sub_id, department=department, is_active=True
            ).first()
            if record is None:
                return jsonify({"success": False, "message": "नोंद सापडली नाही."}), 404
            block_msg = cancel_block_message(record)
            if block_msg:
                return jsonify({"success": False, "message": block_msg}), 409
            try:
                record.is_active = False
                db.session.commit()
            except Exception:
                db.session.rollback()
                return jsonify({"success": False, "message": "नोंद रद्द करता आली नाही."}), 500
            return jsonify({"success": True, "message": "पर्यायी नियोजन रद्द केले."})

        @bp.get("/api/teacher-substitutions/settings")
        def teacher_substitutions_get_settings():
            department, error = authorize()
            if error:
                return error
            ensure_substitution_table()
            year = str(request.args.get("academic_year") or cur_report_year())
            if year not in planner_years:
                return jsonify({"success": False, "message": "योग्य शैक्षणिक वर्ष निवडा."}), 400
            return jsonify({
                "success": True,
                "academic_year": year,
                "leave_limits": serialize_limits(get_leave_limit(department, year)),
            })

        @bp.post("/api/teacher-substitutions/settings")
        def teacher_substitutions_save_settings():
            department, error = authorize()
            if error:
                return error
            if leave_limit_model is None:
                return jsonify({"success": False, "message": "सेटिंग्ज मॉडेल उपलब्ध नाही."}), 500
            ensure_substitution_table()
            payload = request.get_json(silent=True) or {}
            year = str(payload.get("academic_year") or cur_report_year())
            if year not in planner_years:
                return jsonify({"success": False, "message": "योग्य शैक्षणिक वर्ष निवडा."}), 400

            def parse_limit(val, label, max_allowed):
                if val in (None, "", 0, "0"):
                    return None, None
                try:
                    n = int(val)
                except (TypeError, ValueError):
                    return None, f"{label} साठी योग्य संख्या टाका."
                if n < 1 or n > max_allowed:
                    return None, f"{label} 1 ते {max_allowed} दरम्यान असावी."
                return n, None

            max_week, err = parse_limit(payload.get("max_per_week"), "आठवड्याची मर्यादा", 6)
            if err:
                return jsonify({"success": False, "message": err}), 400
            max_month, err = parse_limit(payload.get("max_per_month"), "महिन्याची मर्यादा", 31)
            if err:
                return jsonify({"success": False, "message": err}), 400
            max_year, err = parse_limit(payload.get("max_per_year"), "वार्षिक मर्यादा", 365)
            if err:
                return jsonify({"success": False, "message": err}), 400
            max_teachers_day, err = parse_limit(
                payload.get("max_teachers_per_day"), "एका दिवशी कमाल रजेवरील शिक्षक", 200
            )
            if err:
                return jsonify({"success": False, "message": err}), 400

            if max_week and max_month and max_week > max_month:
                return jsonify({"success": False, "message": "आठवड्याची मर्यादा महिन्याच्या मर्यादेपेक्षा जास्त असू शकत नाही."}), 400
            if max_month and max_year and max_month > max_year:
                return jsonify({"success": False, "message": "महिन्याची मर्यादा वार्षिक मर्यादेपेक्षा जास्त असू शकत नाही."}), 400

            try:
                setting = get_leave_limit(department, year)
                updater = str(helpers.get("uploader_name", lambda: "")() or "")[:120]
                if setting is None:
                    setting = leave_limit_model(
                        department=department,
                        academic_year=year,
                        max_per_week=max_week,
                        max_per_month=max_month,
                        max_per_year=max_year,
                        max_teachers_per_day=max_teachers_day,
                        updated_by=updater,
                    )
                    db.session.add(setting)
                else:
                    setting.max_per_week = max_week
                    setting.max_per_month = max_month
                    setting.max_per_year = max_year
                    setting.max_teachers_per_day = max_teachers_day
                    setting.updated_by = updater
                    setting.updated_at = datetime.utcnow()
                db.session.commit()
            except Exception:
                db.session.rollback()
                app.logger.exception("Leave limit settings save failed")
                return jsonify({"success": False, "message": "रजा मर्यादा जतन करता आल्या नाहीत."}), 500

            return jsonify({
                "success": True,
                "message": "रजा मर्यादा सेटिंग्ज यशस्वीरित्या जतन झाल्या.",
                "leave_limits": serialize_limits(setting),
            })

        @bp.get("/api/teacher-substitutions/report/daily")
        def teacher_substitutions_daily_report():
            department, error = authorize()
            if error:
                return error
            ensure_substitution_table()
            year = str(request.args.get("academic_year") or cur_report_year())
            if year not in planner_years:
                return jsonify({"success": False, "message": "योग्य शैक्षणिक वर्ष निवडा."}), 400
            target_dt = _parse_iso_date(request.args.get("date")) or _school_today()
            upload = latest_schedule_upload(upload_model, department, year)
            rows = _load_upload_rows(upload)
            subs = (
                substitution_model.query
                .filter_by(department=department, academic_year=year, is_active=True)
                .all()
            )
            report_rows = build_daily_substitution_report(rows, target_dt, subs)
            day_label = (
                WEEKDAY_DISPLAY_NAMES[_WEEKDAY_KEYS[target_dt.weekday()]]
                if target_dt.weekday() < 6 else "रविवार"
            )
            return jsonify({
                "success": True,
                "department_name": get_department_display_name(department),
                "academic_year": year,
                "date": target_dt.isoformat(),
                "display_date": _format_ddmmyyyy(target_dt),
                "day": day_label,
                "rows": report_rows,
            })

        @bp.get("/api/teacher-substitutions/report/teacher")
        def teacher_substitutions_teacher_report():
            department, error = authorize()
            if error:
                return error
            ensure_substitution_table()
            year = str(request.args.get("academic_year") or cur_report_year())
            if year not in planner_years:
                return jsonify({"success": False, "message": "योग्य शैक्षणिक वर्ष निवडा."}), 400
            teacher_name = _cell_text(request.args.get("teacher_name"))
            if not teacher_name:
                return jsonify({"success": False, "message": "शिक्षकाचे नाव निवडा."}), 400
            subs = (
                substitution_model.query
                .filter_by(department=department, academic_year=year, is_active=True)
                .all()
            )
            today = _school_today()
            report = build_teacher_leave_report(
                teacher_name, subs, today, limit_setting=get_leave_limit(department, year)
            )
            return jsonify({
                "success": True,
                "department_name": get_department_display_name(department),
                "academic_year": year,
                "generated_date": _format_ddmmyyyy(today),
                **report,
            })

    app.register_blueprint(bp)
