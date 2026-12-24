"""Regression tests for department-scoped All Class Room status."""
import ast
import unittest
from types import SimpleNamespace

from flask import Flask, jsonify, request, session


SOURCE = "organization_app.py"


class Query:
    def __init__(self, rows):
        self.rows = rows

    def filter_by(self, **filters):
        return Query([
            row for row in self.rows
            if all(getattr(row, key, None) == value for key, value in filters.items())
        ])

    def execution_options(self, **_options):
        return self

    def all(self):
        return self.rows


def load_dashboard_routes():
    with open(SOURCE, encoding="utf-8") as source_file:
        tree = ast.parse(source_file.read())

    names = {
        "_class_room_expand_assignments",
        "_class_room_session_department",
        "_class_room_authorized_classes",
        "_class_room_selected_year",
        "_class_room_active_roster_counts",
        "_student_profile_completion",
        "_class_room_profile_completion",
        "_class_room_vocational_trade_label",
        "_class_room_expand_vocational_rows",
        "_class_room_vocational_rosters",
        "_student_name_identity_key",
        "_class_room_test_number",
        "_class_room_configured_test_numbers",
        "_class_room_akarik_has_marks",
        "_class_room_term_exam_has_marks",
        "_class_room_term_coverage",
        "_class_room_teacher_contacts",
        "check_class_student_data",
        "check_class_marks_data",
    }
    selected = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            node.decorator_list = []
            selected.append(node)

    logins = [
        SimpleNamespace(id=1, username="teacher1", name="Teacher 1", mobile="",
                        subject="", department="SCSSV", is_active=True, class_assigned="5th A"),
        SimpleNamespace(id=2, username="teacher2", name="Teacher 2", mobile="",
                        subject="", department="SCSSV", is_active=True, class_assigned="11th SCIENCE"),
        SimpleNamespace(id=3, username="teacher3", name="Teacher 3", mobile="",
                        subject="", department="SCSSV", is_active=True, class_assigned="8th A, D"),
        # Same class should appear once even if more than one login is assigned.
        SimpleNamespace(id=4, username="teacher4", name="Teacher 4", mobile="",
                        subject="", department="SCSSV", is_active=True, class_assigned="8th A"),
        SimpleNamespace(id=5, username="teacher5", name="Teacher 5", mobile="",
                        subject="", department="SCSSV", is_active=False, class_assigned="9th A"),
        SimpleNamespace(id=6, username="teacher6", name="Teacher 6", mobile="",
                        subject="", department="SCSHS", is_active=True, class_assigned="6th B"),
    ]
    student_rows = [
        SimpleNamespace(department="SCSSV", academic_year="2026-27", is_active=True,
                        class_name="5th A", total_students=43,
                        student_json_data='[{"roll_no":"1","class":"5th","division":"A",'
                                          '"marathi_name":"विद्यार्थी नाव",'
                                          '"english_name":"Student Name",'
                                          '"mobile":"9876543210"}]',
                        last_updated=None, id=1, file_name="students.json",
                        teacher_username="teacher1"),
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
                        standard="5th", division="A", test_no="1"),
        SimpleNamespace(department="SCSHS", academic_year="2026-27",
                        standard="6th", division="B", test_no="1"),
        SimpleNamespace(department="SCSSV", academic_year="2025-26",
                        standard="9th", division="A", test_no="1"),
        SimpleNamespace(department="SCSSV", academic_year="2026-27",
                        standard="12th", division="SCIENCE", test_no="1"),
    ]
    first_rows = [
        SimpleNamespace(department="SCSSV", academic_year="2026-27",
                        standard="8th", division="D", roll_no="1",
                        subject="English", marks=75, status="उत्तीर्ण"),
    ]
    second_rows = []
    akarik_rows = [
        SimpleNamespace(department="SCSSV", academic_year="2026-27",
                        standard="5th", division="A", term="first", roll_no="1",
                        subject="Marathi", akarik_total=10, sankalit_total2=10),
        SimpleNamespace(department="SCSHS", academic_year="2026-27",
                        standard="6th", division="B", term="first", roll_no="1",
                        subject="Hindi", akarik_total=10, sankalit_total2=10),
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

    class Subject(Model):
        pass

    StudentData.query = Query(student_rows)
    TeacherLogin.query = Query(logins)
    GhatakMarks.query = Query(ghatak_rows)
    FirstTermMarks.query = Query(first_rows)
    SecondTermMarks.query = Query(second_rows)
    AkarikSankalitMarks.query = Query(akarik_rows)
    Subject.query = Query([])

    app = Flask("all-class-room-test")
    app.secret_key = "test-only"
    app.testing = True
    namespace = {
        "app": app,
        "session": session,
        "request": request,
        "jsonify": jsonify,
        "cur_report_year": lambda: "2026-27",
        "StudentData": StudentData,
        "TeacherLogin": TeacherLogin,
        "GhatakMarks": GhatakMarks,
        "FirstTermMarks": FirstTermMarks,
        "SecondTermMarks": SecondTermMarks,
        "AkarikSankalitMarks": AkarikSankalitMarks,
        "Subject": Subject,
        "CLASS_ROOM_REPORT_YEARS": [
            f"{year}-{str(year + 1)[-2:]}" for year in range(2025, 2043)
        ],
        "DEFAULT_REPORT_YEAR": "2026-27",
        "datetime": __import__("datetime").datetime,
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
        profile = payload["student_profile_completion"]["5th A"]
        self.assertEqual(profile["students"], 1)
        self.assertGreater(profile["percent"], 0)
        self.assertEqual(len(profile["sections"]), 7)
        self.assertNotIn("विद्यार्थी नाव", repr(profile))
        self.assertEqual(payload["department"], "SCSSV")
        self.assertEqual(payload["academic_year"], "2026-27")

    def test_marks_status_uses_scoped_database_records_not_shared_files(self):
        payload = self.client.get("/marks").get_json()
        self.assertEqual(payload["ghatak"], ["5th A"])
        self.assertEqual(payload["firstTerm"], [])
        self.assertEqual(payload["first_term_coverage"]["5th A"]["status"], "partial")
        self.assertEqual(payload["first_term_coverage"]["8th D"]["status"], "partial")
        self.assertEqual(payload["secondTerm"], [])
        self.assertEqual(payload["department"], "SCSSV")

    def test_switching_department_changes_only_its_own_class_and_mark_results(self):
        with self.client.session_transaction() as sess:
            # A previous teacher session may leave SCSSV here; the active
            # department login is the authoritative dashboard context.
            sess["teacher_department"] = "SCSSV"
            sess["logged_in_department"] = "SCSHS"
            sess["user_department"] = "SCSHS"
        students = self.client.get("/students").get_json()
        marks = self.client.get("/marks").get_json()
        self.assertEqual(students["expected_classes"], ["6th B"])
        self.assertEqual(students["classes"], ["6th B"])
        self.assertEqual(marks["ghatak"], ["6th B"])
        self.assertEqual(marks["firstTerm"], [])
        self.assertEqual(marks["first_term_coverage"]["6th B"]["status"], "partial")
        self.assertEqual(marks["department"], "SCSHS")


if __name__ == "__main__":
    unittest.main()
