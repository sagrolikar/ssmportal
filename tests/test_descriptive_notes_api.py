"""Exercise the descriptive-note API without opening the project's database."""
import ast
import json
import unittest
from datetime import datetime
from io import BytesIO
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_file, session

from descriptive_notes_utils import (
    DESCRIPTIVE_NOTE_GROUPS,
    DESCRIPTIVE_NOTE_SUBJECTS,
    build_descriptive_note_template,
    descriptive_note_identity_key,
    descriptive_note_subject_bank_candidates,
    normalize_descriptive_note_items,
    normalize_descriptive_note_sentences,
    parse_descriptive_note_workbook,
)


ROOT = Path(__file__).resolve().parents[1]


class MemoryQuery:
    def __init__(self, model, rows):
        self.model = model
        self.rows = list(rows)

    def filter_by(self, **filters):
        return MemoryQuery(
            self.model,
            [row for row in self.rows
             if all(getattr(row, key, None) == value for key, value in filters.items())],
        )

    def order_by(self, *_columns):
        return self

    def all(self):
        return list(self.rows)

    def first(self):
        return self.rows[0] if self.rows else None


class MemorySession:
    def add(self, row):
        row.__class__.query.rows.append(row)

    def commit(self):
        pass

    def rollback(self):
        pass


class MemoryDB:
    session = MemorySession()


