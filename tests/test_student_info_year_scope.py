"""Exercise the directory against the app's automatic ORM year boundary."""
import json
import os
import unittest
from unittest.mock import patch

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.orm import Session, with_loader_criteria

from education_student_information import register_education_student_information_routes
from report_summary_utils import choose_roster


class StudentInfoOrmYearScopeTests(unittest.TestCase):
    def test_directory_year_selector_is_explicit_without_disabling_normal_scope(self):
        app = Flask("student-info-orm-year-test")
        app.secret_key = "test-only-key"
        app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
        db = SQLAlchemy(app)

        class Roster(db.Model):
            id = db.Column(db.Integer, primary_key=True)
            department = db.Column(db.String)
            academic_year = db.Column(db.String)
            standard = db.Column(db.String)
            division = db.Column(db.String)
            class_name = db.Column(db.String)
            teacher_username = db.Column(db.String)
            file_name = db.Column(db.String)
            student_json_data = db.Column(db.Text)
            is_active = db.Column(db.Boolean)

        class Teacher(db.Model):
            id = db.Column(db.Integer, primary_key=True)
            department = db.Column(db.String)
            username = db.Column(db.String)
            class_assigned = db.Column(db.String)
            name = db.Column(db.String)
            is_active = db.Column(db.Boolean)

        def current_year_scope(state):
            if state.is_select and not state.execution_options.get("include_all_years"):
                state.statement = state.statement.options(
                    with_loader_criteria(Roster, Roster.academic_year == "2026-27")
                )

        register_education_student_information_routes(
            app, {"StudentData": Roster, "TeacherLogin": Teacher}, {
                "cur_report_year": lambda: "2026-27",
                "choose_roster": choose_roster,
                "_canonical_report_roster": lambda students, _dept: [
                    dict(student, _storage_index=index)
                    for index, student in enumerate(students)
                ],
            },
        )
        with app.app_context():
            db.create_all()
            for year, name in (("2025-26", "Historical Student"), ("2026-27", "Current Student")):
                db.session.add(Roster(
                    department="MES", academic_year=year, standard="6th",
                    division="A", class_name="6th A", teacher_username="teacher",
                    file_name="students_teacher.json", is_active=True,
                    student_json_data=json.dumps([{"english_name": name}]),
                ))
            db.session.commit()
            event.listen(Session, "do_orm_execute", current_year_scope)
            try:
                with patch.dict(os.environ, {
                    "EDUCATION_STUDENT_INFO_PASSWORD": "test-directory-password"
                }):
                    client = app.test_client()
                    self.assertEqual(client.post(
                        "/api/education-student-info/auth",
                        json={"password": "test-directory-password"},
                    ).status_code, 200)
                    all_years = client.post(
                        "/api/education-student-info/search", json={"query": "Student"}
                    ).get_json()
                    self.assertEqual(len(all_years["students"]), 2)
                    historical = client.post(
                        "/api/education-student-info/search",
                        json={"query": "Historical", "academic_year": "2025-26"},
                    ).get_json()["students"]
                    self.assertEqual(len(historical), 1)
                    detail = client.post(
                        "/api/education-student-info/detail",
                        json={"record_id": historical[0]["record_id"], "storage_index": 0},
                    ).get_json()
                    self.assertEqual(detail["student"]["academic_year"], "2025-26")
                    # Ordinary school/marks reads still retain their year guard.
                    self.assertEqual([r.academic_year for r in Roster.query.all()], ["2026-27"])
            finally:
                event.remove(Session, "do_orm_execute", current_year_scope)
                db.session.remove()
                db.engine.dispose()
