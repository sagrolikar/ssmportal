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

    def execution_options(self, **_options):
        return self

    def order_by(self, *_columns):
        return self

    def first(self):
        if not self.rows:
            return None
        return max(
            self.rows,
            key=lambda row: (getattr(row, "version", 0), getattr(row, "id", 0)),
        )


class DescendingColumn:
    def desc(self):
        return self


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
        with student_info._hello_chat_lock:
            student_info._hello_chat_requests.clear()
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
        other_department_student = dict(
            self.student,
            english_name="Vijay Garbade Aniket",
            marathi_name="अनिकेत विजय गरबडे",
            father_name_english="Vijay Garbade",
            mother_name_english="Kavita Patil",
            date_of_birth="2011-03-11",
            mobile="9123987650",
            aadhar="987609871234",
            village="Another Village",
            hostel="Other Hostel",
        )
        self.other_department_record = SimpleNamespace(
            id=9, department="MES", academic_year="2026-27",
            is_active=True, teacher_username="mes_teacher",
            class_name="6th A", standard="6th", division="A",
            file_name="students_mes_teacher.json",
            student_json_data=json.dumps(
                [other_department_student], ensure_ascii=False
            ),
        )
        self.old_year_record = SimpleNamespace(
            id=10, department="MES", academic_year="2025-26",
            is_active=True, teacher_username="mes_teacher",
            class_name="7th A", standard="7th", division="A",
            file_name="students_old_year.json",
            student_json_data=json.dumps([dict(
                other_department_student, english_name="HistoricalOnly"
            )], ensure_ascii=False),
        )
        self.teacher = SimpleNamespace(
            username="teacher_a", class_assigned="6th A", name="Current Teacher",
            department="SCSHS", is_active=True,
        )
        self.other_department_teacher = SimpleNamespace(
            username="mes_teacher", class_assigned="6th A", name="MES Teacher",
            department="MES", is_active=True,
        )
        self.students_model = type("StudentDataFake", (), {
            "query": MemoryQuery([
                self.current, self.stale,
                self.other_department_record, self.old_year_record,
            ])
        })
        self.teachers_model = type("TeacherLoginFake", (), {
            "query": MemoryQuery([self.teacher, self.other_department_teacher])
        })
        self.hostel_model = type("HostelStudentFake", (), {
            "query": MemoryQuery([])
        })
        self.skill_student_model = type("SkillStudentFake", (), {
            "query": MemoryQuery([])
        })
        self.ghatak_marks = [
            SimpleNamespace(
                roll_no="7", name="Akash Vichare Pallavi",
                standard="6th", division="A", department="SCSHS",
                academic_year="2026-27", test_no="चाचणी 1",
                subject="गणित", marks=18, saved_at=1,
            ),
            SimpleNamespace(
                roll_no="7", name="Wrong Student",
                standard="6th", division="A", department="SCSHS",
                academic_year="2026-27", test_no="चाचणी 1",
                subject="गणित", marks=2, saved_at=2,
            ),
            SimpleNamespace(
                roll_no="7", name="Akash Vichare Pallavi",
                standard="6th", division="A", department="SCSHS",
                academic_year="2025-26", test_no="चाचणी 1",
                subject="गणित", marks=1, saved_at=3,
            ),
            SimpleNamespace(
                roll_no="7", name="Akash Vichare Pallavi",
                standard="6th", division="A", department="MES",
                academic_year="2026-27", test_no="चाचणी 1",
                subject="गणित", marks=1, saved_at=4,
            ),
        ]
        self.akarik_marks = [
            SimpleNamespace(
                roll_no="7", name="Akash Vichare Pallavi",
                standard="6th", division="A", department="SCSHS",
                academic_year="2026-27", subject="गणित",
                term="first", sankalit_total2=82, akarik_total=20,
                saved_at=1,
            ),
        ]
        self.first_term_marks = []
        self.second_term_marks = []
        self.ghatak_model = type("GhatakMarksFake", (), {
            "query": MemoryQuery(self.ghatak_marks)
        })
        self.first_term_model = type("FirstTermMarksFake", (), {
            "query": MemoryQuery(self.first_term_marks)
        })
        self.second_term_model = type("SecondTermMarksFake", (), {
            "query": MemoryQuery(self.second_term_marks)
        })
        self.akarik_model = type("AkarikSankalitMarksFake", (), {
            "query": MemoryQuery(self.akarik_marks)
        })
        self.subject_model = type("SubjectFake", (), {
            "query": MemoryQuery([
                SimpleNamespace(
                    department="SCSHS", standard="6th", division="A",
                    is_active=True, exam_type="घटक चाचणी", name="गणित",
                    max_marks=20,
                ),
                SimpleNamespace(
                    department="SCSHS", standard="6th", division="A",
                    is_active=True, exam_type="प्रथम सत्र", name="गणित",
                    max_marks=100,
                ),
            ])
        })
        self.departments_model = type("DepartmentFake", (), {
            "query": MemoryQuery([
                SimpleNamespace(code="SCSHS", name="SCSHS", marathi_name="शाळा विभाग", is_active=True),
                SimpleNamespace(code="MES", name="MES", marathi_name="MES विभाग", is_active=True),
            ])
        })
        self.schedule_model = type("TeacherScheduleUploadFake", (), {
            "id": DescendingColumn(),
            "version": DescendingColumn(),
            "query": MemoryQuery([
                SimpleNamespace(
                    id=1, version=1, department="SCSHS", academic_year="2026-27",
                    rows_json=json.dumps([{
                        "teacher_name": "जुने शिक्षक", "subject": "गणित",
                        "mobile_number": "9000000000", "class_name": "6th",
                        "division": "A",
                    }]),
                ),
                SimpleNamespace(
                    id=2, version=2, department="SCSHS", academic_year="2026-27",
                    rows_json=json.dumps([
                        {
                            "teacher_name": "सध्याचे गणित शिक्षक", "subject": "गणित",
                            "class_timing": "10:30 AM - 11:15 AM",
                            "mobile_number": "09123456789", "class_name": "6th",
                            "division": "A", "monday": "1, 4, 5", "thursday": "4",
                        },
                        {
                            "teacher_name": "सध्याचे विज्ञान शिक्षक", "subject": "विज्ञान",
                            "mobile_number": "09111111111", "class_name": "6th",
                            "division": "अ", "tuesday": "2",
                        },
                    ], ensure_ascii=False),
                ),
                SimpleNamespace(
                    id=3, version=1, department="MES", academic_year="2026-27",
                    rows_json=json.dumps([{
                        "teacher_name": "MES शिक्षक", "subject": "गणित",
                        "mobile_number": "9000000001", "class_name": "6th",
                        "division": "A",
                    }]),
                ),
                SimpleNamespace(
                    id=4, version=1, department="SCSHS", academic_year="2025-26",
                    rows_json=json.dumps([{
                        "teacher_name": "जुने वर्ष शिक्षक", "subject": "गणित",
                        "mobile_number": "9000000002", "class_name": "6th",
                        "division": "A",
                    }]),
                ),
            ])
        })

        def canonical_roster(students, _dept):
            result = []
            for index, original in enumerate(students):
                row = dict(original)
                row["_storage_index"] = index
                row["_english_display_name"] = (
                    "Vichare Pallavi Akash"
                    if original.get("english_name") == "Akash Vichare Pallavi"
                    else original.get("english_name", "")
                )
                row["_marathi_display_name"] = original.get("marathi_name", "")
                result.append(row)
            return result

        self.app = Flask("education-student-info-test")
        self.app.secret_key = "test-only-session-key"
        register_education_student_information_routes(
            self.app,
            models={
                "Department": self.departments_model,
                "StudentData": self.students_model,
                "TeacherLogin": self.teachers_model,
                "GhatakMarks": self.ghatak_model,
                "FirstTermMarks": self.first_term_model,
                "SecondTermMarks": self.second_term_model,
                "AkarikSankalitMarks": self.akarik_model,
                "Subject": self.subject_model,
                "TeacherScheduleUpload": self.schedule_model,
                "HostelStudent": self.hostel_model,
                "SkillStudent": self.skill_student_model,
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

    def test_hello_reads_only_matched_hostel_name_from_hostel_roster(self):
        self.current.student_json_data = json.dumps(
            [dict(self.student, hostel="")], ensure_ascii=False
        )
        self.hostel_model.query = MemoryQuery([
            SimpleNamespace(
                department="SCSHS", academic_year="2026-27",
                student_class="6th", division="A",
                name="Vichare Pallavi Akash", hostel_name="सरदार वसतिगृह",
                mobile="9999999999", address="संपूर्ण खाजगी पत्ता",
                fee_paid="50000", fee_remaining="1000",
            ),
            # Same name in another academic year must not be used.
            SimpleNamespace(
                department="SCSHS", academic_year="2025-26",
                student_class="6th", division="A",
                name="Vichare Pallavi Akash", hostel_name="चुकीचे वर्ष",
                mobile="8888888888", address="दुसरा खाजगी पत्ता",
                fee_paid="1", fee_remaining="2",
            ),
        ])
        response = self.client.post(
            "/api/hello/chat", json={"question": "Akash Vichare Pallavi information"}
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()["student"]
        self.assertEqual(payload["hostel_residence"], "सरदार वसतिगृह")
        public_fields = {field["label"]: field["value"] for field in payload["fields"]}
        self.assertEqual(public_fields["वसतिगृह"], "सरदार वसतिगृह")
        body = response.get_data(as_text=True)
        self.assertNotIn("9999999999", body)
        self.assertNotIn("50000", body)
        self.assertNotIn("संपूर्ण खाजगी पत्ता", body)

        self.assertEqual(self.authenticate().status_code, 200)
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
        self.assertEqual(
            profile["teacher_assignments"],
            [
                {
                    "teacher_name": "सध्याचे गणित शिक्षक",
                    "subject": "गणित",
                    "class_timing": "10:30 AM - 11:15 AM",
                    "mobile_number": "09123456789",
                    "weekly_schedule": [
                        {"day": "सोमवार", "periods": "1, 4, 5"},
                        {"day": "गुरुवार", "periods": "4"},
                    ],
                },
                {
                    "teacher_name": "सध्याचे विज्ञान शिक्षक",
                    "subject": "विज्ञान",
                    "class_timing": "",
                    "mobile_number": "09111111111",
                    "weekly_schedule": [
                        {"day": "मंगळवार", "periods": "2"},
                    ],
                },
            ],
        )
        self.assertNotIn("subjects", profile)
        self.assertEqual(profile["department_code"], "SCSHS")
        self.assertEqual(
            profile["academic_progress"],
            [
                {
                    "key": "ghatak_1",
                    "title": "घटक चाचणी 1",
                    "subjects": [
                        {"subject": "गणित", "marks": 18, "status": "गुण नोंदले"}
                    ],
                    "total_marks": 18,
                    "maximum_marks": 20,
                    "percentage": 90.0,
                    "result": "उत्तीर्ण",
                },
                {
                    "key": "first_term",
                    "title": "प्रथम सत्र",
                    "subjects": [
                        {"subject": "गणित", "marks": 82, "status": "गुण नोंदले"}
                    ],
                    "total_marks": 82,
                    "maximum_marks": 100,
                    "percentage": 82.0,
                    "result": "उत्तीर्ण",
                },
            ],
        )

    def test_hello_returns_only_unique_current_skill_registration(self):
        self.skill_student_model.query = MemoryQuery([
            SimpleNamespace(
                department="SCSHS", student_class="6th", division="A",
                name="Vichare Pallavi Akash", skill="रोबोटिक्स",
                aadhaar="123456789012", mobile="9999999999",
                address="खाजगी पत्ता", fee_paid="50000",
            ),
            # Same identity in another department must never leak in.
            SimpleNamespace(
                department="IZEST", student_class="6th", division="A",
                name="Vichare Pallavi Akash", skill="दुसरे कौशल्य",
                aadhaar="", mobile="", address="", fee_paid="",
            ),
        ])
        response = self.client.post(
            "/api/hello/chat",
            json={"question": "Akash Vichare Pallavi skill"},
        )
        self.assertEqual(response.status_code, 200)
        student = response.get_json()["student"]
        self.assertEqual(student["skill_names"], ["रोबोटिक्स"])
        fields = {field["label"]: field["value"] for field in student["fields"]}
        self.assertEqual(fields["नोंदणीकृत कौशल्य"], "रोबोटिक्स")
        body = response.get_data(as_text=True)
        self.assertNotIn("123456789012", body)
        self.assertNotIn("9999999999", body)
        self.assertNotIn("खाजगी पत्ता", body)
        self.assertNotIn("50000", body)

    def test_student_information_defaults_to_current_year_and_keeps_compact_fields(self):
        template = Path("templates/simple_org_dashboard.html").read_text(encoding="utf-8")
        self.assertIn('data-current-year="{{ current_report_year }}"', template)
        self.assertIn(
            '{% if year == current_report_year %}selected{% endif %}', template
        )
        self.assertIn(
            "yearSelect.value = yearSelect.dataset.currentYear || 'ALL';", template
        )
        self.assertIn(
            "grid-template-columns: repeat(13, minmax(0, 1fr));", template
        )
        self.assertIn(
            "grid-template-columns: minmax(0, 1fr);", template
        )
        self.assertIn("grid-template-columns: repeat(6, minmax(0, 1fr));", template)
        self.assertIn("gap: .1rem .12rem;", template)
        self.assertIn('class="modal-dialog modal-fullscreen education-student-info-dialog"', template)
        self.assertIn('id="educationStudentInfoResultsColumn"', template)
        self.assertIn("resultsColumn.classList.add('d-none');", template)
        self.assertIn("profileColumn.classList.add('col-lg-12');", template)
        self.assertIn("शिक्षकाचे नाव", template)
        self.assertIn("मोबाइल नंबर", template)
        self.assertNotIn("दिवस / तासिका", template)
        self.assertNotIn("तासिकेच्या वेळा", template)
        self.assertNotIn("assignment.weekly_schedule", template)
        self.assertIn("शैक्षणिक वर्ष", template)

    def test_progress_marks_are_not_attached_when_roster_name_is_ambiguous(self):
        self.current.student_json_data = json.dumps([
            self.student,
            dict(self.student, roll_no="8", gr_no="GR-46"),
        ], ensure_ascii=False)
        self.authenticate()

        response = self.client.post(
            "/api/education-student-info/detail",
            json={"record_id": 8, "storage_index": 0},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["student"]["academic_progress"], [])

    def test_fee_desk_fee_values_appear_in_student_information_for_each_department(self):
        self.current.student_json_data = json.dumps([
            dict(self.student, fee_paid="51500", fee_remaining="21000",
                 deposit_fee="0", balance_fee="999")
        ], ensure_ascii=False)
        mes_student = json.loads(self.other_department_record.student_json_data)[0]
        self.other_department_record.student_json_data = json.dumps([
            dict(mes_student, fee_paid="32000", fee_remaining="18000",
                 deposit_fee="0", balance_fee="999")
        ], ensure_ascii=False)
        self.authenticate()

        for record_id, expected_paid, expected_remaining in (
            (8, "51500", "21000"),
            (9, "32000", "18000"),
        ):
            with self.subTest(record_id=record_id):
                response = self.client.post(
                    "/api/education-student-info/detail",
                    json={"record_id": record_id, "storage_index": 0},
                )
                self.assertEqual(response.status_code, 200)
                fields = {
                    field["label"]: field["value"]
                    for field in response.get_json()["student"]["fields"]
                }
                self.assertEqual(fields["जमा फी"], expected_paid)
                self.assertEqual(fields["बाकी फी"], expected_remaining)

    def test_teacher_profile_aliases_and_custom_labels_fill_matching_fields(self):
        student = dict(
            self.student,
            dateOfBirth="2012-06-10",
            sex="Female",
            mobileNumber="9876543210",
            custom_fields={
                "Height (cm)": "145",
                "रक्त गट": "B+",
                "पालकाचा मोबाईल": "9876500000",
                "वडिलांचा धंदा": "शेतकरी",
                "जन्मस्थान": "नांदेड",
            },
        )
        self.current.student_json_data = json.dumps([student], ensure_ascii=False)
        self.authenticate()
        response = self.client.post(
            "/api/education-student-info/detail",
            json={"record_id": 8, "storage_index": 0},
        )
        self.assertEqual(response.status_code, 200)
        fields = {
            field["label"]: field["value"]
            for field in response.get_json()["student"]["fields"]
        }
        for label, expected in (
            ("जन्मतारीख", "2012-06-10"),
            ("लिंग", "Female"),
            ("मोबाइल नंबर", "9876543210"),
            ("उंची", "145"),
            ("रक्तगट", "B+"),
            ("पालकाचा मोबाइल", "9876500000"),
            ("वडिलांचा व्यवसाय", "शेतकरी"),
            ("जन्मस्थान", "नांदेड"),
        ):
            with self.subTest(label=label):
                self.assertEqual(fields[label], expected)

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

    def test_full_teacher_details_are_complete_and_not_truncated(self):
        full = dict(self.student, address="पूर्ण पत्ता\nदुसरी ओळ",
                    city="नांदेड", height_cm=145, weight_kg=39,
                    age=0, blood_group="B+", previous_school="मागील शाळा",
                    remarks="नोंद " * 700)
        full["custom_fields"] = {f"नोंद {index}": "माहिती" for index in range(45)}
        full["custom_fields"]["खूप मोठी नोंद"] = "संपूर्ण माहिती " * 800
        full["custom_fields"]["उंची"] = "145 सेमी"
        full["internal_token"] = "must-not-leak"
        self.current.student_json_data = json.dumps([full], ensure_ascii=False)
        original = self.current.student_json_data
        self.authenticate()
        response = self.client.post("/api/education-student-info/detail",
                                    json={"record_id": 8, "storage_index": 0})
        self.assertEqual(response.status_code, 200)
        profile = response.get_json()["student"]
        fields = {f["label"]: f["value"] for f in profile["fields"]}
        for label, value in (
            ("पत्ता", full["address"]), ("शहर", "नांदेड"),
            ("उंची", "145"), ("वजन", "39"), ("वय", "0"),
            ("टिप्पणी", full["remarks"].strip()), ("वसतिगृह", self.student["hostel"]),
        ):
            self.assertEqual(fields[label], value)
        self.assertNotIn("वय (आजच्या दिनांकानुसार)", fields)
        self.assertIn("कायमचा पत्ता", fields)  # Empty values remain explicit.
        self.assertEqual(len(profile["custom_fields"]), 47)
        custom = {f["label"]: f["value"] for f in profile["custom_fields"]}
        self.assertEqual(custom["खूप मोठी नोंद"], full["custom_fields"]["खूप मोठी नोंद"])
        self.assertNotIn("must-not-leak", response.get_data(as_text=True))
        self.assertNotIn("subjects", profile)
        self.assertEqual(self.current.student_json_data, original)

    def test_unfilled_details_keep_headings_with_empty_values(self):
        self.current.student_json_data = json.dumps([{"english_name": "Example Student"}])
        self.authenticate()
        response = self.client.post("/api/education-student-info/detail",
                                    json={"record_id": 8, "storage_index": 0})
        fields = {f["label"]: f["value"] for f in response.get_json()["student"]["fields"]}
        for heading in ("मोबाइल नंबर", "पत्ता", "वसतिगृह", "उंची", "जन्मतारीख", "वय"):
            self.assertIn(heading, fields)
            self.assertEqual(fields[heading], "")
        template = Path("templates/simple_org_dashboard.html").read_text()
        self.assertIn("var missingValueText = '';", template)

    def test_login_fails_closed_and_rate_limits_password_guesses(self):
        with patch.dict("os.environ", {"EDUCATION_STUDENT_INFO_PASSWORD": ""}):
            self.assertEqual(self.authenticate().status_code, 503)
        with patch.dict("os.environ", {"EDUCATION_STUDENT_INFO_PASSWORD": "correct"}):
            for _ in range(student_info.LOGIN_LIMIT):
                self.assertEqual(self.authenticate("wrong").status_code, 401)
            self.assertEqual(self.authenticate("wrong").status_code, 429)
            self.assertEqual(self.authenticate("correct").status_code, 429)

    def test_access_is_global_across_departments_but_expires_on_year_change(self):
        self.authenticate()
        with self.client.session_transaction() as current_session:
            current_session["logged_in_department"] = "SCSSV"
        response = self.client.post(
            "/api/education-student-info/search", json={"query": "Akash"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.get_json()["students"]), 1)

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

    def test_search_from_santha_context_and_short_query_validation(self):
        self.authenticate()
        short = self.client.post(
            "/api/education-student-info/search", json={"query": "A"}
        )
        self.assertEqual(short.status_code, 400)
        self.assertIn("किमान 2", short.get_json()["error"])
        with self.client.session_transaction() as current_session:
            current_session["logged_in_department"] = "SANTHA"
        self.assertEqual(self.authenticate().status_code, 200)

    def test_search_finds_student_in_any_department_but_only_selected_year(self):
        with self.client.session_transaction() as current_session:
            current_session["logged_in_department"] = "SANTHA"
        self.assertEqual(self.authenticate().status_code, 200)
        response = self.client.post(
            "/api/education-student-info/search",
            json={"query": "Vijay Garbade", "academic_year": "2026-27"},
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(len(data["students"]), 1)
        self.assertEqual(data["students"][0]["department_code"], "MES")
        self.assertEqual(data["students"][0]["department_name"], "MES विभाग")
        self.assertEqual(data["academic_year"], "2026-27")
        historical = self.client.post(
            "/api/education-student-info/search",
            json={"query": "HistoricalOnly", "academic_year": "2026-27"},
        )
        self.assertEqual(historical.status_code, 200)
        self.assertEqual(historical.get_json()["students"], [])

        detail = self.client.post(
            "/api/education-student-info/detail",
            json={
                "record_id": data["students"][0]["record_id"],
                "storage_index": data["students"][0]["storage_index"],
            },
        )
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.get_json()["student"]["department_code"], "MES")

    def test_all_years_default_preserves_historical_class_and_profile_year(self):
        self.authenticate()
        response = self.client.post(
            "/api/education-student-info/search",
            json={"query": "HistoricalOnly"},
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["academic_year"], "ALL")
        self.assertEqual(len(data["students"]), 1)
        match = data["students"][0]
        self.assertEqual(match["academic_year"], "2025-26")
        detail = self.client.post(
            "/api/education-student-info/detail",
            json={"record_id": match["record_id"],
                  "storage_index": match["storage_index"]},
        )
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.get_json()["student"]["academic_year"], "2025-26")
        bad_year = self.client.post(
            "/api/education-student-info/search",
            json={"query": "HistoricalOnly", "academic_year": "invalid"},
        )
        self.assertEqual(bad_year.status_code, 400)

    def test_hello_chat_is_password_free_and_never_returns_private_fields(self):
        locked_search = self.client.post(
            "/api/education-student-info/search", json={"query": "Akash"}
        )
        self.assertEqual(locked_search.status_code, 401)

        response = self.client.post(
            "/api/hello/chat",
            json={"question": "Akash Vichare marks 2026-27"},
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "student")
        self.assertEqual(data["intent"], "marks")
        self.assertEqual(data["student"]["department_code"], "SCSHS")
        self.assertEqual(data["student"]["academic_year"], "2026-27")
        self.assertEqual(
            data["student"]["department_name"],
            "श्री छत्रपती शिवाजी हायस्कूल व ज्युनिअर कॉलेज",
        )
        self.assertTrue(data["student"]["academic_progress"])
        self.assertNotIn("mobile_number", response.get_data(as_text=True))
        self.assertNotIn("9876543210", response.get_data(as_text=True))

        mes_student = self.client.post(
            "/api/hello/chat",
            json={"question": "Millennium school Aniket Vijay Garbade marks"},
        ).get_json()
        self.assertEqual(mes_student["status"], "student")
        self.assertEqual(mes_student["student"]["department_code"], "MES")

        partial_name = self.client.post(
            "/api/hello/chat",
            json={"question": "Pallavi marks"},
        )
        self.assertEqual(partial_name.get_json()["status"], "student")

        similar_name = self.client.post(
            "/api/hello/chat",
            json={"question": "Akash Vichare Pallavii marks"},
        )
        self.assertEqual(similar_name.get_json()["status"], "similar_name")
        confirmed_name = self.client.post(
            "/api/hello/chat",
            json={
                "question": "Akash Vichare Pallvii marks",
                "record_id": 8,
                "storage_index": 0,
            },
        )
        self.assertEqual(confirmed_name.get_json()["status"], "student")

        self.current.student_json_data = json.dumps(
            [dict(self.student, guardian_mobile="9800000001")],
            ensure_ascii=False,
        )
        profile = self.client.post(
            "/api/hello/chat",
            json={"question": "Akash Vichare full information 2026-27"},
        )
        profile_data = profile.get_json()
        labels = {item["label"] for item in profile_data["student"]["fields"]}
        self.assertNotIn("मोबाइल नंबर", labels)
        self.assertNotIn("9876543210", profile.get_data(as_text=True))
        self.assertNotIn("9800000001", profile.get_data(as_text=True))
        self.assertNotIn("123456789012", profile.get_data(as_text=True))
        self.assertIn("no-store", profile.headers["Cache-Control"])

    def test_hello_chat_uses_named_school_for_sainiki_and_jbs_students(self):
        records = self.students_model.query.rows[:]
        school_students = (
            ("SCSSV", "SCSSV Demo Student", 31),
            ("JBS", "JBS Demo Student", 32),
        )
        for code, name, record_id in school_students:
            student = {"english_name": name, "roll_no": "1"}
            records.append(SimpleNamespace(
                id=record_id, department=code, academic_year="2026-27",
                is_active=True, teacher_username="", class_name="6th A",
                standard="6th", division="A", file_name="hello-test.json",
                student_json_data=json.dumps([student]),
            ))
        self.students_model.query = MemoryQuery(records)

        cases = (
            ("SCSSV", "Sainiki", "SCSSV Demo Student"),
            ("SCSSV", "sainik school", "SCSSV Demo Student"),
            ("SCSSV", "सैनिक शाळेची", "SCSSV Demo Student"),
            ("SCSSV", "सैनिकी विद्यालयाची", "SCSSV Demo Student"),
            ("JBS", "Junior Basic School", "JBS Demo Student"),
            (
                "JBS",
                "श्री छत्रपती शिवाजी जुनिअर बेसिक स्कूल",
                "JBS Demo Student",
            ),
            (
                "JBS",
                "श्री छत्रपती शिवाजी ज्युनियर बेसिक स्कूल",
                "JBS Demo Student",
            ),
            ("JBS", "जे बी एस", "JBS Demo Student"),
            ("MES", "Millennium English School", "Aniket Vijay Garbade"),
            ("MES", "मिलेनियम इंग्लिश स्कूल", "Aniket Vijay Garbade"),
        )
        for code, alias, name in cases:
            with self.subTest(department=code):
                data = self.client.post(
                    "/api/hello/chat",
                    json={"question": f"{alias} {name} माहिती 2026-27"},
                ).get_json()
                self.assertEqual(data["status"], "student")
                self.assertEqual(data["student"]["department_code"], code)

    def test_hello_ambiguous_student_can_be_selected_by_sainiki_school(self):
        sainiki_student = SimpleNamespace(
            id=31, department="SCSSV", academic_year="2026-27",
            is_active=True, teacher_username="", class_name="6th B",
            standard="6th", division="B", file_name="hello-test.json",
            student_json_data=json.dumps([self.student], ensure_ascii=False),
        )
        self.students_model.query = MemoryQuery(
            self.students_model.query.rows + [sainiki_student]
        )

        ambiguous = self.client.post(
            "/api/hello/chat",
            json={"question": "Akash Vichare Pallavi information"},
        ).get_json()
        self.assertEqual(ambiguous["status"], "ambiguous")
        sainiki_match = next(
            match for match in ambiguous["matches"]
            if match["department_code"] == "SCSSV"
        )

        selected = self.client.post(
            "/api/hello/chat",
            json={
                "question": "Akash Vichare Pallavi information",
                "record_id": sainiki_match["record_id"],
                "storage_index": sainiki_match["storage_index"],
                "follow_up": True,
            },
        ).get_json()
        self.assertEqual(selected["status"], "student")
        self.assertEqual(selected["student"]["department_code"], "SCSSV")
        self.assertEqual(selected["student"]["division"], "B")

    def test_hello_uses_jbs_school_name_to_scope_teacher_lookup(self):
        schedules = self.schedule_model.query.rows[:]
        schedules.append(SimpleNamespace(
            id=5, version=1, department="JBS", academic_year="2026-27",
            rows_json=json.dumps([{
                "teacher_name": "Ramesh Patil", "subject": "गणित",
                "mobile_number": "9000000099", "class_name": "6th",
                "division": "A",
            }], ensure_ascii=False),
        ))
        self.schedule_model.query = MemoryQuery(schedules)

        response = self.client.post(
            "/api/hello/chat",
            json={
                "question": (
                    "Ramesh Patil सर श्री छत्रपती शिवाजी जुनिअर "
                    "बेसिक स्कूलचे 2026-27"
                ),
            },
        )
        data = response.get_json()
        self.assertEqual(data["status"], "teacher")
        self.assertEqual(data["assignments"][0]["department_code"], "JBS")
        self.assertEqual(data["assignments"][0]["teacher_name"], "Ramesh Patil")

    def test_student_info_matches_marathi_spelling_variants_and_cross_script(self):
        jbs_student = {
            "english_name": "मयांक शितलकुमार जोशी",
            "marathi_name": "मयांक शितलकुमार जोशी",
            "roll_no": "070",
        }
        jbs_record = SimpleNamespace(
            id=204, department="JBS", academic_year="2026-27",
            is_active=True, teacher_username="shivrajjbs",
            class_name="4th A", standard="4th", division="A",
            file_name="students_shivrajjbs.json",
            student_json_data=json.dumps([jbs_student], ensure_ascii=False),
        )
        self.students_model.query = MemoryQuery(
            self.students_model.query.rows + [jbs_record]
        )
        self.authenticate()

        marathi_variant = self.client.post(
            "/api/education-student-info/search",
            json={"query": "मयंक शीतलकुमार जोशी", "academic_year": "2026-27"},
        ).get_json()
        self.assertEqual(len(marathi_variant["students"]), 1)
        self.assertEqual(marathi_variant["students"][0]["department_code"], "JBS")
        self.assertEqual(marathi_variant["students"][0]["standard"], "4th")

        english_query = self.client.post(
            "/api/education-student-info/search",
            json={"query": "Mayank Shitalkumar Joshi", "academic_year": "2026-27"},
        ).get_json()
        self.assertEqual(len(english_query["students"]), 1)
        self.assertEqual(english_query["students"][0]["department_code"], "JBS")

        marathi_for_english = self.client.post(
            "/api/education-student-info/search",
            json={"query": "अनिकेत विजय गरबडे", "academic_year": "2026-27"},
        ).get_json()
        self.assertEqual(len(marathi_for_english["students"]), 1)
        self.assertEqual(marathi_for_english["students"][0]["department_code"], "MES")

    def test_hello_jbs_mayank_stt_variant_class_hint_and_current_year_preference(self):
        jbs_2026 = SimpleNamespace(
            id=204, department="JBS", academic_year="2026-27",
            is_active=True, teacher_username="shivrajjbs",
            class_name="4th A", standard="4th", division="A",
            file_name="students_shivrajjbs.json",
            student_json_data=json.dumps([{
                "english_name": "मयांक शितलकुमार जोशी",
                "marathi_name": "मयांक शितलकुमार जोशी",
                "roll_no": "70",
            }], ensure_ascii=False),
        )
        jbs_2025 = SimpleNamespace(
            id=112, department="JBS", academic_year="2025-26",
            is_active=True, teacher_username="meghalijbs",
            class_name="3rd B", standard="3rd", division="B",
            file_name="students_meghalijbs.json",
            student_json_data=json.dumps([{
                "english_name": "Mayank Shitalkumar Joshi",
                "marathi_name": "मयांक शितलकुमार जोशी",
                "roll_no": "12",
            }], ensure_ascii=False),
        )
        scshs_2025 = SimpleNamespace(
            id=76, department="SCSHS", academic_year="2025-26",
            is_active=True, teacher_username="meghalijbs",
            class_name="3rd B", standard="3rd", division="B",
            file_name="students_meghalijbs.json",
            student_json_data=json.dumps([{
                "english_name": "Mayank Shitalkumar Joshi",
                "marathi_name": "मयांक शितलकुमार जोशी",
                "roll_no": "12",
            }], ensure_ascii=False),
        )
        self.students_model.query = MemoryQuery(
            self.students_model.query.rows + [jbs_2026, jbs_2025, scshs_2025]
        )

        # Current-year 2026-27 JBS 4th A must not be eclipsed by two 2025-26 rows.
        res_plain = self.client.post(
            "/api/hello/chat",
            json={"question": "मयंक जोशी माहिती सांगा"},
        ).get_json()
        self.assertIn(res_plain["status"], ("student", "similar_name"))
        matched = res_plain.get("student") or res_plain["matches"][0]
        self.assertEqual(matched["department_code"], "JBS")
        self.assertEqual(matched["academic_year"], "2026-27")
        self.assertEqual(matched["standard"], "4th")

        # Voice STT variant "जुनिअर बीसी स्कूल चौथी" must resolve JBS + 4th.
        res_stt = self.client.post(
            "/api/hello/chat",
            json={"question": "मयंक जोशी श्री छत्रपती शिवाजी जुनिअर बीसी स्कूल चौथी"},
        ).get_json()
        self.assertIn(res_stt["status"], ("student", "similar_name"))
        matched_stt = res_stt.get("student") or res_stt["matches"][0]
        self.assertEqual(matched_stt["department_code"], "JBS")
        self.assertEqual(matched_stt["standard"], "4th")

    def test_hello_jbs_class_teacher_lookup_without_timetable_upload(self):
        jbs_teacher = SimpleNamespace(
            username="shivrajjbs", class_assigned="4th A",
            name="श्री शिवराज राजुरे", department="JBS", is_active=True,
        )
        self.teachers_model.query = MemoryQuery(
            self.teachers_model.query.rows + [jbs_teacher]
        )
        res = self.client.post(
            "/api/hello/chat",
            json={"question": "शिवराज राजुरे सर श्री छत्रपती शिवाजी जुनिअर बेसिक स्कूल"},
        ).get_json()
        self.assertEqual(res["status"], "teacher")
        self.assertEqual(res["source"], "class_teacher")
        self.assertEqual(res["assignments"][0]["department_code"], "JBS")
        self.assertEqual(res["assignments"][0]["class_name"], "4th")
        self.assertEqual(res["assignments"][0]["division"], "A")

    def test_hello_keeps_original_school_hint_when_rewrite_omits_it(self):
        mes_student = json.loads(
            self.other_department_record.student_json_data
        )[0]
        duplicate_name_record = SimpleNamespace(
            id=35, department="SCSHS", academic_year="2026-27",
            is_active=True, teacher_username="", class_name="7th C",
            standard="7th", division="C", file_name="hello-test.json",
            student_json_data=json.dumps([mes_student], ensure_ascii=False),
        )
        self.students_model.query = MemoryQuery(
            self.students_model.query.rows + [duplicate_name_record]
        )
        rewritten_only = self.client.post(
            "/api/hello/chat",
            json={"question": "Aniket Vijay Garbade संपूर्ण माहिती 2026-27"},
        ).get_json()
        self.assertEqual(rewritten_only["status"], "ambiguous")

        with_source_school = self.client.post(
            "/api/hello/chat",
            json={
                "question": "Aniket Vijay Garbade संपूर्ण माहिती 2026-27",
                "source_question": (
                    "Millennium English School Aniket Vijay Garbade "
                    "संपूर्ण माहिती 2026-27"
                ),
            },
        ).get_json()
        self.assertEqual(with_source_school["status"], "student")
        self.assertEqual(with_source_school["student"]["department_code"], "MES")

    def test_hello_sir_question_prefers_teacher_over_student_name(self):
        teacher_name = self.client.post(
            "/api/hello/chat",
            json={"question": "सध्याचे गणित शिक्षक मोबाइल नंबर 2026-27"},
        ).get_json()["assignments"][0]["teacher_name"]
        self.current.student_json_data = json.dumps(
            [dict(self.student, english_name=teacher_name + " Kid")],
            ensure_ascii=False,
        )
        response = self.client.post(
            "/api/hello/chat",
            json={"question": teacher_name + " सरांचा नंबर सांगा 2026-27"},
        )
        self.assertEqual(response.get_json()["status"], "teacher")

    def test_hello_follow_up_uses_selected_student_without_name_matching(self):
        response = self.client.post(
            "/api/hello/chat",
            json={
                "question": "त्याचे प्रथम सत्राचे मार्क सांगा",
                "record_id": 8,
                "storage_index": 0,
                "follow_up": True,
            },
        )
        data = response.get_json()
        self.assertEqual(data["status"], "student")
        self.assertEqual(data["intent"], "marks")
        self.assertEqual(data["student"]["record_id"], 8)
        self.assertNotIn("9876543210", response.get_data(as_text=True))

    def test_hello_payload_has_gender_and_devanagari_spoken_name(self):
        data = self.client.post(
            "/api/hello/chat", json={"question": "Akash Vichare marks 2026-27"},
        ).get_json()
        self.assertEqual(data["student"]["gender"], "female")
        self.assertEqual(data["student"]["spoken_name"], "पल्लवी आकाश विचारे")
        self.assertEqual(student_info._hello_gender({"gender": "मुलगा"}), "male")
        self.assertEqual(student_info._hello_gender({"gender": "F"}), "female")
        self.assertEqual(student_info._hello_gender({}), "")

    def test_hello_understand_uses_ai_rewrite_and_reports_unavailable(self):
        from unittest import mock
        with mock.patch("hello_ai.understand_utterance", return_value={
                "reply_type": "query", "rewritten": "त्याचे गुण", "chitchat_reply": ""}) as ai:
            data = self.client.post("/api/hello/understand", json={
                "utterance": "तिला किती मार्क पडले", "context": {"student_name": "पल्लवी"},
            }).get_json()
        self.assertTrue(data["available"])
        self.assertEqual(data["rewritten"], "त्याचे गुण")
        sent_context = ai.call_args[0][1]
        self.assertEqual(sent_context["student_name"], "पल्लवी")
        self.assertNotIn("9876543210", json.dumps(sent_context, ensure_ascii=False))
        with mock.patch("hello_ai.understand_utterance", return_value=None):
            fallback = self.client.post("/api/hello/understand", json={"utterance": "काहीतरी"}).get_json()
        self.assertFalse(fallback["available"])

    def test_hello_requested_year_parsing(self):
        parse = student_info._hello_requested_year
        self.assertEqual(parse("2025 चा निकाल", "2026-27"), "2025-26")
        self.assertEqual(parse("२०२५ चा निकाल", "2026-27"), "2025-26")
        self.assertEqual(parse("2025-2026 result", "2026-27"), "2025-26")
        self.assertEqual(parse("मागील वर्षीचा निकाल", "2026-27"), "2025-26")
        self.assertIsNone(parse("प्रथम सत्राचा निकाल", "2026-27"))

    def test_hello_department_hint_removes_school_name_from_student_search(self):
        code, cleaned = student_info._hello_department_hint(
            "Millennium school Aniket Vijay Garbade marks"
        )
        self.assertEqual(code, "MES")
        self.assertIn("aniket", cleaned)
        self.assertNotIn("millennium", cleaned)
        code, cleaned = student_info._hello_department_hint(
            "Millennium English School Aniket Vijay Garbade माहिती"
        )
        self.assertEqual(code, "MES")
        self.assertNotIn("english", cleaned)
        code, cleaned = student_info._hello_department_hint(
            "मिलेनियम इंग्लिश स्कूल अनिकेत विजय गरबडे माहिती"
        )
        self.assertEqual(code, "MES")
        self.assertNotIn("इंग्लिश", cleaned)
        code, cleaned = student_info._hello_department_hint(
            "सैनिक शाळेची SCSSV Demo Student माहिती"
        )
        self.assertEqual(code, "SCSSV")
        self.assertNotIn("सैनिक", cleaned)
        self.assertNotIn("शाळेची", cleaned)
        code, cleaned = student_info._hello_department_hint(
            "Rajarshi Shri Chhatrapati Shahu Sainiki Vidyalay student name"
        )
        self.assertEqual(code, "SCSSV")
        self.assertNotIn("sainiki", cleaned)
        self.assertNotIn("vidyalay", cleaned)
        self.assertEqual(
            student_info._hello_department_hint("SCSSV student name")[0],
            "SCSSV",
        )
        self.assertEqual(
            student_info._hello_department_hint("JBS student name")[0],
            "JBS",
        )
        code, cleaned = student_info._hello_department_hint(
            "श्री छत्रपती शिवाजी जुनिअर बेसिक स्कूल विद्यार्थी माहिती"
        )
        self.assertEqual(code, "JBS")
        self.assertNotIn("बेसिक", cleaned)

    def test_hello_frontend_preserves_raw_school_name_for_lookup(self):
        page = Path("templates/hello-ssm/live.html").read_text(encoding="utf-8")
        self.assertIn("payload.source_question", page)
        self.assertIn("routeUtterance(ai.rewritten || q, q)", page)
        self.assertIn("sourceQuestion: pending.sourceQuestion || pending.question", page)
        self.assertIn('state.pending?.type === "choose"', page)
        self.assertIn("sainikiSchoolRequested", page)
        self.assertIn('return reply(TXT.multiple(), {', page)

    def test_hello_follow_up_for_missing_year_never_reuses_current_year(self):
        unknown_year = self.client.post(
            "/api/hello/chat",
            json={"question": "2019 चा निकाल", "record_id": 8,
                  "storage_index": 0, "follow_up": True},
        ).get_json()
        self.assertEqual(unknown_year["status"], "no_data_year")
        self.assertNotIn("student", unknown_year)

    def test_teacher_schedule_status_reports_current_next_and_tomorrow(self):
        from datetime import datetime
        row = {
            "class_name": "9", "division": "ड", "subject": "गणित",
            "class_timing": "P2-10.25AM To 11.05AM, P6-2.40PM To 3.20PM | Sat: P2-9.25AM To 10.00AM",
            "monday": "2, 6", "tuesday": "6", "saturday": "2",
        }
        monday_class = student_info._teacher_schedule_status([row], datetime(2026, 12, 14, 10, 40))
        self.assertEqual(monday_class["current"]["period"], 2)
        self.assertEqual(monday_class["current"]["end"], "11:05")
        self.assertEqual(monday_class["next"]["start"], "14:40")
        self.assertEqual([s["start"] for s in monday_class["tomorrow"]], ["14:40"])
        saturday = student_info._teacher_schedule_status([row], datetime(2026, 12, 19, 9, 30))
        self.assertEqual(saturday["current"]["end"], "10:00")
        self.assertEqual(saturday["tomorrow_name"], "sunday")
        self.assertEqual(saturday["tomorrow"], [])
        free = student_info._teacher_schedule_status([row], datetime(2026, 12, 14, 12, 0))
        self.assertIsNone(free["current"])

    def test_hello_does_not_report_night_as_a_teacher_class(self):
        row = {
            "class_name": "9", "division": "A", "subject": "गणित",
            "class_timing": "P4-7.05PM To 7.45PM",
            "monday": "4",
        }
        sessions = student_info._teacher_day_sessions(row, 0)
        self.assertEqual(sessions, [])
        from pathlib import Path
        page = Path("templates/hello-ssm/live.html").read_text(encoding="utf-8")
        self.assertNotIn('L("रात्री", "रात")', page)

    def test_teacher_meeting_time_followup_uses_cached_schedule_only(self):
        from pathlib import Path
        page = Path("templates/hello-ssm/live.html").read_text(encoding="utf-8")
        follow_up = page.split(
            'if (pending && pending.type === "meet_time" && state.teacher && !hasHonorific && !namesTeacherRole) {',
            1,
        )[1].split("\n        }", 1)[0]
        self.assertIn(
            "answerTeacher(state.teacher.data, q, {meetingTime: true})",
            follow_up,
        )
        self.assertNotIn("askServer(", follow_up)

        tomorrow_branch = page.split(
            "if (RE.tomorrow.test(low)) {", 1
        )[1].split(
            "if (st.today_name === \"sunday\"", 1
        )[0]
        self.assertIn("if (!asksForWholeSchedule)", tomorrow_branch)
        self.assertIn('pending: {type: "meet_time"}', tomorrow_branch)

        meeting_branch = page.split(
            "if ((options.meetingTime || (RE.meet.test(low) && !RE.freeTime.test(low)))) {",
            1,
        )[1].split("\n        if (RE.freeTime.test(low))", 1)[0]
        self.assertLess(
            meeting_branch.index("const minutes = requested.minutes;"),
            meeting_branch.index("meetingDayFromNow(requestedDay, minutes, st.now)"),
        )

    def test_hello_teacher_meeting_query_with_shikshak_and_spoken_surname_variant(self):
        self.schedule_model.query.rows.append(
            SimpleNamespace(
                id=5, version=3, department="SCSHS", academic_year="2026-27",
                rows_json=json.dumps([
                    {
                        "teacher_name": "श्री. साईनाथ जोरगेलवार",
                        "subject": "विज्ञान",
                        "mobile_number": "09999999999",
                        "class_name": "9",
                        "division": "ड",
                        "class_timing": "P2-10.25AM To 11.05AM | Sat: P2-9.25AM To 10.00AM",
                        "monday": "2",
                        "saturday": "2",
                    },
                ], ensure_ascii=False),
            )
        )
        res = self.client.post(
            "/api/hello/chat",
            json={
                "question": "साईनाथ जोरगिरवार विज्ञान शिक्षक श्री छत्रपती शिवाजी हायस्कूल उद्या सकाळी दहा वाजता भेटायचे आहे"
            },
        )
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertEqual(body["status"], "teacher")
        self.assertEqual(body["assignments"][0]["teacher_name"], "श्री. साईनाथ जोरगेलवार")
        self.assertIn("schedule_status", body)

        student_teacher_res = self.client.post(
            "/api/hello/chat",
            json={"question": "Akash Vichare Pallavi विषय शिक्षक कोण"},
        )
        self.assertEqual(student_teacher_res.status_code, 200)
        self.assertEqual(student_teacher_res.get_json()["status"], "student")

    def test_hello_teacher_substitution_applies_only_on_leave_dates_and_reverts(self):
        from datetime import date, datetime
        ashok_row = {
            "teacher_name": "श्री. अशोक फुलेवार",
            "class_name": "10", "division": "क", "subject": "विज्ञान",
            "class_timing": "P2-10.25AM To 11.05AM | Sat: P2-9.25AM To 10.00AM",
            "monday": "2", "saturday": "2",
        }
        sainath_row = {
            "teacher_name": "श्री. साईनाथ जोरगेलवार",
            "class_name": "9", "division": "ब", "subject": "विज्ञान",
            "class_timing": "P4-11.55AM To 12.35PM | Sat: P4-10.45AM To 11.20AM",
            "monday": "4", "saturday": "4",
        }
        all_rows = [ashok_row, sainath_row]
        sub = SimpleNamespace(
            leave_teacher_name="श्री. अशोक फुलेवार",
            substitute_teacher_name="श्री. साईनाथ जोरगेलवार",
            start_date=date(2026, 12, 26),
            end_date=date(2026, 12, 27),
            period_number=None,
            is_active=True,
        )

        # On 26/12/2026 (Saturday) at 9:30 AM: Ashok is on leave, Sainath takes Ashok's P2
        ashok_during = student_info._teacher_schedule_status(
            [ashok_row], datetime(2026, 12, 26, 9, 30),
            teacher_name="श्री. अशोक फुलेवार",
            substitutions=[sub],
            all_department_rows=all_rows,
        )
        self.assertTrue(ashok_during["leave_today"]["on_leave"])
        self.assertEqual(ashok_during["leave_today"]["substitutes"], ["श्री. साईनाथ जोरगेलवार"])
        self.assertEqual(ashok_during["today"], [])
        self.assertIsNone(ashok_during["current"])

        sainath_during = student_info._teacher_schedule_status(
            [sainath_row], datetime(2026, 12, 26, 9, 30),
            teacher_name="श्री. साईनाथ जोरगेलवार",
            substitutions=[sub],
            all_department_rows=all_rows,
        )
        self.assertIsNotNone(sainath_during["current"])
        self.assertEqual(sainath_during["current"]["class_name"], "10")
        self.assertEqual(sainath_during["current"]["substituted_for"], "श्री. अशोक फुलेवार")

        # On 28/12/2026 (Monday) at 10:30 AM: leave ended -> regular timetable automatically restored
        ashok_after = student_info._teacher_schedule_status(
            [ashok_row], datetime(2026, 12, 28, 10, 30),
            teacher_name="श्री. अशोक फुलेवार",
            substitutions=[sub],
            all_department_rows=all_rows,
        )
        self.assertIsNone(ashok_after["leave_today"])
        self.assertIsNotNone(ashok_after["current"])
        self.assertEqual(ashok_after["current"]["class_name"], "10")

        sainath_after = student_info._teacher_schedule_status(
            [sainath_row], datetime(2026, 12, 28, 10, 30),
            teacher_name="श्री. साईनाथ जोरगेलवार",
            substitutions=[sub],
            all_department_rows=all_rows,
        )
        self.assertIsNone(sainath_after["current"])
        self.assertTrue(all("substituted_for" not in item for item in sainath_after["today"]))

    def test_hello_voice_marathi_name_variants_match(self):
        student = {"marathi_name": "स्वराली खासबागे"}
        for question in ("स्वराली खासबागे ची माहिती सांगा",
                         "स्वरालि खासबागेचे गुण सांगा"):
            with self.subTest(question=question):
                self.assertIsNotNone(student_info._hello_name_match(student, question))
        self.assertIsNone(student_info._hello_name_match(student, "रमेश पाटील ची माहिती"))

    def test_hello_chat_asks_for_clarification_and_validates_selected_student(self):
        self.other_department_record.student_json_data = json.dumps(
            [self.student], ensure_ascii=False
        )
        self.students_model.query = MemoryQuery([
            self.current, self.stale, self.other_department_record,
            self.old_year_record,
        ])
        self.authenticate()

        ambiguous = self.client.post(
            "/api/hello/chat",
            json={"question": "Akash Vichare marks 2026-27"},
        )
        self.assertEqual(ambiguous.get_json()["status"], "ambiguous")
        self.assertEqual(len(ambiguous.get_json()["matches"]), 2)
        self.assertNotIn("9876543210", ambiguous.get_data(as_text=True))

        selected = self.client.post(
            "/api/hello/chat",
            json={
                "question": "Akash Vichare marks 2026-27",
                "record_id": 8,
                "storage_index": 0,
            },
        )
        self.assertEqual(selected.get_json()["status"], "student")
        self.assertEqual(selected.get_json()["student"]["department_code"], "SCSHS")

    def test_hello_chat_rejects_conflicting_rosters_and_scopes_explicit_year(self):
        self.authenticate()
        self.teachers_model.query = MemoryQuery([self.other_department_teacher])
        conflict = self.client.post(
            "/api/hello/chat",
            json={"question": "Akash Vichare information 2026-27"},
        )
        self.assertEqual(conflict.get_json()["status"], "conflict")
        self.assertNotIn("9876543210", conflict.get_data(as_text=True))

        self.teachers_model.query = MemoryQuery([
            self.teacher, self.other_department_teacher,
        ])
        all_years = self.client.post(
            "/api/hello/chat",
            json={"question": "HistoricalOnly information"},
        )
        self.assertEqual(all_years.get_json()["status"], "student")
        self.assertEqual(
            all_years.get_json()["student"]["academic_year"], "2025-26"
        )
        historical = self.client.post(
            "/api/hello/chat",
            json={"question": "HistoricalOnly information 2025-26"},
        )
        self.assertEqual(historical.get_json()["status"], "student")
        self.assertEqual(
            historical.get_json()["student"]["academic_year"], "2025-26"
        )
        current_only = self.client.post(
            "/api/hello/chat",
            json={"question": "HistoricalOnly information 2026-27"},
        )
        self.assertEqual(current_only.get_json()["status"], "no_data_year")
        self.assertEqual(current_only.get_json()["academic_year"], "2026-27")

    def test_hello_teacher_contact_comes_from_current_timetable_only(self):
        self.authenticate()
        classes = self.client.post(
            "/api/hello/chat",
            json={"question": "सध्याचे गणित शिक्षक कोणत्या वर्गाला शिकवतात 2026-27"},
        )
        self.assertEqual(classes.get_json()["status"], "teacher")
        self.assertIn("class_name", classes.get_data(as_text=True))
        self.assertNotIn("09123456789", classes.get_data(as_text=True))

        response = self.client.post(
            "/api/hello/chat",
            json={"question": "सध्याचे गणित शिक्षक मोबाइल नंबर 2026-27"},
        )
        self.assertEqual(response.get_json()["status"], "teacher")
        text = response.get_data(as_text=True)
        self.assertIn("09123456789", text)
        self.assertNotIn("9000000000", text)
        self.assertNotIn("9000000002", text)

    def test_hello_chat_rate_limits_repeated_queries(self):
        self.authenticate()
        for _ in range(student_info.HELLO_CHAT_LIMIT):
            response = self.client.post(
                "/api/hello/chat",
                json={"question": "Unknown Student information 2026-27"},
            )
            self.assertEqual(response.status_code, 200)
        limited = self.client.post(
            "/api/hello/chat",
            json={"question": "Unknown Student information 2026-27"},
        )
        self.assertEqual(limited.status_code, 429)
        self.assertIn("no-store", limited.headers["Cache-Control"])

    def test_name_words_match_in_any_order_with_missing_middle_name(self):
        self.authenticate()
        for query in ("Pallavi Vichare", "Pallavi   Akash Vichare", "Vichare, Pallavi"):
            with self.subTest(query=query):
                response = self.client.post(
                    "/api/education-student-info/search", json={"query": query}
                )
                matches = response.get_json()["students"]
                self.assertEqual(len(matches), 1)
                self.assertEqual(matches[0]["record_id"], 8)
                self.assertEqual(matches[0]["match_type"], "exact")

    def test_blank_english_name_and_small_spelling_difference_in_old_year(self):
        self.old_year_record.student_json_data = json.dumps([
            {"english_name": "", "marathi_name": "Kavita Dinesh Samplekar"},
            {"english_name": "Patel Abbu Example"},
        ])
        self.authenticate()
        for query, expected_type in (
                ("Kavita Dinesh Samplekar", "exact"),
                ("Abu Patel", "similar_name")):
            with self.subTest(query=query):
                response = self.client.post(
                    "/api/education-student-info/search", json={"query": query}
                )
                matches = response.get_json()["students"]
                self.assertEqual(len(matches), 1)
                self.assertEqual(matches[0]["academic_year"], "2025-26")
                self.assertEqual(matches[0]["match_type"], expected_type)
                current_only = self.client.post(
                    "/api/education-student-info/search",
                    json={"query": query, "academic_year": "2026-27"},
                )
                self.assertEqual(current_only.get_json()["students"], [])

    def test_similar_names_do_not_fuzzy_match_ids_or_different_fathers(self):
        student = {"english_name": "Aditya Mohan Samplekar", "aadhar": "123456789012"}
        self.assertIsNone(student_info.student_query_match(
            student, "Aditya Sayalu Samplekar", "aditya mohan samplekar 123456789012"
        ))
        self.assertIsNone(student_info.student_query_match(
            student, "123456789013", "aditya mohan samplekar 123456789012"
        ))

    def test_ambiguous_rosters_are_searched_and_marked_as_conflicting_sources(self):
        self.authenticate()
        self.teachers_model.query = MemoryQuery([self.other_department_teacher])
        response = self.client.post(
            "/api/education-student-info/search", json={"query": "Akash"}
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        conflict_matches = [
            row for row in data["students"]
            if row["department_code"] == "SCSHS"
        ]
        self.assertEqual(len(conflict_matches), 2)
        self.assertTrue(all(row["roster_conflict"] for row in conflict_matches))
        self.assertTrue(any("6th A" in warning for warning in data["ambiguous_classes"]))

    def test_education_management_button_and_profile_modal_are_present(self):
        from jinja2 import Environment

        template = (Path(__file__).resolve().parents[1]
                    / "templates" / "simple_org_dashboard.html").read_text()
        Environment().parse(template)
        self.assertIn('id="educationStudentInformationButton"', template)
        self.assertIn('id="educationStudentInformationGlobalButton"', template)
        self.assertIn('id="educationStudentInformationModal"', template)
        self.assertIn('id="educationStudentInfoYear"', template)
        self.assertIn('id="educationStudentInfoContinueProgress"', template)
        self.assertIn('id="educationStudentInfoProgress"', template)
        self.assertIn("शैक्षणिक प्रगती अहवाल", template)
        self.assertIn("selectedProfile.progressReports", template)
        self.assertIn('data-current-year="{{ current_report_year }}"', template)
        self.assertIn('{% if year == current_report_year %}selected{% endif %}', template)
        self.assertIn("student.match_type === 'similar_name'", template)
        self.assertIn("नाव, वडिलांचे नाव, आडनाव", template)
        self.assertIn("आधार क्रमांक", template)
        move_modal = template.index("document.body.appendChild(modalEl)", template.index("window.openEducationStudentInformation"))
        create_modal = template.index("bootstrap.Modal.getOrCreateInstance(modalEl)", move_modal)
        self.assertLess(move_modal, create_modal)

    def test_hello_live_readonly_url_and_session_scoping(self):
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://dev-db.invalid/dev",
                "NEON_DATABASE_URL": "postgres://prod-db.invalid/prod",
                "REPLIT_DEPLOYMENT": "",
            },
            clear=False,
        ):
            self.assertEqual(
                student_info._hello_live_readonly_url(),
                "postgresql://prod-db.invalid/prod",
            )

        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://prod-db.invalid/prod",
                "NEON_DATABASE_URL": "postgresql://prod-db.invalid/prod",
                "REPLIT_DEPLOYMENT": "",
            },
            clear=False,
        ):
            self.assertIsNone(student_info._hello_live_readonly_url())

        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://dev-db.invalid/dev",
                "NEON_DATABASE_URL": "postgresql://prod-db.invalid/prod",
                "REPLIT_DEPLOYMENT": "1",
            },
            clear=False,
        ):
            self.assertIsNone(student_info._hello_live_readonly_url())

        fake_table_model = type("MappedStudentFake", (), {"__table__": object()})
        created_engines = []
        opened_sessions = []

        class FakeSession:
            def __init__(self, engine, **kwargs):
                self.engine = engine
                self.kwargs = kwargs
                opened_sessions.append((engine, kwargs))

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def query(self, model):
                return ("ro-query", model)

        def fake_create_engine(url, **kwargs):
            engine = SimpleNamespace(url=url, kwargs=kwargs, dispose=lambda: None)
            created_engines.append(engine)
            return engine

        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://dev-db.invalid/dev",
                "NEON_DATABASE_URL": "postgresql://prod-db.invalid/prod",
                "REPLIT_DEPLOYMENT": "",
            },
            clear=False,
        ), patch.object(student_info, "_hello_live_engine", None), patch.object(
            student_info, "_hello_live_engine_url", None
        ), patch.object(
            student_info, "create_engine", side_effect=fake_create_engine
        ), patch.object(
            student_info, "Session", side_effect=FakeSession
        ):
            with student_info._hello_read_models({"StudentData": fake_table_model, "Department": None}) as scoped:
                self.assertEqual(scoped["StudentData"].query, ("ro-query", fake_table_model))
                self.assertIsNone(scoped["Department"])
        self.assertEqual(len(created_engines), 1)
        self.assertEqual(
            created_engines[0].kwargs["connect_args"]["options"],
            "-c default_transaction_read_only=on",
        )
        self.assertEqual(opened_sessions[0][1]["autoflush"], False)

    def test_hello_chat_matches_near_spelling_surname_and_confirms_selection(self):
        self.authenticate()
        near = self.client.post(
            "/api/hello/chat",
            json={"question": "Pallavi Vichre"},
        )
        self.assertEqual(near.status_code, 200)
        near_data = near.get_json()
        self.assertEqual(near_data["status"], "similar_name")
        self.assertEqual(len(near_data["matches"]), 1)
        match = near_data["matches"][0]
        confirmed = self.client.post(
            "/api/hello/chat",
            json={
                "question": "Pallavi Vichre",
                "record_id": match["record_id"],
                "storage_index": match["storage_index"],
            },
        )
        self.assertEqual(confirmed.status_code, 200)
        confirmed_data = confirmed.get_json()
        self.assertEqual(confirmed_data["status"], "student")
        self.assertNotIn("9876543210", confirmed.get_data(as_text=True))

    def test_hello_chat_prefers_clean_current_year_over_historical_roster_conflict(self):
        old_copy_a = SimpleNamespace(
            id=21, department="SCSHS", academic_year="2025-26",
            is_active=True, teacher_username="legacy_teacher_1",
            class_name="5th A", standard="5th", division="A",
            file_name="students_legacy_1.json",
            student_json_data=json.dumps([self.student], ensure_ascii=False),
        )
        old_copy_b = SimpleNamespace(
            id=22, department="SCSHS", academic_year="2025-26",
            is_active=True, teacher_username="legacy_teacher_2",
            class_name="5th A", standard="5th", division="A",
            file_name="students_legacy_2.json",
            student_json_data=json.dumps([dict(self.student, roll_no="99")], ensure_ascii=False),
        )
        self.students_model.query = MemoryQuery([
            self.current, self.stale, self.other_department_record,
            self.old_year_record, old_copy_a, old_copy_b,
        ])
        self.authenticate()

        response = self.client.post(
            "/api/hello/chat",
            json={"question": "Pallavi Vichare information"},
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "student")
        self.assertEqual(data["student"]["academic_year"], "2026-27")

        explicit_old = self.client.post(
            "/api/hello/chat",
            json={"question": "Pallavi Vichare information 2025-26"},
        )
        self.assertEqual(explicit_old.status_code, 200)
        # Both duplicate copies name the same student and give the same
        # (name-linked) exam report, so HELLO answers; the roll number differs
        # between copies and is therefore left out.
        old_data = explicit_old.get_json()
        self.assertEqual(old_data["status"], "student")
        self.assertEqual(old_data["student"]["academic_year"], "2025-26")
        labels = {f["label"] for f in old_data["student"]["fields"]}
        self.assertNotIn("रोल नंबर", labels)

        old_copy_b.student_json_data = json.dumps(
            [dict(self.student, name="Other Child", english_name="Other Child",
                  marathi_name="दुसरा")], ensure_ascii=False)
        still_conflict = self.client.post(
            "/api/hello/chat",
            json={"question": "Pallavi Vichare information 2025-26"},
        )
        self.assertEqual(still_conflict.get_json()["status"], "student")

    def test_hello_named_context_uses_current_year_not_stale_student_context(self):
        old_student = {
            "english_name": "Surkutlawar Dnyaneshwar Shivdas",
            "marathi_name": "सुरकुटलवार ज्ञानेश्वर शिवदास",
            "roll_no": "12",
        }
        current_student = {
            "english_name": "Dnyaneshwar Shivdas Surkutlawar",
            "marathi_name": "ज्ञानेश्वर शिवदास सुरकुटलवार",
            "roll_no": "48",
        }
        old_record = SimpleNamespace(
            id=51, department="SCSHS", academic_year="2025-26",
            is_active=True, teacher_username="old_teacher",
            class_name="7th B", standard="7th", division="B",
            file_name="old_roster.json",
            student_json_data=json.dumps([old_student], ensure_ascii=False),
        )
        current_record = SimpleNamespace(
            id=52, department="SCSHS", academic_year="2026-27",
            is_active=True, teacher_username="current_teacher",
            class_name="8th E", standard="8th", division="E",
            file_name="current_roster.json",
            student_json_data=json.dumps([current_student], ensure_ascii=False),
        )
        self.students_model.query = MemoryQuery([
            old_record, current_record, self.current, self.stale,
            self.other_department_record, self.old_year_record,
        ])

        response = self.client.post(
            "/api/hello/chat",
            json={
                "question": "Surkutlawar Dnyaneshwar Shivdas विद्यार्थी माहिती",
                "context_record_id": old_record.id,
                "context_storage_index": 0,
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "student")
        self.assertEqual(data["student"]["academic_year"], "2026-27")
        self.assertEqual(data["student"]["standard"], "8th")
        self.assertEqual(data["student"]["division"], "E")
        self.assertEqual(data["student"]["name"], "Dnyaneshwar Shivdas Surkutlawar")

    def test_hello_marathi_query_matches_english_only_current_year_over_old_and_sibling(self):
        old_student = {
            "english_name": "Surkutlawar Dnyaneshwar Shivdas",
            "marathi_name": "सुरकुटलावार ज्ञानेश्वर शिवदास",
            "roll_no": "47",
        }
        sibling_student = {
            "english_name": "Surkutlawar Manohar Shivdas",
            "marathi_name": "सुरकुटलावार मनोहर शिवदास",
            "roll_no": "39",
        }
        current_english_only = {
            "english_name": "Dnyaneshwar Shivdas Surkutlawar",
            "marathi_name": "Dnyaneshwar Shivdas Surkutlawar",
            "roll_no": "420",
        }
        old_record = SimpleNamespace(
            id=61, department="SCSHS", academic_year="2025-26",
            is_active=True, teacher_username="old_teacher",
            class_name="7th B", standard="7th", division="B",
            file_name="old_7b.json",
            student_json_data=json.dumps([old_student], ensure_ascii=False),
        )
        sibling_record = SimpleNamespace(
            id=62, department="SCSHS", academic_year="2026-27",
            is_active=True, teacher_username="sib_teacher",
            class_name="6th B", standard="6th", division="B",
            file_name="feedesk_6b.json",
            student_json_data=json.dumps([sibling_student], ensure_ascii=False),
        )
        current_record = SimpleNamespace(
            id=63, department="SCSHS", academic_year="2026-27",
            is_active=True, teacher_username="dipak",
            class_name="8th E", standard="8th", division="E",
            file_name="feedesk_dipak_8th_E.json",
            student_json_data=json.dumps([current_english_only], ensure_ascii=False),
        )
        self.students_model.query = MemoryQuery([
            old_record, sibling_record, current_record,
            self.current, self.stale, self.other_department_record,
        ])

        response = self.client.post(
            "/api/hello/chat",
            json={"question": "सुरकुटलावार ज्ञानेश्वर शिवदास माहिती द्या"},
        )

        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "student")
        self.assertEqual(data["student"]["academic_year"], "2026-27")
        self.assertEqual(data["student"]["standard"], "8th")
        self.assertEqual(data["student"]["division"], "E")
        self.assertEqual(data["student"]["name"], "Dnyaneshwar Shivdas Surkutlawar")
        self.assertEqual(
            data["student"]["department_name"],
            "श्री छत्रपती शिवाजी हायस्कूल व ज्युनिअर कॉलेज",
        )

    def test_hello_english_language_returns_english_without_devanagari(self):
        response = self.client.post(
            "/api/hello/chat",
            json={
                "question": "Pallavi Vichare marks",
                "language": "en",
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "student")
        student = data["student"]
        self.assertEqual(
            student["department_name"],
            "Shri Chhatrapati Shivaji High School and Junior College",
        )
        self.assertFalse(student_info._has_devanagari(student["head_teacher"]))
        self.assertFalse(student_info._has_devanagari(student["name"]))
        self.assertTrue(student["academic_progress"])
        for exam in student["academic_progress"]:
            self.assertFalse(student_info._has_devanagari(exam["title"]))
            self.assertFalse(student_info._has_devanagari(exam["result"]))
            for item in exam["subjects"]:
                self.assertFalse(student_info._has_devanagari(item["subject"]))
        for assignment in student.get("teacher_assignments", []):
            self.assertFalse(student_info._has_devanagari(assignment["teacher_name"]))
            self.assertFalse(student_info._has_devanagari(assignment["subject"]))

    def test_hello_teacher_schedule_marks_per_period_covered_tomorrow_as_on_leave(self):
        from datetime import date, datetime
        from zoneinfo import ZoneInfo
        from education_student_information import _teacher_schedule_status

        rows = [
            {
                "teacher_name": "श्री. कैलास कोडळे",
                "class_name": "9", "division": "क", "subject": "विज्ञान",
                "class_timing": "Sat: P1-8.50AM To 9.25AM | Sat: P3-10.00AM To 10.35AM",
                "saturday": "1, 3",
            },
        ]
        subs = [
            SimpleNamespace(
                leave_teacher_name="श्री. कैलास कोडळे",
                substitute_teacher_name="श्री. विनोद वाघमारे",
                start_date=date(2026, 12, 12),
                end_date=date(2026, 12, 12),
                period_number=1,
                is_active=True,
            ),
            SimpleNamespace(
                leave_teacher_name="श्री. कैलास कोडळे",
                substitute_teacher_name="श्री. रमेश शिंदे",
                start_date=date(2026, 12, 12),
                end_date=date(2026, 12, 12),
                period_number=3,
                is_active=True,
            ),
        ]
        now_ist = datetime(2026, 12, 11, 22, 30, tzinfo=ZoneInfo("Asia/Kolkata"))
        st = _teacher_schedule_status(
            rows, now_ist,
            teacher_name="श्री. कैलास कोडळे",
            substitutions=subs,
            all_department_rows=rows,
        )
        self.assertTrue(st["leave_tomorrow"]["on_leave"])
        self.assertTrue(st["leave_tomorrow"]["all_day"])
        self.assertEqual(
            st["leave_tomorrow"]["substitutes"],
            ["श्री. विनोद वाघमारे", "श्री. रमेश शिंदे"],
        )
        self.assertEqual(st["tomorrow"], [])

    def test_hello_marathi_queries_match_english_sainiki_student_names(self):
        sainiki_students = [
            {"english_name": "OMKAR GAIKWAD", "roll_no": "1"},
            {"english_name": "GYANESHWAR SHINDE", "roll_no": "2"},
            {"english_name": "HRISHIKESH KULKARNI", "roll_no": "3"},
            {"english_name": "KRISHNA CHAVAN", "roll_no": "4"},
            {"english_name": "SOURABH JADHAO", "roll_no": "5"},
            {"english_name": "ANUSHKA NAMDEO LOKHANDE", "roll_no": "6"},
            {"english_name": "CHANDRASHEKHAR GANGARAM KHAMSURE", "roll_no": "7"},
        ]
        sainiki_record = SimpleNamespace(
            id=501, department="SCSSV", academic_year="2026-27",
            is_active=True, teacher_username="sainiki_teacher",
            class_name="5th A", standard="5th", division="A",
            file_name="students_sainiki.json",
            student_json_data=json.dumps(sainiki_students, ensure_ascii=False),
        )
        self.students_model.query = MemoryQuery(
            self.students_model.query.rows + [sainiki_record]
        )
        for marathi_q, expected_name in (
            ("ओंकार गायकवाड याची संपूर्ण माहिती", "OMKAR GAIKWAD"),
            ("ज्ञानेश्वर शिंदे याची संपूर्ण माहिती", "GYANESHWAR SHINDE"),
            ("ऋषिकेश कुलकर्णी याची संपूर्ण माहिती", "HRISHIKESH KULKARNI"),
            ("कृष्णा चव्हाण याची संपूर्ण माहिती", "KRISHNA CHAVAN"),
            ("सौरभ जाधव याची संपूर्ण माहिती", "SOURABH JADHAO"),
            ("अनुष्का नामदेव लोखंडे हिची संपूर्ण माहिती", "ANUSHKA NAMDEO LOKHANDE"),
            ("चंद्रशेखर गंगाराम खमसूरे याची संपूर्ण माहिती", "CHANDRASHEKHAR GANGARAM KHAMSURE"),
        ):
            res = self.client.post(
                "/api/hello/chat",
                json={"question": marathi_q, "language": "mr"},
            ).get_json()
            self.assertEqual(res["status"], "student", msg=marathi_q)
            self.assertEqual(res["student"]["name"], expected_name, msg=marathi_q)

        # Unrelated Marathi name must not falsely match English records
        unrelated = self.client.post(
            "/api/hello/chat",
            json={"question": "राहुल पाटील याची संपूर्ण माहिती", "language": "mr"},
        ).get_json()
        self.assertEqual(unrelated["status"], "not_found")

    def test_hello_class_and_division_hint_resolves_same_class_divisions(self):
        rec_a = SimpleNamespace(
            id=601, department="SCSHS", academic_year="2026-27",
            is_active=True, teacher_username="t10a",
            class_name="10th A", standard="10th", division="अ",
            file_name="students_10a.json",
            student_json_data=json.dumps([
                {"marathi_name": "श्रीक्षा माधव मुदळवार", "roll_no": "1"},
            ], ensure_ascii=False),
        )
        rec_b = SimpleNamespace(
            id=602, department="SCSHS", academic_year="2026-27",
            is_active=True, teacher_username="t10b",
            class_name="10th B", standard="10th", division="ब",
            file_name="students_10b.json",
            student_json_data=json.dumps([
                {"marathi_name": "श्रीक्षा माधव मुदळवार", "roll_no": "2"},
            ], ensure_ascii=False),
        )
        self.students_model.query = MemoryQuery(
            self.students_model.query.rows + [rec_a, rec_b]
        )
        res = self.client.post(
            "/api/hello/chat",
            json={
                "question": "श्रीक्षा माधव मुदळवार दहावी ब या विद्यार्थिनीची संपूर्ण माहिती",
                "language": "mr",
            },
        ).get_json()
        self.assertEqual(res["status"], "student")
        self.assertEqual(res["student"]["standard"], "10th")
        self.assertEqual(res["student"]["division"], "ब")


if __name__ == "__main__":
    unittest.main()
