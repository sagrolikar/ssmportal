"""Viewing an approved old class roster must not change its owner or marks."""
import ast
from io import BytesIO
import json
import os
from pathlib import Path
import time
import unittest

from flask import Flask, flash, jsonify, redirect, request, send_file, session
from flask_sqlalchemy import SQLAlchemy


ROOT = Path(__file__).resolve().parents[1]
db = SQLAlchemy()


class SavedRoster(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    teacher_username = db.Column(db.String(80))
    class_name = db.Column(db.String(20))
    standard = db.Column(db.String(20), default='8th')
    division = db.Column(db.String(20), default='A')
    department = db.Column(db.String(20), default='SCSHS')
    academic_year = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, default=True)
    file_name = db.Column(db.String(200))
    student_json_data = db.Column(db.Text)
    total_students = db.Column(db.Integer)


class AssignedTeacher(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80))
    class_assigned = db.Column(db.String(20))
    department = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, default=True)


class OtherMetric(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    department = db.Column(db.String(20))
    name = db.Column(db.String(50))
    is_active = db.Column(db.Boolean)
    student_class = db.Column(db.String(20))
    division = db.Column(db.String(20))
    academic_year = db.Column(db.String(20))
    date = db.Column(db.String(20))
    status = db.Column(db.String(20))
    student_id = db.Column(db.Integer)


class SavedMark(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    department = db.Column(db.String(20))
    academic_year = db.Column(db.String(20))
    roll_no = db.Column(db.String(20))
    marks = db.Column(db.Integer)


class ReceiptFixture(db.Model):
    __tablename__ = 'receipt'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer)


class FeePaymentFixture(db.Model):
    __tablename__ = 'fee_payment'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer)


def students(count, prefix):
    return [dict(roll_no=str(i), english_name=f'{prefix} Person {i}',
                 standard='8th A', division='A', fee_paid=0)
            for i in range(1, count + 1)]


def roster(owner, count, year, prefix, dept='SCSHS', feedesk=False):
    return SavedRoster(
        teacher_username=owner, class_name='8th A', department=dept,
        academic_year=year, file_name=('feedesk_' if feedesk else 'students_')
        + owner + '.json', student_json_data=json.dumps(students(count, prefix)),
        total_students=count)


def canonical(rows, dept):
    return [dict(row, _report_name=row.get('english_name') or row.get('name'),
                 display_roll=i + 1) for i, row in enumerate(rows)]


class HistoricalClassDashboardTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask('historical-class-tests',
                         template_folder=str(ROOT / 'templates'))
        self.app.secret_key = 'isolated-fixture-only'
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite://'
        db.init_app(self.app)
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        self.approved = roster('former', 53, '2025-26', 'Archive')
        self.conflicting = roster('other-former', 44, '2025-26', 'Other')
        self.current = roster('current', 55, '2026-27', 'Current', feedesk=True)
        db.session.add_all([
            self.approved, self.conflicting, self.current,
            roster('former', 23, '2026-27', 'Superseded', feedesk=True),
            roster('mes-former', 53, '2025-26', 'MES', dept='MES'),
            roster('mes-other', 44, '2025-26', 'MES other', dept='MES'),
            AssignedTeacher(username='current', class_assigned='8th A',
                            department='SCSHS'),
            AssignedTeacher(username='former', class_assigned='9th A',
                            department='SCSHS'),
            AssignedTeacher(username='mes-current', class_assigned='8th A',
                            department='MES'),
            SavedMark(department='SCSHS', academic_year='2025-26',
                      roll_no='1', marks=14),
            SavedMark(department='SCSHS', academic_year='2026-27',
                      roll_no='1', marks=19),
        ])
        db.session.commit()
        self.captured = []

        def capture(template, **context):
            self.captured.append(context)
            return 'rendered'

        self.ns = dict(
            json=json, os=os, time=time, db=db, request=request, session=session,
            flash=flash, redirect=redirect, jsonify=jsonify, send_file=send_file,
            render_template=capture, StudentData=SavedRoster,
            TeacherLogin=AssignedTeacher, Subject=OtherMetric,
            GhatakMarks=SavedMark, FirstTermMarks=SavedMark,
            SecondTermMarks=SavedMark, AkarikSankalitMarks=SavedMark,
            SkillStudent=OtherMetric, HostelStudent=OtherMetric,
            HostelAttendance=OtherMetric, CANONICAL_HOSTELS=set(),
            _normalize_hostel_name=lambda name: name,
            cur_report_year=lambda: session.get('report_year', '2026-27'),
            LEGACY_REPORT_YEAR='2025-26', REPORT_YEARS=['2025-26', '2026-27'],
            _canonical_report_roster=canonical,
            _report_disp_name=lambda row, index, *args: row.get('english_name'),
            _student_is_hostel=lambda row: False,
            _surname_first=lambda name: name,
            _class_has_feedesk_students=lambda *args: False,
            _file_cache={}, _cache_timestamp={},
        )
        names = {
            '_teacher_class_assignment_authorized',
            '_session_teacher_assignment_authorized', '_teacher_roster_record',
            '_teacher_roster_read_view', 'school_reports_dashboard',
            'school_report_students', 'download_students_excel',
        }
        nodes = []
        for node in ast.parse((ROOT / 'organization_app.py').read_text()).body:
            if isinstance(node, ast.FunctionDef) and node.name in names:
                node.decorator_list = []
                nodes.append(node)
            elif (isinstance(node, ast.Assign) and any(
                    isinstance(t, ast.Name) and
                    t.id == '_CONFIRMED_HISTORICAL_ROSTER_SELECTIONS'
                    for t in node.targets)):
                nodes.append(node)
        exec(compile(ast.Module(body=nodes, type_ignores=[]),
                     'organization_app.py', 'exec'), self.ns)
        for path, name in (
                ('/school-reports', 'school_reports_dashboard'),
                ('/school-reports/students', 'school_report_students'),
                ('/school-reports/download-excel', 'download_students_excel')):
            self.app.add_url_rule(path, view_func=self.ns[name])
        self.client = self.app.test_client()
        self.set_session()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def set_session(self, year='2025-26', username='current', dept='SCSHS'):
        with self.client.session_transaction() as sess:
            sess.update(teacher_logged_in=True, teacher_username=username,
                        teacher_class='8th A', teacher_department=dept,
                        teacher_name='Fixture teacher', report_year=year)

    def snapshot(self):
        return (
            [(r.id, r.teacher_username, r.academic_year, r.total_students,
              r.student_json_data, r.file_name) for r in SavedRoster.query],
            [(m.id, m.academic_year, m.marks) for m in SavedMark.query],
        )

    def test_dashboard_uses_confirmed_53_without_reassigning_or_copying(self):
        before = self.snapshot()
        self.assertEqual(self.client.get('/school-reports').status_code, 200)
        context = self.captured[-1]
        self.assertEqual(context['stats']['total_students'], 53)
        self.assertEqual(context['chart_labels'], ['8th A'])
        self.assertEqual(context['chart_values'], [53])
        self.assertTrue(context['stats']['historical_roster_read_only'])
        self.assertEqual(self.snapshot(), before)

    def test_current_year_still_uses_current_teachers_55(self):
        before = self.snapshot()
        self.set_session(year='2026-27')
        self.assertEqual(self.client.get('/school-reports').status_code, 200)
        context = self.captured[-1]
        self.assertEqual(context['stats']['total_students'], 55)
        self.assertEqual(context['chart_values'], [55])
        self.assertFalse(context['stats']['historical_roster_read_only'])
        self.assertEqual(self.snapshot(), before)

    def test_student_page_is_53_read_only_without_edit_delete_upload(self):
        before = self.snapshot()
        self.assertEqual(
            self.client.get('/school-reports/students').status_code, 200)
        context = self.captured[-1]
        self.assertEqual(len(context['students']), 53)
        self.assertTrue(context['historical_roster_read_only'])
        self.assertFalse(context['allow_manual_upload'])
        html = self.app.jinja_env.get_template('report_students.html').render(
            **context, report_year='2025-26', report_years=['2025-26', '2026-27'],
            url_for=lambda name, **kwargs: '/fixture')
        self.assertIn('जुनी विद्यार्थी यादी फक्त पाहण्यासाठी', html)
        self.assertNotIn('onclick="editStudent(', html)
        self.assertNotIn('onclick="confirmDeleteStudent(', html)
        self.assertRegex(html, r'id="selectAll"[^>]*disabled')
        self.assertEqual(self.snapshot(), before)

    def test_excel_download_is_same_53_student_roster(self):
        import pandas as pd
        before = self.snapshot()
        response = self.client.get('/school-reports/download-excel')
        self.assertEqual(response.status_code, 200, response.get_data()[:200])
        content = response.get_data()
        response.close()
        exported = pd.read_excel(BytesIO(content))
        # The existing workbook has three descriptive header rows above data.
        student_rows = exported[
            pd.to_numeric(exported.iloc[:, 0], errors='coerce').notna()]
        self.assertEqual(len(student_rows), 53)
        self.assertEqual(self.snapshot(), before)

    def test_former_teacher_stale_session_cannot_read_selected_roster(self):
        self.set_session(username='former')
        self.client.get('/school-reports')
        self.assertEqual(self.captured[-1]['stats']['total_students'], 0)
        self.assertEqual(
            self.client.get('/school-reports/students').status_code, 302)

    def test_other_department_does_not_receive_53_student_exception(self):
        self.set_session(username='mes-current', dept='MES')
        self.client.get('/school-reports')
        self.assertEqual(self.captured[-1]['stats']['total_students'], 0)

    def test_conflicting_same_size_copy_fails_closed_not_largest_or_latest(self):
        db.session.add(roster('third-former', 53, '2025-26', 'Conflicting'))
        db.session.commit()
        before = self.snapshot()
        self.client.get('/school-reports')
        self.assertEqual(self.captured[-1]['stats']['total_students'], 0)
        response = self.client.get('/school-reports/download-excel')
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.snapshot(), before)

    def test_approved_source_does_not_fall_back_to_new_empty_owner_row(self):
        db.session.add(roster('current', 0, '2025-26', 'Empty'))
        db.session.commit()
        before = self.snapshot()
        self.client.get('/school-reports')
        self.assertEqual(self.captured[-1]['stats']['total_students'], 53)
        self.assertTrue(self.captured[-1]['stats']['historical_roster_read_only'])
        self.assertEqual(self.snapshot(), before)


if __name__ == '__main__':
    unittest.main()
