import unittest

from sqlalchemy import create_engine, text

from marks_roll_follow import (MARKS_TABLES, apply_changes,
                               belongs_to_another_student, plan_changes)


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
                ' UNIQUE(roll_no, subject, department))'))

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

    def test_save_guard(self):
        self.assertTrue(belongs_to_another_student('Meena Sham Kale', 'Asha Ram Patil'))
        self.assertFalse(belongs_to_another_student('Patil Asha Ram', 'Asha Ram Patil'))
        self.assertFalse(belongs_to_another_student('Patil Ashaa Ram', 'Asha Ram Patil'))
        self.assertFalse(belongs_to_another_student('आशा राम पाटील', 'Asha Ram Patil'))


if __name__ == '__main__':
    unittest.main()
