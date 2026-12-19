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
                "department": "SCSSV", "academic_year": "2026-27",
                "standard": "8th", "division": "A", "test_no": "चाचणी 2",
            })(),
            type("Mark", (), {
                "department": "SCSHS", "academic_year": "2026-27",
                "standard": "8th", "division": "A", "test_no": "चाचणी 4",
            })(),
        ]
        generic_subject = type("SubjectRow", (), {
            "department": "SCSSV", "academic_year": "2026-27", "is_active": True,
            "standard": "8th", "division": "A", "exam_type": "घटक चाचणी",
        })()
        helpers = load_helpers(
            {
                "_class_room_test_number",
                "_class_room_configured_test_numbers",
                "check_class_marks_data",
            },
            session={"teacher_department": "SCSSV"},
            cur_report_year=lambda: "2026-27",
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
        self.assertEqual(result["ghatak_tests"], [1, 2, 3, 4, 5])
        self.assertEqual(result["ghatak_by_test"]["2"], ["8th A"])
        self.assertNotIn("8th D", result["ghatak_by_test"]["2"])

    def test_dashboard_renders_test_columns_and_clickable_teacher_phone(self):
        template = Path("templates/simple_org_dashboard.html").read_text(encoding="utf-8")
        self.assertIn("ghatakTests.map(testNo => `<th>घटक चाचणी ${testNo}</th>`)", template)
        self.assertIn('href="tel:${tel}"', template)
        self.assertIn("class_teachers", template)


if __name__ == "__main__":
    unittest.main()
