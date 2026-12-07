"""Exercise the descriptive-note API without opening the project's database."""
import ast
import json
import unittest
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, request, session

from descriptive_notes_utils import (
    DESCRIPTIVE_NOTE_GROUPS,
    DESCRIPTIVE_NOTE_SUBJECTS,
    descriptive_note_identity_key,
    normalize_descriptive_note_items,
    normalize_descriptive_note_sentences,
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
        globals_ = {
            'session': session,
            'request': request,
            'jsonify': jsonify,
            'json': json,
            'datetime': datetime,
            'app': None,
            'db': MemoryDB(),
            'DescriptiveNoteSet': DescriptiveNoteSet,
            'DescriptiveSubjectNoteSet': DescriptiveSubjectNoteSet,
            'DescriptiveStudentNote': DescriptiveStudentNote,
            'Subject': Subject,
            'DESCRIPTIVE_NOTE_GROUPS': DESCRIPTIVE_NOTE_GROUPS,
            'DESCRIPTIVE_NOTE_SUBJECTS': DESCRIPTIVE_NOTE_SUBJECTS,
            'normalize_descriptive_note_sentences': normalize_descriptive_note_sentences,
            'normalize_descriptive_note_items': normalize_descriptive_note_items,
            'descriptive_note_identity_key': descriptive_note_identity_key,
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
        self.note_sets = DescriptiveSubjectNoteSet
        self.student_notes = DescriptiveStudentNote
        self.client = self.app.test_client()

    def login_as(self, department='SCSHS', class_name='5th A', year='2026-27'):
        with self.client.session_transaction() as signed_session:
            signed_session['teacher_logged_in'] = True
            signed_session['teacher_username'] = 'teacher1'
            signed_session['teacher_class'] = class_name
            signed_session['teacher_department'] = department
            signed_session['report_year'] = year

    def test_subject_sentence_sets_are_saved_per_department_and_year(self):
        self.assertEqual(
            self.client.get('/api/school-reports/varnanatmak-nondi/settings').status_code,
            401,
        )
        self.login_as()
        response = self.client.post(
            '/api/school-reports/varnanatmak-nondi/settings',
            json={
                'subject': 'पर्यावरण अभ्यास',
                'sentences': [f'वाक्य {index}' for index in range(1, 52)],
            },
        )
        self.assertEqual(response.status_code, 400)

        sentences = [f'वाक्य {index}' for index in range(1, 51)]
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
            '/api/school-reports/varnanatmak-nondi/records'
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
            first_student_notes[0]['student_key'],
            first_student_notes[1]['student_key'],
        )
        self.assertEqual(len({note['student_key'] for note in saved}), 2)

        blank_save = self.client.post(
            '/api/school-reports/varnanatmak-nondi/records',
            json={'notes': []},
        )
        self.assertEqual(blank_save.status_code, 200)
        saved_again = self.client.get(
            '/api/school-reports/varnanatmak-nondi/records'
        ).get_json()['notes']
        self.assertEqual(len(saved_again), 3)

        self.login_as(class_name='6th A')
        self.assertEqual(
            self.client.get('/api/school-reports/varnanatmak-nondi/records')
            .get_json()['notes'],
            [],
        )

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
