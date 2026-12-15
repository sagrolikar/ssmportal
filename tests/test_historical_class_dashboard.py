"""Class reassignment keeps normal corrections on the same year-scoped source."""
import ast
from datetime import datetime
from io import BytesIO
import json
import os
from pathlib import Path
import time
import unittest
from unittest import mock

from flask import Flask, flash, jsonify, redirect, request, send_file, session
from flask_sqlalchemy import SQLAlchemy


ROOT = Path(__file__).resolve().parents[1]
db = SQLAlchemy()


class SavedRoster(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    teacher_username = db.Column(db.String(80))
    teacher_id = db.Column(db.String(80))
    class_name = db.Column(db.String(20))
    standard = db.Column(db.String(20), default='8th')
    division = db.Column(db.String(20), default='A')
    department = db.Column(db.String(20), default='SCSHS')
    academic_year = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, default=True)
    file_name = db.Column(db.String(200))
    student_json_data = db.Column(db.Text)
    total_students = db.Column(db.Integer)
    upload_timestamp = db.Column(db.DateTime)
    last_updated = db.Column(db.DateTime)
    backup_file_path = db.Column(db.String(200))


class AssignedTeacher(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80))
    class_assigned = db.Column(db.String(20))
    department = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, default=True)
    status = db.Column(db.String(20), default='सक्रिय')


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
    standard = db.Column(db.String(20))
    exam_type = db.Column(db.String(50))
    max_marks = db.Column(db.Integer)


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
                 display_roll=i + 1, _storage_index=i)
            for i, row in enumerate(rows)]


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
            AssignedTeacher(username='scssv-current', class_assigned='8th A',
                            department='SCSSV'),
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
            json=json, os=os, time=time, datetime=datetime, db=db,
            request=request, session=session,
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
            _recover_shifted_excel_student_name=lambda _student: '',
            _class_has_feedesk_students=lambda *args: False,
            _file_cache={}, _cache_timestamp={},
        )
        names = {
            '_teacher_class_assignment_authorized',
            '_session_teacher_assignment_authorized', '_teacher_roster_record',
            'school_reports_dashboard', '_display_index_to_storage_index',
            'school_report_students', 'download_students_excel',
            'download_scssv_student_template',
            'edit_student_data', 'delete_student_from_main_data',
            'bulk_update_students_excel', 'upload_students',
            'get_akarik_students',
            'progress_report_card_both',
            'get_profile_name',
        }
        nodes = []
        for node in ast.parse((ROOT / 'organization_app.py').read_text()).body:
            if isinstance(node, ast.FunctionDef) and node.name in names:
                node.decorator_list = []
                nodes.append(node)
            elif (isinstance(node, ast.Assign) and any(
                    isinstance(t, ast.Name) and
                    t.id in ('_CONFIRMED_HISTORICAL_ROSTER_SELECTIONS',
                             '_CONFIRMED_HISTORICAL_TEACHER_ROSTER_SELECTIONS')
                    for t in node.targets)):
                nodes.append(node)
        exec(compile(ast.Module(body=nodes, type_ignores=[]),
                     'organization_app.py', 'exec'), self.ns)
        self.approved.file_name = self.ns[
            '_CONFIRMED_HISTORICAL_ROSTER_SELECTIONS'][('SCSHS', '8th A', '2025-26')]
        db.session.commit()
        for path, name, methods in (
                ('/school-reports', 'school_reports_dashboard', ['GET']),
                ('/school-reports/students', 'school_report_students', ['GET']),
                ('/school-reports/download-excel', 'download_students_excel', ['GET']),
                ('/school-reports/scssv-student-template', 'download_scssv_student_template', ['GET']),
                ('/edit/<int:student_id>', 'edit_student_data', ['POST']),
                ('/delete/<int:student_id>', 'delete_student_from_main_data', ['DELETE']),
                ('/bulk', 'bulk_update_students_excel', ['POST']),
                ('/upload', 'upload_students', ['POST'])):
            self.app.add_url_rule(path, view_func=self.ns[name], methods=methods)
        self.app.add_url_rule('/api/get-akarik-students',
                             view_func=self.ns['get_akarik_students'])
        self.app.add_url_rule('/memo/<roll_no>',
                             view_func=self.ns['progress_report_card_both'])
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

    def install_reassigned_9a(self):
        AssignedTeacher.query.filter_by(username='former').first().class_assigned = '5th D'
        old = roster('old9', 60, '2025-26', 'School9')
        duplicate = roster('foreign9', 44, '2025-26', 'OtherSchool9')
        foreign = roster('foreign9', 45, '2025-26', 'OtherSchool9', dept='SCSSV')
        fresh = roster('new9', 62, '2026-27', 'Fresh9', feedesk=True)
        for row in (old, duplicate, foreign, fresh):
            row.class_name = '9th A'
            row.standard = '9th'
            payload = json.loads(row.student_json_data)
            for index, student in enumerate(payload):
                student['standard'] = '9th A'
                student['student_id'] = str(10000 + index)
                student['gr_no'] = str(20000 + index)
            row.student_json_data = json.dumps(payload)
        # The imported foreign copy differs only in case in some names.
        payload = json.loads(foreign.student_json_data)
        payload[0]['english_name'] = payload[0]['english_name'].upper()
        foreign.student_json_data = json.dumps(payload)
        db.session.add_all([
            old, duplicate, foreign, fresh,
            AssignedTeacher(username='new9', class_assigned='9th A', department='SCSHS'),
            AssignedTeacher(username='old9', class_assigned='5th D', department='SCSHS'),
            AssignedTeacher(username='foreign9', class_assigned='9th A', department='SCSSV'),
        ])
        db.session.commit()
        self.set_session(username='new9')
        with self.client.session_transaction() as sess:
            sess['teacher_class'] = '9th A'
            sess['teacher_id'] = 'new9'
        return old, duplicate, foreign, fresh

    def test_reassigned_9a_old_list_and_dashboard_use_same_60_without_writes(self):
        old, duplicate, foreign, fresh = self.install_reassigned_9a()
        before = self.snapshot()
        self.client.get('/school-reports')
        self.assertEqual(self.captured[-1]['stats']['total_students'], 60)
        self.client.get('/school-reports/students')
        self.assertEqual(len(self.captured[-1]['students']), 60)
        self.assertTrue(all('School9' in student.english_name
                            for student in self.captured[-1]['students']))
        self.assertEqual(self.snapshot(), before)
        with self.app.test_request_context('/'):
            session['report_year'] = '2025-26'
            self.assertIs(self.ns['_teacher_roster_record']('new9', '9th A', 'SCSHS'), old)
            self.assertIsNone(self.ns['_teacher_roster_record']('old9', '9th A', 'SCSHS'))
            self.assertIs(self.ns['_teacher_roster_record']('foreign9', '9th A', 'SCSSV'), foreign)

    def test_reassigned_9a_current_year_remains_62(self):
        self.install_reassigned_9a()
        before = self.snapshot()
        with self.client.session_transaction() as sess:
            sess['report_year'] = '2026-27'
        self.client.get('/school-reports')
        self.assertEqual(self.captured[-1]['stats']['total_students'], 62)
        self.assertEqual(self.snapshot(), before)

    def test_another_teacher_reassignment_keeps_same_historical_9a_source(self):
        old, duplicate, foreign, fresh = self.install_reassigned_9a()
        AssignedTeacher.query.filter_by(username='new9').first().class_assigned = '5th C'
        db.session.add(AssignedTeacher(username='replacement9', class_assigned='9th A',
                                      department='SCSHS'))
        db.session.commit()
        before = self.snapshot()
        with self.app.test_request_context('/'):
            session['report_year'] = '2025-26'
            self.assertIs(self.ns['_teacher_roster_record'](
                'replacement9', '9th A', 'SCSHS'), old)
            self.assertIsNone(self.ns['_teacher_roster_record'](
                'new9', '9th A', 'SCSHS'))
        self.assertEqual(self.snapshot(), before)

    def assert_historical_english_memo(self, division, expected, excluded):
        from flask import render_template as real_render_template
        from pypdf import PdfReader
        for term in ('प्रथम सत्र', 'द्वितीय सत्र'):
            for subject in ('मराठी', 'गणित'):
                db.session.add(OtherMetric(
                    standard='9th', division=division, department='SCSHS', name=subject,
                    exam_type=term, is_active=True, max_marks=100, academic_year='2025-26'))
        db.session.commit()
        self.ns.update(
            render_template=real_render_template,
            load_first_term_marks=lambda *args: {'मराठी': 75, 'गणित': 80},
            load_second_term_marks=lambda *args: {'मराठी': 82, 'गणित': 87},
            get_grade=lambda *args: 'B1',
            get_student_rank=lambda *args, **kwargs: 2,
            _order_report_subject_records=lambda records: records,
            aadhar_mask=lambda value: 'N/A',
            date_to_words=lambda *args: '',
            _load_class_profile=lambda *args: {
                'teacher_name': 'Current Class Teacher', 'principal_name': 'Principal',
            },
        )
        before = self.snapshot()
        response = self.client.get('/memo/1?lang=en')
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn(expected, html)
        if division == 'A':
            self.assertIn('Shri. Mukund Maharaj', html)
            self.assertNotIn('Current Class Teacher', html)
        for other in excluded:
            self.assertNotIn(other, html)
        self.assertIn('Mathematics', html)
        response = self.client.get('/memo/1?lang=en&download=pdf')
        self.assertEqual(response.mimetype, 'application/pdf', response.get_data()[:100])
        pdf = PdfReader(BytesIO(response.get_data()))
        self.assertEqual(len(pdf.pages), 1)
        text = pdf.pages[0].extract_text()
        self.assertIn(expected, text)
        if division == 'A':
            self.assertIn('Shri. Mukund Maharaj', text)
            self.assertNotIn('Current Class Teacher', text)
        for other in excluded:
            self.assertNotIn(other, text)
        self.assertIn('75', text)
        self.assertIn('82', text)
        self.assertNotRegex(text, r'[\u0900-\u097f]')
        self.assertEqual(self.snapshot(), before)

    def test_reassigned_historical_9a_english_memo_and_pdf_use_real_selected_source(self):
        self.install_reassigned_9a()
        self.assert_historical_english_memo('A', 'School9', ('OtherSchool9', 'Fresh9'))

    def test_historical_teacher_signature_ignores_current_cache_without_changing_it(self):
        current_profile = {
            'teacher_name': 'Current Priya Teacher',
            'principal_name': 'Unchanged Principal'}
        self.ns['_load_class_profile'] = lambda *args: current_profile
        with self.app.test_request_context('/'):
            session.update(teacher_department='SCSHS', teacher_class='9th A',
                           report_year='2025-26',
                           class_profile_class='SCSHS_9th A',
                           class_profile=dict(current_profile))
            before = dict(session)
            get_name = self.ns['get_profile_name']
            self.assertEqual(get_name('teacher_name', 'Current login'),
                             'श्री. मुकुंद महाराज')
            self.assertEqual(dict(session), before)
            self.assertEqual(get_name('principal_name', 'Principal'),
                             'Unchanged Principal')
            session['report_year'] = '2026-27'
            self.assertEqual(get_name('teacher_name', 'Current login'),
                             'Current Priya Teacher')
            session['report_year'] = '2025-26'
            session['teacher_department'] = 'SCSSV'
            self.assertEqual(get_name('teacher_name', 'Other department'),
                             'Current Priya Teacher')
            self.assertEqual(current_profile['teacher_name'], 'Current Priya Teacher')

    def install_confirmed_9d(self):
        canonical_source = roster('maloji', 58, '2025-26', 'Archive9D')
        alternate = roster('legacy9d', 58, '2025-26', 'Archive9D')
        fresh = roster('sulbha', 56, '2026-27', 'Fresh9D', feedesk=True)
        canonical_source.file_name = self.ns[
            '_CONFIRMED_HISTORICAL_TEACHER_ROSTER_SELECTIONS'][
                ('SCSHS', '9th D', '2025-26', 'sulbha')]
        for row in (canonical_source, alternate, fresh):
            row.class_name = '9th D'
            row.standard = '9th'
            row.division = 'D'
            payload = json.loads(row.student_json_data)
            for student in payload:
                student['standard'] = '9th D'
                student['division'] = 'D'
            row.student_json_data = json.dumps(payload)
        payload = json.loads(canonical_source.student_json_data)
        payload[0]['address'] = 'Corrected canonical profile'
        canonical_source.student_json_data = json.dumps(payload)
        db.session.add_all([
            canonical_source, alternate, fresh,
            AssignedTeacher(username='sulbha', class_assigned='9th D', department='SCSHS'),
            AssignedTeacher(username='maloji', class_assigned='9th D', department='SCSHS'),
        ])
        db.session.commit()
        self.set_session(username='sulbha')
        with self.client.session_transaction() as sess:
            sess['teacher_class'] = '9th D'
            sess['teacher_id'] = 'sulbha'
        return canonical_source, alternate, fresh

    def test_confirmed_9d_teacher_sees_same_58_source_without_data_or_login_changes(self):
        selected, alternate, fresh = self.install_confirmed_9d()
        before = self.snapshot()
        logins = [(t.username, t.class_assigned, t.is_active) for t in AssignedTeacher.query]
        self.client.get('/school-reports')
        self.assertEqual(self.captured[-1]['stats']['total_students'], 58)
        self.client.get('/school-reports/students')
        students = self.captured[-1]['students']
        self.assertEqual(len(students), 58)
        self.assertEqual(students[0].address, 'Corrected canonical profile')
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(logins, [(t.username, t.class_assigned, t.is_active)
                                 for t in AssignedTeacher.query])
        with self.app.test_request_context('/'):
            session['report_year'] = '2025-26'
            self.assertIs(self.ns['_teacher_roster_record']('sulbha', '9th D', 'SCSHS'), selected)
            self.assertIs(self.ns['_teacher_roster_record']('maloji', '9th D', 'SCSHS'), selected)
        # Existing current-year source and count are independent.
        with self.client.session_transaction() as sess:
            sess['report_year'] = '2026-27'
        self.client.get('/school-reports')
        self.assertEqual(self.captured[-1]['stats']['total_students'], 56)

    def test_confirmed_9d_edits_save_original_archive_not_another_year_or_teacher_copy(self):
        selected, alternate, fresh = self.install_confirmed_9d()
        before = self.snapshot()
        response = self.edit(address='Corrected by assigned teacher')
        self.assertEqual(response.status_code, 200, response.get_json())
        db.session.expire_all()
        self.assertEqual(json.loads(selected.student_json_data)[0]['address'],
                         'Corrected by assigned teacher')
        self.assertEqual(selected.teacher_username, 'maloji')
        after = self.snapshot()
        self.assertEqual([r for r in before[0] if r[0] != selected.id],
                         [r for r in after[0] if r[0] != selected.id])
        self.assertEqual(before[1], after[1])

    def test_confirmed_9d_exception_does_not_authorize_stale_or_unconfirmed_logins(self):
        self.install_confirmed_9d()
        db.session.add(AssignedTeacher(username='unconfirmed9d',
                                      class_assigned='9th D', department='SCSHS'))
        db.session.commit()
        with self.app.test_request_context('/'):
            session['report_year'] = '2025-26'
            self.assertIsNone(self.ns['_teacher_roster_record'](
                'unconfirmed9d', '9th D', 'SCSHS'))
            self.assertIsNone(self.ns['_teacher_roster_record'](
                'sulbha', '9th D', 'SCSSV'))
        AssignedTeacher.query.filter_by(username='sulbha').first().class_assigned = '7th A'
        db.session.commit()
        with self.app.test_request_context('/'):
            session['report_year'] = '2025-26'
            self.assertIsNone(self.ns['_teacher_roster_record'](
                'sulbha', '9th D', 'SCSHS'))

    def test_confirmed_9d_missing_or_invalid_source_cannot_switch_to_same_size_archive(self):
        selected, alternate, fresh = self.install_confirmed_9d()
        for invalid in ('not json', '{}'):
            selected.student_json_data = invalid
            db.session.commit()
            with self.app.test_request_context('/'):
                session['report_year'] = '2025-26'
                self.assertIsNone(self.ns['_teacher_roster_record'](
                    'sulbha', '9th D', 'SCSHS'))
        selected.is_active = False
        db.session.commit()
        with self.app.test_request_context('/'):
            session['report_year'] = '2025-26'
            self.assertIsNone(self.ns['_teacher_roster_record'](
                'sulbha', '9th D', 'SCSHS'))

    def test_confirmed_9d_english_memo_and_pdf_use_selected_historical_source(self):
        self.install_confirmed_9d()
        self.assert_historical_english_memo('D', 'Archive9D', ('Fresh9D',))

    def install_retirement_targets(self):
        selected, alternate, fresh = self.install_confirmed_9d()
        # Match the immutable identity verified in the production read-only audit.
        AssignedTeacher.query.filter_by(username='maloji').first().id = 64
        db.session.add(AssignedTeacher(
            username='malu', class_assigned='9th F', department='SCSHS'))
        db.session.commit()
        return selected, alternate, fresh

    def test_confirmed_retirement_only_disables_obsolete_login_and_preserves_9d_archive(self):
        from teacher_account_retirement import retire_confirmed_legacy_teacher_login
        selected, alternate, fresh = self.install_retirement_targets()
        before = self.snapshot()
        assignments = {t.username: (t.id, t.class_assigned, t.department, t.is_active, t.status)
                       for t in AssignedTeacher.query}
        self.assertEqual(retire_confirmed_legacy_teacher_login(db, AssignedTeacher), 1)
        db.session.expire_all()
        for teacher in AssignedTeacher.query:
            expected = assignments[teacher.username]
            if teacher.username == 'maloji':
                expected = (*expected[:3], False, 'निष्क्रिय')
            self.assertEqual((teacher.id, teacher.class_assigned, teacher.department,
                              teacher.is_active, teacher.status), expected)
        self.assertEqual(self.snapshot(), before)
        with self.app.test_request_context('/'):
            session['report_year'] = '2025-26'
            self.assertFalse(self.ns['_teacher_class_assignment_authorized'](
                'maloji', '9th D', 'SCSHS'))
            self.assertTrue(self.ns['_teacher_class_assignment_authorized'](
                'malu', '9th F', 'SCSHS'))
            self.assertIs(self.ns['_teacher_roster_record'](
                'sulbha', '9th D', 'SCSHS'), selected)
        self.client.get('/school-reports/students')
        self.assertEqual(len(self.captured[-1]['students']), 58)
        self.assertEqual(retire_confirmed_legacy_teacher_login(db, AssignedTeacher), 0)
        self.assertEqual(self.snapshot(), before)

    def test_retirement_does_not_follow_reused_username_or_changed_original_assignment(self):
        from teacher_account_retirement import retire_confirmed_legacy_teacher_login
        self.install_retirement_targets()
        original = AssignedTeacher.query.filter_by(username='maloji').first()
        original.id = 6400
        db.session.commit()
        self.assertEqual(retire_confirmed_legacy_teacher_login(db, AssignedTeacher), 0)
        self.assertTrue(original.is_active)
        original.id = 64
        original.class_assigned = '9th F'
        db.session.commit()
        self.assertEqual(retire_confirmed_legacy_teacher_login(db, AssignedTeacher), 0)
        self.assertTrue(original.is_active)
        original.class_assigned = '9th D'
        original.department = 'SCSSV'
        db.session.commit()
        self.assertEqual(retire_confirmed_legacy_teacher_login(db, AssignedTeacher), 0)
        self.assertTrue(original.is_active)

    def test_retirement_fails_closed_if_a_confirmed_replacement_has_changed(self):
        from teacher_account_retirement import retire_confirmed_legacy_teacher_login
        self.install_retirement_targets()
        replacement = AssignedTeacher.query.filter_by(username='malu').first()
        replacement.class_assigned = '8th F'
        db.session.commit()
        before = self.snapshot()
        with self.assertRaisesRegex(RuntimeError, 'replacement teacher assignment changed'):
            retire_confirmed_legacy_teacher_login(db, AssignedTeacher)
        self.assertTrue(AssignedTeacher.query.filter_by(username='maloji').first().is_active)
        self.assertEqual(self.snapshot(), before)

    def test_retirement_rolls_back_failed_commit_without_losing_archive_or_disabling_others(self):
        from teacher_account_retirement import retire_confirmed_legacy_teacher_login
        self.install_retirement_targets()
        before = self.snapshot()
        with mock.patch.object(db.session, 'commit', side_effect=RuntimeError('fixture failure')):
            with self.assertRaisesRegex(RuntimeError, 'fixture failure'):
                retire_confirmed_legacy_teacher_login(db, AssignedTeacher)
        self.assertTrue(AssignedTeacher.query.filter_by(username='maloji').first().is_active)
        self.assertTrue(AssignedTeacher.query.filter_by(username='malu').first().is_active)
        self.assertEqual(self.snapshot(), before)

    def test_retired_archive_owner_does_not_prevent_sulbha_historical_english_pdf(self):
        from teacher_account_retirement import retire_confirmed_legacy_teacher_login
        self.install_retirement_targets()
        retire_confirmed_legacy_teacher_login(db, AssignedTeacher)
        self.assert_historical_english_memo('D', 'Archive9D', ('Fresh9D',))

    def test_reassigned_9a_edit_retains_original_owner_and_other_sources(self):
        old, duplicate, foreign, fresh = self.install_reassigned_9a()
        before = self.snapshot()
        response = self.edit(english_name='School9 Person 1',
                             address='Corrected historical address')
        self.assertEqual(response.status_code, 200, response.get_json())
        db.session.expire_all()
        updated = db.session.get(SavedRoster, old.id)
        self.assertEqual(updated.teacher_username, 'old9')
        self.assertEqual(json.loads(updated.student_json_data)[0]['address'],
                         'Corrected historical address')
        after = self.snapshot()
        self.assertEqual([r for r in before[0] if r[0] != old.id],
                         [r for r in after[0] if r[0] != old.id])
        self.assertEqual(before[1], after[1])

    def test_multiple_real_cohorts_or_class_assignments_still_fail_closed(self):
        old, duplicate, foreign, fresh = self.install_reassigned_9a()
        foreign.student_json_data = '[]'  # no identity proof for excluding copy
        db.session.commit()
        with self.app.test_request_context('/'):
            session['report_year'] = '2025-26'
            self.assertIsNone(self.ns['_teacher_roster_record']('new9', '9th A', 'SCSHS'))
        db.session.add(AssignedTeacher(username='another9', class_assigned='9th A',
                                      department='SCSHS'))
        db.session.commit()
        with self.app.test_request_context('/'):
            session['report_year'] = '2025-26'
            self.assertIsNone(self.ns['_teacher_roster_record']('new9', '9th A', 'SCSHS'))

    def test_assessment_entry_uses_same_reassigned_class_source(self):
        self.install_reassigned_9a()
        before = self.snapshot()
        response = self.client.get('/api/get-akarik-students?class=9th%20A')
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()['count'], 60)
        self.assertEqual(self.snapshot(), before)
        # Another class's archive cannot be requested through this endpoint.
        self.assertEqual(self.client.get(
            '/api/get-akarik-students?class=8th%20A').status_code, 404)

    def test_dashboard_uses_confirmed_53_without_reassigning_or_copying(self):
        before = self.snapshot()
        self.assertEqual(self.client.get('/school-reports').status_code, 200)
        context = self.captured[-1]
        self.assertEqual(context['stats']['total_students'], 53)
        self.assertEqual(context['chart_labels'], ['8th A'])
        self.assertEqual(context['chart_values'], [53])
        self.assertNotIn('historical_roster_read_only', context['stats'])
        self.assertEqual(self.snapshot(), before)

    def test_current_year_still_uses_current_teachers_55(self):
        before = self.snapshot()
        self.set_session(year='2026-27')
        self.assertEqual(self.client.get('/school-reports').status_code, 200)
        context = self.captured[-1]
        self.assertEqual(context['stats']['total_students'], 55)
        self.assertEqual(context['chart_values'], [55])
        self.assertNotIn('historical_roster_read_only', context['stats'])
        self.assertEqual(self.snapshot(), before)

    def test_student_page_has_normal_edit_delete_and_no_historical_notice(self):
        before = self.snapshot()
        self.assertEqual(
            self.client.get('/school-reports/students').status_code, 200)
        context = self.captured[-1]
        self.assertEqual(len(context['students']), 53)
        self.assertTrue(context['allow_manual_upload'])
        html = self.app.jinja_env.get_template('report_students.html').render(
            **context, report_year='2025-26', report_years=['2025-26', '2026-27'],
            url_for=lambda name, **kwargs: '/fixture')
        self.assertNotIn('फक्त पाहण्यासाठी', html)
        self.assertIn('onclick="editStudent(1)', html)
        self.assertIn('onclick="confirmDeleteStudent(1,', html)
        self.assertNotRegex(html, r'id="selectAll"[^>]*disabled')
        dashboard = (ROOT / 'templates/report_dashboard.html').read_text()
        self.assertNotIn('विद्यार्थ्यांची जुनी यादी दाखवत आहात', dashboard)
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

    def test_duplicate_source_identity_fails_closed(self):
        duplicate = roster('third-former', 53, '2025-26', 'Conflicting')
        duplicate.file_name = self.approved.file_name
        db.session.add(duplicate)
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
        self.assertEqual(self.snapshot(), before)

    def edit(self, **fields):
        # Fixture writes never touch the workspace's real temp-upload files.
        with mock.patch('builtins.open', mock.mock_open()), mock.patch('os.makedirs'):
            return self.client.post('/edit/1', json={
                'original_roll_no': '1', 'roll_number': '1', **fields})

    def test_edit_saves_to_exact_original_row_and_preserves_other_year_and_marks(self):
        before = self.snapshot()
        source_id = self.approved.id
        response = self.edit(address='Corrected address')
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertTrue(response.get_json()['success'])
        db.session.expire_all()
        updated = db.session.get(SavedRoster, source_id)
        self.assertEqual(json.loads(updated.student_json_data)[0]['address'],
                         'Corrected address')
        self.assertEqual(updated.teacher_username, 'former')
        after = self.snapshot()
        self.assertEqual(before[0][1:], after[0][1:])
        self.assertEqual(before[1], after[1])
        self.client.get('/school-reports/students')
        self.assertEqual(len(self.captured[-1]['students']), 53)

    def test_second_teacher_change_keeps_edit_access_and_revokes_stale_session(self):
        AssignedTeacher.query.filter_by(username='current').first().class_assigned = '9th A'
        db.session.add(AssignedTeacher(username='replacement', class_assigned='8th A',
                                       department='SCSHS'))
        db.session.commit()
        self.assertEqual(self.edit(address='Unauthorized').status_code, 403)
        self.set_session(username='replacement')
        self.assertTrue(self.edit(address='After reassignment').get_json()['success'])
        self.client.get('/school-reports')
        self.assertEqual(self.captured[-1]['stats']['total_students'], 53)
        self.assertEqual(self.approved.teacher_username, 'former')

    def test_delete_keeps_binding_when_count_changes_from_53_to_52(self):
        before = self.snapshot()
        with mock.patch('builtins.open', mock.mock_open()), mock.patch('os.makedirs'):
            response = self.client.delete('/delete/1')
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertTrue(response.get_json()['success'])
        self.client.get('/school-reports')
        self.assertEqual(self.captured[-1]['stats']['total_students'], 52)
        self.assertEqual(self.snapshot()[0][1:], before[0][1:])
        self.assertEqual(self.snapshot()[1], before[1])

    def test_unrelated_same_size_roster_cannot_steal_confirmed_source(self):
        db.session.add(roster('third-former', 53, '2025-26', 'Unrelated'))
        db.session.commit()
        self.assertTrue(self.edit(address='Correct source').get_json()['success'])
        self.assertEqual(json.loads(self.approved.student_json_data)[0]['address'],
                         'Correct source')
        self.assertNotIn('address', json.loads(
            SavedRoster.query.filter_by(teacher_username='third-former').first()
            .student_json_data)[0])

    def test_bulk_excel_update_uses_same_source_and_does_not_touch_marks(self):
        import pandas as pd
        before = self.snapshot()
        file = BytesIO()
        pd.DataFrame([{'Roll No / रोल नंबर': '1',
                       'Address / पत्ता': 'Excel correction'}]).to_excel(file, index=False)
        file.seek(0)
        response = self.client.post('/bulk', data={'file': (file, 'corrections.xlsx')})
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertTrue(response.get_json()['success'])
        self.assertEqual(json.loads(self.approved.student_json_data)[0]['address'],
                         'Excel correction')
        self.assertEqual(self.snapshot()[0][1:], before[0][1:])
        self.assertEqual(self.snapshot()[1], before[1])

    def _student_excel(self, rows):
        import pandas as pd
        file = BytesIO()
        pd.DataFrame(rows).to_excel(file, index=False)
        file.seek(0)
        return file

    def test_scssv_template_is_department_limited_and_includes_aadhaar(self):
        response = self.client.get('/school-reports/scssv-student-template')
        self.assertEqual(response.status_code, 403)

        self.set_session(username='scssv-current', dept='SCSSV')
        response = self.client.get('/school-reports/scssv-student-template')
        self.assertEqual(response.status_code, 200)
        from openpyxl import load_workbook
        workbook = load_workbook(BytesIO(response.data), data_only=True)
        headers = [cell.value for cell in workbook.active[4]]
        self.assertIn('Aadhar No / आधार नंबर', headers)

    def test_scssv_excel_update_adds_then_matches_again_by_aadhaar(self):
        self.set_session(username='scssv-current', dept='SCSSV')
        headers = {
            'Roll No / रोल नंबर': '17',
            'English Name / इंग्रजी नाव': 'Panchal Virendra Chandrakant',
            'Aadhar No / आधार नंबर': '012345678901',
            'GR No / जी.आर. नंबर': 'GR-17',
        }
        first = self.client.post(
            '/bulk', data={'file': (self._student_excel([headers]), 'students.xlsx')})
        self.assertEqual(first.status_code, 200, first.get_json())
        self.assertEqual(first.get_json()['added'], 1)
        stored = SavedRoster.query.filter_by(
            teacher_username='scssv-current', department='SCSSV',
            academic_year='2025-26').one()
        students = json.loads(stored.student_json_data)
        self.assertEqual(len(students), 1)
        self.assertEqual(students[0]['aadhar'], '012345678901')
        self.assertEqual(students[0]['english_name'], 'Chandrakant Panchal Virendra')

        # A changed roll/GR with the same Aadhaar updates the existing identity.
        headers['Roll No / रोल नंबर'] = '88'
        headers['GR No / जी.आर. नंबर'] = 'GR-88'
        second = self.client.post(
            '/bulk', data={'file': (self._student_excel([headers]), 'students.xlsx')})
        self.assertEqual(second.status_code, 200, second.get_json())
        self.assertEqual(second.get_json()['added'], 0)
        students = json.loads(stored.student_json_data)
        self.assertEqual(len(students), 1)
        self.assertEqual(students[0]['roll_no'], '17')

    def test_scssv_upload_rejects_duplicate_aadhaar_without_saving(self):
        self.set_session(username='scssv-current', dept='SCSSV')
        rows = [
            {'Roll No / रोल नंबर': '17',
             'English Name / इंग्रजी नाव': 'Student One',
             'Aadhar No / आधार नंबर': '012345678901'},
            {'Roll No / रोल नंबर': '18',
             'English Name / इंग्रजी नाव': 'Student Two',
             'Aadhar No / आधार नंबर': '012345678901'},
        ]
        response = self.client.post(
            '/bulk', data={'file': (self._student_excel(rows), 'students.xlsx')})
        self.assertEqual(response.status_code, 400)
        message = response.get_json()['message']
        self.assertIn('****8901', message)
        self.assertNotIn('012345678901', message)
        self.assertIn('Student One', message)
        self.assertIn('Student Two', message)
        self.assertEqual(SavedRoster.query.filter_by(
            teacher_username='scssv-current', department='SCSSV').count(), 0)

    def test_scssv_upload_matches_legacy_name_roll_records_without_duplicating(self):
        self.set_session(username='scssv-current', dept='SCSSV')
        existing_students = [
            {'roll_no': 'GADAMBE RIVA RAMESH',
             'marathi_name': 'विद्यार्थी GADAMBE RIVA RAMESH',
             'english_name': '', 'standard': 'A'},
            {'roll_no': 'GADE SHRIKAR LAXMIKANT',
             'marathi_name': 'विद्यार्थी GADE SHRIKAR LAXMIKANT',
             'english_name': '', 'standard': 'A'},
        ]
        saved_roster = roster('scssv-current', 2, '2025-26', 'Fixture', dept='SCSSV')
        saved_roster.student_json_data = json.dumps(existing_students)
        saved_roster.total_students = len(existing_students)
        db.session.add(saved_roster)
        db.session.commit()

        rows = [
            {'Roll No / रोल नंबर': '1',
             'English Name / इंग्रजी नाव': 'ALKATWAR SHASHWAT AMBADAS',
             'Aadhar No / आधार नंबर': '111122223333'},
            {'Roll No / रोल नंबर': '7',
             'English Name / इंग्रजी नाव': 'GADAMBE RIVA RAMESH',
             'Aadhar No / आधार नंबर': '444455556666'},
            {'Roll No / रोल नंबर': '8',
             'English Name / इंग्रजी नाव': 'GADE SHRIKAR LAXMIKANT',
             'Aadhar No / आधार नंबर': '777788889999'},
        ]
        response = self.client.post(
            '/bulk', data={'file': (self._student_excel(rows), 'students.xlsx')})
        self.assertEqual(response.status_code, 200, response.get_json())
        payload = response.get_json()
        self.assertEqual(payload['added'], 1)
        self.assertEqual(payload['updated'], 2)
        self.assertEqual(payload['total'], 3)
        stored = json.loads(saved_roster.student_json_data)
        self.assertEqual(len(stored), 3)
        self.assertEqual(stored[0]['aadhar'], '444455556666')
        self.assertEqual(stored[0]['roll_no'], 'GADAMBE RIVA RAMESH')

    def test_scssv_upload_allows_duplicate_aadhaar_when_unique_existing_rolls_match(self):
        self.set_session(username='scssv-current', dept='SCSSV')
        shared_aadhaar = '123456789012'
        existing_students = [
            {'roll_no': '11', 'english_name': 'Existing Student One',
             'standard': '8th A', 'division': 'A'},
            {'roll_no': '22', 'english_name': 'Existing Student Two',
             'standard': '8th A', 'division': 'A'},
            {'roll_no': '31', 'english_name': 'Existing Student Three',
             'aadhar': shared_aadhaar, 'standard': '8th A', 'division': 'A'},
            {'roll_no': '32', 'english_name': 'Existing Student Four',
             'aadhar': shared_aadhaar, 'standard': '8th A', 'division': 'A'},
        ]
        saved_roster = roster('scssv-current', 2, '2025-26', 'Fixture', dept='SCSSV')
        saved_roster.student_json_data = json.dumps(existing_students)
        saved_roster.total_students = len(existing_students)
        db.session.add(saved_roster)
        db.session.commit()

        rows = [
            {'Roll No / रोल नंबर': '11',
             'Aadhar No / आधार नंबर': shared_aadhaar},
            {'Roll No / रोल नंबर': '22',
             'Aadhar No / आधार नंबर': shared_aadhaar},
            {'Roll No / रोल नंबर': '31',
             'Aadhar No / आधार नंबर': shared_aadhaar},
            {'Roll No / रोल नंबर': '32',
             'Aadhar No / आधार नंबर': shared_aadhaar},
        ]
        response = self.client.post(
            '/bulk', data={'file': (self._student_excel(rows), 'students.xlsx')})

        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()['added'], 0)
        stored_students = json.loads(saved_roster.student_json_data)
        self.assertEqual(len(stored_students), 4)
        self.assertEqual([student.get('aadhar') for student in stored_students],
                         [shared_aadhaar] * 4)

    def test_feedesk_scssv_aadhaar_helper_returns_only_unique_identity(self):
        source = (ROOT / 'organization_app.py').read_text()
        function = next(node for node in ast.parse(source).body
                        if isinstance(node, ast.FunctionDef)
                        and node.name == '_feedesk_scssv_aadhaar_match')
        namespace = {}
        exec(compile(ast.Module(body=[function], type_ignores=[]),
                     'organization_app.py', 'exec'), namespace)
        existing = [{'aadhar': '012345678901'}, {'aadhar': '987654321098'}]
        self.assertEqual(namespace['_feedesk_scssv_aadhaar_match'](
            {'aadhar': '012345678901'}, existing), 0)
        self.assertEqual(namespace['_feedesk_scssv_aadhaar_match'](
            {'aadhar': '000000000000'}, existing), None)
        self.assertEqual(namespace['_feedesk_scssv_aadhaar_match'](
            {'aadhar': '012345678901'}, existing + [{'aadhar': '012345678901'}]), -1)

    def test_upload_updates_existing_source_instead_of_creating_new_owner_copy(self):
        import pandas as pd
        before = self.snapshot()
        replacement = json.loads(self.approved.student_json_data)
        replacement[0]['address'] = 'Upload correction'
        self.ns.update(
            pd=pd, allowed_file=lambda filename: True,
            process_student_excel_data=lambda frame: replacement,
            relink_marks_after_upload=lambda *args: dict(
                success=True, auto_linked=0, unmatched=0, ambiguous=0))
        file = BytesIO()
        pd.DataFrame([{'fixture': 1}]).to_excel(file, index=False)
        file.seek(0)
        with mock.patch('builtins.open', mock.mock_open()), mock.patch('os.makedirs'):
            response = self.client.post('/upload', data={'file': (file, 'students.xlsx')})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(SavedRoster.query.count(), len(before[0]))
        self.assertEqual(json.loads(self.approved.student_json_data)[0]['address'],
                         'Upload correction')
        self.assertEqual(self.snapshot()[0][1:], before[0][1:])
        self.assertEqual(self.snapshot()[1], before[1])

    def test_failed_db_save_does_not_claim_success_or_write_backup(self):
        before = self.snapshot()
        with mock.patch.object(db.session, 'commit', side_effect=RuntimeError('fixture failure')):
            with mock.patch('builtins.open', mock.mock_open()) as backup:
                response = self.client.post('/edit/1', json={
                    'original_roll_no': '1', 'roll_number': '1', 'address': 'Not saved'})
                self.assertEqual(response.status_code, 500)
                self.assertFalse(response.get_json()['success'])
                backup.assert_not_called()
        self.assertEqual(self.snapshot(), before)

    def test_unambiguous_other_department_roster_still_allows_normal_corrections(self):
        other = SavedRoster.query.filter_by(teacher_username='mes-other').first()
        db.session.delete(other)
        db.session.commit()
        before = self.snapshot()
        self.set_session(username='mes-current', dept='MES')
        response = self.edit(address='MES correction')
        self.assertEqual(response.status_code, 200, response.get_json())
        selected = SavedRoster.query.filter_by(teacher_username='mes-former').first()
        self.assertEqual(json.loads(selected.student_json_data)[0]['address'], 'MES correction')
        self.assertEqual(self.approved.student_json_data, before[0][0][4])
        self.assertEqual(self.snapshot()[1], before[1])


if __name__ == '__main__':
    unittest.main()
