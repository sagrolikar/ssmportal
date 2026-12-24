import json
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from sqlalchemy import text

import organization_app as org


class StudentResultSmsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for thread in threading.enumerate():
            if thread is not threading.current_thread() and thread.is_alive() and thread.daemon:
                thread.join(timeout=5.0)
        org.app.config["TESTING"] = True
        cls.client = org.app.test_client()

    def setUp(self):
        self.dept = "SCSHS"
        self.year = str(org.cur_report_year())
        self.username = "__sms_result_teacher__"
        self.admin_username = "__sms_result_admin__"
        self.standard = "11th"
        self.division = "HSC_VOCATIONAL"
        self.class_name = "11th HSC_VOCATIONAL"
        self.exam = "प्रथम सत्र परीक्षण"
        self._cleanup()
        with org.app.app_context():
            org.db.session.add(org.TeacherLogin(
                teacher_id=self.username,
                username=self.username,
                name="SMS Test Teacher",
                class_assigned=self.class_name,
                password="not-used",
                department=self.dept,
                is_active=True,
            ))
            org.db.session.add(org.StudentData(
                teacher_username=self.username,
                teacher_id=self.username,
                class_name=self.class_name,
                standard=self.standard,
                division=self.division,
                department=self.dept,
                file_name="sms_test_roster.json",
                student_json_data=json.dumps([
                    {"roll_no": "SMS01", "name": "Student One", "mobile": "9876543210"},
                    {"roll_no": "SMS02", "name": "Student Two"},
                ]),
                total_students=2,
                is_active=True,
                academic_year=self.year,
            ))
            org.db.session.add(org.Subject(
                name="__sms_result_subject__",
                standard=self.standard,
                division=self.division,
                exam_type=self.exam,
                max_marks=50,
                department=self.dept,
                teacher_username=self.username,
                academic_year=self.year,
                is_active=True,
            ))
            org.db.session.add(org.Subject(
                name="__sms_result_subject_two__",
                standard=self.standard,
                division=self.division,
                exam_type=self.exam,
                max_marks=50,
                department=self.dept,
                teacher_username=self.username,
                academic_year=self.year,
                is_active=True,
            ))
            org.db.session.add(org.FirstTermMarks(
                roll_no="SMS01",
                name="Student One",
                standard=self.standard,
                division=self.division,
                subject="__sms_result_subject__",
                marks=40,
                department=self.dept,
                academic_year=self.year,
            ))
            org.db.session.add(org.FirstTermMarks(
                roll_no="SMS01",
                name="Student One",
                standard=self.standard,
                division=self.division,
                subject="__sms_result_subject_two__",
                marks=45,
                department=self.dept,
                academic_year=self.year,
            ))
            org.db.session.add(org.FirstTermMarks(
                roll_no="SMS02",
                name="Student Two",
                standard=self.standard,
                division=self.division,
                subject="__sms_result_subject__",
                marks=30,
                department=self.dept,
                academic_year=self.year,
            ))
            org.db.session.add(org.OrganizationUser(
                username=self.admin_username,
                password_hash="not-used",
                department=self.dept,
                role="admin",
                full_name="SMS Test Admin",
                is_active=True,
            ))
            org.db.session.commit()

    def tearDown(self):
        self._cleanup()

    def _cleanup(self):
        with org.app.app_context():
            org.db.session.execute(
                text("""
                    DELETE FROM first_term_marks
                    WHERE roll_no IN ('SMS01', 'SMS02')
                      AND standard = :standard AND division = :division
                      AND department = :department AND academic_year = :year
                      AND subject IN ('__sms_result_subject__', '__sms_result_subject_two__')
                """),
                {
                    "standard": self.standard, "division": self.division,
                    "department": self.dept, "year": self.year,
                },
            )
            org.db.session.execute(
                text("""
                    DELETE FROM ghatak_marks
                    WHERE roll_no IN ('SMS01', 'SMS02')
                      AND standard = :standard AND division = :division
                      AND department = :department AND academic_year = :year
                      AND subject IN ('__sms_result_ghatak_subject__', 'मराठी')
                """),
                {
                    "standard": self.standard, "division": self.division,
                    "department": self.dept, "year": self.year,
                },
            )
            org.db.session.execute(
                text("""
                    DELETE FROM subjects
                    WHERE (
                        name IN (
                            '__sms_result_subject__', '__sms_result_subject_two__',
                            '__sms_result_ghatak_subject__'
                        )
                        OR teacher_username = :username
                    )
                      AND standard = :standard AND division = :division
                      AND department = :department AND academic_year = :year
                """),
                {
                    "standard": self.standard, "division": self.division,
                    "department": self.dept, "year": self.year,
                    "username": self.username,
                },
            )
            org.db.session.execute(
                text("""
                    DELETE FROM subjects
                    WHERE name = '__sms_other_department_subject__'
                      AND standard = :standard AND division = :division
                      AND department = 'OTHER' AND academic_year = :year
                """),
                {"standard": self.standard, "division": self.division, "year": self.year},
            )
            org.db.session.execute(
                text("""
                    DELETE FROM student_result_sms_settings
                    WHERE class_name = :class_name AND department = :department
                      AND academic_year = :year
                """),
                {"class_name": self.class_name, "department": self.dept, "year": self.year},
            )
            org.db.session.execute(
                text("DELETE FROM student_data WHERE teacher_username = :username"),
                {"username": self.username},
            )
            org.db.session.execute(
                text("DELETE FROM teacher_logins WHERE username = :username"),
                {"username": self.username},
            )
            org.db.session.execute(
                text("DELETE FROM organization_users WHERE username = :username"),
                {"username": self.admin_username},
            )
            org.db.session.commit()

    def _teacher_session(self):
        with self.client.session_transaction() as session:
            session["teacher_logged_in"] = True
            session["teacher_username"] = self.username
            session["teacher_class"] = self.class_name
            session["teacher_department"] = self.dept
            session["logged_in_department"] = self.dept
            session["user_department"] = self.dept
            session.pop("hello_ssm_admin_authenticated", None)
            session.pop("hello_ssm_admin_username", None)

    def _admin_session(self):
        with self.client.session_transaction() as session:
            session.clear()
            session["logged_in_department"] = self.dept
            session["hello_ssm_admin_authenticated"] = True
            session["hello_ssm_admin_username"] = self.admin_username

    def test_exam_types_are_scoped_and_missing_mobile_is_reported(self):
        with org.app.app_context():
            org.db.session.add(org.Subject(
                name="__sms_other_department_subject__",
                standard=self.standard,
                division=self.division,
                exam_type="__other_department_exam_type__",
                max_marks=50,
                department="OTHER",
                teacher_username=self.username,
                academic_year=self.year,
                is_active=True,
            ))
            org.db.session.commit()
        self._teacher_session()
        exams = self.client.get("/api/student-result-sms/exams")
        self.assertEqual(exams.status_code, 200)
        exam_list = exams.get_json()["exams"]
        self.assertIn(self.exam, exam_list)
        self.assertIn("घटक चाचणी 4", exam_list)
        self.assertIn("अकारिक व संकलित - द्वितीय सत्र", exam_list)
        self.assertNotIn("__other_department_exam_type__", exam_list)

        with patch(
            "education_teacher_schedule.send_bulk_smsplans_sms",
            return_value={"ok": True},
        ) as sender:
            response = self.client.post(
                "/api/student-result-sms/send",
                json={"exam_type": self.exam, "roll_numbers": ["SMS01", "SMS02"]},
            )
        self.assertEqual(response.status_code, 200)
        result = response.get_json()["result"]
        self.assertEqual(result["sent"], 1)
        self.assertEqual(result["missing_mobile"], 1)
        self.assertEqual(result["failed"], 0)
        sender.assert_called_once()
        self.assertIn("40/50", sender.call_args.args[1])
        self.assertIn("Dear Parents,\nName - One Student", sender.call_args.args[1])
        self.assertIn(f"Exam {self.exam} year {self.year}", sender.call_args.args[1])
        self.assertIn("Subjects - __sms_result_subject__ - 40/50; __sms_result_subject_two__ - 45/50", sender.call_args.args[1])
        self.assertIn("Total Marks - 85/100", sender.call_args.args[1])
        self.assertIn("Percentage- 85%", sender.call_args.args[1])
        self.assertIn("Result- PASS - First Division", sender.call_args.args[1])
        self.assertTrue(sender.call_args.args[1].endswith("Thank you.\nSANSKRITI SAMVARDHAN MANDAL"))
        self.assertIn("__sms_result_subject__ - 40/50", sender.call_args.args[1])
        self.assertIn("__sms_result_subject_two__ - 45/50", sender.call_args.args[1])

    def test_scshs_first_term_uses_approved_template_for_one_passing_student(self):
        user = "__sms_scshs_first_term_teacher__"
        roll = "SMS-SCSHS-001"
        division = "SMS_TEST"
        class_name = f"5th {division}"
        subject_marks = [
            ("मराठी", 85),
            ("हिंदी", 97),
            ("इंग्रजी", 83),
            ("गणित", 77),
            ("विज्ञान", 91),
            ("सा. शास्त्र", 93),
            ("कला", 88),
            ("कार्यानुभव", 90),
            ("शा. शिक्षण", 95),
        ]
        try:
            with org.app.app_context():
                org.db.session.add(org.TeacherLogin(
                    teacher_id=user, username=user, name="SCSHS SMS Test",
                    class_assigned=class_name, password="not-used",
                    department="SCSHS", is_active=True,
                ))
                org.db.session.add(org.StudentData(
                    teacher_username=user, teacher_id=user,
                    class_name=class_name, standard="5th", division=division,
                    department="SCSHS", file_name="scshs_sms_test.json",
                    student_json_data=json.dumps([{
                        "roll_no": roll,
                        "name": "Joshi Martand shitalkumar",
                        "mobile": "9876543210",
                    }]),
                    total_students=1, is_active=True, academic_year=self.year,
                ))
                for subject_name, mark in subject_marks:
                    org.db.session.add(org.AkarikSankalitMarks(
                        roll_no=roll, name="Joshi Martand shitalkumar",
                        standard="5th", division=division, subject=subject_name,
                        term="first", akarik_total=0, sankalit_total1=mark,
                        department="SCSHS", academic_year=self.year,
                    ))
                org.db.session.commit()

            with self.client.session_transaction() as sess:
                sess.clear()
                sess["teacher_logged_in"] = True
                sess["teacher_username"] = user
                sess["teacher_class"] = class_name
                sess["teacher_department"] = "SCSHS"
                sess["logged_in_department"] = "SCSHS"
                sess["user_department"] = "SCSHS"

            with patch(
                "education_teacher_schedule.send_bulk_smsplans_sms",
                return_value={"ok": True},
            ) as sender:
                response = self.client.post(
                    "/api/student-result-sms/send",
                    json={
                        "exam_type": "अकारिक व संकलित - प्रथम सत्र",
                        "roll_numbers": [roll],
                    },
                )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()["result"]["sent"], 1)
            self.assertEqual(response.get_json()["result"]["template_mismatch"], 0)
            sender.assert_called_once()
            self.assertEqual(
                sender.call_args.args[1],
                "Dear Parents, Name - shitalkumar Joshi Martand First Term Exam Result "
                "Marathi - 85 Hindi - 97 English - 83 Math - 77 Science - 91 "
                "So.Sci. - 93 Art- 88 WE- 90 PE- 95 Total - 799/900 "
                "Percentage- 88.78% Result- PASS - First Division "
                "Thank you. Shri Chhatrapati Shivaji High School Sharadanagar Sagroli",
            )
        finally:
            with org.app.app_context():
                org.db.session.execute(
                    text("""
                        DELETE FROM akarik_sankalit_marks
                        WHERE roll_no = :roll AND standard = '5th'
                          AND division = :division AND department = 'SCSHS'
                          AND academic_year = :year
                          AND term = 'first'
                    """),
                    {"roll": roll, "year": self.year, "division": division},
                )
                org.db.session.execute(
                    text("DELETE FROM student_data WHERE teacher_username = :user"),
                    {"user": user},
                )
                org.db.session.execute(
                    text("DELETE FROM teacher_logins WHERE username = :user"),
                    {"user": user},
                )
                org.db.session.commit()

    def test_scshs_5th_combines_parisar_1_and_2_into_so_sci_matching_mark_memo(self):
        user = "__sms_result_scshs_5th_parisar__"
        division = "Z8"
        class_name = f"5th {division}"
        roll = "SMS5P1"
        try:
            with org.app.app_context():
                org.db.session.add(org.TeacherLogin(
                    teacher_id=user,
                    username=user,
                    name="SCSHS 5th Parisar Test",
                    class_assigned=class_name,
                    password="not-used",
                    department="SCSHS",
                    is_active=True,
                ))
                org.db.session.add(org.StudentData(
                    teacher_username=user,
                    teacher_id=user,
                    class_name=class_name,
                    standard="5th",
                    division=division,
                    department="SCSHS",
                    file_name="scshs_5th_parisar_test.json",
                    student_json_data=json.dumps([
                        {
                            "roll_no": roll,
                            "name": "Aryan Bhagwan Gudappe",
                            "mobile_number": "9876543210",
                        },
                    ]),
                    total_students=1,
                    is_active=True,
                    academic_year=self.year,
                ))
                for name, max_marks, mark in (
                    ("मराठी", 100, 89),
                    ("हिंदी", 100, 92),
                    ("इंग्लिश", 100, 97),
                    ("गणित", 100, 92),
                    ("कला", 100, 92),
                    ("कार्यानुभव", 100, 93),
                    ("शारीरिक शिक्षण", 100, 96),
                    ("परिसर अभ्यास १", 60, 56),
                    ("परिसर अभ्यास २", 40, 30),
                ):
                    org.db.session.add(org.Subject(
                        name=name, standard="5th", division=division,
                        exam_type="अकारिक व संकलित - प्रथम सत्र",
                        max_marks=max_marks, department="SCSHS",
                        teacher_username=user, academic_year=self.year,
                        is_active=True,
                    ))
                    org.db.session.add(org.AkarikSankalitMarks(
                        roll_no=roll, name="Aryan Bhagwan Gudappe",
                        standard="5th", division=division, subject=name,
                        term="first", akarik_total=0, sankalit_total1=mark,
                        department="SCSHS", academic_year=self.year,
                    ))
                org.db.session.commit()

            with self.client.session_transaction() as sess:
                sess.clear()
                sess["teacher_logged_in"] = True
                sess["teacher_username"] = user
                sess["teacher_class"] = class_name
                sess["teacher_department"] = "SCSHS"
                sess["logged_in_department"] = "SCSHS"
                sess["user_department"] = "SCSHS"

            with patch(
                "education_teacher_schedule.send_bulk_smsplans_sms",
                return_value={"ok": True},
            ) as sender:
                response = self.client.post(
                    "/api/student-result-sms/send",
                    json={
                        "exam_type": "अकारिक व संकलित - प्रथम सत्र",
                        "roll_numbers": [roll],
                    },
                )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()["result"]["sent"], 1)
            self.assertEqual(response.get_json()["result"]["template_mismatch"], 0)
            sender.assert_called_once()
            self.assertEqual(
                sender.call_args.args[1],
                "Dear Parents, Name - Gudappe Aryan Bhagwan First Term Exam Result "
                "Marathi - 89 Hindi - 92 English - 97 Math - 92 Science - NA "
                "So.Sci. - 86 Art- 92 WE- 93 PE- 96 Total - 737/800 "
                "Percentage- 92.12% Result- PASS - First Division "
                "Thank you. Shri Chhatrapati Shivaji High School Sharadanagar Sagroli",
            )
        finally:
            with org.app.app_context():
                org.db.session.execute(
                    text("""
                        DELETE FROM akarik_sankalit_marks
                        WHERE roll_no = :roll AND standard = '5th'
                          AND division = :division AND department = 'SCSHS'
                          AND academic_year = :year AND term = 'first'
                    """),
                    {"roll": roll, "year": self.year, "division": division},
                )
                org.db.session.execute(
                    text("DELETE FROM subjects WHERE teacher_username = :user"),
                    {"user": user},
                )
                org.db.session.execute(
                    text("DELETE FROM student_data WHERE teacher_username = :user"),
                    {"user": user},
                )
                org.db.session.execute(
                    text("DELETE FROM teacher_logins WHERE username = :user"),
                    {"user": user},
                )
                org.db.session.commit()

    def test_scshs_9th_combines_split_subjects_and_matches_padded_roll_without_mixup(self):
        user = "__sms_result_scshs_9th_split__"
        division = "Z9"
        class_name = f"9th {division}"
        try:
            with org.app.app_context():
                org.db.session.add(org.TeacherLogin(
                    teacher_id=user, username=user, name="SCSHS 9th Test",
                    class_assigned=class_name, password="not-used",
                    department="SCSHS", is_active=True,
                ))
                org.db.session.add(org.StudentData(
                    teacher_username=user, teacher_id=user,
                    class_name=class_name, standard="9th", division=division,
                    department="SCSHS", file_name="scshs_9th_split.json",
                    student_json_data=json.dumps([
                        {"roll_no": "1", "name": "Patil Aarav", "mobile_number": "9876543211"},
                        {"roll_no": "2", "name": "Deshmukh Riya", "mobile_number": "9876543212"},
                    ]),
                    total_students=2, is_active=True, academic_year=self.year,
                ))
                subjects = [
                    ("मराठी", 100), ("हिंदी", 100), ("इंग्रजी", 100),
                    ("गणित भाग १", 50), ("गणित भाग २", 50),
                    ("विज्ञान भाग १", 50), ("विज्ञान भाग २", 50),
                    ("इतिहास", 50), ("भूगोल", 50),
                ]
                for subj_name, max_m in subjects:
                    org.db.session.add(org.Subject(
                        name=subj_name, standard="9th", division=division,
                        exam_type="प्रथम सत्र", max_marks=max_m,
                        department="SCSHS", teacher_username="",
                        academic_year=self.year, is_active=True,
                    ))
                student_marks = {
                    "001": {
                        "मराठी": 80, "हिंदी": 81, "इंग्रजी": 82,
                        "गणित भाग १": 40, "गणित भाग २": 45,
                        "विज्ञान भाग १": 38, "विज्ञान भाग २": 42,
                        "इतिहास": 44, "भूगोल": 46,
                    },
                    "002": {
                        "मराठी": 70, "हिंदी": 71, "इंग्रजी": 72,
                        "गणित भाग १": 30, "गणित भाग २": 35,
                        "विज्ञान भाग १": 28, "विज्ञान भाग २": 32,
                        "इतिहास": 34, "भूगोल": 36,
                    },
                }
                for padded_roll, smap in student_marks.items():
                    for subj_name, val in smap.items():
                        org.db.session.add(org.FirstTermMarks(
                            roll_no=padded_roll, name=f"Student {padded_roll}",
                            standard="9th", division=division, subject=subj_name,
                            marks=val, department="SCSHS", academic_year=self.year,
                        ))
                org.db.session.commit()

            with self.client.session_transaction() as sess:
                sess.clear()
                sess["teacher_logged_in"] = True
                sess["teacher_username"] = user
                sess["teacher_class"] = class_name
                sess["teacher_department"] = "SCSHS"
                sess["logged_in_department"] = "SCSHS"
                sess["user_department"] = "SCSHS"

            with patch(
                "education_teacher_schedule.send_bulk_smsplans_sms",
                return_value={"ok": True},
            ) as sender:
                response = self.client.post(
                    "/api/student-result-sms/send",
                    json={"exam_type": "प्रथम सत्र", "roll_numbers": ["1", "2"]},
                )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()["result"]["sent"], 2)
            self.assertEqual(sender.call_count, 2)
            sent_by_mobile = {call.args[0]: call.args[1] for call in sender.call_args_list}
            self.assertEqual(
                sent_by_mobile["919876543211"],
                "Dear Parents, Name - Aarav Patil First Term Exam Result "
                "Marathi - 80 Hindi - 81 English - 82 Math - 85 Science - 80 "
                "So.Sci. - 90 Art- NA WE- NA PE- NA Total - 498/600 "
                "Percentage- 83% Result- PASS - First Division "
                "Thank you. Shri Chhatrapati Shivaji High School Sharadanagar Sagroli",
            )
            self.assertEqual(
                sent_by_mobile["919876543212"],
                "Dear Parents, Name - Riya Deshmukh First Term Exam Result "
                "Marathi - 70 Hindi - 71 English - 72 Math - 65 Science - 60 "
                "So.Sci. - 70 Art- NA WE- NA PE- NA Total - 408/600 "
                "Percentage- 68% Result- PASS - First Division "
                "Thank you. Shri Chhatrapati Shivaji High School Sharadanagar Sagroli",
            )
        finally:
            with org.app.app_context():
                org.db.session.execute(
                    text("""
                        DELETE FROM first_term_marks
                        WHERE standard = '9th' AND division = :division
                          AND department = 'SCSHS' AND academic_year = :year
                    """),
                    {"year": self.year, "division": division},
                )
                org.db.session.execute(
                    text("""
                        DELETE FROM subjects
                        WHERE standard = '9th' AND division = :division
                          AND department = 'SCSHS' AND academic_year = :year
                    """),
                    {"year": self.year, "division": division},
                )
                org.db.session.execute(
                    text("DELETE FROM student_data WHERE teacher_username = :user"),
                    {"user": user},
                )
                org.db.session.execute(
                    text("DELETE FROM teacher_logins WHERE username = :user"),
                    {"user": user},
                )
                org.db.session.commit()

    def test_scshs_10th_matches_two_digit_roll_and_sends_fail_result_via_168230(self):
        user = "__sms_result_scshs_10th_fail__"
        division = "Z10"
        class_name = f"10th {division}"
        try:
            with org.app.app_context():
                org.db.session.add(org.TeacherLogin(
                    teacher_id=user, username=user, name="SCSHS 10th Test",
                    class_assigned=class_name, password="not-used",
                    department="SCSHS", is_active=True,
                ))
                org.db.session.add(org.StudentData(
                    teacher_username=user, teacher_id=user,
                    class_name=class_name, standard="10th", division=division,
                    department="SCSHS", file_name="scshs_10th_fail.json",
                    student_json_data=json.dumps([
                        {"roll_no": "1", "name": "Ambe Shivshankar", "mobile_number": "9923612554"},
                    ]),
                    total_students=1, is_active=True, academic_year=self.year,
                ))
                for subj_name, max_m, val in (
                    ("मराठी", 100, 8), ("हिंदी", 100, 8), ("इंग्लिश", 100, 16),
                    ("गणित भाग १", 50, 11), ("गणित भाग २", 50, 11),
                    ("विज्ञान भाग १", 50, 13), ("विज्ञान भाग २", 50, 13),
                    ("इतिहास", 50, 19), ("भूगोल", 50, 22),
                ):
                    org.db.session.add(org.Subject(
                        name=subj_name, standard="10th", division=division,
                        exam_type="प्रथम सत्र", max_marks=max_m,
                        department="SCSHS", teacher_username="",
                        academic_year=self.year, is_active=True,
                    ))
                    org.db.session.add(org.FirstTermMarks(
                        roll_no="01", name="Ambe Shivshankar",
                        standard="10th", division=division, subject=subj_name,
                        marks=val, department="SCSHS", academic_year=self.year,
                    ))
                org.db.session.commit()

            with self.client.session_transaction() as sess:
                sess.clear()
                sess["teacher_logged_in"] = True
                sess["teacher_username"] = user
                sess["teacher_class"] = class_name
                sess["teacher_department"] = "SCSHS"
                sess["logged_in_department"] = "SCSHS"
                sess["user_department"] = "SCSHS"

            with patch(
                "education_teacher_schedule.send_bulk_smsplans_sms",
                return_value={"ok": True},
            ) as sender:
                response = self.client.post(
                    "/api/student-result-sms/send",
                    json={"exam_type": "प्रथम सत्र", "roll_numbers": ["1"]},
                )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()["result"]["sent"], 1)
            sender.assert_called_once()
            self.assertEqual(
                sender.call_args.args[1],
                "Dear Parents, Name - Shivshankar Ambe First Term Exam Result "
                "Marathi - 8 Hindi - 8 English - 16 Math - 22 Science - 26 "
                "So.Sci. - 41 Art- NA WE- NA PE- NA Total - 121/600 "
                "Percentage- 20.17% Result- FAIL "
                "Thank you. Shri Chhatrapati Shivaji High School Sharadanagar Sagroli",
            )
        finally:
            with org.app.app_context():
                org.db.session.execute(
                    text("""
                        DELETE FROM first_term_marks
                        WHERE standard = '10th' AND division = :division
                          AND department = 'SCSHS' AND academic_year = :year
                    """),
                    {"year": self.year, "division": division},
                )
                org.db.session.execute(
                    text("""
                        DELETE FROM subjects
                        WHERE standard = '10th' AND division = :division
                          AND department = 'SCSHS' AND academic_year = :year
                    """),
                    {"year": self.year, "division": division},
                )
                org.db.session.execute(
                    text("DELETE FROM student_data WHERE teacher_username = :user"),
                    {"user": user},
                )
                org.db.session.execute(
                    text("DELETE FROM teacher_logins WHERE username = :user"),
                    {"user": user},
                )
                org.db.session.commit()

    def test_scshs_10th_sanskrit_and_joint_hindi_uses_approved_template_128127(self):
        user = "__sms_result_scshs_10th_sanskrit__"
        division = "Z11"
        class_name = f"10th {division}"
        try:
            with org.app.app_context():
                org.db.session.add(org.TeacherLogin(
                    teacher_id=user, username=user, name="SCSHS 10th Sanskrit Test",
                    class_assigned=class_name, password="not-used",
                    department="SCSHS", is_active=True,
                ))
                org.db.session.add(org.StudentData(
                    teacher_username=user, teacher_id=user,
                    class_name=class_name, standard="10th", division=division,
                    department="SCSHS", file_name="scshs_10th_sanskrit.json",
                    student_json_data=json.dumps([
                        {"roll_no": "1", "name": "Kulkarni Om", "mobile_number": "9876543221"},
                        {"roll_no": "2", "name": "Jadhav Sara", "mobile_number": "9876543222"},
                    ]),
                    total_students=2, is_active=True, academic_year=self.year,
                ))
                for subj_name, max_m in (
                    ("मराठी", 100), ("हिंदी", 50), ("संस्कृत", 50), ("पूर्ण हिंदी", 100),
                    ("इंग्लिश", 100),
                    ("गणित भाग १", 50), ("गणित भाग २", 50),
                    ("विज्ञान भाग १", 50), ("विज्ञान भाग २", 50),
                    ("इतिहास", 50), ("भूगोल", 50),
                ):
                    org.db.session.add(org.Subject(
                        name=subj_name, standard="10th", division=division,
                        exam_type="प्रथम सत्र", max_marks=max_m,
                        department="SCSHS", teacher_username="",
                        academic_year=self.year, is_active=True,
                    ))
                marks_rows = {
                    "01": {
                        "मराठी": 85, "हिंदी": 40, "संस्कृत": 45, "इंग्लिश": 80,
                        "गणित भाग १": 42, "गणित भाग २": 43,
                        "विज्ञान भाग १": 40, "विज्ञान भाग २": 44,
                        "इतिहास": 41, "भूगोल": 42,
                    },
                    "02": {
                        "मराठी": 75, "पूर्ण हिंदी": 78, "इंग्लिश": 74,
                        "गणित भाग १": 35, "गणित भाग २": 37,
                        "विज्ञान भाग १": 36, "विज्ञान भाग २": 38,
                        "इतिहास": 39, "भूगोल": 40,
                    },
                }
                for roll_key, smap in marks_rows.items():
                    for subj_name, val in smap.items():
                        org.db.session.add(org.FirstTermMarks(
                            roll_no=roll_key, name=f"Student {roll_key}",
                            standard="10th", division=division, subject=subj_name,
                            marks=val, department="SCSHS", academic_year=self.year,
                        ))
                org.db.session.commit()

            with self.client.session_transaction() as sess:
                sess.clear()
                sess["teacher_logged_in"] = True
                sess["teacher_username"] = user
                sess["teacher_class"] = class_name
                sess["teacher_department"] = "SCSHS"
                sess["logged_in_department"] = "SCSHS"
                sess["user_department"] = "SCSHS"

            with patch(
                "education_teacher_schedule.send_bulk_smsplans_sms",
                return_value={"ok": True},
            ) as sender:
                response = self.client.post(
                    "/api/student-result-sms/send",
                    json={"exam_type": "प्रथम सत्र", "roll_numbers": ["1", "2"]},
                )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()["result"]["sent"], 2)
            sent_by_mobile = {call.args[0]: call.args[1] for call in sender.call_args_list}
            self.assertEqual(
                sent_by_mobile["919876543221"],
                "Dear Parents, Name - Om Kulkarni First Term Exam Result "
                "Marathi - 85 Hindi/Sanskrtu- 85 English - 80 Math- 85 "
                "Science- 84 So.Sci. - 83 Total- 502/600 Percentage - 83.67% "
                "Result - PASS - First Division Thank you. SCSHSS",
            )
            self.assertEqual(
                sent_by_mobile["919876543222"],
                "Dear Parents, Name - Sara Jadhav First Term Exam Result "
                "Marathi - 75 Hindi/Sanskrtu- 78 English - 74 Math- 72 "
                "Science- 74 So.Sci. - 79 Total- 452/600 Percentage - 75.33% "
                "Result - PASS - First Division Thank you. SCSHSS",
            )
        finally:
            with org.app.app_context():
                org.db.session.execute(
                    text("""
                        DELETE FROM first_term_marks
                        WHERE standard = '10th' AND division = :division
                          AND department = 'SCSHS' AND academic_year = :year
                    """),
                    {"year": self.year, "division": division},
                )
                org.db.session.execute(
                    text("""
                        DELETE FROM subjects
                        WHERE standard = '10th' AND division = :division
                          AND department = 'SCSHS' AND academic_year = :year
                    """),
                    {"year": self.year, "division": division},
                )
                org.db.session.execute(
                    text("DELETE FROM student_data WHERE teacher_username = :user"),
                    {"user": user},
                )
                org.db.session.execute(
                    text("DELETE FROM teacher_logins WHERE username = :user"),
                    {"user": user},
                )
                org.db.session.commit()

    def test_scshs_8th_c_uses_approved_template_200572(self):
        user = "__sms_result_scshs_8th_c__"
        division = "C"
        # Unused year: cleanup can never touch real 8th C development data.
        self.year = "2029-30"
        class_name = f"8th {division}"
        try:
            with org.app.app_context():
                org.db.session.add(org.TeacherLogin(
                    teacher_id=user, username=user, name="SCSHS 8th Sanskrit Test",
                    class_assigned=class_name, password="not-used",
                    department="SCSHS", is_active=True,
                ))
                org.db.session.add(org.StudentData(
                    teacher_username=user, teacher_id=user,
                    class_name=class_name, standard="8th", division=division,
                    department="SCSHS", file_name="scshs_8th_sanskrit.json",
                    student_json_data=json.dumps([
                        {"roll_no": "1", "name": "Kulkarni Om", "mobile_number": "9876543221"},
                        {"roll_no": "2", "name": "Jadhav Sara", "mobile_number": "9876543222"},
                    ]),
                    total_students=2, is_active=True, academic_year=self.year,
                ))
                marks = {
                    "मराठी": 85, "हिंदी": 40, "संस्कृत": 45, "इंग्लिश": 80, "गणित": 85,
                    "विज्ञान": 84, "इतिहास": 50, "भूगोल": 33, "कला": 90,
                    "कार्यानुभव": 91, "शारीरिक शिक्षण": 92,
                }
                for subj_name, val in marks.items():
                    max_m = {"हिंदी": 50, "संस्कृत": 50, "इतिहास": 60, "भूगोल": 40}.get(subj_name, 100)
                    org.db.session.add(org.Subject(
                        name=subj_name, standard="8th", division=division,
                        exam_type="अकारिक व संकलित - प्रथम सत्र", max_marks=max_m,
                        department="SCSHS", teacher_username="",
                        academic_year=self.year, is_active=True,
                    ))
                    org.db.session.add(org.AkarikSankalitMarks(
                        roll_no="1", name="Kulkarni Om", standard="8th", division=division,
                        subject=subj_name, term="first", sankalit_total2=val,
                        department="SCSHS", academic_year=self.year,
                    ))
                org.db.session.add(org.Subject(
                    name="पूर्ण हिंदी", standard="8th", division=division,
                    exam_type="अकारिक व संकलित - प्रथम सत्र", max_marks=100,
                    department="SCSHS", teacher_username="",
                    academic_year=self.year, is_active=True,
                ))
                org.db.session.commit()

            with self.client.session_transaction() as sess:
                sess.clear()
                sess["report_year"] = self.year
                sess["teacher_logged_in"] = True
                sess["teacher_username"] = user
                sess["teacher_class"] = class_name
                sess["teacher_department"] = "SCSHS"
                sess["logged_in_department"] = "SCSHS"
                sess["user_department"] = "SCSHS"

            with patch(
                "education_teacher_schedule.send_bulk_smsplans_sms",
                return_value={"ok": True},
            ) as sender:
                response = self.client.post(
                    "/api/student-result-sms/send",
                    json={"exam_type": "अकारिक व संकलित - प्रथम सत्र", "roll_numbers": ["1"]},
                )

            self.assertEqual(response.get_json()["result"]["sent"], 1)
            self.assertEqual(
                sender.call_args.args[1],
                "Dear Parents,\nName - Om Kulkarni\nFirst Term Exam Result\n"
                "Marathi - 85\nHindi/Sanskrit - 85\nEnglish - 80\nMath - 85\n"
                "Science - 84\nSo.Sci. - 83\nArt- 90\nWE- 91\nPE- 92\n"
                "Total - 775/900\nPercentage- 86.11%\n"
                "Result - PASS - First Division\nSanskriti Samvardhan Mandal",
            )
        finally:
            with org.app.app_context():
                org.db.session.execute(
                    text("""
                        DELETE FROM akarik_sankalit_marks
                        WHERE standard = '8th' AND division = :division
                          AND department = 'SCSHS' AND academic_year = :year
                    """),
                    {"year": self.year, "division": division},
                )
                org.db.session.execute(
                    text("""
                        DELETE FROM subjects
                        WHERE standard = '8th' AND division = :division
                          AND department = 'SCSHS' AND academic_year = :year
                    """),
                    {"year": self.year, "division": division},
                )
                org.db.session.execute(
                    text("DELETE FROM student_data WHERE teacher_username = :user"),
                    {"user": user},
                )
                org.db.session.execute(
                    text("DELETE FROM teacher_logins WHERE username = :user"),
                    {"user": user},
                )
                org.db.session.commit()

    def test_scshs_10th_vocational_v1_uses_approved_template_128128(self):
        user = "__sms_result_scshs_10th_voc__"
        division = "Z12"
        class_name = f"10th {division}"
        try:
            with org.app.app_context():
                org.db.session.add(org.TeacherLogin(
                    teacher_id=user, username=user, name="SCSHS 10th Voc Test",
                    class_assigned=class_name, password="not-used",
                    department="SCSHS", is_active=True,
                ))
                org.db.session.add(org.StudentData(
                    teacher_username=user, teacher_id=user,
                    class_name=class_name, standard="10th", division=division,
                    department="SCSHS", file_name="scshs_10th_voc.json",
                    student_json_data=json.dumps([
                        {"roll_no": "1", "name": "Shinde Rohan", "mobile_number": "9876543231"},
                    ]),
                    total_students=1, is_active=True, academic_year=self.year,
                ))
                for subj_name, max_m, val in (
                    ("मराठी", 100, 76), ("हिंदी", 100, 78), ("इंग्लिश", 100, 72),
                    ("गणित भाग १", 50, 36), ("गणित भाग २", 50, 38),
                    ("विज्ञान भाग १", 50, 34), ("विज्ञान भाग २", 50, 36),
                    ("V 1 (मल्टीस्किल टेक्नीशियन ) लेखी", 30, 24),
                    ("V 1 (मल्टीस्किल टेक्नीशियन ) प्रत्याक्षिक", 70, 62),
                ):
                    org.db.session.add(org.Subject(
                        name=subj_name, standard="10th", division=division,
                        exam_type="प्रथम सत्र", max_marks=max_m,
                        department="SCSHS", teacher_username="",
                        academic_year=self.year, is_active=True,
                    ))
                    org.db.session.add(org.FirstTermMarks(
                        roll_no="01", name="Shinde Rohan",
                        standard="10th", division=division, subject=subj_name,
                        marks=val, department="SCSHS", academic_year=self.year,
                    ))
                org.db.session.commit()

            with self.client.session_transaction() as sess:
                sess.clear()
                sess["teacher_logged_in"] = True
                sess["teacher_username"] = user
                sess["teacher_class"] = class_name
                sess["teacher_department"] = "SCSHS"
                sess["logged_in_department"] = "SCSHS"
                sess["user_department"] = "SCSHS"

            with patch(
                "education_teacher_schedule.send_bulk_smsplans_sms",
                return_value={"ok": True},
            ) as sender:
                response = self.client.post(
                    "/api/student-result-sms/send",
                    json={"exam_type": "प्रथम सत्र", "roll_numbers": ["1"]},
                )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()["result"]["sent"], 1)
            sender.assert_called_once()
            self.assertEqual(
                sender.call_args.args[1],
                "Dear Parents, Name - Rohan Shinde First Term Exam Result "
                "Marathi - 76 Hindi- 78 English - 72 Math- 74 Science- 70 "
                "Tech 86 Total- 456/600 Percentage - 76% "
                "Result - PASS - First Division Thank you SCSHSS",
            )
        finally:
            with org.app.app_context():
                org.db.session.execute(
                    text("""
                        DELETE FROM first_term_marks
                        WHERE standard = '10th' AND division = :division
                          AND department = 'SCSHS' AND academic_year = :year
                    """),
                    {"year": self.year, "division": division},
                )
                org.db.session.execute(
                    text("""
                        DELETE FROM subjects
                        WHERE standard = '10th' AND division = :division
                          AND department = 'SCSHS' AND academic_year = :year
                    """),
                    {"year": self.year, "division": division},
                )
                org.db.session.execute(
                    text("DELETE FROM student_data WHERE teacher_username = :user"),
                    {"user": user},
                )
                org.db.session.execute(
                    text("DELETE FROM teacher_logins WHERE username = :user"),
                    {"user": user},
                )
                org.db.session.commit()

    def test_scssv_science_template_186181_exact_text_and_guards(self):
        marks = {
            "English": "40", "Physics": "41", "Chemestry": "42",
            "Mathematics": "43", "Biology": "44", "General knowladge": "45",
        }
        subjects = [SimpleNamespace(name=name) for name in marks]
        args = (subjects, marks, 255, 300, 85.0, "PASS - First Division")
        self.assertEqual(
            org._scssv_science_sms_message("Demo Student", *args),
            "Dear Parents,\nName - Demo Student\nExam Result\nEnglish- 40\n"
            "Physics - 41\nChemistry - 42\nMaths - 43\nBiology - 44\nGK - 45\n"
            "Total Marks - 255/300\nPercentage- 85%\nResult- PASS - First Division\n"
            "Thank you.\nSainiki Vidyalay Sagroli\nSSMSAG",
        )
        self.assertIsNone(org._scssv_science_sms_message("A" * 41, *args))
        self.assertIsNone(org._scssv_science_sms_message(
            "Demo Student", subjects[:5], marks, 210, 250, 84.0, "PASS - First Division",
        ))
        self.assertIsNone(org._scssv_science_sms_message(
            "Demo Student", subjects, marks, 255, 300, 85.0, "INCOMPLETE",
        ))

    def test_scssv_11th_science_route_uses_each_students_own_marks(self):
        user, division = "__sms_result_scssv_science__", "SCIENCE"
        year = self.year
        names = ("English", "Physics", "Chemestry", "Mathematics", "Biology", "General Knowladge")
        rolls = {"901": 40, "902": 30}
        marks_filter = (
            "DELETE FROM first_term_marks WHERE department='SCSSV' AND standard='11th' "
            "AND division='SCIENCE' AND academic_year=:year AND roll_no IN ('901','902')"
        )
        with org.app.app_context():
            if org.Subject.query.filter_by(
                department="SCSSV", standard="11th", division=division, academic_year=year,
            ).count():
                self.skipTest("development data already has these subjects")
        try:
            with org.app.app_context():
                org.db.session.add(org.TeacherLogin(
                    teacher_id=user, username=user, name="SCSSV SMS Test",
                    class_assigned="11th SCIENCE", password="not-used",
                    department="SCSSV", is_active=True,
                ))
                org.db.session.add(org.StudentData(
                    teacher_username=user, teacher_id=user, class_name="11th SCIENCE",
                    standard="11th", division=division, department="SCSSV",
                    file_name="scssv_sms.json", total_students=2, is_active=True,
                    academic_year=year,
                    student_json_data=json.dumps([
                        {"roll_no": roll, "name": f"Demo {roll}", "mobile": f"9876543{roll}"}
                        for roll in rolls
                    ]),
                ))
                for name in names:
                    org.db.session.add(org.Subject(
                        name=name, standard="11th", division=division, exam_type="प्रथम सत्र",
                        max_marks=50, department="SCSSV", teacher_username="",
                        academic_year=year, is_active=True,
                    ))
                    for roll, mark in rolls.items():
                        org.db.session.add(org.FirstTermMarks(
                            roll_no=roll, name=f"Demo {roll}", standard="11th",
                            division=division, subject=name, marks=mark,
                            department="SCSSV", academic_year=year,
                        ))
                org.db.session.commit()
            with self.client.session_transaction() as sess:
                sess.clear()
                sess.update({
                    "teacher_logged_in": True, "teacher_username": user,
                    "teacher_class": "11th SCIENCE", "teacher_department": "SCSSV",
                    "logged_in_department": "SCSSV", "user_department": "SCSSV",
                })
            with patch(
                "education_teacher_schedule.send_bulk_smsplans_sms", return_value={"ok": True},
            ) as sender:
                response = self.client.post(
                    "/api/student-result-sms/send",
                    json={"exam_type": "प्रथम सत्र", "roll_numbers": list(rolls)},
                )
            self.assertEqual(response.get_json()["result"]["sent"], 2)
            sent = {c.args[0]: c.args[1] for c in sender.call_args_list}
            for roll, mark in rolls.items():
                message = sent[f"919876543{roll}"]
                self.assertIn(f"Physics - {mark}\n", message)
                self.assertIn(f"Total Marks - {mark * 6}/300\n", message)
                self.assertTrue(message.endswith("Thank you.\nSainiki Vidyalay Sagroli\nSSMSAG"))
        finally:
            with org.app.app_context():
                org.db.session.execute(text(marks_filter), {"year": year})
                org.db.session.execute(text(
                    "DELETE FROM subjects WHERE department='SCSSV' AND standard='11th' "
                    "AND division='SCIENCE' AND academic_year=:year"), {"year": year})
                for table, column in (("student_data", "teacher_username"), ("teacher_logins", "username")):
                    org.db.session.execute(
                        text(f"DELETE FROM {table} WHERE {column} = :user"), {"user": user})
                org.db.session.commit()

    def test_scshs_approved_template_rejects_failures_unmapped_subjects_and_long_names(self):
        subjects = [SimpleNamespace(name="मराठी")]
        marks = {"मराठी": "85"}
        self.assertIsNone(org._scshs_first_term_sms_message(
            "Student One", subjects, marks, 85, 100, 85, "INCOMPLETE - some subject marks are missing",
        ))
        self.assertIsNone(org._scshs_first_term_sms_message(
            "Student One", [SimpleNamespace(name="संस्कृत")], marks,
            85, 100, 85, "PASS - First Division",
        ))
        self.assertIsNone(org._scshs_first_term_sms_message(
            "A" * 31, subjects, marks, 85, 100, 85, "PASS - First Division",
        ))

    def test_admin_can_disable_only_their_department_class(self):
        self._admin_session()
        response = self.client.get("/api/student-result-sms/admin/classes")
        self.assertEqual(response.status_code, 200)
        classes = response.get_json()["classes"]
        self.assertIn(self.class_name, [entry["class_name"] for entry in classes])

        saved = self.client.post(
            "/api/student-result-sms/admin/setting",
            json={"class_name": self.class_name, "enabled": False},
        )
        self.assertEqual(saved.status_code, 200)
        self.assertFalse(saved.get_json()["enabled"])

        self._teacher_session()
        exams = self.client.get("/api/student-result-sms/exams")
        self.assertFalse(exams.get_json()["enabled"])
        with patch("education_teacher_schedule.send_bulk_smsplans_sms") as sender:
            sent = self.client.post(
                "/api/student-result-sms/send",
                json={"exam_type": self.exam, "roll_numbers": ["SMS01"]},
            )
        self.assertEqual(sent.status_code, 403)
        sender.assert_not_called()

    def test_teacher_cannot_manage_sms_settings(self):
        self._teacher_session()
        response = self.client.get("/api/student-result-sms/admin/classes")
        self.assertEqual(response.status_code, 403)

    def test_generic_ghatak_subject_offers_saved_test_numbers(self):
        with org.app.app_context():
            org.db.session.add(org.Subject(
                name="मराठी",
                standard=self.standard,
                division=self.division,
                exam_type="घटक चाचणी",
                max_marks=50,
                department=self.dept,
                teacher_username=self.username,
                academic_year=self.year,
                is_active=True,
            ))
            org.db.session.add(org.GhatakMarks(
                roll_no="SMS01",
                name="Student One",
                standard=self.standard,
                division=self.division,
                test_no="चाचणी 1",
                subject="मराठी",
                marks=40,
                department=self.dept,
                academic_year=self.year,
            ))
            org.db.session.commit()

        self._teacher_session()
        exams = self.client.get("/api/student-result-sms/exams").get_json()["exams"]
        self.assertEqual(
            exams[:8],
            [
                "घटक चाचणी 1",
                "घटक चाचणी 2",
                "घटक चाचणी 3",
                "घटक चाचणी 4",
                "प्रथम सत्र",
                "द्वितीय सत्र",
                "अकारिक व संकलित - प्रथम सत्र",
                "अकारिक व संकलित - द्वितीय सत्र",
            ],
        )
        self.assertIn("घटक चाचणी 1", exams)
        self.assertIn("घटक चाचणी 2", exams)
        self.assertIn("घटक चाचणी 3", exams)
        self.assertIn("घटक चाचणी 4", exams)
        with patch(
            "education_teacher_schedule.send_bulk_smsplans_sms",
            return_value={"ok": True},
        ) as sender:
            response = self.client.post(
                "/api/student-result-sms/send",
                json={"exam_type": "घटक चाचणी 1", "roll_numbers": ["SMS01"]},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["result"]["sent"], 1)
        self.assertIn("Unit Test 1 Exam Result Marathi - 40", sender.call_args.args[1])
        self.assertIn("Total - 40/50", sender.call_args.args[1])
        self.assertTrue(
            sender.call_args.args[1].endswith(
                "Thank you. Shri Chhatrapati Shivaji High School Sharadanagar Sagroli"
            )
        )

    def test_teacher_student_list_renders_exam_dropdown_and_send_button(self):
        self._teacher_session()
        response = self.client.get("/school-reports/students")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('id="studentResultSmsExam"', html)
        self.assertIn('id="studentResultSmsSendBtn"', html)

    def test_primary_class_first_term_reads_first_term_marks_before_akarik(self):
        mes_user = "__sms_mes_6a_teacher__"
        try:
            with org.app.app_context():
                org.db.session.add(org.TeacherLogin(
                    teacher_id=mes_user,
                    username=mes_user,
                    name="MES 6A Teacher",
                    class_assigned="6th A",
                    password="not-used",
                    department="MES",
                    is_active=True,
                ))
                org.db.session.add(org.StudentData(
                    teacher_username=mes_user,
                    teacher_id=mes_user,
                    class_name="6th A",
                    standard="6th",
                    division="A",
                    department="MES",
                    file_name="mes_6a_sms_test.json",
                    student_json_data=json.dumps([
                        {"roll_no": "047", "name": "Martand Joshi", "mobile": "9923612554"},
                    ]),
                    total_students=1,
                    is_active=True,
                    academic_year=self.year,
                ))
                org.db.session.add(org.Subject(
                    name="__mes_6a_english__",
                    standard="6th",
                    division="A",
                    exam_type="प्रथम सत्र",
                    max_marks=100,
                    department="MES",
                    teacher_username="",
                    academic_year=self.year,
                    is_active=True,
                ))
                org.db.session.add(org.FirstTermMarks(
                    roll_no="047",
                    name="Martand Joshi",
                    standard="6th",
                    division="A",
                    subject="__mes_6a_english__",
                    marks=85,
                    department="MES",
                    academic_year=self.year,
                ))
                org.db.session.commit()

            with self.client.session_transaction() as sess:
                sess.clear()
                sess["teacher_logged_in"] = True
                sess["teacher_username"] = mes_user
                sess["teacher_class"] = "6th A"
                sess["teacher_department"] = "MES"
                sess["logged_in_department"] = "MES"
                sess["user_department"] = "MES"

            with patch(
                "education_teacher_schedule.send_bulk_smsplans_sms",
                return_value={"ok": True},
            ) as sender:
                res = self.client.post(
                    "/api/student-result-sms/send",
                    json={"exam_type": "प्रथम सत्र", "roll_numbers": ["047"]},
                )
            self.assertEqual(res.status_code, 200)
            result = res.get_json()["result"]
            self.assertEqual(result["sent"], 1)
            self.assertEqual(result["missing_marks"], 0)
            self.assertIn("__mes_6a_english__ - 85/100", sender.call_args.args[1])
        finally:
            with org.app.app_context():
                org.db.session.execute(
                    text("DELETE FROM first_term_marks WHERE department='MES' AND subject='__mes_6a_english__' AND academic_year=:y"),
                    {"y": self.year},
                )
                org.db.session.execute(
                    text("DELETE FROM subjects WHERE department='MES' AND name='__mes_6a_english__' AND academic_year=:y"),
                    {"y": self.year},
                )
                org.db.session.execute(
                    text("DELETE FROM student_data WHERE teacher_username=:u"),
                    {"u": mes_user},
                )
                org.db.session.execute(
                    text("DELETE FROM teacher_logins WHERE username=:u"),
                    {"u": mes_user},
                )
                org.db.session.commit()


if __name__ == "__main__":
    unittest.main()
