import io
import json
import os
from pathlib import Path
import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from flask import Flask
from openpyxl import Workbook, load_workbook

from education_teacher_schedule import (
    SCHEDULE_COLUMNS,
    WEEKDAY_COLUMNS,
    build_teacher_schedule_template,
    compute_available_substitutes,
    education_schedule_department_for_user,
    latest_schedule_upload,
    parse_teacher_schedule_workbook,
    register_education_teacher_schedule_routes,
    send_bulk_smsplans_sms,
    teacher_assignments_for_class,
)


def workbook_bytes(rows=None, headers=None):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Teacher Schedule"
    sheet.append(headers or [label for _key, label in SCHEDULE_COLUMNS])
    for row in rows or []:
        sheet.append(row)
    stream = io.BytesIO()
    workbook.save(stream)
    stream.seek(0)
    return stream


class ScheduleQuery:
    def __init__(self, rows):
        self.rows = list(rows)

    def execution_options(self, **_kwargs):
        return self

    def filter_by(self, **filters):
        return ScheduleQuery([
            row for row in self.rows
            if all(getattr(row, key, None) == value for key, value in filters.items())
        ])

    def with_for_update(self):
        return self

    def order_by(self, *_columns):
        return self

    def all(self):
        return list(self.rows)

    def first(self):
        if not self.rows:
            return None
        if not hasattr(self.rows[0], "version"):
            return self.rows[0]
        return max(self.rows, key=lambda row: (row.version, row.id))


class ScheduleUploadStore:
    rows = []
    version = SimpleNamespace(desc=lambda: None)
    id = SimpleNamespace(desc=lambda: None)

    def __init__(self, **values):
        self.__dict__.update(values)
        self.id = len(type(self).rows) + 1
        self.created_at = None

    @classmethod
    @property
    def query(cls):
        return ScheduleQuery(cls.rows)


class FakeTeacherSubstitution:
    rows = []
    _fake_kind = "substitution"
    start_date = SimpleNamespace(desc=lambda: None)
    id = SimpleNamespace(desc=lambda: None)

    def __init__(self, **values):
        self.__dict__.update(values)
        self.id = len(type(self).rows) + 1
        self.created_at = None

    @classmethod
    @property
    def query(cls):
        return ScheduleQuery(cls.rows)


class FakeTeacherSubstitutionExclusion:
    rows = []
    _fake_kind = "exclusion"

    def __init__(self, **values):
        self.__dict__.update(values)
        self.id = len(type(self).rows) + 1

    @classmethod
    @property
    def query(cls):
        return ScheduleQuery(cls.rows)


class FakeSession:
    def __init__(self):
        self.commit_count = 0
        self.fail_commit = False

    def add(self, row):
        if getattr(row, "_fake_kind", "") == "substitution":
            FakeTeacherSubstitution.rows.append(row)
        elif getattr(row, "_fake_kind", "") == "exclusion":
            FakeTeacherSubstitutionExclusion.rows.append(row)
        else:
            ScheduleUploadStore.rows.append(row)

    def commit(self):
        self.commit_count += 1
        if self.fail_commit:
            raise RuntimeError("test commit failure")
        return None

    def rollback(self):
        return None

    def delete(self, row):
        if getattr(row, "_fake_kind", "") == "exclusion":
            FakeTeacherSubstitutionExclusion.rows.remove(row)


