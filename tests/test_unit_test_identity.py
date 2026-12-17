"""Duplicate source rolls must not share saved marks or overwrite one another."""
import ast
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from flask import Flask, jsonify, request, session, render_template
from flask_sqlalchemy import SQLAlchemy

from unit_test_identity import (
    roster_key, unit_marks_identity, prepare_unit_marks_save,
)


ROOT = Path(__file__).resolve().parents[1]
db = SQLAlchemy()


class Mark(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    roll_no = db.Column(db.String(20), nullable=False)
    name = db.Column(db.String(100))
    standard = db.Column(db.String(20))
    division = db.Column(db.String(20))
    department = db.Column(db.String(20))
    academic_year = db.Column(db.String(20), default='2026-27')
    test_no = db.Column(db.String(20))
    subject = db.Column(db.String(50))
    marks = db.Column(db.Integer)
    grade = db.Column(db.String(10))
    status = db.Column(db.String(20))
    saved_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint(
        'roll_no', 'standard', 'division', 'department', 'academic_year',
        'test_no', 'subject'),)


class ConfiguredSubject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50))
    standard = db.Column(db.String(20))
    division = db.Column(db.String(20))
    department = db.Column(db.String(20))
    academic_year = db.Column(db.String(20), default='2026-27')
    exam_type = db.Column(db.String(50), default='घटक चाचणी')
    is_active = db.Column(db.Boolean, default=True)


class YearScopedModel:
    """Mirror the app's year-scoped ORM listener without importing app startup."""
    def __init__(self, model):
        self.model = model

    @property
    def query(self):
        return self.model.query.filter_by(academic_year='2026-27')

    def __getattr__(self, key):
        return getattr(self.model, key)

    def __call__(self, **values):
        return self.model(**values)


def canonical(rows, dept):
    return [dict(row, _storage_index=i, _report_name=row['english_name'],
                 display_roll=i + 1)
            for i, row in enumerate(rows)]


class UnitTestDuplicateRollTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask('unit-identity-tests', template_folder=str(ROOT / 'templates'))
        self.app.secret_key = 'isolated-test-only'
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite://'
        db.init_app(self.app)
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        self.roster = [
            dict(roll_no='28', english_name='Patil Riya Arun'),
            dict(roll_no='28', english_name='Jadhav Amit Mohan'),
        ]
        self.record = SimpleNamespace(student_json_data=json.dumps(self.roster))
        base = dict(roll_no='28', name='Patil Riya Arun', standard='5th',
                    division='A', department='SCSHS', test_no='चाचणी 2',
                    subject='Marathi', marks=12, status='उत्तीर्ण')
        db.session.add_all([
            Mark(**base),
            Mark(**dict(base, department='MES', marks=19)),
            Mark(**dict(base, academic_year='2025-26', marks=18)),
            Mark(**dict(base, test_no='चाचणी 1', marks=17)),
        ])
        db.session.add(ConfiguredSubject(
            name='Marathi', standard='5th', division='A', department='SCSHS'))
        db.session.commit()
        self.globals = {
            'jsonify': jsonify, 'request': request, 'session': session,
            'json': json, 'db': db,
            'GhatakMarks': YearScopedModel(Mark),
            'Subject': YearScopedModel(ConfiguredSubject),
            'LEGACY_REPORT_YEAR': '2025-26',
            'cur_report_year': lambda: '2026-27',
            '_session_teacher_assignment_authorized': lambda: True,
            '_teacher_roster_record': lambda *args: self.record,
            '_canonical_report_roster': canonical,
            '_order_report_subjects': lambda names: list(dict.fromkeys(names)),
            'get_grade': lambda *args: 'D',
            'unit_roster_key': roster_key,
            'unit_marks_identity': unit_marks_identity,
            'prepare_unit_marks_save': prepare_unit_marks_save,
        }
        names = {
            '_student_name_identity_key', '_resolve_marks_entries_to_roster',
            '_normalize_unit_subject_name', '_report_class_parts', 'get_students_api',
            'get_unit_test_marks', 'save_ghatak_marks',
            'calculate_class_statistics_from_session', 'load_student_saved_marks',
        }
        functions = [node for node in ast.parse(
            (ROOT / 'organization_app.py').read_text()).body
            if isinstance(node, ast.FunctionDef) and node.name in names]
        for node in functions:
            node.decorator_list = []
        exec(compile(ast.Module(body=functions, type_ignores=[]),
                     'organization_app.py', 'exec'), self.globals)
        for route, function, methods in (
                ('/api/get-students', 'get_students_api', ['GET']),
                ('/api/get-unit-test-marks', 'get_unit_test_marks', ['GET']),
                ('/api/save-ghatak-marks', 'save_ghatak_marks', ['POST'])):
            self.app.add_url_rule(
                route, view_func=self.globals[function], methods=methods)
        self.client = self.app.test_client()
        with self.client.session_transaction() as sess:
            sess.update(teacher_logged_in=True, teacher_username='fixture',
                        teacher_class='5th A', teacher_department='SCSHS',
                        report_year='2026-27')

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def report(self):
        response = self.client.get(
            '/api/get-unit-test-marks?standard=5th&division=A'
            '&test_no=चाचणी 2&subject=Marathi')
        self.assertEqual(response.status_code, 200)
        return response.get_json()

    def save(self, rows):
        return self.client.post('/api/save-ghatak-marks', json=dict(
            standard='5th', division='A', test_no='चाचणी 2',
            subject='Marathi', marks_data=rows))

    def snapshot(self):
        return [(m.id, m.roll_no, m.name, m.marks, m.academic_year,
                 m.department, m.test_no) for m in Mark.query.order_by(Mark.id)]

    def statistics(self):
        with self.app.test_request_context():
            session.update(teacher_username='fixture', teacher_class='5th A',
                           teacher_department='SCSHS', report_year='2026-27')
            with patch('glob.glob', return_value=[]):
                return self.globals['calculate_class_statistics_from_session'](
                    'चाचणी 2')

    def test_report_does_not_copy_saved_marks_to_duplicate_roll_student(self):
        report = self.report()
        rows = {row['name']: row for row in report['marks_data']}
        self.assertEqual(rows['Patil Riya Arun']['unit_subject_1'], 12)
        self.assertEqual(rows['Jadhav Amit Mohan']['total_marks'], 0)
        self.assertNotEqual(rows['Patil Riya Arun']['roll_no'],
                            rows['Jadhav Amit Mohan']['roll_no'])
        self.assertNotEqual(rows['Patil Riya Arun']['roster_key'],
                            rows['Jadhav Amit Mohan']['roster_key'])
        stats = self.statistics()['subjects']['Marathi']
        self.assertEqual((stats['appeared'], stats['absent'],
                          stats['not_entered']), (1, 0, 1))
        with self.app.test_request_context():
            html = render_template('class_statistics_report.html', data=dict(
                statistics=self.statistics(), teacher_class='5th A'))
        self.assertRegex(html, r'<strong>Absent</strong>[\s\S]*?<td>0</td>')
        self.assertRegex(html, r'<strong>गुण नोंद नाही</strong>[\s\S]*?<td>1</td>')

    def test_save_reload_and_pdf_stats_keep_both_students_independent(self):
        before = self.snapshot()
        response = self.save([
            dict(roll_no='28', roster_key='28::0',
                 name='Patil Riya Arun', marks=12),
            dict(roll_no='28', roster_key='28::1',
                 name='Jadhav Amit Mohan', marks=15),
        ])
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(self.snapshot()[:4], before)
        report = self.report()
        rows = {row['name']: row for row in report['marks_data']}
        self.assertEqual(rows['Patil Riya Arun']['unit_subject_1'], 12)
        self.assertEqual(rows['Jadhav Amit Mohan']['unit_subject_1'], 15)
        with self.app.test_request_context():
            session.update(teacher_class='5th A', teacher_department='SCSHS')
            individual = self.globals['load_student_saved_marks'](
                rows['Jadhav Amit Mohan']['roll_no'], '5th A', 'चाचणी 2')
        self.assertEqual([(s['name'], s['marks']) for s in individual],
                         [('Marathi', 15)])
        stats = self.statistics()['subjects']['Marathi']
        self.assertEqual((stats['appeared'], stats['absent'],
                          stats['not_entered']), (2, 0, 0))
        # Editing the new identity updates only that student's row.
        response = self.save([dict(
            roll_no=rows['Jadhav Amit Mohan']['roll_no'], roster_key='28::1',
            name='Jadhav Amit Mohan', marks=16)])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Mark.query.count(), 5)
        self.assertEqual(self.snapshot()[:4], before)

    def test_old_page_cannot_overwrite_or_copy_duplicate_roll_marks(self):
        before = self.snapshot()
        response = self.save([dict(
            roll_no='28', name='Jadhav Amit Mohan', marks=15)])
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.snapshot(), before)

    def test_another_class_cannot_be_saved_from_this_teacher_session(self):
        before = self.snapshot()
        response = self.client.post('/api/save-ghatak-marks', json=dict(
            standard='6th', division='A', test_no='चाचणी 2',
            subject='Marathi', marks_data=[dict(
                roll_no='28', name='Patil Riya Arun', marks=20)]))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.snapshot(), before)

    def test_new_duplicate_identity_is_stable_and_does_not_modify_roster(self):
        roster = canonical(self.roster, 'SCSHS')
        before = json.dumps(roster, sort_keys=True)
        identity = unit_marks_identity(roster[1], roster)
        self.assertLessEqual(len(identity), 20)
        reordered_name = dict(roster[1], english_name='Mohan Jadhav Amit')
        self.assertEqual(identity, unit_marks_identity(
            reordered_name, [roster[0], reordered_name]))
        self.assertEqual(json.dumps(roster, sort_keys=True), before)

    def test_entire_batch_rejected_before_any_student_is_updated(self):
        before = self.snapshot()
        response = self.save([
            dict(roll_no='28', roster_key='28::0',
                 name='Patil Riya Arun', marks=19),
            dict(roll_no='28', roster_key='28::0',
                 name='Jadhav Amit Mohan', marks=15),
        ])
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.snapshot(), before)

    def test_explicit_absence_is_separate_from_missing_marks(self):
        response = self.save([dict(
            roll_no='28', roster_key='28::1',
            name='Jadhav Amit Mohan', marks='A')])
        self.assertEqual(response.status_code, 200)
        stats = self.statistics()['subjects']['Marathi']
        self.assertEqual((stats['appeared'], stats['absent'],
                          stats['not_entered']), (1, 1, 0))

    def test_entry_screen_only_labels_the_matching_student_saved(self):
        students = self.client.get(
            '/api/get-students?standard=5th&division=A').get_json()
        report = self.report()
        template = (ROOT / 'templates/result_entry_tabs.html').read_text()
        source = re.search(
            r'        function unitStudentNameKey[\s\S]+?'
            r'(?=\n        function fillBatchMarks)', template).group(0)
        script = """
const assert = require('node:assert/strict');
const tbody = {innerHTML: ''};
const nodes = {ghatakStudents: tbody, ghatakTestNo: {value:'चाचणी 2'},
  ghatakSubject:{value:'Marathi'}, ghatakClass:{value:'5th A'},
  batchMarks:{value:20}};
global.document = {getElementById: id => nodes[id]};
global.parseMarksClass = () => ({standard:'5th',division:'A'});
global.getGradeForMarks = () => 'D';
global.getSubjectKey = () => 'unit_subject_1';
global.IS_MES_RESULT_ENTRY = false;
global.showSainikiGroup = () => {};
global.fetch = async url => ({ok:true, json:async () =>
  url.startsWith('/api/get-students?') ? STUDENTS : REPORT});
""" .replace('STUDENTS', json.dumps(students)).replace('REPORT', json.dumps(report))
        script += source + """
(async () => {
  await loadGhatakStudents(true);
  const rows = tbody.innerHTML.match(/<tr[\\s\\S]*?<\\/tr>/g);
  const saved = rows.find(r => r.includes('Patil Riya Arun'));
  const missing = rows.find(r => r.includes('Jadhav Amit Mohan'));
  assert(saved.includes('value="12"') && saved.includes('✓ Saved'));
  assert(missing.includes('value=""') && !missing.includes('✓ Saved'));
  assert(missing.includes('data-roster-key="28::1"'));
})().catch(e => {console.error(e);process.exit(1)});
"""
        result = subprocess.run(['node', '-e', script], text=True,
                                capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
