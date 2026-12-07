import unittest

from descriptive_notes_utils import (
    DESCRIPTIVE_NOTE_GROUPS,
    build_descriptive_note_students,
    ensure_descriptive_student_note_schema,
    normalize_descriptive_note_items,
    normalize_descriptive_note_sentences,
)


class DescriptiveNoteValidationTests(unittest.TestCase):
    def test_roster_rows_keep_real_roll_and_unique_name_identity(self):
        students = build_descriptive_note_students([
            {'roll_no': '7', 'name': 'पहिला विद्यार्थी', '_report_name': 'विद्यार्थी पहिला'},
            {'roll_no': '7', 'name': 'दुसरा विद्यार्थी'},
            {'roll_no': '8', 'name': ''},
        ])
        self.assertEqual(len(students), 2)
        self.assertEqual(students[0]['roll_no'], '7')
        self.assertEqual(students[0]['name'], 'विद्यार्थी पहिला')
        self.assertNotEqual(students[0]['student_key'], students[1]['student_key'])

    def test_legacy_notes_schema_migration_adds_identity_without_dropping_rows(self):
        from sqlalchemy import create_engine, text

        engine = create_engine('sqlite:///:memory:')
        with engine.begin() as connection:
            connection.execute(text(
                'CREATE TABLE descriptive_student_notes ('
                'id INTEGER PRIMARY KEY, department VARCHAR(20), '
                'academic_year VARCHAR(20), class_name VARCHAR(50), '
                'roll_no VARCHAR(30), subject VARCHAR(100), '
                'group_code VARCHAR(8), sentence VARCHAR(500))'
            ))
            connection.execute(text(
                "INSERT INTO descriptive_student_notes "
                "(id, department, academic_year, class_name, roll_no, subject, group_code, sentence) "
                "VALUES (1, 'SCSHS', '2026-27', '5th A', '7', 'मराठी', 'अ', 'जुनी नोंद')"
            ))
        ensure_descriptive_student_note_schema(engine)
        with engine.connect() as connection:
            row = connection.execute(text(
                'SELECT roll_no, sentence, student_key '
                'FROM descriptive_student_notes WHERE id = 1'
            )).one()
        self.assertEqual(row.roll_no, '7')
        self.assertEqual(row.sentence, 'जुनी नोंद')
        self.assertEqual(row.student_key, 'legacy:1')
        engine.dispose()

    def test_sentence_sets_accept_four_or_five_unique_sentences(self):
        self.assertEqual(DESCRIPTIVE_NOTE_GROUPS, ('अ', 'ब', 'क', 'ड'))
        self.assertEqual(
            normalize_descriptive_note_sentences([
                ' वाक्य १ ', 'वाक्य २', 'वाक्य ३', 'वाक्य ४', 'वाक्य ४',
            ]),
            ['वाक्य १', 'वाक्य २', 'वाक्य ३', 'वाक्य ४'],
        )
        self.assertEqual(
            len(normalize_descriptive_note_sentences([
                'एक', 'दोन', 'तीन', 'चार', 'पाच',
            ])),
            5,
        )

    def test_sentence_sets_reject_oversized_or_invalid_values(self):
        with self.assertRaises(ValueError):
            normalize_descriptive_note_sentences(['x' * 301])
        with self.assertRaises(ValueError):
            normalize_descriptive_note_sentences(['पहिले', 2])
        with self.assertRaises(ValueError):
            normalize_descriptive_note_sentences(['एक', 'दोन', 'तीन', 'चार', 'पाच', 'सहा'])

    def test_student_note_rows_are_scoped_and_unique_by_roll_and_subject(self):
        normalized = normalize_descriptive_note_items([{
            'roll_no': '007',
            'student_name': 'विद्यार्थी एक',
            'subject': 'मराठी',
            'group': 'अ',
            'sentence': 'सुंदर वाचन करतो.',
        }])
        self.assertEqual(normalized[0]['roll_no'], '007')
        self.assertEqual(normalized[0]['subject'], 'मराठी')
        self.assertEqual(normalized[0]['group_code'], 'अ')
        self.assertEqual(normalized[0]['sentence'], 'सुंदर वाचन करतो.')
        self.assertEqual(len(normalized[0]['student_key']), 64)
        with self.assertRaises(ValueError):
            normalize_descriptive_note_items([
                {'roll_no': '7', 'student_name': 'एक', 'subject': 'मराठी', 'group': 'अ', 'sentence': 'पहिले'},
                {'roll_no': '7', 'student_name': 'एक', 'subject': 'मराठी', 'group': 'ब', 'sentence': 'दुसरे'},
            ])
        duplicates = normalize_descriptive_note_items([
            {'roll_no': '7', 'student_name': 'एक', 'subject': 'मराठी', 'group': 'अ', 'sentence': 'पहिले'},
            {'roll_no': '7', 'student_name': 'दोन', 'subject': 'मराठी', 'group': 'ब', 'sentence': 'दुसरे'},
        ])
        self.assertEqual(len(duplicates), 2)
        with self.assertRaises(ValueError):
            normalize_descriptive_note_items([{
                'roll_no': '7',
                'student_name': 'विद्यार्थी',
                'subject': 'unknown',
                'group': 'अ',
                'sentence': 'नोंद',
            }])


if __name__ == '__main__':
    unittest.main()
