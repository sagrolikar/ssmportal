import os
import re
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from flask import Flask

from education_monitoring import (
    EDUCATION_CARD_CODES,
    _academic_year_bounds,
    _academic_year_for_date,
    _education_card_department_names,
    _education_result_row_identity,
    _filter_marks_for_roster_names,
    _preferred_dashboard_year,
    _school_data_entry_status,
    classify_education_class,
    normalize_dashboard_subject,
    register_education_monitoring_routes,
)


class _MemoryScheduleQuery:
    def get(self, record_id):
        return _MemorySchedule.records.get(record_id)


class _MemorySchedule:
    records = {}
    next_id = 1
    query = _MemoryScheduleQuery()

    def __init__(self, is_active=True):
        self.id = None
        self.is_active = is_active


class _MemorySession:
    def add(self, record):
        record.id = _MemorySchedule.next_id
        _MemorySchedule.next_id += 1
        _MemorySchedule.records[record.id] = record

    def commit(self):
        pass

    def rollback(self):
        pass


class _MemoryDB:
    session = _MemorySession()


class EducationMonitoringTests(unittest.TestCase):
    def setUp(self):
        _MemorySchedule.records = {}
        _MemorySchedule.next_id = 1
        root = Path(__file__).resolve().parents[1]
        self.app = Flask(
            __name__,
            template_folder=str(root / "templates"),
        )
        self.app.secret_key = "test-session-secret"
        placeholders = {
            name: object()
            for name in (
                "Department", "StudentData", "TeacherLogin", "GhatakMarks",
                "FirstTermMarks", "SecondTermMarks", "AkarikSankalitMarks",
                "Subject", "SkillStudent", "SkillTrainer", "SkillClassRecord",
                "UdyamitaStudent", "UdyamitaBatch", "Event",
                "EducationExamSchedule", "SocialMediaPost",
            )
        }
        placeholders["EducationExamSchedule"] = _MemorySchedule
        register_education_monitoring_routes(
            self.app,
            models=placeholders,
            helpers={
                "cur_report_year": lambda: "2026-27",
                "_canonical_report_roster": lambda roster, dept: roster,
                "_resolve_marks_entries_to_roster": lambda rows, roster: (rows, {}),
            },
            schedule_db=_MemoryDB(),
        )
        self.client = self.app.test_client()

    def _csrf_from(self, response):
        match = re.search(
            rb'name="csrf_token"\s+value="([^"]+)"',
            response.data,
        )
        self.assertIsNotNone(match)
        return match.group(1).decode("utf-8")

    def test_dashboard_and_api_require_education_login(self):
        dashboard = self.client.get("/education-monitoring")
        self.assertEqual(dashboard.status_code, 302)
        self.assertIn("/education-monitoring/login", dashboard.headers["Location"])
        api = self.client.get("/api/education-monitoring/overview")
        self.assertEqual(api.status_code, 401)

    def test_login_csrf_session_and_logout(self):
        with patch.dict(os.environ, {"EDUCATION_DASHBOARD_PASSWORD": "test-only-password"}):
            login = self.client.get("/education-monitoring/login")
            self.assertEqual(login.status_code, 200)
            self.assertIn(b"Sign in to continue", login.data)
            self.assertIn("no-store", login.headers.get("Cache-Control", ""))

            csrf = self._csrf_from(login)
            invalid = self.client.post(
                "/education-monitoring/login",
                data={
                    "csrf_token": "invalid",
                    "username": "education",
                    "password": "test-only-password",
                },
            )
            self.assertEqual(invalid.status_code, 400)

            signed_in = self.client.post(
                "/education-monitoring/login",
                data={
                    "csrf_token": csrf,
                    "username": "education",
                    "password": "test-only-password",
                },
                follow_redirects=True,
            )
            self.assertEqual(signed_in.status_code, 200)
            self.assertIn(b"Education KPI Dashboard", signed_in.data)

            logout_csrf = self._csrf_from(signed_in)
            signed_out = self.client.post(
                "/education-monitoring/logout",
                data={"csrf_token": logout_csrf},
            )
            self.assertEqual(signed_out.status_code, 302)
            self.assertEqual(
                self.client.get("/api/education-monitoring/overview").status_code,
                401,
            )

    def test_subject_aliases_and_school_groups_are_canonicalized(self):
        for variant in ("MARATHI", "Marthi", "मराठी"):
            self.assertEqual(normalize_dashboard_subject(variant), "marathi")
        for variant in ("SCI", "Science", "विज्ञान"):
            self.assertEqual(normalize_dashboard_subject(variant), "science")
        self.assertEqual(
            normalize_dashboard_subject("HISTORY / GEOGRAPHY"),
            "history",
        )
        self.assertEqual(
            classify_education_class("SCSHS", "10th", "A"),
            "High School (5–10)",
        )
        self.assertEqual(
            classify_education_class("SCSHS", "11th", "A"),
            "Junior College",
        )
        self.assertEqual(
            classify_education_class("SCSHS", "12th", "HSC_VOCATIONAL"),
            "HSC Vocational",
        )
        self.assertEqual(
            _education_result_row_identity("SCSHS", "HSC Vocational", "school"),
            ("SCSHS_HSC_VOCATIONAL", "HSC Vocational"),
        )
        self.assertEqual(
            _education_result_row_identity("SCSHS", "Junior College", "school"),
            ("IZEST", "जुनिअर कॉलेज (iZest)"),
        )
        self.assertEqual(
            _education_result_row_identity("SCSHS", "High School (5–10)", "school"),
            ("SCSHS", "school"),
        )
        em_roster = [{"roll_no": "10", "english_name": "Abhijit Ananda Sangnale"}]
        et_roster = [{"roll_no": "10", "english_name": "Girgaonkar Shivaji Shankar"}]
        shared_marks = [
            SimpleNamespace(roll_no="10", name="Abhijit Ananda Sangnale", marks=15),
            SimpleNamespace(roll_no="10", name="Girgaonkar Shivaji Shankar", marks=9),
        ]
        self.assertEqual(
            [m.name for m in _filter_marks_for_roster_names(shared_marks, em_roster)],
            ["Abhijit Ananda Sangnale"],
        )
        self.assertEqual(
            [m.name for m in _filter_marks_for_roster_names(shared_marks, et_roster)],
            ["Girgaonkar Shivaji Shankar"],
        )

    def test_school_overview_matches_education_cards_and_marks_missing_entries(self):
        self.assertEqual(
            EDUCATION_CARD_CODES,
            {"SCSHS", "IZEST", "SCSSV", "JBS", "MES", "BBA"},
        )
        self.assertEqual(_school_data_entry_status(0, 0), "Data Entry Pending")
        self.assertEqual(_school_data_entry_status(0, 4), "Data Entry Pending")
        self.assertEqual(_school_data_entry_status(2, 4), "Partially Entered")
        self.assertEqual(_school_data_entry_status(4, 4), "Data Entered")
        names = _education_card_department_names([
            SimpleNamespace(
                code="SCSHS", marathi_name="श्री छत्रपती शिवाजी हायस्कूल",
                name="SCSHS", is_active=True),
            SimpleNamespace(
                code="TCS", marathi_name="कन्सेप्ट स्कूल",
                name="The Concept School", is_active=True),
            SimpleNamespace(
                code="MES", marathi_name="मिलेनियम स्कूल",
                name="MES", is_active=False),
        ])
        self.assertEqual(set(names), {"SCSHS", "IZEST"})
        self.assertEqual(names["SCSHS"], "श्री छत्रपती शिवाजी हायस्कूल")
        self.assertEqual(names["IZEST"], "जुनिअर कॉलेज (iZest)")

        dashboard = (
            Path(__file__).resolve().parents[1]
            / "templates/education_monitoring/dashboard.html"
        ).read_text()
        self.assertIn("School-wise exam results", dashboard)
        self.assertIn("<th>Exam type</th>", dashboard)
        self.assertIn("<th>Exam given</th>", dashboard)
        self.assertIn("Data Entry Pending", dashboard)
        self.assertNotIn("<th>Department</th>", dashboard)
        self.assertIn("const chartRows = depts.slice();", dashboard)
        self.assertIn("all education departments", dashboard)
        self.assertIn("data-switch-exam", dashboard)

    def test_academic_year_uses_june_to_may_boundaries(self):
        self.assertEqual(_academic_year_for_date("2026-06-01"), "2026-27")
        self.assertEqual(_academic_year_for_date("2027-05-31"), "2026-27")
        self.assertEqual(_academic_year_for_date("2026-05-31"), "2025-26")
        self.assertEqual(
            tuple(value.strftime("%Y-%m-%d") for value in _academic_year_bounds("2026-27")),
            ("2026-06-01", "2027-06-01"),
        )
        with self.assertRaises(ValueError):
            _academic_year_bounds("2026-28")

    def test_dashboard_defaults_to_latest_populated_year_without_changing_current_year_data(self):
        self.assertEqual(
            _preferred_dashboard_year("2026-27", ["2025-26"]),
            ("2025-26", "2026-27"),
        )
        self.assertEqual(
            _preferred_dashboard_year("2026-27", ["2025-26", "2026-27"]),
            ("2026-27", None),
        )
        self.assertEqual(
            _preferred_dashboard_year("2026-27", ["invalid"]),
            ("2026-27", None),
        )

    def test_schedule_mutations_require_login_and_csrf_and_validate_scope(self):
        denied = self.client.post(
            "/api/education-monitoring/exam-schedule",
            json={"exam_name": "Test"},
        )
        self.assertEqual(denied.status_code, 401)

        with patch.dict(os.environ, {"EDUCATION_DASHBOARD_PASSWORD": "test-only-password"}):
            login = self.client.get("/education-monitoring/login")
            csrf = self._csrf_from(login)
            signed_in = self.client.post(
                "/education-monitoring/login",
                data={
                    "csrf_token": csrf,
                    "username": "education",
                    "password": "test-only-password",
                },
                follow_redirects=True,
            )
            csrf = self._csrf_from(signed_in)
            invalid_csrf = self.client.post(
                "/api/education-monitoring/exam-schedule",
                json={"department_code": "SCSHS"},
                headers={"X-CSRF-Token": "invalid"},
            )
            self.assertEqual(invalid_csrf.status_code, 400)
            invalid_scope = self.client.post(
                "/api/education-monitoring/exam-schedule",
                json={"department_code": "UNKNOWN"},
                headers={"X-CSRF-Token": csrf},
            )
            self.assertEqual(invalid_scope.status_code, 400)

    def test_exam_schedule_can_be_created_updated_and_archived(self):
        with patch.dict(os.environ, {"EDUCATION_DASHBOARD_PASSWORD": "test-only-password"}):
            login = self.client.get("/education-monitoring/login")
            self.client.post(
                "/education-monitoring/login",
                data={
                    "csrf_token": self._csrf_from(login),
                    "username": "education",
                    "password": "test-only-password",
                },
            )
            csrf = self._csrf_from(self.client.get("/education-monitoring"))
            payload = {
                "department_code": "SCSHS",
                "academic_year": "2026-27",
                "exam_name": "Unit Test 1",
                "exam_type": "ghatak",
                "standard": "8th A",
                "subject": "Science",
                "exam_date": "2026-09-15",
                "start_time": "10:00",
                "max_marks": 20,
                "venue": "Room 1",
                "notes": "Morning session",
            }
            created = self.client.post(
                "/api/education-monitoring/exam-schedule",
                json=payload,
                headers={"X-CSRF-Token": csrf},
            )
            self.assertEqual(created.status_code, 200)
            schedule_id = created.get_json()["id"]
            self.assertEqual(_MemorySchedule.records[schedule_id].department_code, "SCSHS")

            payload["exam_name"] = "Unit Test 1 Revised"
            updated = self.client.put(
                f"/api/education-monitoring/exam-schedule/{schedule_id}",
                json=payload,
                headers={"X-CSRF-Token": csrf},
            )
            self.assertEqual(updated.status_code, 200)
            self.assertEqual(
                _MemorySchedule.records[schedule_id].exam_name,
                "Unit Test 1 Revised",
            )

            archived = self.client.delete(
                f"/api/education-monitoring/exam-schedule/{schedule_id}",
                headers={"X-CSRF-Token": csrf},
            )
            self.assertEqual(archived.status_code, 200)
            self.assertFalse(_MemorySchedule.records[schedule_id].is_active)


if __name__ == "__main__":
    unittest.main()