class EducationTeacherScheduleTests(unittest.TestCase):
    def setUp(self):
        ScheduleUploadStore.rows = []
        FakeTeacherSubstitution.rows = []
        FakeTeacherSubstitutionExclusion.rows = []
        self.sms_calls = []
        self.scope = {"department": "SCSHS"}
        self.app = Flask("education-teacher-schedule-test")
        self.app.secret_key = "test-only-session-key"
        self.app.config["TESTING"] = True
        self.fake_session = FakeSession()
        register_education_teacher_schedule_routes(
            self.app,
            SimpleNamespace(session=self.fake_session),
            ScheduleUploadStore,
            {
                "caller_department": lambda: self.scope["department"],
                "cur_report_year": lambda: "2026-27",
                "report_years": ["2025-26", "2026-27"],
                "uploader_name": lambda: "school-admin",
                "sms_sender": self._fake_sms_sender,
            },
            substitution_model=FakeTeacherSubstitution,
            exclusion_model=FakeTeacherSubstitutionExclusion,
        )
        self.client = self.app.test_client()

    def _fake_sms_sender(self, mobile, message):
        self.assertGreater(self.fake_session.commit_count, 0)
        self.sms_calls.append((mobile, message))
        return {"ok": True}

    def test_bulk_smsplans_sender_uses_configured_fields_without_live_network(self):
        class FakeResponse:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self, _size):
                return b'{"status":"accepted"}'

        settings = {
            "REPLIT_DEPLOYMENT": "1",
            "BULKSMSPLANS_API_ID": "test-id",
            "BULKSMSPLANS_API_PASSWORD": "test-password",
            "BULKSMSPLANS_SENDER_ID": "TESTID",
        }
        with patch.dict(os.environ, settings, clear=True), patch(
            "education_teacher_schedule.urlopen", return_value=FakeResponse()
        ) as mocked_urlopen:
            result = send_bulk_smsplans_sms(
                "919876543210", "नमस्कार सर, ही चाचणी सूचना आहे."
            )

        self.assertEqual(result, {"ok": True})
        request = mocked_urlopen.call_args.args[0]
        params = parse_qs(urlparse(request.full_url).query)
        self.assertEqual(params["api_id"], ["test-id"])
        self.assertEqual(params["api_password"], ["test-password"])
        self.assertEqual(params["sms_type"], ["Transactional"])
        self.assertEqual(params["sms_encoding"], ["Unicode"])
        self.assertEqual(params["sender"], ["TESTID"])
        self.assertEqual(params["number"], ["919876543210"])
        self.assertEqual(params["message"], ["नमस्कार सर, ही चाचणी सूचना आहे."])

    def test_bulk_smsplans_sender_fails_closed_without_configuration(self):
        with patch.dict(os.environ, {"REPLIT_DEPLOYMENT": "1"}, clear=True), patch(
            "education_teacher_schedule.urlopen"
        ) as mocked_urlopen:
            result = send_bulk_smsplans_sms("919876543210", "dummy")

        self.assertEqual(result, {"ok": False, "reason": "not_configured"})
        mocked_urlopen.assert_not_called()

    def test_bulk_smsplans_sender_never_sends_from_preview(self):
        settings = {
            "BULKSMSPLANS_API_ID": "test-id",
            "BULKSMSPLANS_API_PASSWORD": "test-password",
            "BULKSMSPLANS_SENDER_ID": "TESTID",
        }
        with patch.dict(os.environ, settings, clear=True), patch(
            "education_teacher_schedule.urlopen"
        ) as mocked_urlopen:
            result = send_bulk_smsplans_sms("919876543210", "dummy")

        self.assertEqual(result, {"ok": False, "reason": "deployment_required"})
        mocked_urlopen.assert_not_called()

    def test_template_has_all_requested_columns_and_parser_keeps_rows(self):
        template = load_workbook(build_teacher_schedule_template(), read_only=True)
        headers = [cell.value for cell in next(template["Teacher Schedule"].iter_rows())]
        self.assertEqual(
            headers,
            [label for _key, label in SCHEDULE_COLUMNS + WEEKDAY_COLUMNS],
        )
        self.assertIn("Class Timing", headers)
        self.assertEqual(
            headers[-6:],
            ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
        )
        instructions = list(template["Instructions"].values)
        self.assertTrue(any("P1: 2:30 PM" in str(row[0]) for row in instructions))

        upload = workbook_bytes([[
            1, "शिक्षक अ", "09123456789", 5, "6th", "A", "गणित", "10:30 AM - 11:15 AM", "समिती", 1,
        ]])
        records = parse_teacher_schedule_workbook(upload)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["mobile_number"], "09123456789")
        self.assertEqual(records[0]["class_timing"], "10:30 AM - 11:15 AM")
        self.assertEqual(records[0]["other_activity"], "समिती")
        self.assertEqual(records[0]["monday"], "")
        template.close()

    def test_parser_keeps_weekday_periods_and_normalizes_them(self):
        headers = [label for _key, label in SCHEDULE_COLUMNS + WEEKDAY_COLUMNS]
        row = [
            1, "शिक्षक अ", "09123456789", 5, "8th", "A", "गणित",
            "P1: 2:30 PM - 3:00 PM; P4: 3:30 PM - 4:00 PM; P5: 4:00 PM - 4:30 PM",
            "", "",
            "P1, 4, 5", "2", "", "3", "1; 5", "",
        ]
        records = parse_teacher_schedule_workbook(workbook_bytes([row], headers))
        self.assertEqual(records[0]["monday"], "1, 4, 5")
        self.assertEqual(records[0]["tuesday"], "2")
        self.assertEqual(records[0]["wednesday"], "")
        self.assertEqual(records[0]["friday"], "1, 5")
        self.assertIn("P4: 3:30 PM - 4:00 PM", records[0]["class_timing"])

    def test_parser_rejects_invalid_weekday_period_values(self):
        headers = [label for _key, label in SCHEDULE_COLUMNS + WEEKDAY_COLUMNS]
        base = [1, "शिक्षक अ", "09123456789", 5, "8th", "A", "गणित", "", "", ""]
        for value, message in (("9", "1 ते 8"), ("first", "क्रमांक"), ("2, 2", "पुन्हा आली")):
            with self.subTest(value=value):
                row = base + [value, "", "", "", "", ""]
                with self.assertRaisesRegex(ValueError, message):
                    parse_teacher_schedule_workbook(workbook_bytes([row], headers))

    def test_parser_rejects_missing_columns_and_incomplete_rows(self):
        missing = workbook_bytes(headers=["Teacher Name", "Class Name"])
        with self.assertRaisesRegex(ValueError, "आवश्यक columns"):
            parse_teacher_schedule_workbook(missing)

        incomplete = workbook_bytes([[
            1, "", "09123456789", 5, "6th", "A", "गणित", "10:30 - 11:15", "", "",
        ]])
        with self.assertRaisesRegex(ValueError, "teacher name रिकामे"):
            parse_teacher_schedule_workbook(incomplete)

    def test_scs_hs_can_keep_school_activity_rows_without_class_assignment(self):
        headers = [label for _key, label in SCHEDULE_COLUMNS + WEEKDAY_COLUMNS]
        activity = [
            1, "शिक्षक अ", "", 5, "", "", "छंद", "", "सांस्कृतिक कार्यक्रम", "",
            "P2", "P2", "", "", "", "",
        ]
        with self.assertRaisesRegex(ValueError, "class name रिकामे"):
            parse_teacher_schedule_workbook(workbook_bytes([activity], headers))

        records = parse_teacher_schedule_workbook(
            workbook_bytes([activity], headers), allow_nonclass_rows=True
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["class_name"], "")
        self.assertEqual(records[0]["division"], "")
        self.assertEqual(records[0]["monday"], "2")
        self.assertEqual(
            teacher_assignments_for_class(records, "6th", "A"),
            [],
        )

    def test_upload_keeps_scs_hs_activity_rows_and_warns_without_affecting_other_depts(self):
        headers = [label for _key, label in SCHEDULE_COLUMNS + WEEKDAY_COLUMNS]
        rows = [
            [
                1, "विषय शिक्षक", "", 5, "8th", "A", "गणित", "", "", "",
                "P2", "", "", "", "", "",
            ],
            [
                2, "उपक्रम शिक्षक", "", 5, "", "", "छंद", "", "सांस्कृतिक कार्यक्रम", "",
                "P3", "", "", "", "", "",
            ],
            [
                3, "अपूर्ण तुकडी शिक्षक", "", 5, 12, "", "मराठी", "",
                "वर्गशिक्षक 10 ब", "", "P4", "", "", "", "", "",
            ],
            [
                4, "रिकामी ओळ", "", 5, "", "", "", "", "", "",
                "", "", "", "", "", "",
            ],
        ]
        response = self.client.post(
            "/api/education-teacher-schedule/upload",
            data={
                "academic_year": "2026-27",
                "file": (workbook_bytes(rows, headers), "scshs-school-format.xlsx"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()
        self.assertEqual(data["row_count"], 3)
        self.assertEqual(data["rows_without_complete_class"], 2)
        saved_rows = json.loads(ScheduleUploadStore.rows[-1].rows_json)
        self.assertEqual(len(saved_rows), 3)
        self.assertEqual(saved_rows[1]["other_activity"], "सांस्कृतिक कार्यक्रम")

        self.scope["department"] = "MES"
        other_dept_response = self.client.post(
            "/api/education-teacher-schedule/upload",
            data={
                "academic_year": "2026-27",
                "file": (workbook_bytes([rows[1]], headers), "mes-school-format.xlsx"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(other_dept_response.status_code, 400)

    def test_assignment_lookup_matches_only_the_same_class_and_division(self):
        rows = [
            {"teacher_name": "Math Teacher", "subject": "गणित",
             "class_timing": "10:30 AM - 11:15 AM",
             "mobile_number": "091", "class_name": "6th", "division": "A"},
            {"teacher_name": "Math Teacher", "subject": "गणित",
             "class_timing": "10:30 AM - 11:15 AM",
             "mobile_number": "091", "class_name": "6th", "division": "A",
             "monday": "1, 4", "wednesday": "2"},
            {"teacher_name": "Science Teacher", "subject": "विज्ञान",
             "mobile_number": "092", "class_name": "6 वी", "division": "अ"},
            {"teacher_name": "Wrong Division", "subject": "गणित",
             "class_timing": "11:15 AM - 12:00 PM",
             "mobile_number": "093", "class_name": "6th", "division": "B"},
            {"teacher_name": "Wrong Class", "subject": "गणित",
             "class_timing": "12:00 PM - 12:45 PM",
             "mobile_number": "094", "class_name": "7th", "division": "A"},
        ]
        assignments = teacher_assignments_for_class(rows, "6th", "A")
        self.assertEqual(
            [(row["teacher_name"], row["subject"], row["class_timing"]) for row in assignments],
            [
                ("Math Teacher", "गणित", "10:30 AM - 11:15 AM"),
                ("Science Teacher", "विज्ञान", ""),
            ],
        )
        self.assertEqual(
            assignments[0]["weekly_schedule"],
            [
                {"day": "सोमवार", "periods": "1, 4"},
                {"day": "बुधवार", "periods": "2"},
            ],
        )
        self.assertEqual(assignments[1]["weekly_schedule"], [])

    def test_new_upload_replaces_active_schedule_and_keeps_old_version_archived(self):
        for expected_version in (1, 2):
            response = self.client.post(
                "/api/education-teacher-schedule/upload",
                data={
                    "academic_year": "2026-27",
                    "file": (workbook_bytes([[
                        1, f"Teacher {expected_version}", "09123456789", 5,
                        "6th", "A", "Maths", "10:30 - 11:15", "", "",
                    ]]), f"schedule-{expected_version}.xlsx"),
                },
                content_type="multipart/form-data",
            )
            self.assertEqual(response.status_code, 200, response.get_json())
            self.assertEqual(response.get_json()["version"], expected_version)

        self.assertEqual(len(ScheduleUploadStore.rows), 2)
        active = latest_schedule_upload(
            ScheduleUploadStore, "SCSHS", "2026-27"
        )
        active_rows = json.loads(active.rows_json)
        self.assertEqual(active_rows[0]["teacher_name"], "Teacher 2")
        self.assertIn("सक्रिय झाले", response.get_json()["message"])
        status = self.client.get(
            "/api/education-teacher-schedule/current?academic_year=2026-27"
        ).get_json()
        self.assertEqual(status["version"], 2)
        self.assertEqual(status["row_count"], 1)

    def test_upload_persists_weekday_periods(self):
        headers = [label for _key, label in SCHEDULE_COLUMNS + WEEKDAY_COLUMNS]
        row = [
            1, "Teacher", "09123456789", 5, "8th", "A", "Maths",
            "P1: 2:30 PM - 3:00 PM", "", "",
            "1, 4, 5", "2", "", "3", "", "",
        ]
        response = self.client.post(
            "/api/education-teacher-schedule/upload",
            data={
                "academic_year": "2026-27",
                "file": (workbook_bytes([row], headers), "week-schedule.xlsx"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        stored = json.loads(ScheduleUploadStore.rows[0].rows_json)[0]
        self.assertEqual(stored["monday"], "1, 4, 5")
        self.assertEqual(stored["tuesday"], "2")
        self.assertEqual(stored["thursday"], "3")

    def _install_sms_schedule(self):
        rows = [
            {
                "teacher_name": "Govind Bodhankar",
                "mobile_number": "",
                "class_name": "8th",
                "division": "F",
                "subject": "Bulletin",
                "class_timing": "P3: 11:15 AM - 11:55 AM",
                "monday": "3",
            },
            {
                "teacher_name": "Ram Shirgire",
                "mobile_number": "9876543210",
                "class_name": "9th",
                "division": "A",
                "subject": "Maths",
                "class_timing": "",
                "monday": "",
            },
        ]
        ScheduleUploadStore.rows.append(ScheduleUploadStore(
            department="SCSHS",
            academic_year="2026-27",
            version=1,
            filename="schedule.xlsx",
            rows_json=json.dumps(rows, ensure_ascii=False),
            row_count=len(rows),
            uploaded_by="test",
        ))

    def test_save_commits_before_sending_sms_with_assignment_details(self):
        self._install_sms_schedule()
        response = self.client.post(
            "/api/teacher-substitutions/save",
            json={
                "academic_year": "2026-27",
                "entries": [{
                    "leave_teacher_name": "Govind Bodhankar",
                    "substitute_teacher_name": "Ram Shirgire",
                    "start_date": "2027-01-04",
                    "end_date": "2027-01-04",
                    "period_number": 3,
                    "class_name": "8th",
                    "division": "F",
                    "subject": "Bulletin",
                }],
            },
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()
        self.assertEqual(data["sms"]["status"], "sent")
        self.assertEqual(data["sms"]["sent"], 1)
        self.assertEqual(len(self.sms_calls), 1)
        mobile, message = self.sms_calls[0]
        self.assertEqual(mobile, "919876543210")
        self.assertEqual(
            message,
            "नमस्कार सर, दि. 04/01/2027 रोजी Govind Bodhankar रजेवर असल्यामुळे "
            "त्यांचा वर्ग 8th F, तासिका P3 (11:15-11:55), विषय Bulletin "
            "हा पर्यायी तास आपल्याला देण्यात आला आहे. धन्यवाद. SCSHSS",
        )

    def test_scshs_multiple_periods_send_one_approved_dlt_sms_per_period(self):
        from education_teacher_schedule import (
            _normalize,
            build_substitution_sms_notifications,
        )

        rows = [
            {
                "teacher_name": "श्री. आकाश शिंदे",
                "mobile_number": "",
                "class_name": "9",
                "division": "अ",
                "subject": "मराठी",
                "class_timing": "P2: 10:25 AM - 11:05 AM",
                "wednesday": "2",
            },
            {
                "teacher_name": "श्री. आकाश शिंदे",
                "mobile_number": "",
                "class_name": "10",
                "division": "अ",
                "subject": "मराठी",
                "class_timing": "P4: 11:55 AM - 12:35 PM",
                "wednesday": "4",
            },
            {
                "teacher_name": "shitalkumar joshi",
                "mobile_number": "9876543210",
                "class_name": "",
                "division": "",
                "subject": "",
                "class_timing": "",
                "wednesday": "",
            },
        ]
        target = date(2026, 12, 16)
        parsed = [
            {
                "leave_key": _normalize("श्री. आकाश शिंदे"),
                "leave_name": "श्री. आकाश शिंदे",
                "sub_key": _normalize("shitalkumar joshi"),
                "start_dt": target,
                "end_dt": target,
                "period_num": 4,
                "class_name": "10",
                "division": "अ",
                "subject": "मराठी",
            },
            {
                "leave_key": _normalize("श्री. आकाश शिंदे"),
                "leave_name": "श्री. आकाश शिंदे",
                "sub_key": _normalize("shitalkumar joshi"),
                "start_dt": target,
                "end_dt": target,
                "period_num": 2,
                "class_name": "9",
                "division": "अ",
                "subject": "मराठी",
            },
        ]
        notifications, skipped = build_substitution_sms_notifications(
            parsed, rows, today=target, department="SCSHS"
        )
        self.assertEqual(skipped, 0)
        self.assertEqual(len(notifications), 2)
        self.assertEqual(
            notifications[0]["message"],
            "नमस्कार सर, दि. 16/12/2026 रोजी श्री. आकाश शिंदे रजेवर असल्यामुळे "
            "त्यांचा वर्ग 9 अ, तासिका P2 (10:25-11:05), विषय मराठी "
            "हा पर्यायी तास आपल्याला देण्यात आला आहे. धन्यवाद. SCSHSS",
        )
        self.assertEqual(
            notifications[1]["message"],
            "नमस्कार सर, दि. 16/12/2026 रोजी श्री. आकाश शिंदे रजेवर असल्यामुळे "
            "त्यांचा वर्ग 10 अ, तासिका P4 (11:55-12:35), विषय मराठी "
            "हा पर्यायी तास आपल्याला देण्यात आला आहे. धन्यवाद. SCSHSS",
        )

    def test_sms_is_not_attempted_when_substitution_commit_fails(self):
        self._install_sms_schedule()
        self.fake_session.fail_commit = True
        response = self.client.post(
            "/api/teacher-substitutions/save",
            json={
                "academic_year": "2026-27",
                "entries": [{
                    "leave_teacher_name": "Govind Bodhankar",
                    "substitute_teacher_name": "Ram Shirgire",
                    "start_date": "2027-01-04",
                    "end_date": "2027-01-04",
                    "period_number": 3,
                    "class_name": "8th",
                    "division": "F",
                    "subject": "Bulletin",
                }],
            },
        )

        self.assertEqual(response.status_code, 500)
        self.assertEqual(self.sms_calls, [])

    def test_free_teacher_is_appended_as_a_new_schedule_version(self):
        self._install_sms_schedule()
        original = ScheduleUploadStore.rows[0]
        original_rows_json = original.rows_json
        response = self.client.post(
            "/api/education-teacher-schedule/free-teacher",
            json={
                "academic_year": "2026-27",
                "teacher_name": "Demo Teacher",
                "mobile_number": "9876543210",
            },
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()["version"], 2)
        self.assertEqual(original.rows_json, original_rows_json)
        self.assertEqual(original.row_count, 2)
        latest = latest_schedule_upload(ScheduleUploadStore, "SCSHS", "2026-27")
        saved_rows = json.loads(latest.rows_json)
        self.assertEqual(latest.row_count, 3)
        demo_row = saved_rows[-1]
        self.assertEqual(demo_row["teacher_name"], "Demo Teacher")
        self.assertEqual(demo_row["mobile_number"], "9876543210")
        self.assertTrue(all(demo_row[key] == "" for key, _label in WEEKDAY_COLUMNS))
        availability = compute_available_substitutes(
            saved_rows,
            "Govind Bodhankar",
            date.fromisoformat("2027-01-04"),
            date.fromisoformat("2027-01-04"),
        )
        self.assertIn("Demo Teacher", availability["free_teachers_all"])

    def test_free_teacher_addition_rejects_other_departments_and_duplicates(self):
        self._install_sms_schedule()
        self.scope["department"] = "MES"
        denied = self.client.post(
            "/api/education-teacher-schedule/free-teacher",
            json={
                "academic_year": "2026-27",
                "teacher_name": "Demo Teacher",
                "mobile_number": "9876543210",
            },
        )
        self.assertEqual(denied.status_code, 403)
        self.assertEqual(len(ScheduleUploadStore.rows), 1)

        self.scope["department"] = "SCSHS"
        added = self.client.post(
            "/api/education-teacher-schedule/free-teacher",
            json={
                "academic_year": "2026-27",
                "teacher_name": "Demo Teacher",
                "mobile_number": "9876543210",
            },
        )
        duplicate = self.client.post(
            "/api/education-teacher-schedule/free-teacher",
            json={
                "academic_year": "2026-27",
                "teacher_name": "Demo Teacher",
                "mobile_number": "9876543210",
            },
        )
        self.assertEqual(added.status_code, 200)
        self.assertTrue(duplicate.get_json()["already_exists"])
        self.assertEqual(len(ScheduleUploadStore.rows), 2)

    def test_free_teacher_can_be_removed_as_a_new_schedule_version(self):
        self._install_sms_schedule()
        add_response = self.client.post(
            "/api/education-teacher-schedule/free-teacher",
            json={
                "academic_year": "2026-27",
                "teacher_name": "Fully Free Demo",
                "mobile_number": "9876543210",
            },
        )
        self.assertEqual(add_response.status_code, 200, add_response.get_json())
        self.assertEqual(len(ScheduleUploadStore.rows), 2)

        remove_response = self.client.delete(
            "/api/education-teacher-schedule/free-teacher",
            json={
                "academic_year": "2026-27",
                "teacher_name": "Fully Free Demo",
            },
        )
        self.assertEqual(remove_response.status_code, 200, remove_response.get_json())
        self.assertEqual(remove_response.get_json()["version"], 3)
        self.assertEqual(len(ScheduleUploadStore.rows), 3)
        active_rows = json.loads(ScheduleUploadStore.rows[-1].rows_json)
        self.assertNotIn("Fully Free Demo", [row["teacher_name"] for row in active_rows])
        self.assertIn("Govind Bodhankar", [row["teacher_name"] for row in active_rows])
        archived_rows = json.loads(ScheduleUploadStore.rows[1].rows_json)
        self.assertIn("Fully Free Demo", [row["teacher_name"] for row in archived_rows])

    def test_upload_rejects_unauthorized_context_and_invalid_year(self):
        self.scope["department"] = None
        denied = self.client.post("/api/education-teacher-schedule/upload")
        self.assertEqual(denied.status_code, 403)
        self.scope["department"] = "SCSHS"
        invalid_year = self.client.get(
            "/api/education-teacher-schedule/current?academic_year=1900-01"
        )
        self.assertEqual(invalid_year.status_code, 400)

    def test_department_resolution_requires_authenticated_admin_scope(self):
        self.assertIsNone(education_schedule_department_for_user(
            SimpleNamespace(is_authenticated=False, department="SCSHS", role="user")
        ))
        self.assertIsNone(education_schedule_department_for_user(
            SimpleNamespace(is_authenticated=True, department="SCSHS", role="teacher")
        ))
        self.assertEqual(education_schedule_department_for_user(
            SimpleNamespace(is_authenticated=True, department="SCSHS", role="user")
        ), "SCSHS")
        self.assertEqual(education_schedule_department_for_user(
            SimpleNamespace(is_authenticated=True, department="ADMIN", role="admin"),
            "BBA",
        ), "BBA")
        self.assertIsNone(education_schedule_department_for_user(
            SimpleNamespace(is_authenticated=True, department="ADMIN", role="admin"),
            "SANTHA",
        ))
        self.assertEqual(
            education_schedule_department_for_user(
                SimpleNamespace(is_authenticated=False),
                session_department="SCSHS",
            ),
            "SCSHS",
        )
        self.assertIsNone(
            education_schedule_department_for_user(
                SimpleNamespace(
                    is_authenticated=True,
                    department="SCSHS",
                    role="teacher",
                    username="teacher-1",
                ),
                session_department="SCSHS",
            )
        )

    def test_administration_button_uses_the_new_upload_page_and_template(self):
        template = (Path(__file__).resolve().parents[1]
                    / "templates" / "simple_org_dashboard.html").read_text(
                        encoding="utf-8"
                    )
        self.assertIn('id="excelUploadButton"', template)
        self.assertIn("/api/education-teacher-schedule/template", template)
        self.assertIn("/api/education-teacher-schedule/upload", template)
        self.assertIn("Total Classes", template)
        self.assertIn("Class Timing", template)
        self.assertIn("Monday–Saturday columns", template)
        self.assertIn("period क्रमांक", template)
        self.assertIn("वर्ग वेळ", template)
        self.assertIn("Other Activity", template)
        self.assertIn("Extra Classes", template)
        self.assertIn("सक्रिय वेळापत्रकाची जागा घेईल", template)
        self.assertIn("rows_without_complete_class", template)
        self.assertEqual(template.count("function openExcelUploadModal()"), 1)
        self.assertNotIn("Excel Upload feature उपलब्ध लवकरच", template)

    def test_compute_available_substitutes_filters_only_free_teachers(self):
        from datetime import date
        from education_teacher_schedule import compute_available_substitutes

        rows = [
            {
                "teacher_name": "श्री. अशोक फुलेवार",
                "class_name": "10", "division": "क", "subject": "विज्ञान",
                "class_timing": "P2-10.25AM To 11.05AM | Sat: P2-9.25AM To 10.00AM",
                "monday": "2", "saturday": "2",
            },
            {
                "teacher_name": "श्री. साईनाथ जोरगेलवार",
                "class_name": "9", "division": "ब", "subject": "विज्ञान",
                "class_timing": "P4-11.55AM To 12.35PM | Sat: P4-10.45AM To 11.20AM",
                "monday": "4", "saturday": "4",
            },
            {
                "teacher_name": "श्री. व्यस्त शिक्षक",
                "class_name": "8", "division": "अ", "subject": "गणित",
                "class_timing": "P2-10.25AM To 11.05AM | Sat: P2-9.25AM To 10.00AM",
                "monday": "2", "saturday": "2",
            },
        ]
        result = compute_available_substitutes(
            rows, "श्री. अशोक फुलेवार", date(2026, 12, 26), date(2026, 12, 27)
        )
        self.assertTrue(result["found"])
        self.assertEqual(result["free_teachers_all"], ["श्री. साईनाथ जोरगेलवार"])
        self.assertNotIn("श्री. व्यस्त शिक्षक", result["free_teachers_all"])
        self.assertNotIn("श्री. अशोक फुलेवार", result["free_teachers_all"])

        # Once Sainath is already assigned for 26-27 Dec, he is no longer free for another teacher on P2
        existing = SimpleNamespace(
            leave_teacher_name="श्री. अशोक फुलेवार",
            substitute_teacher_name="श्री. साईनाथ जोरगेलवार",
            start_date=date(2026, 12, 26),
            end_date=date(2026, 12, 27),
            period_number=None,
            is_active=True,
        )
        after = compute_available_substitutes(
            rows, "श्री. व्यस्त शिक्षक", date(2026, 12, 26), date(2026, 12, 27),
            existing_substitutions=[existing],
        )
        self.assertEqual(after["free_teachers_all"], [])

    def test_exclusion_is_saved_and_removed_from_all_free_teacher_lists(self):
        self._install_sms_schedule()
        add_response = self.client.post(
            "/api/teacher-substitutions/exclusions",
            json={
                "academic_year": "2026-27",
                "teacher_name": "Ram Shirgire",
            },
        )
        self.assertEqual(add_response.status_code, 200, add_response.get_json())
        self.assertEqual(
            add_response.get_json()["exclusions"][0]["teacher_name"],
            "Ram Shirgire",
        )

        availability_response = self.client.post(
            "/api/teacher-substitutions/available",
            json={
                "academic_year": "2026-27",
                "leave_teacher_name": "Govind Bodhankar",
                "start_date": "2027-01-04",
                "end_date": "2027-01-04",
            },
        )
        self.assertEqual(availability_response.status_code, 200, availability_response.get_json())
        availability = availability_response.get_json()
        self.assertNotIn("Ram Shirgire", availability["free_teachers_all"])
        self.assertNotIn("Ram Shirgire", availability["period_free_teachers"]["3"])

    def test_save_rejects_excluded_teacher_even_if_client_submits_directly(self):
        self._install_sms_schedule()
        self.client.post(
            "/api/teacher-substitutions/exclusions",
            json={
                "academic_year": "2026-27",
                "teacher_name": "Ram Shirgire",
            },
        )
        response = self.client.post(
            "/api/teacher-substitutions/save",
            json={
                "academic_year": "2026-27",
                "entries": [{
                    "leave_teacher_name": "Govind Bodhankar",
                    "substitute_teacher_name": "Ram Shirgire",
                    "start_date": "2027-01-04",
                    "end_date": "2027-01-04",
                    "period_number": 3,
                    "class_name": "8th",
                    "division": "F",
                    "subject": "Bulletin",
                }],
            },
        )
        self.assertEqual(response.status_code, 400, response.get_json())
        self.assertIn("अतिरिक्त तास देण्यास मनाई", response.get_json()["message"])
        self.assertEqual(FakeTeacherSubstitution.rows, [])

    def test_full_free_teacher_can_be_saved_as_leave_only_without_sms(self):
        self._install_sms_schedule()
        added = self.client.post(
            "/api/education-teacher-schedule/free-teacher",
            json={
                "academic_year": "2026-27",
                "teacher_name": "Fully Free Demo",
                "mobile_number": "9876543210",
            },
        )
        self.assertEqual(added.status_code, 200, added.get_json())

        availability = self.client.post(
            "/api/teacher-substitutions/available",
            json={
                "academic_year": "2026-27",
                "leave_teacher_name": "Fully Free Demo",
                "start_date": "2027-01-04",
                "end_date": "2027-01-04",
            },
        )
        self.assertEqual(availability.status_code, 200, availability.get_json())
        self.assertTrue(availability.get_json()["leave_only_allowed"])
        self.assertEqual(availability.get_json()["unique_periods"], [])

        saved = self.client.post(
            "/api/teacher-substitutions/save",
            json={
                "academic_year": "2026-27",
                "entries": [{
                    "leave_teacher_name": "Fully Free Demo",
                    "substitute_teacher_name": "",
                    "start_date": "2027-01-04",
                    "end_date": "2027-01-04",
                    "period_number": None,
                    "leave_only": True,
                }],
            },
        )
        self.assertEqual(saved.status_code, 200, saved.get_json())
        self.assertTrue(saved.get_json()["saved"][0]["leave_only"])
        self.assertEqual(saved.get_json()["sms"]["sent"], 0)
        self.assertEqual(self.sms_calls, [])

    def test_leave_only_record_reports_as_leave_without_period_or_substitute(self):
        from datetime import date
        from education_teacher_schedule import (
            build_daily_substitution_report,
            build_teacher_leave_report,
        )

        leave_record = SimpleNamespace(
            is_active=True,
            start_date=date(2027, 1, 4),
            end_date=date(2027, 1, 4),
            leave_teacher_name="Fully Free Demo",
            substitute_teacher_name="",
            period_number=None,
            class_name="",
            division="",
            subject="",
        )
        daily = build_daily_substitution_report(
            [], date(2027, 1, 4), [leave_record]
        )
        self.assertEqual(daily[0]["period"], "फक्त रजेची नोंद")
        self.assertEqual(daily[0]["substitute_teacher_name"], "")
        leave_report = build_teacher_leave_report(
            "Fully Free Demo", [leave_record], date(2026, 12, 14)
        )
        self.assertEqual(leave_report["records"][0]["substitutes"], "")
        self.assertIn("पर्यायी तास नाही", leave_report["records"][0]["details"])

    def test_exclusion_can_be_removed_only_in_its_department_and_year(self):
        self._install_sms_schedule()
        add_response = self.client.post(
            "/api/teacher-substitutions/exclusions",
            json={
                "academic_year": "2026-27",
                "teacher_name": "Ram Shirgire",
            },
        )
        exclusion_id = add_response.get_json()["exclusions"][0]["id"]
        self.scope["department"] = "SCSSV"
        blocked_remove = self.client.delete(
            f"/api/teacher-substitutions/exclusions/{exclusion_id}?academic_year=2026-27"
        )
        self.assertEqual(blocked_remove.status_code, 404)
        self.assertEqual(len(FakeTeacherSubstitutionExclusion.rows), 1)

    def test_leave_conflicts_limits_and_reports(self):
        from datetime import date
        from education_teacher_schedule import (
            build_daily_substitution_report,
            build_teacher_leave_report,
            validate_teacher_leave_conflicts,
            validate_teacher_leave_limits,
        )

        rows = [
            {
                "teacher_name": "श्री. गंगाधर दुबुकलोड",
                "class_name": "9", "division": "फ", "subject": "गणित",
                "class_timing": "P4-11.55AM To 12.35PM",
                "monday": "4",
            },
            {
                "teacher_name": "श्री. दीपक सोनकांबळे",
                "class_name": "7", "division": "ड", "subject": "विज्ञान",
                "class_timing": "P2-10.25AM To 11.05AM",
                "monday": "2",
            },
        ]
        existing = [
            SimpleNamespace(
                leave_teacher_name="श्री. गंगाधर दुबुकलोड",
                substitute_teacher_name="श्री. दीपक सोनकांबळे",
                start_date=date(2026, 12, 14),
                end_date=date(2026, 12, 14),
                period_number=4,
                class_name="9",
                division="फ",
                subject="गणित",
                is_active=True,
            ),
            SimpleNamespace(
                leave_teacher_name="श्री. गंगाधर दुबुकलोड",
                substitute_teacher_name="श्री. कैलास कोडळे",
                start_date=date(2026, 12, 14),
                end_date=date(2026, 12, 14),
                period_number=2,
                class_name="10",
                division="ड",
                subject="गणित",
                is_active=True,
            ),
        ]

        # 1. Duplicate leave on same date is blocked
        dup_msg = validate_teacher_leave_conflicts(
            "श्री. गंगाधर दुबुकलोड", date(2026, 12, 14), date(2026, 12, 14), existing
        )
        self.assertIsNotNone(dup_msg)
        self.assertIn("14/12/2026", dup_msg)
        self.assertIn("आधीच रजा", dup_msg)

        # 2. Substitute teacher taking leave on same date is blocked with cancel notice
        sub_conflict_msg = validate_teacher_leave_conflicts(
            "श्री. दीपक सोनकांबळे", date(2026, 12, 14), date(2026, 12, 14), existing
        )
        self.assertIsNotNone(sub_conflict_msg)
        self.assertIn("श्री. गंगाधर दुबुकलोड", sub_conflict_msg)
        self.assertIn("रद्द करा", sub_conflict_msg)

        # 3. Leave limits count distinct leave dates (2 period rows on 14/12 = 1 day)
        limit = SimpleNamespace(max_per_week=1, max_per_month=3, max_per_year=10)
        week_err = validate_teacher_leave_limits(
            "श्री. गंगाधर दुबुकलोड", date(2026, 12, 15), date(2026, 12, 15), existing, limit
        )
        self.assertIsNotNone(week_err)
        self.assertIn("आठवड्याची रजा मर्यादा", week_err)

        # Different week within monthly/yearly cap is allowed
        next_week_ok = validate_teacher_leave_limits(
            "श्री. गंगाधर दुबुकलोड", date(2026, 12, 21), date(2026, 12, 21), existing, limit
        )
        self.assertIsNone(next_week_ok)

        # 4. Daily A4 report includes P4 and timing from uploaded schedule
        daily = build_daily_substitution_report(rows, date(2026, 12, 14), existing)
        p4_rows = [r for r in daily if r["period"] == "P4"]
        self.assertEqual(len(p4_rows), 1)
        self.assertEqual(p4_rows[0]["substitute_teacher_name"], "श्री. दीपक सोनकांबळे")
        self.assertEqual(p4_rows[0]["timing"], "11:55 - 12:35")
        self.assertEqual(p4_rows[0]["class_name"], "9")
        self.assertEqual(p4_rows[0]["division"], "फ")

        # 5. Teacher-wise report counts 14/12/2026 as 1 distinct leave day
        t_report = build_teacher_leave_report(
            "श्री. गंगाधर दुबुकलोड", existing, date(2026, 12, 14), limit
        )
        self.assertEqual(t_report["counts"]["this_week"], 1)
        self.assertEqual(t_report["counts"]["this_month"], 1)
        self.assertEqual(t_report["counts"]["this_year"], 1)
        self.assertEqual(len(t_report["records"]), 1)
        self.assertEqual(t_report["records"][0]["date"], "14/12/2026")

    def test_planning_date_cutoff_after_4pm_ist(self):
        from datetime import date, datetime
        from zoneinfo import ZoneInfo
        from education_teacher_schedule import planning_date_window, validate_planning_date

        ist = ZoneInfo("Asia/Kolkata")

        # Before 4:00 PM (11:30 AM): today is allowed, past date is blocked
        morning = datetime(2026, 12, 11, 11, 30, tzinfo=ist)
        w_morning = planning_date_window(morning)
        self.assertFalse(w_morning["after_cutoff"])
        self.assertEqual(w_morning["min_date"], date(2026, 12, 11))
        self.assertIsNone(validate_planning_date(date(2026, 12, 11), morning))
        self.assertIsNotNone(validate_planning_date(date(2026, 12, 10), morning))

        # After 4:00 PM (10:20 PM on 11/12/2026): today is blocked, tomorrow 12/12/2026 is default & allowed
        night = datetime(2026, 12, 11, 22, 20, tzinfo=ist)
        w_night = planning_date_window(night)
        self.assertTrue(w_night["after_cutoff"])
        self.assertEqual(w_night["min_date"], date(2026, 12, 12))
        self.assertEqual(w_night["default_date"], date(2026, 12, 12))
        err_today = validate_planning_date(date(2026, 12, 11), night)
        self.assertIsNotNone(err_today)
        self.assertIn("4:00", err_today)
        self.assertIn("12/12/2026", err_today)
        self.assertIsNone(validate_planning_date(date(2026, 12, 12), night))

        # Saturday after 4:00 PM: default_date skips Sunday to Monday
        sat_eve = datetime(2026, 12, 12, 16, 5, tzinfo=ist)
        w_sat = planning_date_window(sat_eve)
        self.assertEqual(w_sat["min_date"], date(2026, 12, 13))
        self.assertEqual(w_sat["default_date"], date(2026, 12, 14))

    def test_cancel_cutoff_after_10am_ist_on_leave_date(self):
        from datetime import date, datetime
        from zoneinfo import ZoneInfo
        from education_teacher_schedule import can_cancel_substitution, cancel_block_message

        ist = ZoneInfo("Asia/Kolkata")
        sub = SimpleNamespace(start_date=date(2026, 12, 12), end_date=date(2026, 12, 12))

        # Night before (11/12 11:00 PM): cancellable
        self.assertTrue(can_cancel_substitution(sub, datetime(2026, 12, 11, 23, 0, tzinfo=ist)))
        # Same morning before 10:00 AM (12/12 9:59 AM): cancellable
        self.assertTrue(can_cancel_substitution(sub, datetime(2026, 12, 12, 9, 59, tzinfo=ist)))
        # Same day at 10:00 AM or later (12/12 10:00 AM): locked
        self.assertFalse(can_cancel_substitution(sub, datetime(2026, 12, 12, 10, 0, tzinfo=ist)))
        msg = cancel_block_message(sub, datetime(2026, 12, 12, 10, 5, tzinfo=ist))
        self.assertIsNotNone(msg)
        self.assertIn("12/12/2026", msg)
        self.assertIn("10:00", msg)
        # Next day (13/12): locked
        self.assertFalse(can_cancel_substitution(sub, datetime(2026, 12, 13, 8, 0, tzinfo=ist)))

    def test_daily_max_teachers_leave_cap(self):
        from datetime import date
        from education_teacher_schedule import validate_daily_teacher_leave_cap

        existing = [
            SimpleNamespace(
                leave_teacher_name="श्री. शिक्षक 1",
                start_date=date(2026, 12, 12),
                end_date=date(2026, 12, 12),
                is_active=True,
            ),
            SimpleNamespace(
                leave_teacher_name="श्री. शिक्षक 2",
                start_date=date(2026, 12, 12),
                end_date=date(2026, 12, 12),
                is_active=True,
            ),
        ]
        limit = SimpleNamespace(max_teachers_per_day=2)

        # 3rd distinct teacher on 12/12/2026 is blocked
        err = validate_daily_teacher_leave_cap(
            "श्री. शिक्षक 3", date(2026, 12, 12), date(2026, 12, 12), existing, limit
        )
        self.assertIsNotNone(err)
        self.assertIn("12/12/2026", err)
        self.assertIn("2", err)

        # Same teacher on another date (14/12/2026) is allowed
        self.assertIsNone(
            validate_daily_teacher_leave_cap(
                "श्री. शिक्षक 3", date(2026, 12, 14), date(2026, 12, 14), existing, limit
            )
        )


if __name__ == "__main__":
    unittest.main()
