"""Exercise the descriptive-notes roster route with an isolated fixture."""
import ast
import json
import os
import unittest
from pathlib import Path

from flask import Flask, abort, flash, redirect, request, session
from werkzeug.exceptions import NotFound

from descriptive_notes_utils import (
    DESCRIPTIVE_NOTE_SUBJECTS,
    build_descriptive_note_students,
)


ROOT = Path(__file__).resolve().parents[1]


class RowsQuery:
    def __init__(self, rows):
        self.rows = list(rows)

    def filter_by(self, **filters):
        return self

    def order_by(self, *_columns):
        return self

    def all(self):
        return list(self.rows)


class DescriptiveNotesRosterRouteTests(unittest.TestCase):
    def test_page_uses_class_roster_even_when_no_marks_exist(self):
        app = Flask('descriptive-notes-roster-test')
        app.secret_key = 'test-only'

        class SubjectRow:
            id = 1
            name = 'पर्यावरण अभ्यास'

        class Subject:
            id = 'id'
            query = RowsQuery([SubjectRow()])

        class Roster:
            student_json_data = json.dumps([
                {'roll_no': '4', 'name': 'रोहन पाटील'},
                {'roll_no': '9', 'name': 'सई देशमुख', 'gender': 'Female'},
            ], ensure_ascii=False)

        captured = {}
        globals_ = {
            'session': session,
            'json': json,
            'flash': flash,
            'redirect': redirect,
            'request': request,
            '_session_teacher_assignment_authorized': lambda: True,
            '_report_class_parts': lambda value: tuple(
                (str(value).split(' ', 1) + ['A'])[:2]
            ),
            '_teacher_roster_record': lambda *_args: Roster(),
            '_canonical_report_roster': lambda rows, _department: rows,
            'build_descriptive_note_students': build_descriptive_note_students,
            'DESCRIPTIVE_NOTE_SUBJECTS': DESCRIPTIVE_NOTE_SUBJECTS,
            'Subject': Subject,
            'cur_report_year': lambda: '2026-27',
            'render_template': lambda template, **context: captured.update(
                {'template': template, **context}
            ) or context,
        }
        tree = ast.parse((ROOT / 'organization_app.py').read_text())
        route_names = {
            '_descriptive_note_page_data',
            '_descriptive_note_teacher_context',
            'varnanatmak_nondi',
            'descriptive_note_settings_page',
            'descriptive_note_student_page',
        }
        routes = [
            node for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name in route_names
        ]
        for route in routes:
            route.decorator_list = []
        exec(
            compile(ast.Module(body=routes, type_ignores=[]), '<test-route>', 'exec'),
            globals_,
        )

        with app.test_request_context('/school-reports/varnanatmak-nondi'):
            session.update({
                'teacher_logged_in': True,
                'teacher_username': 'teacher1',
                'teacher_class': '5th A',
                'teacher_department': 'SCSHS',
                'user_department': 'SCSHS',
            })
            globals_['varnanatmak_nondi']()

        self.assertEqual([student['roll_no'] for student in captured['students']], ['4', '9'])
        self.assertEqual(captured['template'], 'varnanatmak_nondi_list.html')
        self.assertEqual(captured['students'][0]['identity_name'], 'रोहन पाटील')
        self.assertEqual(captured['students'][1]['gender'], 'Female')
        self.assertEqual(captured['teacher_class'], '5th A')

        with app.test_request_context(
            '/school-reports/varnanatmak-nondi/settings?term=second'
        ):
            session.update({
                'teacher_logged_in': True,
                'teacher_username': 'teacher1',
                'teacher_class': '5th A',
                'teacher_department': 'SCSHS',
                'user_department': 'SCSHS',
            })
            globals_['descriptive_note_settings_page']()
        self.assertEqual(captured['template'], 'descriptive_note_settings.html')
        self.assertEqual(captured['subject_names'], ['पर्यावरण अभ्यास'])
        self.assertEqual(captured['note_term'], 'second')

        selected_student = captured['students'][0]
        with app.test_request_context(
            f"/school-reports/varnanatmak-nondi/student/{selected_student['student_key']}?term=second"
        ):
            session.update({
                'teacher_logged_in': True,
                'teacher_username': 'teacher1',
                'teacher_class': '5th A',
                'teacher_department': 'SCSHS',
                'user_department': 'SCSHS',
            })
            globals_['descriptive_note_student_page'](selected_student['student_key'])
        self.assertEqual(captured['students'], [selected_student])
        self.assertEqual(captured['template'], 'varnanatmak_nondi.html')
        self.assertEqual(captured['note_term'], 'second')
        self.assertEqual(captured['subject_names'], ['पर्यावरण अभ्यास'])

    def test_demo_route_uses_fake_students_and_is_not_available_on_production_host(self):
        app = Flask('descriptive-notes-demo-test')
        captured = {}
        globals_ = {
            'request': request,
            'abort': abort,
            'os': os,
            'render_template': lambda _template, **context: captured.update(context) or context,
            'build_descriptive_note_students': build_descriptive_note_students,
            'DESCRIPTIVE_NOTE_SUBJECTS': DESCRIPTIVE_NOTE_SUBJECTS,
        }
        tree = ast.parse((ROOT / 'organization_app.py').read_text())
        names = {'_is_replit_development_preview', 'varnanatmak_nondi_demo'}
        functions = [
            node for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name in names
        ]
        for function in functions:
            function.decorator_list = []
        exec(
            compile(ast.Module(body=functions, type_ignores=[]), '<test-demo-route>', 'exec'),
            globals_,
        )

        preview_host = (
            os.environ.get('REPLIT_DEV_DOMAIN')
            or 'workspace.pike.replit.dev'
        ).removeprefix('https://').split('/', 1)[0].split(':', 1)[0]
        with app.test_request_context(
            '/school-reports/varnanatmak-nondi/demo',
            base_url=f'https://{preview_host}',
        ):
            globals_['varnanatmak_nondi_demo']()

        self.assertTrue(captured['demo_mode'])
        self.assertEqual(
            [student['roll_no'] for student in captured['students']],
            ['D-01', 'D-02', 'D-03'],
        )
        self.assertEqual(captured['students'][1]['gender'], 'Female')
        self.assertEqual(captured['students'][1]['name'], 'डेमो विद्यार्थिनी २')
        self.assertEqual(len(captured['demo_sentences']['मराठी']), 10)
        self.assertEqual(
            captured['demo_sentences']['मराठी'][:2],
            [
                'अक्षर ऐकून शब्दातील अक्षर ओळखतो.',
                'चित्र पाहून शब्द सांगतो.',
            ],
        )

        with app.test_request_context(
            '/school-reports/varnanatmak-nondi/demo',
            base_url='https://ssmportal.net',
        ):
            with self.assertRaises(NotFound):
                globals_['varnanatmak_nondi_demo']()


if __name__ == '__main__':
    unittest.main()
