import os
import re
import unittest
from pathlib import Path
from unittest.mock import patch

from flask import Flask

from education_monitoring import (
    classify_education_class,
    normalize_dashboard_subject,
    register_education_monitoring_routes,
)


class EducationMonitoringTests(unittest.TestCase):
    def setUp(self):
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
                "UdyamitaStudent", "UdyamitaBatch", "Event", "SocialMediaPost",
            )
        }
        register_education_monitoring_routes(
            self.app,
            models=placeholders,
            helpers={
                "cur_report_year": lambda: "2026-27",
                "_canonical_report_roster": lambda roster, dept: roster,
                "_resolve_marks_entries_to_roster": lambda rows, roster: (rows, {}),
            },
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


if __name__ == "__main__":
    unittest.main()
