import json
import threading
import unittest
from sqlalchemy import text

import organization_app as org


class HscVocationalSubjectIsolationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Wait for organization_app's background DDL thread to finish before running DB tests
        for th in threading.enumerate():
            if th is not threading.current_thread() and th.is_alive() and th.daemon:
                th.join(timeout=5.0)
        org.app.config["TESTING"] = True
        cls.client = org.app.test_client()

    def setUp(self):
        self.dept = "SCSHS"
        self.year = org.cur_report_year()
        self.test_std = "11th"
        self.test_div = "HSC_VOCATIONAL"
        self.mt_user = "__test_mt_voc__"
        self.et_user = "__test_et_voc__"
        self.normal_user = "__test_10a_user__"
        self._cleanup()

    def tearDown(self):
        self._cleanup()

    def _cleanup(self):
        with org.app.app_context():
            org.db.session.execute(
                text(
                    "DELETE FROM subjects WHERE teacher_username IN (:u1, :u2) "
                    "OR name LIKE '__test_subj_%'"
                ),
                {"u1": self.mt_user, "u2": self.et_user},
            )
            org.db.session.execute(
                text(
                    "DELETE FROM ghatak_marks WHERE subject LIKE '__test_subj_%'"
                )
            )
            org.db.session.execute(
                text(
                    "DELETE FROM first_term_marks WHERE subject LIKE '__test_subj_%'"
                )
            )
            org.db.session.execute(
                text(
                    "DELETE FROM student_data WHERE teacher_username IN (:u1, :u2)"
                ),
                {"u1": self.mt_user, "u2": self.et_user},
            )
            org.db.session.commit()

    def _login(self, username, teacher_class="11th HSC_VOCATIONAL", dept="SCSHS"):
        with self.client.session_transaction() as sess:
            sess["teacher_logged_in"] = True
            sess["teacher_username"] = username
            sess["teacher_class"] = teacher_class
            sess["teacher_department"] = dept
            sess["logged_in_department"] = dept
            sess["user_department"] = dept

    def test_two_hsc_vocational_teachers_have_independent_subjects(self):
        # MT teacher adds GFC + Mechanical Technology 1
        self._login(self.mt_user)
        r1 = self.client.post("/api/add-subject", json={
            "name": "__test_subj_GFC",
            "standard": "11th",
            "division": "HSC_VOCATIONAL",
            "exam_type": "घटक चाचणी 1",
            "max_marks": 25,
        })
        self.assertEqual(r1.status_code, 200, r1.get_data(as_text=True))
        r2 = self.client.post("/api/add-subject", json={
            "name": "__test_subj_MT1",
            "standard": "11th",
            "division": "HSC_VOCATIONAL",
            "exam_type": "घटक चाचणी 1",
            "max_marks": 50,
        })
        self.assertEqual(r2.status_code, 200, r2.get_data(as_text=True))

        # ET teacher adds the SAME GFC name + Electronics 1 — must NOT conflict
        self._login(self.et_user)
        r3 = self.client.post("/api/add-subject", json={
            "name": "__test_subj_GFC",
            "standard": "11th",
            "division": "HSC_VOCATIONAL",
            "exam_type": "घटक चाचणी 1",
            "max_marks": 25,
        })
        self.assertEqual(r3.status_code, 200, r3.get_data(as_text=True))
        r4 = self.client.post("/api/add-subject", json={
            "name": "__test_subj_ET1",
            "standard": "11th",
            "division": "HSC_VOCATIONAL",
            "exam_type": "घटक चाचणी 1",
            "max_marks": 50,
        })
        self.assertEqual(r4.status_code, 200, r4.get_data(as_text=True))

        # ET teacher deletes GFC — must NOT affect MT teacher's GFC
        d1 = self.client.post("/api/delete-subject", json={
            "subject_name": "__test_subj_GFC",
            "exam_type": "घटक चाचणी 1",
            "standard": "11th",
            "division": "HSC_VOCATIONAL",
        })
        self.assertEqual(d1.status_code, 200, d1.get_data(as_text=True))

        # ET teacher only sees ET1
        et_list = self.client.get("/api/get-subjects?exam_type=ghatak").get_json()["subjects"]
        self.assertIn("__test_subj_ET1", et_list)
        self.assertNotIn("__test_subj_GFC", et_list)
        self.assertNotIn("__test_subj_MT1", et_list)

        # MT teacher STILL sees both GFC and MT1 (and NOT ET1)
        self._login(self.mt_user)
        mt_list = self.client.get("/api/get-subjects?exam_type=ghatak").get_json()["subjects"]
        self.assertIn("__test_subj_GFC", mt_list)
        self.assertIn("__test_subj_MT1", mt_list)
        self.assertNotIn("__test_subj_ET1", mt_list)

    def test_hsc_vocational_teacher_cannot_delete_shared_legacy_subject(self):
        with org.app.app_context():
            legacy = org.Subject(
                name="__test_subj_LEGACY",
                standard=self.test_std,
                division=self.test_div,
                exam_type="घटक चाचणी 1",
                department=self.dept,
                teacher_username="",
                is_active=True,
            )
            org.db.session.add(legacy)
            org.db.session.commit()

        self._login(self.et_user)
        d = self.client.post("/api/delete-subject", json={
            "subject_name": "__test_subj_LEGACY",
            "exam_type": "घटक चाचणी 1",
            "standard": "11th",
            "division": "HSC_VOCATIONAL",
        })
        self.assertEqual(d.status_code, 400)

        with org.app.app_context():
            row = org.Subject.query.filter_by(
                name="__test_subj_LEGACY", teacher_username=""
            ).first()
            self.assertIsNotNone(row)
            self.assertTrue(row.is_active)

    def test_saved_ghatak_marks_stay_visible_only_to_owning_trade_teacher(self):
        with org.app.app_context():
            org.db.session.add(org.StudentData(
                teacher_username=self.mt_user,
                teacher_id=self.mt_user,
                class_name="11th HSC_VOCATIONAL",
                standard="11th",
                division="HSC_VOCATIONAL",
                department=self.dept,
                file_name="mt_roster.xlsx",
                student_json_data=json.dumps([{"roll_no": "MT01", "name": "Student MT"}]),
                is_active=True,
            ))
            org.db.session.add(org.StudentData(
                teacher_username=self.et_user,
                teacher_id=self.et_user,
                class_name="11th HSC_VOCATIONAL",
                standard="11th",
                division="HSC_VOCATIONAL",
                department=self.dept,
                file_name="et_roster.xlsx",
                student_json_data=json.dumps([{"roll_no": "ET01", "name": "Student ET"}]),
                is_active=True,
            ))
            org.db.session.add(org.GhatakMarks(
                roll_no="MT01",
                name="Student MT",
                standard="11th",
                division="HSC_VOCATIONAL",
                test_no="चाचणी 1",
                subject="__test_subj_MT_SAVED",
                marks=18,
                department=self.dept,
            ))
            org.db.session.commit()

        # MT teacher sees saved ghatak subject even if not in Subject table
        self._login(self.mt_user)
        mt_list = self.client.get("/api/get-subjects?exam_type=ghatak").get_json()["subjects"]
        self.assertIn("__test_subj_MT_SAVED", mt_list)

        # ET teacher does NOT see MT's saved ghatak subject
        self._login(self.et_user)
        et_list = self.client.get("/api/get-subjects?exam_type=ghatak").get_json()["subjects"]
        self.assertNotIn("__test_subj_MT_SAVED", et_list)

    def test_normal_class_scope_remains_shared_empty_string(self):
        self.assertEqual(org._subject_teacher_scope("A", self.normal_user), "")
        self.assertEqual(org._subject_teacher_scope("HSC_VOCATIONAL", "2554"), "")
        self.assertEqual(org._subject_teacher_scope("HSC_VOCATIONAL", self.mt_user), self.mt_user)

    def test_hsc_vocational_space_class_name_normalizes_to_underscore(self):
        self.assertEqual(
            org._normalize_assigned_class_name("11th HSC VOCATIONAL"),
            "11th HSC_VOCATIONAL",
        )
        self.assertEqual(
            org._normalize_assigned_class_name("12th HSC VOCATIONAL"),
            "12th HSC_VOCATIONAL",
        )
        self.assertEqual(
            org._normalize_assigned_class_name("10th A"),
            "10th A",
        )

    def test_first_term_intelligent_marks_returns_configured_subject_max_marks(self):
        configured = {
            "__test_subj_FA": (100, 50),
            "__test_subj_FB": (100, 55),
            "__test_subj_FC": (100, 50),
            "__test_subj_ENG": (50, 18),
            "__test_subj_MAR": (50, 18),
            "__test_subj_GFC": (100, 40),
        }
        with org.app.app_context():
            org.db.session.add(org.StudentData(
                teacher_username=self.mt_user,
                teacher_id=self.mt_user,
                class_name="11th HSC_VOCATIONAL",
                standard="11th",
                division="HSC_VOCATIONAL",
                department=self.dept,
                file_name="mt_max_roster.xlsx",
                student_json_data=json.dumps([{"roll_no": "MT01", "name": "Student MT"}]),
                is_active=True,
            ))
            for subj_name, (max_m, obt_m) in configured.items():
                org.db.session.add(org.Subject(
                    name=subj_name,
                    standard="11th",
                    division="HSC_VOCATIONAL",
                    exam_type="प्रथम सत्र",
                    max_marks=max_m,
                    department=self.dept,
                    teacher_username=self.mt_user,
                ))
                org.db.session.add(org.FirstTermMarks(
                    roll_no="MT01",
                    name="Student MT",
                    standard="11th",
                    division="HSC_VOCATIONAL",
                    subject=subj_name,
                    marks=obt_m,
                    department=self.dept,
                ))
            org.db.session.commit()

        self._login(self.mt_user)
        resp = self.client.get(
            "/api/get-class-marks-intelligent?standard=11th&division=HSC_VOCATIONAL&term=first"
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.get_json()
        max_map = payload.get("subject_max_marks") or {}
        for subj_name, (max_m, _obt_m) in configured.items():
            self.assertEqual(max_map.get(subj_name), max_m)

        # Verify 231/500 = 46.20% and 18/50 >= ceil(50*0.35)=18 -> PASS
        total_obt = sum(v[1] for v in configured.values())
        total_max = sum(max_map[k] for k in configured)
        self.assertEqual(total_obt, 231)
        self.assertEqual(total_max, 500)
        self.assertAlmostEqual((total_obt / total_max) * 100.0, 46.2, places=2)
        for subj_name, (_max_m, obt_m) in configured.items():
            pass_threshold = -(-(max_map[subj_name] * 35) // 100)  # ceil(max * 0.35)
            self.assertGreaterEqual(obt_m, pass_threshold)

        with open("templates/school_reports_ahwal.html", "r", encoding="utf-8") as fh:
            ahwal_html = fh.read()
        self.assertIn("marksData.subject_max_marks", ahwal_html)
        self.assertIn("getSubjectMaxMarks", ahwal_html)
        self.assertIn("getSubjectPassMarks", ahwal_html)


if __name__ == "__main__":
    unittest.main()
