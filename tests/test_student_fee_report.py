"""The class fee page is a strictly read-only view of the synced roster."""
import ast
import json
import unittest
from pathlib import Path

from flask import Flask, flash, jsonify, redirect, render_template, request, session
from flask_sqlalchemy import SQLAlchemy


class StudentFeeReportTest(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__, template_folder=str(Path('templates').resolve()))
        self.app.config.update(SECRET_KEY='isolated-test', SQLALCHEMY_DATABASE_URI='sqlite://')
        self.db = SQLAlchemy(self.app)
        db = self.db

        class StudentData(db.Model):
            id = db.Column(db.Integer, primary_key=True)
            teacher_username = db.Column(db.String(80))
            class_name = db.Column(db.String(20))
            department = db.Column(db.String(20))
            academic_year = db.Column(db.String(20))
            is_active = db.Column(db.Boolean)
            student_json_data = db.Column(db.Text)

        self.StudentData = StudentData
        self.namespace = dict(
            app=self.app, session=session, flash=flash, redirect=redirect,
            render_template=render_template, request=request, jsonify=jsonify,
            StudentData=StudentData, _session_teacher_assignment_authorized=lambda: True,
            cur_report_year=lambda: '2026-27', json=json, re=__import__('re'),
        )
        source = ast.parse(Path('organization_app.py').read_text())
        route = next(n for n in source.body if isinstance(n, ast.FunctionDef)
                     and n.name == 'school_reports_student_fee')
        exec(compile(ast.Module(body=[route], type_ignores=[]), '<student-fee-route>', 'exec'),
             self.namespace)
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        self.client = self.app.test_client()
        self.rows = [
            {'source': 'feedesk', 'marathi_name': 'Student Two', 'roll_no': '2',
             'gr_no': 'G2', 'fee_category': 'शैक्षणिक फी',
             'fee_paid': '1,250', 'fee_remaining': '750'},
            {'source': 'feedesk', 'english_name': 'Student One', 'roll_no': '1',
             'gr_no': 'G1', 'fee_type_name': 'Hostel', 'fee_paid': '500', 'fee_remaining': '0'},
            {'source': 'manual', 'marathi_name': 'Do Not Include', 'fee_paid': '9999',
             'fee_remaining': '1'},
        ]
        self.original_json = json.dumps(self.rows)
        db.session.add(StudentData(
            teacher_username='teacher-a', class_name='5th A', department='SCSHS',
            academic_year='2026-27', is_active=True, student_json_data=self.original_json))
        # Similar records in another class, school, year, and teacher must not leak in.
        for username, cls, dept, year, name in [
                ('teacher-b', '5th B', 'SCSHS', '2026-27', 'Other class'),
                ('teacher-a', '5th A', 'JBS', '2026-27', 'Other department'),
                ('teacher-a', '5th A', 'SCSHS', '2025-26', 'Other year'),
                ('teacher-c', '5th A', 'SCSHS', '2026-27', 'Other teacher')]:
            db.session.add(StudentData(
                teacher_username=username, class_name=cls, department=dept,
                academic_year=year, is_active=True,
                student_json_data=json.dumps([{'source': 'feedesk', 'marathi_name': name,
                                               'fee_paid': '100000'}])))
        db.session.commit()

    def tearDown(self):
        self.db.session.remove()
        self.db.drop_all()
        self.ctx.pop()

    def login(self, *, dept='SCSHS', cls='5th A', username='teacher-a'):
        with self.client.session_transaction() as state:
            state.update(teacher_logged_in=True, teacher_department=dept,
                         logged_in_department=dept, teacher_class=cls,
                         teacher_username=username)

    def test_current_class_only_shows_synced_fee_data_and_calculates_totals(self):
        self.login()
        before = self.StudentData.query.filter_by(
            teacher_username='teacher-a', class_name='5th A',
            department='SCSHS', academic_year='2026-27').first().student_json_data
        response = self.client.get('/school-reports/student-fee')
        self.assertEqual(response.status_code, 200)
        self.assertIn('विद्यार्थी फी तपशील'.encode(), response.data)
        self.assertIn('₹ 2,500.00</div>'.encode(), response.data)
        self.assertIn('₹ 1,750.00</div>'.encode(), response.data)
        self.assertIn('₹ 750.00</div>'.encode(), response.data)
        self.assertIn(b'>2,000.00</td>', response.data)
        self.assertIn('शैक्षणिक फी'.encode(), response.data)
        self.assertIn(b'Hostel', response.data)
        self.assertNotIn(b'Do Not Include', response.data)
        self.assertNotIn(b'Other class', response.data)
        after = self.StudentData.query.filter_by(
            teacher_username='teacher-a', class_name='5th A',
            department='SCSHS', academic_year='2026-27').first().student_json_data
        self.assertEqual(before, after)

    def test_no_login_redirects_to_teacher_login(self):
        response = self.client.get('/school-reports/student-fee')
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, '/teacher-login')

    def test_department_context_mismatch_is_rejected(self):
        self.login(dept='SCSHS')
        with self.client.session_transaction() as state:
            state['logged_in_department'] = 'JBS'
        response = self.client.get('/school-reports/student-fee')
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, '/login')

    def test_fee_report_page_is_removed_from_coming_soon_placeholder(self):
        source = Path('organization_app.py').read_text()
        block = source[source.index('_COMING_SOON_PAGES ='):source.index('def _school_reports_coming_soon')]
        self.assertNotIn("'student-fee'", block)
        self.assertTrue(Path('templates/report_student_fee.html').exists())


if __name__ == '__main__':
    unittest.main()
