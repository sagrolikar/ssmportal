import json
import os
from pathlib import Path
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from flask import Flask, session

import education_student_information as student_info
from education_student_information import register_education_student_information_routes
from report_summary_utils import choose_roster


class MemoryQuery:
    def __init__(self, rows):
        self.rows = rows

    def filter_by(self, **filters):
        return MemoryQuery([
            row for row in self.rows
            if all(getattr(row, key, None) == value
                   for key, value in filters.items())
        ])

    def all(self):
        return list(self.rows)


class EducationStudentInformationTests(unittest.TestCase):
    def setUp(self):
        env_patch = patch.dict(
            os.environ,
            {"EDUCATION_STUDENT_INFO_PASSWORD": "student-info-test-password"},
        )
        env_patch.start()
        self.addCleanup(env_patch.stop)
        with student_info._login_lock:
            student_info._login_failures.clear()
        self.student = {
            "english_name": "Akash Vichare Pallavi",
            "marathi_name": "पल्लवी आकाश विचारे",
            "father_name_english": "Akash Vichare",
            "father_name_marathi": "आकाश विचारे",
            "mother_name_english": "Meera Vichare",
            "date_of_birth": "2012-06-10",
            "mobile": "9876543210",
            "aadhar": "123456789012",
            "village": "Sagaroli",
            "hostel": "सरदार वसतिगृह",
            "gr_no": "GR-45",
            "roll_no": "7",
            "gender": "Female",
            "custom_fields": {"विशेष नोंद": "शिक्षकांची नोंद"},
            "subjects": {"गणित": 20},
        }
        self.current = SimpleNamespace(
            id=8, department="SCSHS", academic_year="2026-27",
            is_active=True, teacher_username="teacher_a",
            class_name="6th A", standard="6th", division="A",
            file_name="students_teacher_a.json",
            student_json_data=json.dumps([self.student], ensure_ascii=False),
        )
        self.stale = SimpleNamespace(
            id=7, department="SCSHS", academic_year="2026-27",
            is_active=True, teacher_username="old_teacher",
            class_name="6th A", standard="6th", division="A",
            file_name="students_old_teacher.json",
            student_json_data=json.dumps([dict(self.student, english_name="Wrong Student")]),
        )
        self.teacher = SimpleNamespace(
            username="teacher_a", class_assigned="6th A", name="Current Teacher",
            department="SCSHS", is_active=True,
        )
        self.students_model = type("StudentDataFake", (), {
            "query": MemoryQuery([self.current, self.stale])
        })
        self.teachers_model = type("TeacherLoginFake", (), {
            "query": MemoryQuery([self.teacher])
        })

        def canonical_roster(students, _dept):
            result = []
            for index, original in enumerate(students):
                row = dict(original)
                row["_storage_index"] = index
                row["_english_display_name"] = "Vichare Pallavi Akash"
                row["_marathi_display_name"] = "विचारे पल्लवी आकाश"
                result.append(row)
            return result

        self.app = Flask("education-student-info-test")
        self.app.secret_key = "test-only-session-key"
        register_education_student_information_routes(
            self.app,
            models={
                "StudentData": self.students_model,
                "TeacherLogin": self.teachers_model,
            },
            helpers={
                "cur_report_year": lambda: session.get("report_year", "2026-27"),
                "_canonical_report_roster": canonical_roster,
                "choose_roster": choose_roster,
            },
        )
        self.client = self.app.test_client()
        with self.client.session_transaction() as current_session:
            current_session["logged_in_department"] = "SCSHS"

    def authenticate(self, password="student-info-test-password"):
        return self.client.post(
            "/api/education-student-info/auth",
            json={"password": password},
            environ_overrides={"REMOTE_ADDR": "192.0.2.10"},
        )

    def test_search_and_detail_require_password_and_use_current_class_roster(self):
        response = self.client.post(
            "/api/education-student-info/search", json={"query": "Akash"}
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.authenticate().status_code, 200)

        response = self.client.post(
            "/api/education-student-info/search", json={"query": "Akash"}
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(len(data["students"]), 1)
        self.assertEqual(data["students"][0]["record_id"], 8)
        self.assertEqual(data["students"][0]["name"], "Vichare Pallavi Akash")
        self.assertNotIn("aadhar", data["students"][0])
        self.assertIn("no-store", response.headers["Cache-Control"])

        detail = self.client.post(
            "/api/education-student-info/detail",
            json={"record_id": 8, "storage_index": 0},
        )
        self.assertEqual(detail.status_code, 200)
        profile = detail.get_json()["student"]
        self.assertEqual(profile["head_teacher"], "Current Teacher")
        fields = {field["label"]: field["value"] for field in profile["fields"]}
        self.assertEqual(fields["आधार क्रमांक"], "123456789012")
        self.assertEqual(fields["जन्मतारीख"], "2012-06-10")
        self.assertEqual(profile["custom_fields"][0]["value"], "शिक्षकांची नोंद")
        self.assertNotIn("subjects", profile)

    def test_search_matches_each_requested_profile_field(self):
        self.authenticate()
        for term in (
            "Pallavi", "Vichare", "Akash", "Sagaroli", "2012-06",
            "सरदार", "987654", "123456",
        ):
            with self.subTest(term=term):
                response = self.client.post(
                    "/api/education-student-info/search", json={"query": term}
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(len(response.get_json()["students"]), 1)

    def test_login_fails_closed_and_rate_limits_password_guesses(self):
        with patch.dict("os.environ", {"EDUCATION_STUDENT_INFO_PASSWORD": ""}):
            self.assertEqual(self.authenticate().status_code, 503)
        with patch.dict("os.environ", {"EDUCATION_STUDENT_INFO_PASSWORD": "correct"}):
            for _ in range(student_info.LOGIN_LIMIT):
                self.assertEqual(self.authenticate("wrong").status_code, 401)
            self.assertEqual(self.authenticate("wrong").status_code, 429)
            self.assertEqual(self.authenticate("correct").status_code, 429)

    def test_access_expires_on_department_or_academic_year_change(self):
        self.authenticate()
        with self.client.session_transaction() as current_session:
            current_session["logged_in_department"] = "SCSSV"
        response = self.client.post(
            "/api/education-student-info/search", json={"query": "Akash"}
        )
        self.assertEqual(response.status_code, 401)

        with self.client.session_transaction() as current_session:
            current_session["logged_in_department"] = "SCSHS"
            current_session["education_student_info_department"] = "SCSHS"
            current_session["education_student_info_year"] = "2026-27"
            current_session["education_student_info_login_at"] = student_info.time.time()
            current_session["report_year"] = "2027-28"
        response = self.client.post(
            "/api/education-student-info/search", json={"query": "Akash"}
        )
        self.assertEqual(response.status_code, 401)

    def test_short_search_and_unknown_department_are_rejected(self):
        self.authenticate()
        short = self.client.post(
            "/api/education-student-info/search", json={"query": "A"}
        )
        self.assertEqual(short.status_code, 400)
        self.assertIn("किमान 2", short.get_json()["error"])
        with self.client.session_transaction() as current_session:
            current_session["logged_in_department"] = "SANTHA"
        self.assertEqual(self.authenticate().status_code, 403)

    def test_ambiguous_duplicate_class_rosters_are_not_searched(self):
        self.authenticate()
        with self.client.session_transaction() as current_session:
            current_session["education_student_info_department"] = "SCSHS"
            current_session["logged_in_department"] = "SCSHS"
        self.teachers_model.query = MemoryQuery([])
        response = self.client.post(
            "/api/education-student-info/search", json={"query": "Akash"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["students"], [])
        self.assertEqual(response.get_json()["ambiguous_classes"], ["6th A"])

    def test_education_management_button_and_profile_modal_are_present(self):
        from jinja2 import Environment

        template = (Path(__file__).resolve().parents[1]
                    / "templates" / "simple_org_dashboard.html").read_text()
        Environment().parse(template)
        self.assertIn('id="educationStudentInformationButton"', template)
        self.assertIn('id="educationStudentInformationModal"', template)
        self.assertIn("नाव, वडिलांचे नाव, आडनाव", template)
        self.assertIn("आधार क्रमांक", template)
        move_modal = template.index("document.body.appendChild(modalEl)", template.index("window.openEducationStudentInformation"))
        create_modal = template.index("bootstrap.Modal.getOrCreateInstance(modalEl)", move_modal)
        self.assertLess(move_modal, create_modal)


if __name__ == "__main__":
    unittest.main()
