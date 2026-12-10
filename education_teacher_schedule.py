"""Department- and year-scoped teacher assignment schedule uploads."""

import json
import re
import unicodedata
from io import BytesIO

from flask import Blueprint, jsonify, request, send_file
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.comments import Comment
from werkzeug.utils import secure_filename


EDUCATION_DEPARTMENTS = frozenset({
    "SCSHS", "IZEST", "SCSSV", "JBS", "MES", "TCS", "BBA",
})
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


def register_education_teacher_schedule_routes(app, db, upload_model, helpers):
    """Register authenticated template/upload/status endpoints."""
    bp = Blueprint("education_teacher_schedule", __name__)
    caller_department = helpers["caller_department"]
    cur_report_year = helpers["cur_report_year"]
    report_years = tuple(helpers["report_years"])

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

    app.register_blueprint(bp)
