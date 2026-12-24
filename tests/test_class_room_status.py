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
    def test_active_dashboard_department_overrides_stale_teacher_department(self):
        department = load_helpers(
            {"_class_room_session_department"},
            session={
                "logged_in_department": "SCSHS",
                "user_department": "SCSHS",
                "teacher_department": "SCSSV",
            },
        )["_class_room_session_department"]
        self.assertEqual(department(), "SCSHS")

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

    def test_one_missing_subject_mark_reports_99_percent_and_names_the_subject(self):
        helper = load_helpers({"_class_room_term_coverage"})["_class_room_term_coverage"]
        rolls = {str(index) for index in range(1, 50)}
        records = {
            "exam": {
                "9th A": {
                    "इंग्लिश": set(rolls),
                    "इतिहास व भूगोल": set(rolls),
                    "गणित": set(rolls),
                    "मराठी": set(rolls),
                    "विज्ञान": set(rolls),
                    "संस्कृत": set(rolls - {"49"}),
                }
            },
            "akarik": {},
        }
        result = helper(
            ["9th A"],
            {"9th A": 49},
            {"exam": {}, "akarik": {}},
            records,
        )["9th A"]
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["percent"], 99)
        self.assertEqual(result["saved_entries"], 293)
        self.assertEqual(result["expected_entries"], 294)
        self.assertEqual(result["completed_subjects"], 5)
        self.assertEqual(
            [item["subject"] for item in result["subject_details"] if not item["complete"]],
            ["संस्कृत"],
        )

    def test_student_status_and_contacts_use_the_selected_department_year(self):
        student_rows = [
            type("StudentRow", (), {
                "id": 1, "department": "SCSSV", "academic_year": "2025-26", "is_active": True,
                "class_name": "8th A", "teacher_username": "teachera", "file_name": "feedesk_a.json",
                "total_students": 25, "last_updated": None,
            })(),
            type("StudentRow", (), {
                "id": 2, "department": "SCSSV", "academic_year": "2026-27", "is_active": True,
                "class_name": "8th A", "teacher_username": "teachera", "file_name": "feedesk_a.json",
                "total_students": 30, "last_updated": None,
            })(),
            type("StudentRow", (), {
                "id": 3, "department": "SCSHS", "academic_year": "2025-26", "is_active": True,
                "class_name": "8th A", "teacher_username": "other", "file_name": "feedesk_o.json",
                "total_students": 40, "last_updated": None,
            })(),
        ]
        teacher_rows = [
            type("Teacher", (), {
                "id": 1, "department": "SCSSV", "is_active": True,
                "username": "teachera", "class_assigned": "8th A", "name": "Teacher A",
                "mobile": "9876543210", "subject": "गणित",
            })()
        ]
        fake_student_data = type("StudentData", (), {"query": FakeQuery(student_rows)})
        fake_login = type("TeacherLogin", (), {"query": FakeQuery(teacher_rows)})
        from datetime import datetime
        helpers = load_helpers(
            {
                "_class_room_expand_assignments",
                "_class_room_session_department",
                "_class_room_selected_year",
                "_class_room_active_roster_counts",
                "_student_profile_completion",
                "_class_room_profile_completion",
                "_class_room_vocational_trade_label",
                "_class_room_expand_vocational_rows",
                "_class_room_vocational_rosters",
                "_student_name_identity_key",
                "_class_room_teacher_contacts",
                "check_class_student_data",
            },
            datetime=datetime,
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
            "standard": "8th", "division": "A", "exam_type": "घटक चाचणी", "name": "गणित",
        })()
        from datetime import datetime
        helpers = load_helpers(
            {
                "_class_room_expand_assignments",
                "_class_room_session_department",
                "_class_room_test_number",
                "_class_room_configured_test_numbers",
                "_class_room_selected_year",
                "_class_room_active_roster_counts",
                "_student_profile_completion",
                "_class_room_profile_completion",
                "_class_room_vocational_trade_label",
                "_class_room_expand_vocational_rows",
                "_class_room_vocational_rosters",
                "_student_name_identity_key",
                "_class_room_akarik_has_marks",
                "_class_room_term_exam_has_marks",
                "_class_room_term_coverage",
                "check_class_marks_data",
            },
            datetime=datetime,
            request=type("Request", (), {"args": {"year": "2025-26"}})(),
            session={"teacher_department": "SCSSV"},
            CLASS_ROOM_REPORT_YEARS=[
                f"{start_year}-{str(start_year + 1)[-2:]}"
                for start_year in range(2025, 2043)
            ],
            DEFAULT_REPORT_YEAR="2026-27",
            _class_room_authorized_classes=lambda department: ["8th A", "8th D"],
            TeacherLogin=FakeModel([]),
            StudentData=FakeModel([]),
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

    def test_first_term_coverage_distinguishes_partial_complete_zero_and_empty_rosters(self):
        class FakeModel:
            def __init__(self, rows):
                self.query = FakeQuery(rows)

        from datetime import datetime
        teachers = [
            type("T", (), {"id": 1, "department": "SCSSV", "is_active": True, "username": "tara", "class_assigned": "5th A", "name": "Tara", "mobile": "", "subject": "Marathi"})(),
            type("T", (), {"id": 2, "department": "SCSSV", "is_active": True, "username": "balaji", "class_assigned": "6th C", "name": "Balaji", "mobile": "", "subject": "Marathi"})(),
            type("T", (), {"id": 3, "department": "SCSSV", "is_active": True, "username": "rajesh", "class_assigned": "8th A", "name": "Rajesh", "mobile": "", "subject": "Marathi"})(),
            type("T", (), {"id": 4, "department": "SCSSV", "is_active": True, "username": "archana", "class_assigned": "6th B", "name": "Archana", "mobile": "", "subject": "English"})(),
        ]
        student_rows = [
            # 5th A: 91 students
            type("S", (), {"id": 1, "department": "SCSSV", "academic_year": "2026-27", "is_active": True, "class_name": "5th A", "teacher_username": "tara", "file_name": "feedesk_tara_5th_A.json", "total_students": 91, "last_updated": datetime(2026, 12, 19)})(),
            # 6th C: 0 students -> must NOT count as having student data
            type("S", (), {"id": 2, "department": "SCSSV", "academic_year": "2026-27", "is_active": True, "class_name": "6th C", "teacher_username": "balaji", "file_name": "students_balaji_6th_C.json", "total_students": 0, "last_updated": datetime(2026, 12, 12)})(),
            # 6th B: old teacher row (5) + active teacher row (2) -> active teacher wins
            type("S", (), {"id": 3, "department": "SCSSV", "academic_year": "2026-27", "is_active": True, "class_name": "6th B", "teacher_username": "old_teacher", "file_name": "feedesk_old_6th_B.json", "total_students": 5, "last_updated": datetime(2026, 12, 18)})(),
            type("S", (), {"id": 4, "department": "SCSSV", "academic_year": "2026-27", "is_active": True, "class_name": "6th B", "teacher_username": "archana", "file_name": "feedesk_archana_6th_B.json", "total_students": 2, "last_updated": datetime(2026, 12, 19)})(),
            # 8th A: 2 students
            type("S", (), {"id": 5, "department": "SCSSV", "academic_year": "2026-27", "is_active": True, "class_name": "8th A", "teacher_username": "rajesh", "file_name": "feedesk_rajesh_8th_A.json", "total_students": 2, "last_updated": datetime(2026, 12, 19)})(),
        ]
        subjects = [
            type("Sub", (), {"department": "SCSSV", "academic_year": "2026-27", "is_active": True, "standard": "5th", "division": "A", "exam_type": "अकारिक व संकलित - प्रथम सत्र", "name": "Marathi"})(),
            type("Sub", (), {"department": "SCSSV", "academic_year": "2026-27", "is_active": True, "standard": "5th", "division": "A", "exam_type": "अकारिक व संकलित - प्रथम सत्र", "name": "English"})(),
            # 8th A has both akarik and unused first-term exam subjects configured
            type("Sub", (), {"department": "SCSSV", "academic_year": "2026-27", "is_active": True, "standard": "8th", "division": "A", "exam_type": "अकारिक व संकलित - प्रथम सत्र", "name": "Marathi"})(),
            type("Sub", (), {"department": "SCSSV", "academic_year": "2026-27", "is_active": True, "standard": "8th", "division": "A", "exam_type": "प्रथम सत्र", "name": "UnusedSubject"})(),
            type("Sub", (), {"department": "SCSSV", "academic_year": "2026-27", "is_active": True, "standard": "6th", "division": "B", "exam_type": "अकारिक व संकलित - प्रथम सत्र", "name": "Hindi"})(),
        ]
        akarik_rows = [
            # 5th A: only 3 rows in Marathi out of 91 students and 2 subjects -> partial
            type("A", (), {"department": "SCSSV", "academic_year": "2026-27", "term": "first", "standard": "5th", "division": "A", "subject": "Marathi", "roll_no": "R1", "sankalit_total2": 17})(),
            type("A", (), {"department": "SCSSV", "academic_year": "2026-27", "term": "first", "standard": "5th", "division": "A", "subject": "Marathi", "roll_no": "R2", "sankalit_total2": 90})(),
            type("A", (), {"department": "SCSSV", "academic_year": "2026-27", "term": "first", "standard": "5th", "division": "A", "subject": "Marathi", "roll_no": "R3", "sankalit_total2": 79})(),
            # 6th B: all-zero rows only -> none
            type("A", (), {"department": "SCSSV", "academic_year": "2026-27", "term": "first", "standard": "6th", "division": "B", "subject": "Hindi", "roll_no": "1", "sankalit_total2": 0, "akarik_total": 0})(),
            # 8th A: 2/2 students in MARATHI (case-insensitive match with Marathi) -> complete
            type("A", (), {"department": "SCSSV", "academic_year": "2026-27", "term": "first", "standard": "8th", "division": "A", "subject": "MARATHI", "roll_no": "1", "sankalit_total2": 80})(),
            type("A", (), {"department": "SCSSV", "academic_year": "2026-27", "term": "first", "standard": "8th", "division": "A", "subject": "MARATHI", "roll_no": "2", "sankalit_total2": 85})(),
        ]
        helpers = load_helpers(
            {
                "_class_room_expand_assignments",
                "_class_room_session_department",
                "_class_room_test_number",
                "_class_room_configured_test_numbers",
                "_class_room_selected_year",
                "_class_room_active_roster_counts",
                "_student_profile_completion",
                "_class_room_profile_completion",
                "_class_room_vocational_trade_label",
                "_class_room_expand_vocational_rows",
                "_class_room_vocational_rosters",
                "_student_name_identity_key",
                "_class_room_akarik_has_marks",
                "_class_room_term_exam_has_marks",
                "_class_room_term_coverage",
                "_class_room_teacher_contacts",
                "check_class_student_data",
                "check_class_marks_data",
            },
            datetime=datetime,
            request=type("Request", (), {"args": {"year": "2026-27"}})(),
            session={"teacher_department": "SCSSV"},
            CLASS_ROOM_REPORT_YEARS=[f"{y}-{str(y + 1)[-2:]}" for y in range(2025, 2043)],
            DEFAULT_REPORT_YEAR="2026-27",
            _class_room_authorized_classes=lambda dept: ["5th A", "6th B", "6th C", "8th A"],
            TeacherLogin=FakeModel(teachers),
            StudentData=FakeModel(student_rows),
            GhatakMarks=FakeModel([]),
            FirstTermMarks=FakeModel([]),
            SecondTermMarks=FakeModel([]),
            AkarikSankalitMarks=FakeModel(akarik_rows),
            Subject=FakeModel(subjects),
            jsonify=lambda payload: payload,
            app=FakeApp(),
        )
        student_res = helpers["check_class_student_data"]()
        self.assertNotIn("6th C", student_res["classes"])
        self.assertEqual(student_res["class_counts"]["6th B"], 2)

        marks_res = helpers["check_class_marks_data"]()
        self.assertEqual(marks_res["first_term_coverage"]["5th A"]["status"], "partial")
        self.assertEqual(marks_res["first_term_coverage"]["5th A"]["percent"], 2)
        self.assertEqual(marks_res["first_term_coverage"]["5th A"]["students_with_marks"], 3)
        self.assertEqual(marks_res["first_term_coverage"]["5th A"]["student_count"], 91)
        self.assertEqual(marks_res["first_term_coverage"]["5th A"]["subjects_with_marks"], 1)
        self.assertEqual(marks_res["first_term_coverage"]["5th A"]["subject_count"], 2)
        self.assertEqual(marks_res["first_term_coverage"]["6th B"]["status"], "none")
        self.assertEqual(marks_res["first_term_coverage"]["6th B"]["percent"], 0)
        self.assertEqual(marks_res["first_term_coverage"]["8th A"]["status"], "complete")
        self.assertEqual(marks_res["first_term_coverage"]["8th A"]["percent"], 100)
        self.assertEqual(marks_res["firstTerm"], ["8th A"])

    def test_dashboard_renders_test_columns_and_clickable_teacher_phone(self):
        template = Path("templates/simple_org_dashboard.html").read_text(encoding="utf-8")
        self.assertIn("Array.from({ length: 18 }", template)
        self.assertIn("const defaultClassRoomYear = '2026-27'", template)
        self.assertIn("fetch(`/api/check-class-marks-data${yearQuery}`)", template)
        self.assertIn("विद्यार्थी माहिती अपडेट", template)
        self.assertIn("student_profile_completion", template)
        self.assertIn("अपूर्ण:", template)
        self.assertIn("(फी वगळून)", template)
        self.assertIn("ghatakTests.map(testNo => `<th>${english ? 'Unit Test' : 'घटक चाचणी'} ${testNo}</th>`)", template)
        self.assertIn('href="tel:${tel}"', template)
        self.assertIn("class_teachers", template)
        self.assertIn("first_term_coverage", template)
        self.assertIn("second_term_coverage", template)
        self.assertIn("0% काम", template)
        self.assertIn("english ? 'Complete' : 'पूर्ण'", template)
        self.assertIn("printAllClassRoomDashboard()", template)
        self.assertIn("@page { size: A4 landscape", template)
        self.assertIn("return allClassRoomIsMes;", template)

    def test_hsc_vocational_expands_per_trade_teacher_and_isolates_marks(self):
        import json
        from datetime import datetime
        from types import SimpleNamespace

        class FakeModel:
            def __init__(self, rows):
                self.query = FakeQuery(rows)

        logins = [
            SimpleNamespace(id=1, department="SCSHS", is_active=True, username="ashokmcvc",
                            name="अशोक मिहलवार (EM)", mobile="9999999991", subject="EM",
                            class_assigned="11th HSC_VOCATIONAL"),
            SimpleNamespace(id=2, department="SCSHS", is_active=True, username="mayurimcvc",
                            name="मयुरी जोशी (ET)", mobile="9999999992", subject="ET",
                            class_assigned="11th HSC_VOCATIONAL"),
            SimpleNamespace(id=3, department="SCSHS", is_active=True, username="sahebraomcvc",
                            name="साहेबराव भिसे (MT)", mobile="9999999993", subject="MT",
                            class_assigned="11th HSC_VOCATIONAL"),
        ]
        student_rows = [
            SimpleNamespace(id=10, department="SCSHS", academic_year="2026-27", is_active=True,
                            teacher_username="ashokmcvc", class_name="11th HSC_VOCATIONAL",
                            total_students=2, last_updated=datetime(2026, 10, 1),
                            student_json_data=json.dumps([
                                {"roll_no": "1", "english_name": "Em Student One"},
                                {"roll_no": "2", "english_name": "Em Student Two"},
                            ])),
            SimpleNamespace(id=11, department="SCSHS", academic_year="2026-27", is_active=True,
                            teacher_username="mayurimcvc", class_name="11th HSC_VOCATIONAL",
                            total_students=1, last_updated=datetime(2026, 10, 1),
                            student_json_data=json.dumps([
                                {"roll_no": "1", "english_name": "Et Student One"},
                            ])),
            SimpleNamespace(id=12, department="SCSHS", academic_year="2026-27", is_active=True,
                            teacher_username="sahebraomcvc", class_name="11th HSC_VOCATIONAL",
                            total_students=1, last_updated=datetime(2026, 10, 1),
                            student_json_data=json.dumps([
                                {"roll_no": "1", "english_name": "Mt Student One"},
                            ])),
        ]
        ghatak_rows = [
            SimpleNamespace(department="SCSHS", academic_year="2026-27",
                            standard="11th", division="HSC_VOCATIONAL",
                            test_no="चाचणी 1", roll_no="1", name="Mt Student One",
                            subject="English", marks=18),
        ]
        first_term_rows = [
            SimpleNamespace(department="SCSHS", academic_year="2026-27",
                            standard="11th", division="HSC_VOCATIONAL",
                            roll_no="1", name="Et Student One",
                            subject="English", marks=40, status=""),
        ]
        subjects = [
            SimpleNamespace(department="SCSHS", academic_year="2026-27", is_active=True,
                            standard="11th", division="HSC_VOCATIONAL",
                            exam_type="प्रथम सत्र", name="English"),
        ]
        helpers = load_helpers(
            {
                "_class_room_expand_assignments",
                "_class_room_session_department",
                "_class_room_authorized_classes",
                "_class_room_test_number",
                "_class_room_configured_test_numbers",
                "_class_room_selected_year",
                "_class_room_active_roster_counts",
                "_student_profile_completion",
                "_class_room_profile_completion",
                "_class_room_vocational_trade_label",
                "_class_room_expand_vocational_rows",
                "_class_room_vocational_rosters",
                "_student_name_identity_key",
                "_class_room_teacher_contacts",
                "_class_room_akarik_has_marks",
                "_class_room_term_exam_has_marks",
                "_class_room_term_coverage",
                "check_class_student_data",
                "check_class_marks_data",
            },
            session={"logged_in_department": "SCSHS"},
            request=SimpleNamespace(args={"year": "2026-27"}),
            CLASS_ROOM_REPORT_YEARS={"2026-27"},
            cur_report_year=lambda: "2026-27",
            datetime=datetime,
            TeacherLogin=FakeModel(logins),
            StudentData=FakeModel(student_rows),
            GhatakMarks=FakeModel(ghatak_rows),
            FirstTermMarks=FakeModel(first_term_rows),
            SecondTermMarks=FakeModel([]),
            AkarikSankalitMarks=FakeModel([]),
            Subject=FakeModel(subjects),
            jsonify=lambda payload: payload,
            app=FakeApp(),
        )
        student_res = helpers["check_class_student_data"]()
        self.assertEqual(
            student_res["expected_classes"],
            ["11th HSC_VOCATIONAL (EM)", "11th HSC_VOCATIONAL (ET)", "11th HSC_VOCATIONAL (MT)"],
        )
        self.assertEqual(student_res["class_counts"]["11th HSC_VOCATIONAL (EM)"], 2)
        self.assertEqual(student_res["class_counts"]["11th HSC_VOCATIONAL (ET)"], 1)
        self.assertEqual(student_res["class_counts"]["11th HSC_VOCATIONAL (MT)"], 1)
        self.assertEqual(len(student_res["class_teachers"]["11th HSC_VOCATIONAL (EM)"]), 1)

        marks_res = helpers["check_class_marks_data"]()
        self.assertEqual(marks_res["ghatak_by_test"]["1"], ["11th HSC_VOCATIONAL (MT)"])
        self.assertEqual(marks_res["first_term_coverage"]["11th HSC_VOCATIONAL (ET)"]["status"], "complete")
        self.assertEqual(marks_res["first_term_coverage"]["11th HSC_VOCATIONAL (EM)"]["status"], "none")
        self.assertEqual(marks_res["first_term_coverage"]["11th HSC_VOCATIONAL (MT)"]["status"], "none")


if __name__ == "__main__":
    unittest.main()
