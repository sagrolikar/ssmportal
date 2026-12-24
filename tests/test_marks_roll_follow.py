import json
import unittest

from sqlalchemy import create_engine, text

from marks_roll_follow import (MARKS_TABLES, apply_changes,
                               belongs_to_another_student, plan_changes,
                               repair_orphaned_marks,
                               covered_by, give_new_students_free_rolls,
                               saved_work_checker, assign_vocational_boxes)


def student(roll, name):
    return {'roll_no': roll, 'english_name': name}


class MarksFollowRosterTests(unittest.TestCase):
    def setUp(self):
        self.db = create_engine('sqlite://').connect()
        for table in MARKS_TABLES:
            self.db.execute(text(
                f'CREATE TABLE {table} (id INTEGER PRIMARY KEY, roll_no TEXT, name TEXT,'
                ' test_no TEXT, subject TEXT, term TEXT, standard TEXT, division TEXT,'
                ' department TEXT, academic_year TEXT, marks INTEGER, student_aadhaar TEXT,'
                ' previous_roll_no TEXT, saved_at TEXT, marks_box TEXT DEFAULT \'\','
                ' UNIQUE(roll_no, subject, department, marks_box))'))

    def add(self, roll, name, marks, department='SCSSV'):
        self.db.execute(text(
            'INSERT INTO first_term_marks (roll_no,name,subject,standard,division,'
            'department,academic_year,marks) VALUES (:r,:n,\'Physics\',\'11th\','
            "'SCIENCE',:d,'2026-27',:m)"), dict(r=roll, n=name, d=department, m=marks))

    def save(self, old, new):
        apply_changes(self.db, plan_changes(old, new), 'SCSSV', '11th', 'SCIENCE', '2026-27')
        return list(self.db.execute(text(
            'SELECT roll_no,name,marks,department FROM first_term_marks ORDER BY id')))

    def test_renumbered_student_keeps_marks_and_other_department_untouched(self):
        self.add('418', 'Patil Asha Ram', 71)
        self.add('418', 'Patil Asha Ram', 50, 'SCSHS')
        rows = self.save([student('418', 'Asha Ram Patil')], [student('01', 'Asha Ram Patil')])
        self.assertEqual([r[0] for r in rows], ['01', '418'])
        self.assertEqual([r[2] for r in rows], [71, 50])

    def test_swapped_rolls(self):
        self.add('1', 'Asha Ram Patil', 71)
        self.add('2', 'Meena Sham Kale', 82)
        rows = self.save(
            [student('1', 'Asha Ram Patil'), student('2', 'Meena Sham Kale')],
            [student('2', 'Asha Ram Patil'), student('1', 'Meena Sham Kale')])
        self.assertEqual([(r[0], r[2]) for r in rows], [('2', 71), ('1', 82)])

    def test_never_overwrites_an_occupied_roll(self):
        self.add('1', 'Asha Ram Patil', 71)
        self.add('2', 'Meena Sham Kale', 82)
        rows = self.save([student('1', 'Asha Ram Patil')], [student('2', 'Asha Ram Patil')])
        self.assertEqual([(r[0], r[2]) for r in rows], [('1', 71), ('2', 82)])

    def test_aadhaar_is_the_identity(self):
        old = [dict(student('418', 'Asha Ram Patil'), aadhar='111122223333')]
        self.add('418', 'Asha Ram Patil', 71)
        self.save(old, [dict(old[0], roll_no='01')])
        # Roll and name both change: the stored Aadhaar still finds the marks.
        rows = self.save([dict(old[0], roll_no='01')],
                         [dict(student('7', 'A R Patil'), aadhar='111122223333')])
        self.assertEqual((rows[0][0], rows[0][2]), ('7', 71))
        # Same name with a different Aadhaar is another student.
        self.assertEqual(plan_changes(old, [dict(old[0], roll_no='9', aadhar='999922223333')]), [])
        self.assertTrue(belongs_to_another_student(
            'Asha Ram Patil', 'Asha Ram Patil', (), '111122223333', '999922223333'))

    def test_repair_moves_only_certain_rows_and_loses_nothing(self):
        self.db.execute(text(
            'CREATE TABLE student_data (department TEXT, class_name TEXT,'
            ' student_json_data TEXT, academic_year TEXT, is_active INTEGER)'))
        roster = [student('01', 'Asha Ram Patil'), student('02', 'Meena Sham Kale'),
                  student('03', 'Ravi Dev More')]
        self.db.execute(text(
            "INSERT INTO student_data VALUES ('SCSSV','11th SCIENCE',:j,'2026-27',1)"),
            {'j': json.dumps(roster)})
        self.add('418', 'Patil Asha Ram', 71)   # certain: moves to 01
        self.add('419', 'Kale Meena Sham', 82)  # 02 already has a newer entry
        self.add('02', 'Meena Sham Kale', 90)
        self.add('420', 'Unknown Person Name', 33)  # no match: stays
        self.db.execute(text("UPDATE first_term_marks SET saved_at='2026-12-19'"))
        query = 'SELECT id, marks, name FROM first_term_marks ORDER BY id'
        before = list(self.db.execute(text(query)))
        self.assertEqual(sum(repair_orphaned_marks(self.db, '2026-27').values()), 1)
        self.assertEqual(before, list(self.db.execute(text(query))))
        self.assertEqual(
            [tuple(r) for r in self.db.execute(text(
                'SELECT roll_no, previous_roll_no FROM first_term_marks ORDER BY id'))],
            [('01', '418'), ('419', None), ('02', None), ('420', None)])
        self.assertEqual(repair_orphaned_marks(self.db, '2026-27'), {})

    def test_sync_protection(self):
        self.add('1', 'Asha Ram Patil', 71)
        has_work = saved_work_checker(self.db, '2026-27')
        self.assertTrue(has_work(student('9', 'Patil Asha Ram'), 'SCSSV', '11th SCIENCE'))
        self.assertFalse(has_work(student('2', 'New Child Name'), 'SCSSV', '11th SCIENCE'))
        self.assertTrue(covered_by(student('01', 'Asha Ram Patil'),
                                   [student('1', 'Patil Asha Ram')]))
        rows = [student('1', 'Asha Ram Patil'), student('1', 'New Child Name')]
        give_new_students_free_rolls(rows, 1)
        self.assertEqual([r['roll_no'] for r in rows], ['1', '2'])

    def test_corrected_aadhaar_follows_the_marks(self):
        old = [dict(student('1', 'Asha Ram Patil'), aadhar='111122223333')]
        new = [dict(old[0], aadhar='444455556666')]
        self.add('1', 'Asha Ram Patil', 71)
        self.db.execute(text("UPDATE first_term_marks SET student_aadhaar='111122223333'"))
        self.save(old, new)
        self.assertEqual(self.db.execute(text(
            'SELECT student_aadhaar FROM first_term_marks')).scalar(), '444455556666')

    def test_each_vocational_trade_gets_its_own_box(self):
        self.db.execute(text(
            'CREATE TABLE teacher_logins (username TEXT, department TEXT, is_active INTEGER)'))
        self.db.execute(text(
            'CREATE TABLE student_data (department TEXT, class_name TEXT,'
            ' teacher_username TEXT, student_json_data TEXT, academic_year TEXT,'
            ' is_active INTEGER)'))
        for user, name in (('a', 'Asha Ram Patil'), ('b', 'Meena Sham Kale')):
            self.db.execute(text("INSERT INTO teacher_logins VALUES (:u,'SCSHS',1)"), {'u': user})
            self.db.execute(text(
                "INSERT INTO student_data VALUES ('SCSHS','11th HSC_VOCATIONAL',:u,:j,'2026-27',1)"),
                {'u': user, 'j': json.dumps([student('1', name)])})
        insert = text(
            'INSERT INTO first_term_marks (roll_no,name,subject,standard,division,department,'
            "academic_year,marks,marks_box) VALUES ('1',:n,'English','11th','HSC_VOCATIONAL',"
            "'SCSHS','2026-27',:m,:b)")
        self.db.execute(insert, dict(n='Asha Ram Patil', m=40, b=''))
        self.assertEqual(assign_vocational_boxes(self.db, '2026-27'), 1)
        # Same roll and subject in another trade is a separate entry.
        self.db.execute(insert, dict(n='Meena Sham Kale', m=55, b='b'))
        self.assertEqual(
            [tuple(r) for r in self.db.execute(text(
                'SELECT marks_box, marks FROM first_term_marks ORDER BY id'))],
            [('a', 40), ('b', 55)])

    def test_save_guard(self):
        self.assertTrue(belongs_to_another_student('Meena Sham Kale', 'Asha Ram Patil'))
        self.assertFalse(belongs_to_another_student('Patil Asha Ram', 'Asha Ram Patil'))
        self.assertFalse(belongs_to_another_student('Patil Ashaa Ram', 'Asha Ram Patil'))
        self.assertFalse(belongs_to_another_student('आशा राम पाटील', 'Asha Ram Patil'))


if __name__ == '__main__':
    unittest.main()
