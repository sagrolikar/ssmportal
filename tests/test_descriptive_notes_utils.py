import unittest

from descriptive_notes_utils import (
    DESCRIPTIVE_NOTE_GROUPS,
    adapt_descriptive_sentence_for_gender,
    build_descriptive_note_template,
    build_descriptive_note_students,
    descriptive_note_subject_bank_candidates,
    ensure_descriptive_student_note_schema,
    normalize_descriptive_note_items,
    normalize_descriptive_note_sentences,
    parse_descriptive_note_workbook,
)


class DescriptiveNoteValidationTests(unittest.TestCase):
    def test_common_english_subjects_resolve_to_existing_marathi_sentence_banks(self):
        self.assertEqual(
            descriptive_note_subject_bank_candidates('SCIENCE'),
            ['SCIENCE', 'विज्ञान'],
        )
        self.assertEqual(
            descriptive_note_subject_bank_candidates('Maths'),
            ['Maths', 'गणित'],
        )

    def test_gender_adaptation_handles_marathi_hindi_english_and_unknown(self):
        self.assertEqual(
            adapt_descriptive_sentence_for_gender('तो वाचन करतो.', 'Female'),
            'ती वाचन करते.',
        )
        self.assertEqual(
            adapt_descriptive_sentence_for_gender('वह अच्छा पढ़ता है.', 'मुलगी'),
            'वह अच्छा पढ़ती है.',
        )
        self.assertEqual(
            adapt_descriptive_sentence_for_gender('He reads well.', 'Female'),
            'She reads well.',
        )
        self.assertEqual(
            adapt_descriptive_sentence_for_gender('ती वाचन करते.', 'Male'),
            'तो वाचन करतो.',
        )
        self.assertEqual(
            adapt_descriptive_sentence_for_gender('तो वाचन करतो.', ''),
            'तो वाचन करतो.',
        )

    def test_excel_template_round_trips_sentence_rows_and_subject_instructions(self):
        from io import BytesIO
        from openpyxl import load_workbook

        template = build_descriptive_note_template('मराठी')
        workbook = load_workbook(template)
        self.assertEqual(workbook['वाक्ये']['A1'].value, 'वर्णनात्मक वाक्य')
        self.assertEqual(workbook['सूचना']['B2'].value, 'मराठी')
        worksheet = workbook['वाक्ये']
        worksheet['A2'] = 'पहिले वाक्य.'
        worksheet['A3'] = 'दुसरे वाक्य.'
        output = BytesIO()
        workbook.save(output)
        workbook.close()

        self.assertEqual(
            parse_descriptive_note_workbook(output.getvalue()),
            ['पहिले वाक्य.', 'दुसरे वाक्य.'],
        )

    def test_excel_import_rejects_missing_header_but_accepts_more_than_fifty_sentences(self):
        from io import BytesIO
        from openpyxl import Workbook

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = 'वाक्ये'
        worksheet.append(['चुकीचा Header'])
        worksheet.append(['वाक्य'])
        output = BytesIO()
        workbook.save(output)
        workbook.close()
        with self.assertRaises(ValueError):
            parse_descriptive_note_workbook(output.getvalue())

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = 'वाक्ये'
        worksheet.append(['वर्णनात्मक वाक्य'])
        for index in range(1, 126):
            worksheet.append([f'वाक्य {index}'])
        output = BytesIO()
        workbook.save(output)
        workbook.close()
        self.assertEqual(
            len(parse_descriptive_note_workbook(output.getvalue())),
            125,
        )

    def test_roster_rows_keep_real_roll_and_unique_name_identity(self):
        students = build_descriptive_note_students([
            {'roll_no': '7', 'name': 'पहिला विद्यार्थी', '_report_name': 'विद्यार्थी पहिला',
             'gender': 'Female'},
            {'roll_no': '7', 'name': 'दुसरा विद्यार्थी'},
            {'roll_no': '8', 'name': ''},
        ])
        self.assertEqual(len(students), 2)
        self.assertEqual(students[0]['roll_no'], '7')
        self.assertEqual(students[0]['name'], 'विद्यार्थी पहिला')
        self.assertEqual(students[0]['gender'], 'Female')
        self.assertEqual(students[1]['gender'], '')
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
                'SELECT roll_no, sentence, student_key, sentences_json '
                'FROM descriptive_student_notes WHERE id = 1'
            )).one()
        self.assertEqual(row.roll_no, '7')
        self.assertEqual(row.sentence, 'जुनी नोंद')
        self.assertEqual(row.student_key, 'legacy:1')
        self.assertIsNone(row.sentences_json)
        engine.dispose()

    def test_sentence_sets_accept_more_than_fifty_unique_sentences(self):
        self.assertEqual(DESCRIPTIVE_NOTE_GROUPS, ('अ', 'ब', 'क', 'ड'))
        self.assertEqual(
            normalize_descriptive_note_sentences([
                ' वाक्य १ ', 'वाक्य २', 'वाक्य ३', 'वाक्य ४', 'वाक्य ४',
            ]),
            ['वाक्य १', 'वाक्य २', 'वाक्य ३', 'वाक्य ४'],
        )
        self.assertEqual(
            len(normalize_descriptive_note_sentences([
                f'वाक्य {index}' for index in range(1, 126)
            ])),
            125,
        )

    def test_sentence_sets_reject_oversized_or_invalid_values(self):
        with self.assertRaises(ValueError):
            normalize_descriptive_note_sentences(['x' * 301])
        with self.assertRaises(ValueError):
            normalize_descriptive_note_sentences(['पहिले', 2])
        self.assertEqual(
            len(normalize_descriptive_note_sentences([
                f'वाक्य {index}' for index in range(1, 52)
            ])),
            51,
        )

    def test_student_note_rows_accept_one_to_six_sentences(self):
        for count in (1, 2, 3, 6):
            with self.subTest(sentence_count=count):
                accepted = normalize_descriptive_note_items([{
                    'roll_no': '007',
                    'student_name': 'विद्यार्थी एक',
                    'subject': 'मराठी',
                    'sentences': [f'वाक्य {index}' for index in range(1, count + 1)],
                }])
                self.assertEqual(len(accepted[0]['sentences']), count)

        normalized = normalize_descriptive_note_items([{
            'roll_no': '007',
            'student_name': 'विद्यार्थी एक',
            'subject': 'मराठी',
            'sentences': ['सुंदर वाचन'],
        }])
        self.assertEqual(normalized[0]['roll_no'], '007')
        self.assertEqual(normalized[0]['subject'], 'मराठी')
        self.assertEqual(normalized[0]['group_code'], 'अ')
        self.assertEqual(len(normalized[0]['sentences']), 1)
        self.assertEqual(len(normalized[0]['student_key']), 64)
        with self.assertRaises(ValueError):
            normalize_descriptive_note_items([
                {'roll_no': '7', 'student_name': 'एक', 'subject': 'मराठी',
                 'sentences': ['पहिले'] * 5},
                {'roll_no': '7', 'student_name': 'एक', 'subject': 'मराठी',
                 'sentences': ['दुसरे'] * 5},
            ])
        duplicates = normalize_descriptive_note_items([
            {'roll_no': '7', 'student_name': 'एक', 'subject': 'मराठी',
             'sentences': [f'पहिले {index}' for index in range(1, 6)]},
            {'roll_no': '7', 'student_name': 'दोन', 'subject': 'मराठी',
             'sentences': [f'दुसरे {index}' for index in range(1, 6)]},
        ])
        self.assertEqual(len(duplicates), 2)
        with self.assertRaises(ValueError):
            normalize_descriptive_note_items([{
                'roll_no': '7',
                'student_name': 'विद्यार्थी',
                'subject': 'unknown',
                'sentences': [f'नोंद {index}' for index in range(1, 6)],
            }])
        with self.assertRaises(ValueError):
            normalize_descriptive_note_items([{
                'roll_no': '7',
                'student_name': 'विद्यार्थी',
                'subject': 'मराठी',
                'sentences': [],
            }])


if __name__ == '__main__':
    unittest.main()
