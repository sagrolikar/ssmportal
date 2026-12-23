import json
import threading
import unittest

from sqlalchemy import text

import organization_app as org
from izest_science_roster import is_izest_science_class, order_izest_science_roster


class IzeStScienceRosterTests(unittest.TestCase):
    def test_11th_science_uses_confirmed_excel_serials_and_group_breaks(self):
        source = [
            {'roll_no': '143', 'display_roll': 1},
            {'roll_no': '032', 'display_roll': 2},
            {'roll_no': '63', 'display_roll': 3},
            {'roll_no': '1842', 'display_roll': 4},
        ]

        result = order_izest_science_roster(
            source, '11th SCIENCE', 'IZEST', '2026-27')

        self.assertEqual(
            [(row['roll_no'], row['science_excel_serial'], row['science_group'])
             for row in result],
            [
                ('1842', 1, 'GEN'),
                ('63', 28, 'CROP'),
                ('143', 49, 'IT'),
                ('032', None, 'गट तपासा'),
            ],
        )
        self.assertEqual(
            [row['science_group_sep'] for row in result],
            [True, True, True, True],
        )
        self.assertEqual([row['display_roll'] for row in result], [1, 28, 49, '—'])
        self.assertEqual([row['roll_no'] for row in source],
                         ['143', '032', '63', '1842'])
        self.assertNotIn('science_group', source[0])

    def test_12th_science_maps_confirmed_roster_ids_without_inventing_missing_rows(self):
        source = [
            {'roll_no': '51'},
            {'roll_no': '25'},
            {'roll_no': '26'},
            {'roll_no': '2'},
        ]

        result = order_izest_science_roster(
            source, '12th A', 'IZEST', '2026-27')

        self.assertEqual(
            [(row['roll_no'], row['science_excel_serial'], row['science_group'])
             for row in result],
            [
                ('2', 1, 'GEN'),
                ('26', 25, 'CROP'),
                ('51', 50, 'IT'),
                ('25', None, 'गट तपासा'),
            ],
        )

    def test_other_departments_classes_and_years_keep_their_roster(self):
        source = [{'roll_no': '1842', 'display_roll': 8}]

        for department, class_name, year in (
            ('SCSHS', '11th SCIENCE', '2026-27'),
            ('IZEST', '12th ART', '2026-27'),
            ('IZEST', '11th SCIENCE', '2025-26'),
        ):
            result = order_izest_science_roster(
                source, class_name, department, year)
            self.assertIs(result, source)
            self.assertNotIn('science_group', source[0])

    def test_manual_science_group_override_moves_unmatched_student_into_group(self):
        source = [
            {'roll_no': '143', 'name': 'IT Student'},
            {'roll_no': '032', 'name': 'Unmatched Student', 'science_group_override': 'CROP'},
            {'roll_no': '63', 'name': 'CROP Student'},
            {'roll_no': '1842', 'name': 'GEN Student'},
            {'roll_no': '2000', 'name': 'Still Unmatched'},
        ]

        result = order_izest_science_roster(
            source, '11th SCIENCE', 'IZEST', '2026-27')

        self.assertEqual(
            [(row['roll_no'], row['science_group'], row['science_group_unmatched'], row['display_roll'])
             for row in result],
            [
                ('1842', 'GEN', False, 1),
                ('63', 'CROP', False, 28),
                ('032', 'CROP', False, '032'),
                ('143', 'IT', False, 49),
                ('2000', 'गट तपासा', True, '—'),
            ],
        )
        self.assertTrue(is_izest_science_class('11th SCIENCE', 'IZEST', '2026-27'))
        self.assertTrue(is_izest_science_class('12th A', 'IZEST', '2026-27'))
        self.assertFalse(is_izest_science_class('12th ART', 'IZEST', '2026-27'))
        self.assertFalse(is_izest_science_class('11th SCIENCE', 'SCSHS', '2026-27'))


class IzeStScienceGroupApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for thread in threading.enumerate():
            if thread is not threading.current_thread() and thread.is_alive() and thread.daemon:
                thread.join(timeout=5.0)
        org.app.config["TESTING"] = True
        cls.client = org.app.test_client()

    def setUp(self):
        self.username = "__izest_group_teacher__"
        self.class_name = "11th SCIENCE"
        self.year = "2026-27"
        self._cleanup()
        with org.app.app_context():
            org.db.session.add(org.TeacherLogin(
                teacher_id=self.username,
                username=self.username,
                name="Test iZest Teacher",
                class_assigned=self.class_name,
                password="not-used",
                department="IZEST",
                is_active=True,
            ))
            org.db.session.add(org.StudentData(
                teacher_username=self.username,
                teacher_id=self.username,
                class_name=self.class_name,
                standard="11th",
                division="SCIENCE",
                department="IZEST",
                file_name="test_izest_group.json",
                student_json_data=json.dumps([
                    {"roll_no": "1842", "name": "Matched Gen", "gr_no": "11Science-1"},
                    {"roll_no": "032", "name": "Pooja Maroti burge", "gr_no": "11Science-032"},
                ]),
                total_students=2,
                is_active=True,
                academic_year=self.year,
            ))
            org.db.session.commit()

    def tearDown(self):
        self._cleanup()

    def _cleanup(self):
        with org.app.app_context():
            org.db.session.execute(
                text("DELETE FROM student_data WHERE teacher_username = :u"),
                {"u": self.username},
            )
            org.db.session.execute(
                text("DELETE FROM teacher_logins WHERE username = :u"),
                {"u": self.username},
            )
            org.db.session.commit()

    def _login(self, dept="IZEST", class_name=None):
        with self.client.session_transaction() as sess:
            sess["teacher_logged_in"] = True
            sess["teacher_username"] = self.username
            sess["teacher_class"] = class_name or self.class_name
            sess["teacher_department"] = dept
            sess["logged_in_department"] = dept
            sess["user_department"] = dept
            sess["report_academic_year"] = self.year

    def test_teacher_can_assign_group_and_locks_for_feedesk_sync(self):
        self._login()
        res = self.client.post(
            "/api/izest-science/assign-group",
            json={"roll_no": "032", "group": "IT"},
        )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.get_json()["success"])
        self.assertEqual(res.get_json()["group"], "IT")

        with org.app.app_context():
            rec = org.StudentData.query.filter_by(
                teacher_username=self.username, department="IZEST"
            ).first()
            rows = json.loads(rec.student_json_data)
            target = next(r for r in rows if r["roll_no"] == "032")
            self.assertEqual(target["science_group_override"], "IT")
            self.assertIn("science_group_override", target["teacher_locked"])

        page = self.client.get("/school-reports/students")
        self.assertEqual(page.status_code, 200)
        html = page.get_data(as_text=True)
        self.assertIn("izest-science-group-select", html)
        self.assertIn("— IT विभाग —", html)
        self.assertNotIn("Excel यादीशी खात्रीची जुळणी नाही", html)

    def test_invalid_group_and_other_department_are_rejected(self):
        self._login()
        bad = self.client.post(
            "/api/izest-science/assign-group",
            json={"roll_no": "032", "group": "INVALID"},
        )
        self.assertEqual(bad.status_code, 400)

        self._login(dept="SCSHS")
        denied = self.client.post(
            "/api/izest-science/assign-group",
            json={"roll_no": "032", "group": "GEN"},
        )
        self.assertEqual(denied.status_code, 403)


if __name__ == '__main__':
    unittest.main()
