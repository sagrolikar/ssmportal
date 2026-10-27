"""The class fee page is a strictly read-only view of the synced roster."""
import ast
import json
import unittest
from pathlib import Path

from flask import Flask, flash, jsonify, redirect, render_template, request, session
from flask_sqlalchemy import SQLAlchemy
from student_name_utils import surname_first_student_name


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

        class ClassProfile(db.Model):
            id = db.Column(db.Integer, primary_key=True)
            profile_key = db.Column(db.String(120))
            school_name = db.Column(db.String(300))
            teacher_name = db.Column(db.String(200))

        class SkillStudent(db.Model):
            id = db.Column(db.Integer, primary_key=True)
            department = db.Column(db.String(50))
            name = db.Column(db.String(200))
            aadhaar = db.Column(db.String(20))
            student_class = db.Column(db.String(30))
            division = db.Column(db.String(30))
            fee_paid = db.Column(db.String(30))
            fee_remaining = db.Column(db.String(30))
            mobile = db.Column(db.String(15))

        self.StudentData = StudentData
        self.namespace = dict(
            app=self.app, session=session, flash=flash, redirect=redirect,
            render_template=render_template, request=request, jsonify=jsonify,
            StudentData=StudentData, ClassProfile=ClassProfile, SkillStudent=SkillStudent,
            _session_teacher_assignment_authorized=lambda: True,
            _report_class_parts=lambda value: (value.split(' ', 1)[0], value.split(' ', 1)[1]),
            _normalize_hostel_name=lambda value: (
                'सरदार वसतीगृह' if 'सरदार' in value else value),
            _strip_ku_jbs=lambda value: value,
            surname_first_student_name=surname_first_student_name,
            _first_name_first=lambda value: (
                ' '.join(str(value or '').strip().split()[1:] +
                         str(value or '').strip().split()[:1])
                if len(str(value or '').strip().split()) >= 2
                else str(value or '').strip()),
            CANONICAL_HOSTELS=('सरदार वसतीगृह',),
            cur_report_year=lambda: '2026-27', DEFAULT_REPORT_YEAR='2026-27',
            json=json, re=__import__('re'),
        )
        source = ast.parse(Path('organization_app.py').read_text())
        route = next(n for n in source.body if isinstance(n, ast.FunctionDef)
                     and n.name == 'school_reports_student_fee')
        roster_name = next(n for n in source.body if isinstance(n, ast.FunctionDef)
                           and n.name == '_report_disp_name')
        first_name_first = next(n for n in source.body if isinstance(n, ast.FunctionDef)
                                and n.name == '_first_name_first')
        exec(compile(ast.Module(body=[first_name_first, roster_name], type_ignores=[]),
                     '<student-name-policy>', 'exec'), self.namespace)
        exec(compile(ast.Module(body=[route], type_ignores=[]), '<student-fee-route>', 'exec'),
             self.namespace)
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        self.client = self.app.test_client()
        self.rows = [
            {'source': 'feedesk', 'marathi_name': 'मराठी नाव दोन',
             'english_name': 'English Name Two', 'roll_no': '2',
             'gr_no': 'G2', 'fee_category': 'शैक्षणिक फी',
             'fee_paid': '1,250', 'fee_remaining': '750',
             'hostel': 'सरदार वसतीगृह'},
            {'source': 'feedesk', 'english_name': 'Student One', 'roll_no': '1',
             'gr_no': 'G1', 'fee_type_name': 'पॅकेज फी',
             'fee_paid': '600', 'fee_remaining': '400', 'fee_total': '1000',
             'fee_breakdown': {
                 'regular': {'total': '200', 'paid': '100', 'remaining': '100'},
                  'skill': {'total': '800', 'paid': '500', 'remaining': '300'},
              }, 'receipt_numbers': ['NIY0001', 'PKG0001'],
              'fee_items': [{'key': '11', 'name': 'ग्रंथालय शुल्क',
                             'total': '200', 'paid': '100', 'remaining': '100'}]},
            {'source': 'feedesk', 'english_name': 'Paid Student', 'roll_no': '3',
             'gr_no': 'G3', 'fee_category': 'नियमित फी',
             'fee_paid': '1,000', 'fee_remaining': '0'},
            {'source': 'manual', 'marathi_name': 'Do Not Include', 'fee_paid': '9999',
             'fee_remaining': '1'},
        ]
        self.original_json = json.dumps(self.rows)
        db.session.add(StudentData(
            teacher_username='teacher-a', class_name='5th A', department='SCSHS',
            academic_year='2026-27', is_active=True, student_json_data=self.original_json))
        db.session.add(ClassProfile(
            profile_key='SCSHS_5th A', school_name='Test School', teacher_name='Test Teacher'))
        db.session.add(SkillStudent(
            department='SCSHS', name='Student One', student_class='5th', division='A',
            fee_paid='999999', fee_remaining='999999'))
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
        self.assertIn(b'English Name Two', response.data)
        self.assertNotIn('मराठी नाव दोन'.encode(), response.data)
        self.assertIn('₹ 4,000.00</div>'.encode(), response.data)
        self.assertIn('₹ 2,850.00</div>'.encode(), response.data)
        self.assertIn('₹ 1,150.00</div>'.encode(), response.data)
        self.assertIn(b'>2,000.00</td>', response.data)
        self.assertIn(b'>1,000.00</td>', response.data)
        self.assertIn(b'Test School', response.data)
        self.assertIn(b'Test Teacher', response.data)
        self.assertIn('सरदार वसतीगृह'.encode(), response.data)
        self.assertIn(b'class="hostel-row"', response.data)
        self.assertIn(b'class="fee-col fully-paid-fee"', response.data)
        self.assertNotIn(b'class="paid-row"', response.data)
        self.assertIn('एकूण फी (₹)'.encode(), response.data)
        self.assertIn('नियमित फी'.encode(), response.data)
        self.assertIn('कौशल्य फी'.encode(), response.data)
        self.assertIn(b'NIY0001, PKG0001', response.data)
        self.assertIn('वर्ग: 5th A'.encode(), response.data)
        self.assertGreaterEqual(response.data.count(b'>2,000.00'), 2)
        self.assertNotIn('रोल नं.'.encode(), response.data)
        self.assertNotIn(b'Do Not Include', response.data)
        self.assertNotIn(b'Other class', response.data)
        after = self.StudentData.query.filter_by(
            teacher_username='teacher-a', class_name='5th A',
            department='SCSHS', academic_year='2026-27').first().student_json_data
        self.assertEqual(before, after)

    def test_print_batches_students_into_thirty_per_landscape_page(self):
        self.login()
        many = [
            {'source': 'feedesk', 'marathi_name': f'Student {i}', 'fee_paid': '10',
             'fee_remaining': '0'}
            for i in range(31)
        ]
        row = self.StudentData.query.filter_by(
            teacher_username='teacher-a', class_name='5th A',
            department='SCSHS', academic_year='2026-27').first()
        row.student_json_data = json.dumps(many)
        self.db.session.commit()
        response = self.client.get('/school-reports/student-fee')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data.count(b'class="print-page"'), 2)
        self.assertIn(b'@page { size:A4 landscape;', response.data)

    def test_fee_components_have_independent_paid_colors_and_all_receipts(self):
        self.login()
        row = self.StudentData.query.filter_by(
            teacher_username='teacher-a', class_name='5th A',
            department='SCSHS', academic_year='2026-27').first()
        row.student_json_data = json.dumps([{
            'source': 'feedesk', 'english_name': 'Component Test',
            'fee_total': '3000', 'fee_paid': '1500', 'fee_remaining': '1500',
            'fee_breakdown': {
                'regular': {'total': '1000', 'paid': '1000', 'remaining': '0'},
                'skill': {'total': '2000', 'paid': '500', 'remaining': '1500'},
            },
            'fee_items': [
                {'key': '1', 'name': 'शिक्षण शुल्क', 'total': '1000',
                 'paid': '1000', 'remaining': '0'},
            ],
            'receipt_numbers': ['NIY0001', 'NIY0002', 'PKG0001'],
        }])
        self.db.session.commit()
        html = self.client.get('/school-reports/student-fee').data.decode()
        self.assertIn('शिक्षण शुल्क (₹)', html)
        self.assertIn('NIY0001, NIY0002, PKG0001', html)
        self.assertRegex(html, r'<td class="fee-col fully-paid-fee"[^>]*>\s*1,000.00')
        self.assertIn('<td class="fee-col ">2,000.00<small', html)
        self.assertNotIn('<td class="fee-col fully-paid-fee">2,000.00', html)
        self.assertIn('भरलेली 500.00', html)

    def test_legacy_package_is_combined_not_a_zero_regular_fee(self):
        self.login()
        row = self.StudentData.query.filter_by(
            teacher_username='teacher-a', class_name='5th A',
            department='SCSHS', academic_year='2026-27').first()
        row.student_json_data = json.dumps([{
            'source': 'feedesk', 'english_name': 'Legacy Student',
            'fee_category': 'पॅकेज फी', 'fee_paid': '2800', 'fee_remaining': '600',
        }])
        self.db.session.commit()
        response = self.client.get('/school-reports/student-fee')
        self.assertEqual(response.status_code, 200)
        self.assertIn('स्वतंत्र विभागणी आलेली नाही'.encode(), response.data)
        self.assertIn('₹ 3,400.00</div>'.encode(), response.data)
        self.assertIn(b'>3,400.00</td>', response.data)
        self.assertIn(b'>2,800.00</td>', response.data)
        self.assertIn(b'>600.00</td>', response.data)
        self.assertEqual(response.data.count('<td class="fee-col ">—</td>'.encode()), 2)
        self.assertNotIn(b'>0.00</td>', response.data)

    def test_invalid_source_shows_error_instead_of_partial_totals(self):
        self.login()
        row = self.StudentData.query.filter_by(
            teacher_username='teacher-a', class_name='5th A',
            department='SCSHS', academic_year='2026-27').first()
        row.student_json_data = json.dumps(self.rows + [{
            'source': 'feedesk', 'english_name': 'Invalid Source',
            'fee_paid': 'not an amount',
        }])
        self.db.session.commit()
        response = self.client.get('/school-reports/student-fee')
        self.assertIn('अपूर्ण किंवा अंदाजे आकडे दाखवलेले नाहीत'.encode(), response.data)
        self.assertNotIn(b'class="amount"', response.data)
        self.assertNotIn(b'English Name Two', response.data)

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
