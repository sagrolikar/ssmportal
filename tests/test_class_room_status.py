import ast
from pathlib import Path
import unittest


SOURCE = Path("organization_app.py").read_text(encoding="utf-8")


def load_helpers(names, **injected):
    tree = ast.parse(SOURCE)
    functions = [
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in names
    ]
    namespace = dict(injected)
    exec(
        compile(ast.Module(body=functions, type_ignores=[]), "organization_app.py", "exec"),
        namespace,
    )
    return namespace


class FakeQuery:
    def __init__(self, rows):
        self.rows = rows

    def filter_by(self, **filters):
        return FakeQuery([
            row for row in self.rows
            if all(getattr(row, key, None) == value for key, value in filters.items())
        ])

    def execution_options(self, **_options):
        return self

    def all(self):
        return list(self.rows)


class FakeApp:
    logger = type("Logger", (), {"exception": lambda *args: None})()

    @staticmethod
    def route(*args, **kwargs):
        return lambda function: function


class ClassRoomStatusTests(unittest.TestCase):
    def test_test_numbers_parse_numbered_and_legacy_labels(self):
        helper = load_helpers({"_class_room_test_number"})["_class_room_test_number"]
        self.assertEqual(helper("चाचणी 1"), 1)
        self.assertEqual(helper("घटक चाचणी 5"), 5)
        self.assertEqual(helper("घटक चाचणी"), 1)
        self.assertIsNone(helper("प्रथम सत्र"))

    def test_class_room_year_defaults_and_rejects_years_outside_the_allowed_range(self):
        years = [
            f"{start_year}-{str(start_year + 1)[-2:]}"
            for start_year in range(2025, 2043)
        ]
        helper = load_helpers(
            {"_class_room_selected_year"},
            CLASS_ROOM_REPORT_YEARS=years,
            DEFAULT_REPORT_YEAR="2026-27",
        )["_class_room_selected_year"]
        self.assertEqual(helper(None), "2026-27")
        self.assertEqual(helper("2025-26"), "2025-26")
        self.assertEqual(helper("2042-43"), "2042-43")
        self.assertIsNone(helper("2043-44"))

    def test_generic_unit_test_configuration_exposes_tests_one_through_five(self):
        subject_rows = [
            type("SubjectRow", (), {
                "department": "SCSSV", "academic_year": "2026-27", "is_active": True,
                "standard": "8th", "division": "A", "exam_type": "घटक चाचणी",
            })(),
            type("SubjectRow", (), {
                "department": "SCSSV", "academic_year": "2026-27", "is_active": True,
                "standard": "9th", "division": "A", "exam_type": "घटक चाचणी 5",
            })(),
            type("SubjectRow", (), {
                "department": "SCSHS", "academic_year": "2026-27", "is_active": True,
                "standard": "10th", "division": "A", "exam_type": "घटक चाचणी 4",
            })(),
        ]
        fake_subject = type("Subject", (), {"query": FakeQuery(subject_rows)})
        helper = load_helpers(
            {"_class_room_test_number", "_class_room_configured_test_numbers"},
            Subject=fake_subject,
        )["_class_room_configured_test_numbers"]
        result = helper("SCSSV", "2026-27", ["8th A", "9th A"])
        self.assertEqual(result, {1, 2, 3, 4, 5})

    def test_student_status_and_contacts_use_the_selected_department_year(self):
        student_rows = [
            type("StudentRow", (), {
                "department": "SCSSV", "academic_year": "2025-26", "is_active": True,
                "class_name": "8th A", "total_students": 25,
            })(),
            type("StudentRow", (), {
                "department": "SCSSV", "academic_year": "2026-27", "is_active": True,
                "class_name": "8th A", "total_students": 30,
            })(),
            type("StudentRow", (), {
                "department": "SCSHS", "academic_year": "2025-26", "is_active": True,
                "class_name": "8th A", "total_students": 40,
            })(),
        ]
        teacher_rows = [
            type("Teacher", (), {
                "id": 1, "department": "SCSSV", "is_active": True,
                "class_assigned": "8th A", "name": "Teacher A",
                "mobile": "9876543210", "subject": "गणित",
            })()
        ]
        fake_student_data = type("StudentData", (), {"query": FakeQuery(student_rows)})
        fake_login = type("TeacherLogin", (), {"query": FakeQuery(teacher_rows)})
        helpers = load_helpers(
            {
                "_class_room_expand_assignments",
                "_class_room_selected_year",
                "_class_room_teacher_contacts",
                "check_class_student_data",
            },
            request=type("Request", (), {"args": {"year": "2025-26"}})(),
            session={"teacher_department": "SCSSV", "report_year": "2026-27"},
            CLASS_ROOM_REPORT_YEARS=[
                f"{start_year}-{str(start_year + 1)[-2:]}"
                for start_year in range(2025, 2043)
            ],
            DEFAULT_REPORT_YEAR="2026-27",
            _class_room_authorized_classes=lambda department: ["8th A"],
            StudentData=fake_student_data,
            TeacherLogin=fake_login,
            jsonify=lambda payload: payload,
            app=FakeApp(),
        )
        result = helpers["check_class_student_data"]()
        self.assertEqual(result["academic_year"], "2025-26")
        self.assertEqual(result["class_counts"], {"8th A": 25})
        self.assertEqual(result["class_teachers"]["8th A"][0]["mobile"], "9876543210")

    def test_teacher_contacts_follow_active_department_class_assignments(self):
        teachers = [
            type("Teacher", (), {
                "id": 1, "department": "SCSSV", "is_active": True,
                "class_assigned": "8th A, D", "name": "Teacher A",
                "mobile": "9876543210", "subject": "गणित",
            })(),
            type("Teacher", (), {
                "id": 2, "department": "SCSHS", "is_active": True,
                "class_assigned": "8th A", "name": "Other Department",
                "mobile": "9000000000", "subject": "विज्ञान",
            })(),
        ]
        fake_login = type("TeacherLogin", (), {"query": FakeQuery(teachers)})
        helpers = load_helpers(
            {"_class_room_expand_assignments", "_class_room_teacher_contacts"},
            TeacherLogin=fake_login,
        )
        contacts = helpers["_class_room_teacher_contacts"]("SCSSV", ["8th A", "8th D"])
        self.assertEqual(contacts["8th A"][0]["name"], "Teacher A")
        self.assertEqual(contacts["8th D"][0]["mobile"], "9876543210")

    def test_marks_status_returns_test_by_test_rows_only_for_department_year_classes(self):
        class FakeModel:
            def __init__(self, rows):
                self.query = FakeQuery(rows)

        ghatak_rows = [
            type("Mark", (), {
                "department": "SCSSV", "academic_year": "2025-26",
                "standard": "8th", "division": "A", "test_no": "चाचणी 2",
            })(),
            type("Mark", (), {
                "department": "SCSHS", "academic_year": "2025-26",
                "standard": "8th", "division": "A", "test_no": "चाचणी 4",
            })(),
        ]
        generic_subject = type("SubjectRow", (), {
            "department": "SCSSV", "academic_year": "2025-26", "is_active": True,
            "standard": "8th", "division": "A", "exam_type": "घटक चाचणी",
        })()
        helpers = load_helpers(
            {
                "_class_room_test_number",
                "_class_room_configured_test_numbers",
                "_class_room_selected_year",
                "check_class_marks_data",
            },
            request=type("Request", (), {"args": {"year": "2025-26"}})(),
            session={"teacher_department": "SCSSV"},
            CLASS_ROOM_REPORT_YEARS=[
                f"{start_year}-{str(start_year + 1)[-2:]}"
                for start_year in range(2025, 2043)
            ],
            DEFAULT_REPORT_YEAR="2026-27",
            _class_room_authorized_classes=lambda department: ["8th A", "8th D"],
            GhatakMarks=FakeModel(ghatak_rows),
            FirstTermMarks=FakeModel([]),
            SecondTermMarks=FakeModel([]),
            AkarikSankalitMarks=FakeModel([]),
            Subject=FakeModel([generic_subject]),
            jsonify=lambda payload: payload,
            app=FakeApp(),
        )
        result = helpers["check_class_marks_data"]()
        self.assertTrue(result["success"])
        self.assertEqual(result["academic_year"], "2025-26")
        self.assertEqual(result["ghatak_tests"], [1, 2, 3, 4, 5])
        self.assertEqual(result["ghatak_by_test"]["2"], ["8th A"])
        self.assertNotIn("8th D", result["ghatak_by_test"]["2"])

    def test_dashboard_renders_test_columns_and_clickable_teacher_phone(self):
        template = Path("templates/simple_org_dashboard.html").read_text(encoding="utf-8")
        self.assertIn("Array.from({ length: 18 }", template)
        self.assertIn("const defaultClassRoomYear = '2026-27'", template)
        self.assertIn("fetch(`/api/check-class-marks-data${yearQuery}`)", template)
        self.assertIn("ghatakTests.map(testNo => `<th>घटक चाचणी ${testNo}</th>`)", template)
        self.assertIn('href="tel:${tel}"', template)
        self.assertIn("class_teachers", template)


if __name__ == "__main__":
    unittest.main()