class DescriptiveNoteApiTests(unittest.TestCase):
    def setUp(self):
        class DescriptiveNoteSet:
            query = MemoryQuery(None, [])

            def __init__(self, **values):
                for key, value in values.items():
                    setattr(self, key, value)

        class DescriptiveSubjectNoteSet:
            query = MemoryQuery(None, [])

            def __init__(self, **values):
                for key, value in values.items():
                    setattr(self, key, value)

        class DescriptiveStudentNote:
            query = MemoryQuery(None, [])
            id = 'id'
            student_key = 'student_key'
            roll_no = 'roll_no'
            subject = 'subject'

            def __init__(self, **values):
                for key, value in values.items():
                    setattr(self, key, value)

        class DescriptiveStudentTermNote:
            query = MemoryQuery(None, [])
            id = 'id'
            student_key = 'student_key'
            roll_no = 'roll_no'
            subject = 'subject'

            def __init__(self, **values):
                for key, value in values.items():
                    setattr(self, key, value)

        class SubjectRow:
            def __init__(self, **values):
                for key, value in values.items():
                    setattr(self, key, value)

        DescriptiveNoteSet.query = MemoryQuery(DescriptiveNoteSet, [])
        DescriptiveSubjectNoteSet.query = MemoryQuery(
            DescriptiveSubjectNoteSet, []
        )
        DescriptiveStudentNote.query = MemoryQuery(DescriptiveStudentNote, [])
        DescriptiveStudentTermNote.query = MemoryQuery(
            DescriptiveStudentTermNote, []
        )
        Subject = type('Subject', (), {})
        Subject.query = MemoryQuery(Subject, [
            SubjectRow(
                standard='5th', division='A', department='SCSHS',
                is_active=True, name='पर्यावरण अभ्यास',
            ),
            SubjectRow(
                standard='5th', division='A', department='SCSSV',
                is_active=True, name='विज्ञान',
            ),
        ])
        self.subject_model = Subject
        globals_ = {
            'session': session,
            'request': request,
            'jsonify': jsonify,
            'send_file': send_file,
            'abort': abort,
            'json': json,
            'BytesIO': BytesIO,
            'datetime': datetime,
            'app': None,
            'db': MemoryDB(),
            'DescriptiveNoteSet': DescriptiveNoteSet,
            'DescriptiveSubjectNoteSet': DescriptiveSubjectNoteSet,
            'DescriptiveStudentNote': DescriptiveStudentNote,
            'DescriptiveStudentTermNote': DescriptiveStudentTermNote,
            'Subject': Subject,
            'DESCRIPTIVE_NOTE_GROUPS': DESCRIPTIVE_NOTE_GROUPS,
            'DESCRIPTIVE_NOTE_SUBJECTS': DESCRIPTIVE_NOTE_SUBJECTS,
            'normalize_descriptive_note_sentences': normalize_descriptive_note_sentences,
            'normalize_descriptive_note_items': normalize_descriptive_note_items,
            'build_descriptive_note_template': build_descriptive_note_template,
            'parse_descriptive_note_workbook': parse_descriptive_note_workbook,
            'descriptive_note_identity_key': descriptive_note_identity_key,
            'descriptive_note_subject_bank_candidates': descriptive_note_subject_bank_candidates,
            '_is_replit_development_preview': lambda: True,
            '_report_class_parts': lambda value: tuple(
                (str(value).split(' ', 1) + ['A'])[:2]
            ),
            'cur_report_year': lambda: session.get('report_year', '2026-27'),
        }
        source = (ROOT / 'organization_app.py').read_text()
        tree = ast.parse(source)
        names = {
            '_descriptive_note_scope',
            '_descriptive_note_allowed_subjects',
            'descriptive_note_settings_api',
            'descriptive_note_template_api',
            '_read_descriptive_note_upload',
            'descriptive_note_settings_import_api',
            'descriptive_student_notes_api',
        }
        functions = [
            node for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name in names
        ]
        for function in functions:
            function.decorator_list = []
        exec(
            compile(ast.Module(body=functions, type_ignores=[]),
                    str(ROOT / 'organization_app.py'), 'exec'),
            globals_,
        )

        self.app = Flask('descriptive-notes-test')
        self.app.secret_key = 'test-session-only'
        globals_['app'] = self.app
        self.app.add_url_rule(
            '/api/school-reports/varnanatmak-nondi/settings',
            view_func=globals_['descriptive_note_settings_api'],
            methods=['GET', 'POST'],
        )
        self.app.add_url_rule(
            '/api/school-reports/varnanatmak-nondi/records',
            view_func=globals_['descriptive_student_notes_api'],
            methods=['GET', 'POST'],
        )
        self.app.add_url_rule(
            '/api/school-reports/varnanatmak-nondi/settings/template',
            view_func=globals_['descriptive_note_template_api'],
            methods=['GET'],
        )
        self.app.add_url_rule(
            '/api/school-reports/varnanatmak-nondi/settings/import',
            view_func=globals_['descriptive_note_settings_import_api'],
            methods=['POST'],
        )
        self.note_sets = DescriptiveSubjectNoteSet
        self.student_notes = DescriptiveStudentNote
        self.student_term_notes = DescriptiveStudentTermNote
        self.client = self.app.test_client()

    def login_as(self, department='SCSHS', class_name='5th A', year='2026-27'):
        with self.client.session_transaction() as signed_session:
            signed_session['teacher_logged_in'] = True
            signed_session['teacher_username'] = 'teacher1'
            signed_session['teacher_class'] = class_name
            signed_session['teacher_department'] = department
            signed_session['report_year'] = year

    @staticmethod
    def make_excel_upload(sentences):
        from openpyxl import load_workbook

        workbook = load_workbook(
            build_descriptive_note_template('पर्यावरण अभ्यास')
        )
        worksheet = workbook['वाक्ये']
        for sentence in sentences:
            worksheet.append([sentence])
        output = BytesIO()
        workbook.save(output)
        workbook.close()
        output.seek(0)
        return output

    def test_template_download_contains_expected_heading_and_subject(self):
        self.login_as()
        response = self.client.get(
            '/api/school-reports/varnanatmak-nondi/settings/template'
            '?subject=%E0%A4%AA%E0%A4%B0%E0%A5%8D%E0%A4%AF%E0%A4%BE%E0%A4%B5%E0%A4%B0%E0%A4%A3%20%E0%A4%85%E0%A4%AD%E0%A5%8D%E0%A4%AF%E0%A4%BE%E0%A4%B8'
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            response.content_type,
        )
        from openpyxl import load_workbook
        workbook = load_workbook(BytesIO(response.data))
        self.assertEqual(workbook['वाक्ये']['A1'].value, 'वर्णनात्मक वाक्य')
        self.assertEqual(workbook['सूचना']['B2'].value, 'पर्यावरण अभ्यास')
        workbook.close()

    def test_excel_upload_appends_more_than_fifty_unique_sentences(self):
        self.login_as()
        imported = [f'नवे वाक्य {index}' for index in range(1, 52)]
        first_file = self.make_excel_upload(imported + ['नवे वाक्य 1'])
        response = self.client.post(
            '/api/school-reports/varnanatmak-nondi/settings/import',
            data={
                'subject': 'मराठी',
                'file': (first_file, 'phrases.xlsx'),
            },
            content_type='multipart/form-data',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['added_count'], 51)
        self.assertEqual(response.get_json()['total_count'], 51)

        second_file = self.make_excel_upload(['नवे वाक्य 51', 'नवे वाक्य 52'])
        response = self.client.post(
            '/api/school-reports/varnanatmak-nondi/settings/import',
            data={
                'subject': 'मराठी',
                'file': (second_file, 'phrases.xlsx'),
            },
            content_type='multipart/form-data',
        )
        self.assertEqual(response.get_json()['total_count'], 52)
        self.assertEqual(
            len(json.loads(self.note_sets.query.rows[0].sentences_json)),
            52,
        )
        for class_name in ('5th A', '6th A', '7th A', '8th A'):
            with self.subTest(class_name=class_name):
                self.login_as(class_name=class_name)
                available = self.client.get(
                    '/api/school-reports/varnanatmak-nondi/settings'
                ).get_json()['subjects']['मराठी']
                self.assertEqual(len(available), 52)

    def test_demo_excel_import_never_saves_to_database(self):
        demo_file = self.make_excel_upload(['डेमो वाक्य १', 'डेमो वाक्य २'])
        response = self.client.post(
            '/api/school-reports/varnanatmak-nondi/settings/import',
            data={
                'subject': 'मराठी',
                'demo': '1',
                'file': (demo_file, 'phrases.xlsx'),
            },
            content_type='multipart/form-data',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['sentences'], [
            'डेमो वाक्य १', 'डेमो वाक्य २',
        ])
        self.assertEqual(self.note_sets.query.rows, [])

    def test_subject_sentence_sets_are_saved_per_department_and_year(self):
        self.assertEqual(
            self.client.get('/api/school-reports/varnanatmak-nondi/settings').status_code,
            401,
        )
        self.login_as()
        sentences = [f'वाक्य {index}' for index in range(1, 76)]
        response = self.client.post(
            '/api/school-reports/varnanatmak-nondi/settings',
            json={'subject': 'पर्यावरण अभ्यास', 'sentences': sentences},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.note_sets.query.rows[0].academic_year, '2026-27')
        self.assertEqual(self.note_sets.query.rows[0].department, 'SCSHS')

        saved = self.client.get(
            '/api/school-reports/varnanatmak-nondi/settings'
        ).get_json()['subjects']
        self.assertEqual(saved['पर्यावरण अभ्यास'], sentences)

        self.login_as(department='SCSSV')
        other_department = self.client.get(
            '/api/school-reports/varnanatmak-nondi/settings'
        ).get_json()['subjects']
        self.assertEqual(other_department.get('पर्यावरण अभ्यास', []), [])

        self.login_as(department='SCSHS', year='2025-26')
        other_year = self.client.get(
            '/api/school-reports/varnanatmak-nondi/settings'
        ).get_json()['subjects']
        self.assertEqual(other_year['पर्यावरण अभ्यास'], [])

    def test_english_subject_label_can_use_existing_marathi_sentence_bank(self):
        self.login_as(class_name='7th A')
        for subject_name in ('science', 'विज्ञान'):
            self.subject_model.query.rows.append(type(
                'SubjectRow', (), {
                    'standard': '7th',
                    'division': 'A',
                    'department': 'SCSHS',
                    'is_active': True,
                    'name': subject_name,
                })())
        sentence = 'विज्ञानातील संकल्पना समजून घेतो.'
        self.note_sets.query.rows.append(self.note_sets(
            department='SCSHS',
            academic_year='2026-27',
            subject='विज्ञान',
            sentences_json=json.dumps([sentence], ensure_ascii=False),
        ))

        response = self.client.get('/api/school-reports/varnanatmak-nondi/settings')
        self.assertEqual(response.status_code, 200)
        subjects = response.get_json()['subjects']
        self.assertEqual(subjects['science'], [sentence])
        self.assertEqual(subjects['विज्ञान'], [sentence])

    def test_saving_fewer_or_zero_sentences_keeps_removals_from_reappearing(self):
        self.login_as()
        initial = ['जुने वाक्य १', 'जुने वाक्य २', 'जुने वाक्य ३']
        saved = self.client.post(
            '/api/school-reports/varnanatmak-nondi/settings',
            json={'subject': 'पर्यावरण अभ्यास', 'sentences': initial},
        )
        self.assertEqual(saved.status_code, 200)

        removed_one = self.client.post(
            '/api/school-reports/varnanatmak-nondi/settings',
            json={'subject': 'पर्यावरण अभ्यास', 'sentences': ['जुने वाक्य १']},
        )
        self.assertEqual(removed_one.status_code, 200)
        current = self.client.get(
            '/api/school-reports/varnanatmak-nondi/settings'
        ).get_json()['subjects']['पर्यावरण अभ्यास']
        self.assertEqual(current, ['जुने वाक्य १'])

        removed_all = self.client.post(
            '/api/school-reports/varnanatmak-nondi/settings',
            json={'subject': 'पर्यावरण अभ्यास', 'sentences': []},
        )
        self.assertEqual(removed_all.status_code, 200)
        current = self.client.get(
            '/api/school-reports/varnanatmak-nondi/settings'
        ).get_json()['subjects']['पर्यावरण अभ्यास']
        self.assertEqual(current, [])

    def test_student_notes_reload_and_blank_save_never_erases_existing_rows(self):
        self.login_as()
        notes = [{
            'roll_no': '7',
            'student_name': 'पहिला विद्यार्थी',
            'subject': 'मराठी',
            'sentences': [f'पहिले {index}' for index in range(1, 6)],
        }, {
            'roll_no': '7',
            'student_name': 'पहिला विद्यार्थी',
            'subject': 'हिंदी / संस्कृत',
            'sentences': [f'हिंदी {index}' for index in range(1, 7)],
        }, {
            'roll_no': '7',
            'student_name': 'दुसरा विद्यार्थी',
            'subject': 'मराठी',
            'sentences': [f'दुसरे {index}' for index in range(1, 7)],
        }]
        response = self.client.post(
            '/api/school-reports/varnanatmak-nondi/records',
            json={'notes': notes},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['saved_count'], 3)

        saved = self.client.get(
            '/api/school-reports/varnanatmak-nondi/records?term=first'
        ).get_json()['notes']
        self.assertEqual(len(saved), 3)
        first_student_notes = [
            note for note in saved
            if note['student_key'] == descriptive_note_identity_key(
                '7', 'पहिला विद्यार्थी'
            )
        ]
        self.assertEqual(len(first_student_notes), 2)
        self.assertEqual(
            {note['subject']: len(note['sentences']) for note in first_student_notes},
            {'मराठी': 5, 'हिंदी / संस्कृत': 6},
        )
        self.assertEqual(
            [note['subject'] for note in first_student_notes],
            ['मराठी', 'हिंदी / संस्कृत'],
        )
        self.assertEqual(
            first_student_notes[0]['student_key'],
            first_student_notes[1]['student_key'],
        )
        self.assertEqual(len({note['student_key'] for note in saved}), 2)

        # A later save may include only one student's one subject; omitted
        # students and subjects must remain unchanged.
        single_student_save = self.client.post(
            '/api/school-reports/varnanatmak-nondi/records',
            json={'notes': [{
                'roll_no': '7',
                'student_name': 'पहिला विद्यार्थी',
                'subject': 'मराठी',
                'sentences': ['नवीन मराठी १', 'नवीन मराठी २'],
            }]},
        )
        self.assertEqual(single_student_save.status_code, 200)
        saved_after_single = self.client.get(
            '/api/school-reports/varnanatmak-nondi/records?term=first'
        ).get_json()['notes']
        self.assertEqual(len(saved_after_single), 3)
        saved_lookup = {
            (note['student_key'], note['subject']): note['sentences']
            for note in saved_after_single
        }
        first_key = descriptive_note_identity_key('7', 'पहिला विद्यार्थी')
        second_key = descriptive_note_identity_key('7', 'दुसरा विद्यार्थी')
        self.assertEqual(
            saved_lookup[(first_key, 'मराठी')],
            ['नवीन मराठी १', 'नवीन मराठी २'],
        )
        self.assertEqual(
            saved_lookup[(first_key, 'हिंदी / संस्कृत')],
            [f'हिंदी {index}' for index in range(1, 7)],
        )
        self.assertEqual(
            saved_lookup[(second_key, 'मराठी')],
            [f'दुसरे {index}' for index in range(1, 7)],
        )

        second_term_notes = [{
            'roll_no': '7',
            'student_name': 'पहिला विद्यार्थी',
            'subject': 'मराठी',
            'sentences': [f'द्वितीय सत्र {index}' for index in range(1, 6)],
        }]
        second_save = self.client.post(
            '/api/school-reports/varnanatmak-nondi/records',
            json={'term': 'second', 'notes': second_term_notes},
        )
        self.assertEqual(second_save.status_code, 200)
        self.assertEqual(second_save.get_json()['term'], 'second')
        second_saved = self.client.get(
            '/api/school-reports/varnanatmak-nondi/records?term=second'
        ).get_json()['notes']
        self.assertEqual(len(second_saved), 1)
        self.assertEqual(
            second_saved[0]['sentences'],
            [f'द्वितीय सत्र {index}' for index in range(1, 6)],
        )
        first_saved_again = self.client.get(
            '/api/school-reports/varnanatmak-nondi/records?term=first'
        ).get_json()['notes']
        first_marathi = next(
            note for note in first_saved_again
            if note['student_key'] == descriptive_note_identity_key(
                '7', 'पहिला विद्यार्थी'
            ) and note['subject'] == 'मराठी'
        )
        self.assertEqual(
            first_marathi['sentences'],
            ['नवीन मराठी १', 'नवीन मराठी २'],
        )

        blank_save = self.client.post(
            '/api/school-reports/varnanatmak-nondi/records',
            json={'notes': []},
        )
        self.assertEqual(blank_save.status_code, 200)
        saved_again = self.client.get(
            '/api/school-reports/varnanatmak-nondi/records?term=first'
        ).get_json()['notes']
        self.assertEqual(len(saved_again), 3)

        self.login_as(class_name='6th A')
        self.assertEqual(
            self.client.get('/api/school-reports/varnanatmak-nondi/records')
            .get_json()['notes'],
            [],
        )

    def test_legacy_student_notes_stay_under_first_term_only(self):
        self.login_as()
        self.student_notes.query.rows.append(self.student_notes(
            department='SCSHS',
            academic_year='2026-27',
            class_name='5th A',
            roll_no='11',
            student_key='legacy:21',
            subject='मराठी',
            group_code='अ',
            sentence='जुनी जतन केलेली नोंद',
            sentences_json=json.dumps(['जुनी जतन केलेली नोंद'], ensure_ascii=False),
        ))

        first = self.client.get(
            '/api/school-reports/varnanatmak-nondi/records?term=first'
        ).get_json()
        second = self.client.get(
            '/api/school-reports/varnanatmak-nondi/records?term=second'
        ).get_json()
        self.assertEqual(len(first['notes']), 1)
        self.assertTrue(first['notes'][0]['legacy'])
        self.assertEqual(first['notes'][0]['term'], 'first')
        self.assertEqual(second['notes'], [])

    def test_notes_api_rejects_unknown_term_values(self):
        self.login_as()
        invalid_get = self.client.get(
            '/api/school-reports/varnanatmak-nondi/records?term=annual'
        )
        invalid_post = self.client.post(
            '/api/school-reports/varnanatmak-nondi/records',
            json={'term': 'annual', 'notes': []},
        )
        self.assertEqual(invalid_get.status_code, 400)
        self.assertEqual(invalid_post.status_code, 400)

    def test_custom_subjects_are_limited_to_the_signed_in_class_and_department(self):
        self.login_as()
        custom_note = {
            'roll_no': '1',
            'student_name': 'विद्यार्थी',
            'subject': 'पर्यावरण अभ्यास',
            'sentences': [f'नोंद {index}' for index in range(1, 6)],
        }
        response = self.client.post(
            '/api/school-reports/varnanatmak-nondi/records',
            json={'notes': [custom_note]},
        )
        self.assertEqual(response.status_code, 200)

        self.login_as(department='SCSHS', class_name='6th A')
        denied_other_class = self.client.post(
            '/api/school-reports/varnanatmak-nondi/records',
            json={'notes': [custom_note]},
        )
        self.assertEqual(denied_other_class.status_code, 400)

        self.login_as(department='SCSSV')
        denied_other_department = self.client.post(
            '/api/school-reports/varnanatmak-nondi/records',
            json={'notes': [custom_note]},
        )
        self.assertEqual(denied_other_department.status_code, 400)


if __name__ == '__main__':
    unittest.main()
