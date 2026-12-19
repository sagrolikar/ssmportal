"""Regression tests for department-scoped All Class Room status."""
import ast
import unittest
from types import SimpleNamespace

from flask import Flask, jsonify, session


SOURCE = "organization_app.py"


class Query:
    def __init__(self, rows):
        self.rows = rows

    def filter_by(self, **filters):
        return Query([
            row for row in self.rows
            if all(getattr(row, key, None) == value for key, value in filters.items())
        ])

    def all(self):
        return self.rows


def load_dashboard_routes():
    with open(SOURCE, encoding="utf-8") as source_file:
        tree = ast.parse(source_file.read())

    names = {
        "_class_room_expand_assignments",
        "_class_room_authorized_classes",
        "check_class_student_data",
        "check_class_marks_data",
    }
    selected = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            node.decorator_list = []
            selected.append(node)

    logins = [
        SimpleNamespace(department="SCSSV", is_active=True, class_assigned="5th A"),
        SimpleNamespace(department="SCSSV", is_active=True, class_assigned="11th SCIENCE"),
        SimpleNamespace(department="SCSSV", is_active=True, class_assigned="8th A, D"),
        # Same class should appear once even if more than one login is assigned.
        SimpleNamespace(department="SCSSV", is_active=True, class_assigned="8th A"),
        SimpleNamespace(department="SCSSV", is_active=False, class_assigned="9th A"),
        SimpleNamespace(department="SCSHS", is_active=True, class_assigned="6th B"),
    ]
    student_rows = [
        SimpleNamespace(department="SCSSV", academic_year="2026-27", is_active=True,
                        class_name="5th A", total_students=43),
        SimpleNamespace(department="SCSHS", academic_year="2026-27", is_active=True,
                        class_name="6th B", total_students=29),
        SimpleNamespace(department="SCSSV", academic_year="2025-26", is_active=True,
                        class_name="9th A", total_students=31),
        # Active database row with no active login must not be listed.
        SimpleNamespace(department="SCSSV", academic_year="2026-27", is_active=True,
                        class_name="12th SCIENCE", total_students=50),
    ]
    ghatak_rows = [
        SimpleNamespace(department="SCSSV", academic_year="2026-27",
                        standard="5th", division="A"),
        SimpleNamespace(department="SCSHS", academic_year="2026-27",
                        standard="6th", division="B"),
        SimpleNamespace(department="SCSSV", academic_year="2025-26",
                        standard="9th", division="A"),
        SimpleNamespace(department="SCSSV", academic_year="2026-27",
                        standard="12th", division="SCIENCE"),
    ]
    first_rows = [
        SimpleNamespace(department="SCSSV", academic_year="2026-27",
                        standard="8th", division="D"),
    ]
    second_rows = []
    akarik_rows = [
        SimpleNamespace(department="SCSSV", academic_year="2026-27",
                        standard="5th", division="A", term="first"),
        SimpleNamespace(department="SCSHS", academic_year="2026-27",
                        standard="6th", division="B", term="first"),
    ]

    class Model:
        pass

    class StudentData(Model):
        pass

    class TeacherLogin(Model):
        pass

    class GhatakMarks(Model):
        pass

    class FirstTermMarks(Model):
        pass

    class SecondTermMarks(Model):
        pass

    class AkarikSankalitMarks(Model):
        pass

    StudentData.query = Query(student_rows)
    TeacherLogin.query = Query(logins)
    GhatakMarks.query = Query(ghatak_rows)
    FirstTermMarks.query = Query(first_rows)
    SecondTermMarks.query = Query(second_rows)
    AkarikSankalitMarks.query = Query(akarik_rows)

    app = Flask("all-class-room-test")
    app.secret_key = "test-only"
    app.testing = True
    namespace = {
        "app": app,
        "session": session,
        "jsonify": jsonify,
        "cur_report_year": lambda: "2026-27",
        "StudentData": StudentData,
        "TeacherLogin": TeacherLogin,
        "GhatakMarks": GhatakMarks,
        "FirstTermMarks": FirstTermMarks,
        "SecondTermMarks": SecondTermMarks,
        "AkarikSankalitMarks": AkarikSankalitMarks,
    }
    exec(compile(ast.Module(body=selected, type_ignores=[]), SOURCE, "exec"), namespace)
    app.add_url_rule("/students", view_func=namespace["check_class_student_data"])
    app.add_url_rule("/marks", view_func=namespace["check_class_marks_data"])
    return app, namespace


class AllClassRoomDepartmentScopeTests(unittest.TestCase):
    def setUp(self):
        self.app, self.namespace = load_dashboard_routes()
        self.client = self.app.test_client()
        with self.client.session_transaction() as sess:
            sess["teacher_department"] = "SCSSV"

    def test_class_list_is_unique_active_logins_only_and_expands_divisions(self):
        with self.app.test_request_context():
            expand = self.namespace["_class_room_expand_assignments"]
            self.assertEqual(expand("8th A, D"), ["8th A", "8th D"])
            self.assertEqual(
                expand("8th A, 9th B"),
                ["8th A", "9th B"],
            )
        payload = self.client.get("/students").get_json()
        self.assertEqual(payload["expected_classes"], [
            "5th A", "8th A", "8th D", "11th SCIENCE",
        ])

    def test_student_data_status_is_department_year_and_login_scoped(self):
        payload = self.client.get("/students").get_json()
        self.assertEqual(payload["classes"], ["5th A"])
        self.assertEqual(payload["class_counts"], {"5th A": 43})
        self.assertEqual(payload["department"], "SCSSV")
        self.assertEqual(payload["academic_year"], "2026-27")

    def test_marks_status_uses_scoped_database_records_not_shared_files(self):
        payload = self.client.get("/marks").get_json()
        self.assertEqual(payload["ghatak"], ["5th A"])
        self.assertEqual(payload["firstTerm"], ["5th A", "8th D"])
        self.assertEqual(payload["secondTerm"], [])
        self.assertEqual(payload["department"], "SCSSV")

    def test_switching_department_changes_only_its_own_class_and_mark_results(self):
        with self.client.session_transaction() as sess:
            sess["teacher_department"] = "SCSHS"
        students = self.client.get("/students").get_json()
        marks = self.client.get("/marks").get_json()
        self.assertEqual(students["expected_classes"], ["6th B"])
        self.assertEqual(students["classes"], ["6th B"])
        self.assertEqual(marks["ghatak"], ["6th B"])
        self.assertEqual(marks["firstTerm"], ["6th B"])
        self.assertEqual(marks["department"], "SCSHS")


if __name__ == "__main__":
    unittest.main()
