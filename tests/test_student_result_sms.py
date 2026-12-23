import json
import threading
import unittest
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
        self.exam = "प्रथम सत्र"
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
                      AND subject = '__sms_result_ghatak_subject__'
                """),
                {
                    "standard": self.standard, "division": self.division,
                    "department": self.dept, "year": self.year,
                },
            )
            org.db.session.execute(
                text("""
                    DELETE FROM subjects
                    WHERE name IN (
                        '__sms_result_subject__', '__sms_result_subject_two__',
                        '__sms_result_ghatak_subject__'
                    )
                      AND standard = :standard AND division = :division
                      AND department = :department AND academic_year = :year
                """),
                {
                    "standard": self.standard, "division": self.division,
                    "department": self.dept, "year": self.year,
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
                name="__sms_result_ghatak_subject__",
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
                subject="__sms_result_ghatak_subject__",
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
        self.assertIn("40/50", sender.call_args.args[1])
        self.assertIn("Subjects - __sms_result_ghatak_subject__ - 40/50", sender.call_args.args[1])
        self.assertTrue(sender.call_args.args[1].endswith("SANSKRITI SAMVARDHAN MANDAL"))

    def test_teacher_student_list_renders_exam_dropdown_and_send_button(self):
        self._teacher_session()
        response = self.client.get("/school-reports/students")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('id="studentResultSmsExam"', html)
        self.assertIn('id="studentResultSmsSendBtn"', html)


if __name__ == "__main__":
    unittest.main()
