"""Exercise the real report route with a production-shaped, read-only fixture."""
import ast
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
import json
import unittest

from flask import Flask, abort, render_template, request, session, template_rendered


ROOT = Path(__file__).resolve().parents[1]


class ReadOnlyQuery:
    def __init__(self, rows):
        self.rows = rows

    def filter_by(self, **filters):
        return ReadOnlyQuery([
            row for row in self.rows
            if all(getattr(row, key, None) == value for key, value in filters.items())
        ])

    def order_by(self, *columns):
        return self

    def all(self):
        return list(self.rows)

    def first(self):
        return self.rows[0] if self.rows else None


class DepartmentReportRouteTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask('report-regression', root_path=str(ROOT),
                         template_folder=str(ROOT / 'templates'))
        self.app.secret_key = 'test-session-only'
        self.original = SimpleNamespace(
            id=45, teacher_username='former', class_name='8th A',
            standard='8th', division='A', department='SCSHS', is_active=True,
            file_name='original.json', student_json_data=json.dumps([
                {'roll_no': str(i), 'english_name': f'Original Student {i}'}
                for i in range(1, 54)]))
        self.other = SimpleNamespace(
            id=96, teacher_username='other', class_name='8th A',
            standard='8th', division='A', department='SCSHS', is_active=True,
            file_name='other.json', student_json_data=json.dumps([
                {'roll_no': str(i), 'english_name': f'Different Student {i}'}
                for i in range(1, 45)]))
        self.marks = [
            SimpleNamespace(
                roll_no=str(i), name=f'Original Student {i}',
                standard='8th', division='A', department='SCSHS',
                test_no='चाचणी 1', subject='MARATHI', marks=i % 20 + 1,
                status='', saved_at=datetime(2025, 10, 8))
            for i in range(1, 53)]
        self.source_before = (
            self.original.student_json_data, self.other.student_json_data)
        globals_ = {
            'app': self.app, 'session': session, 'request': request,
            'abort': abort, 'render_template': render_template, 'datetime': datetime,
            'cur_report_year': lambda: session.get('report_year', '2025-26'),
            '_canonical_report_roster': lambda rows, dept: [
                dict(row, _storage_index=i, _report_name=row['english_name'],
                     display_roll=i + 1)
                for i, row in enumerate(rows)],
        }
        sources = {
            'StudentData': [self.original, self.other],
            'TeacherLogin': [],
            'GhatakMarks': self.marks,
            'FirstTermMarks': [], 'SecondTermMarks': [], 'AkarikSankalitMarks': [],
            'Subject': [SimpleNamespace(
                standard='8th', division='A', department='SCSHS',
                is_active=True, name='मराठी', max_marks=20)],
            'Department': [],
        }
        for name, rows in sources.items():
            globals_[name] = type(name, (), {
                'query': ReadOnlyQuery(rows), 'standard': 'standard',
                'division': 'division',
            })
        # Compile the actual functions without importing the application's
        # startup/migrations or attaching a database to the regression test.
        tree = ast.parse((ROOT / 'organization_app.py').read_text())
        names = {
            'department_summary_preview', '_student_name_identity_key',
            '_resolve_marks_entries_to_roster',
        }
        functions = [node for node in tree.body
                     if isinstance(node, ast.FunctionDef) and node.name in names]
        for function in functions:
            function.decorator_list = []
        exec(compile(ast.Module(body=functions, type_ignores=[]),
                     str(ROOT / 'organization_app.py'), 'exec'), globals_)
        self.app.add_url_rule(
            '/school-reports/department-summary-preview',
            view_func=globals_['department_summary_preview'])
        self.captured = []
        self.collect = lambda sender, template, context, **extra: self.captured.append(context)
        template_rendered.connect(self.collect, self.app)
        self.client = self.app.test_client()
        with self.client.session_transaction(base_url='https://report-test.invalid') as sess:
            sess['user_department'] = 'SCSHS'
            sess['report_year'] = '2025-26'

    def tearDown(self):
        template_rendered.disconnect(self.collect, self.app)

    def get_report(self):
        return self.client.get(
            '/school-reports/department-summary-preview?exam=ghatak_1&group=school',
            base_url='https://report-test.invalid')

    def test_teacher_reassignment_does_not_block_saved_8th_a_report(self):
        response = self.get_report()
        self.assertEqual(response.status_code, 200)
        context = self.captured[-1]
        self.assertEqual(context['summary'][0]['students'], 53)
        self.assertEqual(context['summary'][0]['present'], 52)
        self.assertEqual(context['summary'][0]['unentered'], 1)
        self.assertEqual(context['roster_issues'], [])
        html = response.get_data(as_text=True)
        self.assertEqual(html.count('<section class="page'), 4)
        self.assertEqual(html.count('<button'), 1)
        self.assertNotIn('href="/school-reports"', html)
        self.assertEqual(self.source_before, (
            self.original.student_json_data, self.other.student_json_data))

    def test_truly_unresolved_class_is_inline_not_a_replacement_dashboard(self):
        for mark in self.marks:
            mark.name = 'Student not present in either roster'
        response = self.get_report()
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('अहवाल अपूर्ण:', html)
        self.assertEqual(html.count('<section class="page'), 4)
        self.assertNotIn('href="/school-reports"', html)
        self.assertEqual(self.captured[-1]['totals']['students'], 0)
        self.assertEqual(self.source_before, (
            self.original.student_json_data, self.other.student_json_data))


if __name__ == '__main__':
    unittest.main()
