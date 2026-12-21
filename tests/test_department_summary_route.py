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
        self.model_globals = globals_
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

    def test_every_education_department_supports_all_six_exam_reports(self):
        from student_name_utils import surname_first_student_name
        self.model_globals['_canonical_report_roster'] = lambda rows, dept: [
            dict(row, _storage_index=i,
                 _report_name=surname_first_student_name(row),
                 display_roll=i + 1)
            for i, row in enumerate(rows)]
        expected_names = {
            surname_first_student_name(row)
            for row in json.loads(self.original.student_json_data)}
        for dept in ('SCSHS', 'JBS', 'MES', 'TCS', 'SCSSV', 'BBA', 'IZEST'):
            self.original.department = dept
            self.other.department = dept
            for row in self.marks:
                row.department = dept
            for row in self.model_globals['Subject'].query.rows:
                row.department = dept
            self.model_globals['TeacherLogin'].query = ReadOnlyQuery([
                SimpleNamespace(
                    department=dept, is_active=True,
                    username=self.original.teacher_username,
                    class_assigned=self.original.class_name)])
            with self.client.session_transaction(
                    base_url='https://report-test.invalid') as sess:
                sess['logged_in_department'] = dept
                sess['user_department'] = dept
            for exam in ('ghatak_1', 'ghatak_2', 'ghatak_3', 'ghatak_4',
                         'first', 'second'):
                with self.subTest(department=dept, exam=exam):
                    if exam.startswith('ghatak_'):
                        for row in self.marks:
                            row.test_no = f'चाचणी {exam[-1]}'
                    response = self.client.get(
                        '/school-reports/department-summary-preview?exam=' + exam,
                        base_url='https://report-test.invalid')
                    self.assertEqual(response.status_code, 200)
                    context = self.captured[-1]
                    self.assertEqual(context['department_code'], dept)
                    self.assertEqual(context['totals']['students'], 53)
                    self.assertFalse(context['roster_issues'])
                    self.assertIn('मुख्याध्यापक', response.get_data(as_text=True))
                    self.assertIn('उपमुख्याध्यापक', response.get_data(as_text=True))
                    self.assertIn('window.print()', response.get_data(as_text=True))
                    for row in context['rank_summary']:
                        for student in row.get('rank1_students', []):
                            self.assertIn(student['name'], expected_names)
            self.assertEqual(self.source_before, (
                self.original.student_json_data, self.other.student_json_data))

    def test_report_card_is_in_administration_for_all_education_departments(self):
        import re
        from jinja2 import Environment
        source = (ROOT / 'templates/simple_org_dashboard.html').read_text()
        heading = source.index('शैक्षणिक घोषवारा रिपोर्ट')
        self.assertEqual(source.count('शैक्षणिक घोषवारा रिपोर्ट'), 1)
        self.assertGreater(heading, source.index('id="admin"'))
        start = source.rfind('{% if', 0, heading)
        depth = 0
        end = None
        for match in re.finditer(
                r'\{%\s*(if|endif)\b.*?%\}', source[start:], re.S):
            depth += 1 if match.group(1) == 'if' else -1
            if depth == 0:
                end = start + match.end()
                break
        self.assertIsNotNone(end)
        template = Environment().from_string(source[start:end])
        for code in ('SCSHS', 'JBS', 'MES', 'TCS', 'SCSSV', 'BBA', 'IZEST'):
            with self.subTest(department=code):
                card = template.render(department=SimpleNamespace(code=code))
                self.assertIn('शैक्षणिक घोषवारा रिपोर्ट', card)
                self.assertIn('id="adminDepartmentSummaryExam"', card)
                self.assertIn('openDepartmentSummaryPreview(', card)
                self.assertEqual(card.count('<option value='), 9 if code == 'SCSHS' else 6)
        self.assertNotIn('शैक्षणिक घोषवारा रिपोर्ट', template.render(
            department=SimpleNamespace(code='UTKASH')))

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

    def test_unit_test_ignores_annual_100_point_subject_maximum(self):
        self.model_globals['Subject'].query.rows[0].max_marks = 100
        response = self.get_report()
        self.assertEqual(response.status_code, 200)
        context = self.captured[-1]
        expected_passed = sum(mark.marks >= 7 for mark in self.marks)
        self.assertGreater(expected_passed, 0)
        self.assertEqual(context['totals']['passed'], expected_passed)
        self.assertGreater(context['chart_max'], 0)
        for key in ('subject_summary', 'division_subject_summary'):
            self.assertEqual(context[key][0]['max_marks'], 20)
            self.assertEqual(context[key][0]['passed'], expected_passed)
            self.assertGreater(context[key][0]['percentage'], 0)
        self.assertEqual(context['totals']['present'],
                         context['totals']['passed'] + context['totals']['failed'])

    def test_legacy_science_alias_is_one_subject(self):
        self.marks.extend([
            SimpleNamespace(**dict(vars(self.marks[0]),
                                   subject='विज्ञान/परिसर अ.१', marks=12)),
            SimpleNamespace(**dict(vars(self.marks[0]),
                                   subject='SCI', marks=12)),
        ])
        self.get_report()
        rows = [r for r in self.captured[-1]['subject_summary']
                if r['subject'] == 'विज्ञान']
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['present'], 1)
        self.assertEqual(rows[0]['passed'], 1)

    def test_annual_subject_without_unit_test_rows_is_not_invented(self):
        self.model_globals['Subject'].query.rows.append(SimpleNamespace(
            standard='8th', division='A', department='SCSHS',
            is_active=True, name='भूगोल', max_marks=100))
        self.get_report()
        self.assertEqual(
            [r['subject'] for r in self.captured[-1]['subject_summary']],
            ['मराठी'])
        # Explicitly saved missing entries remain visible for the same exam.
        self.marks.append(SimpleNamespace(
            **dict(vars(self.marks[0]), subject='भूगोल', marks=0)))
        self.get_report()
        row = next(r for r in self.captured[-1]['subject_summary']
                   if r['subject'] == 'भूगोल')
        self.assertEqual(row['unentered'], 53)
        self.assertEqual(row['present'], 0)
        self.assertEqual(row['max_marks'], 20)

    def test_no_entered_marks_do_not_appear_as_zero_percent_failure(self):
        self.model_globals['TeacherLogin'].query.rows.append(SimpleNamespace(
            username='former', class_assigned='8th A',
            department='SCSHS', is_active=True))
        for mark in self.marks:
            mark.marks = 0
        response = self.get_report()
        html = response.get_data(as_text=True)
        self.assertIn('निकालासाठी गुणनोंद उपलब्ध नाही.', html)
        self.assertNotIn('कमी निकालाचा वर्ग', html)
        self.assertIn('<span class="bar-value">—</span>', html)

    def test_each_ranked_student_has_total_marks_and_percentage(self):
        for index, mark in enumerate(self.marks):
            mark.marks = 20 - index if index < 3 else 10
        response = self.get_report()
        self.assertEqual(response.status_code, 200)
        row = self.captured[-1]['rank_summary'][0]
        for rank in (1, 2, 3):
            students = row[f'rank{rank}_students']
            self.assertTrue(students)
            for student in students:
                self.assertEqual(student['rank'], rank)
                self.assertEqual(student['max_score'], 20)
                self.assertEqual(student['score'], 21 - rank)
                self.assertEqual(student['percentage'], (21 - rank) * 5)
        html = response.get_data(as_text=True)
        self.assertIn('100.00%', html)
        self.assertIn('95.00%', html)
        self.assertIn('90.00%', html)
        self.assertEqual(self.source_before, (
            self.original.student_json_data, self.other.student_json_data))

    def test_tied_scores_keep_all_three_rank_columns_populated(self):
        self.get_report()
        context = self.captured[-1]
        row = context['rank_summary'][0]
        self.assertTrue(row['rank1_students'])
        self.assertTrue(row['rank2_students'])
        self.assertTrue(row['rank3_students'])
        for rank in (1, 2, 3):
            self.assertTrue(all(student['score'] == 21 - rank
                                for student in row[f'rank{rank}_students']))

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

    def test_subject_order_and_msfc_aliases_count_each_student_once(self):
        names = [
            'English', 'Maths', 'SCI', 'HISTORY/GEOGRAPHY', 'GEOGRAPHY',
            'Hindi', 'SANSKRIT', 'MSFC(v1)', 'V1', 'MSFC(v2)', 'V2',
            'MSFC(v3)', 'V3',
        ]
        self.model_globals['Subject'].query.rows.extend([
            SimpleNamespace(
                standard='8th', division='A', department='SCSHS',
                is_active=True, name=name, max_marks=20)
            for name in names
        ])
        self.marks.extend([
            SimpleNamespace(**dict(vars(self.marks[0]), subject=name, marks=10))
            for name in names
        ])
        response = self.get_report()
        self.assertEqual(response.status_code, 200)
        context = self.captured[-1]
        expected = [
            'मराठी', 'इंग्रजी', 'गणित', 'विज्ञान', 'इतिहास', 'भूगोल',
            'हिंदी', 'संस्कृत', 'V1', 'V3', 'V2',
        ]
        self.assertEqual([r['subject'] for r in context['subject_summary']], expected)
        self.assertEqual([r['subject'] for r in context['division_subject_summary']], expected)
        for rows in (context['subject_summary'], context['division_subject_summary']):
            for row in rows:
                self.assertEqual(row['students'],
                                 row['present'] + row['absent'] + row['unentered'])
                self.assertEqual(row['present'], row['passed'] + row['failed'])
            for row in rows:
                if row['subject'] in ('V1', 'V2', 'V3'):
                    self.assertEqual(row['present'], 1)
                    self.assertEqual(row['passed'], 1)
        self.assertEqual(context['totals']['students'], 53)
        self.assertEqual(self.source_before, (
            self.original.student_json_data, self.other.student_json_data))

    def test_sixth_a_legacy_sociology_is_history_without_changing_saved_marks(self):
        for record in (self.original, self.other):
            record.standard = '6th'
            record.class_name = '6th A'
        for subject in self.model_globals['Subject'].query.rows:
            subject.standard = '6th'
        for mark in self.marks:
            mark.standard = '6th'
        self.model_globals['Subject'].query.rows.append(SimpleNamespace(
            standard='6th', division='A', department='SCSHS',
            is_active=True, name='SOCIOLOGY', max_marks=20))
        self.get_report()
        previous_passed = self.captured[-1]['totals']['passed']
        self.marks.extend([
            SimpleNamespace(**dict(
                vars(mark), subject='SOCIOLOGY',
                marks=1 if mark.roll_no == '19' else 20))
            for mark in list(self.marks)
        ])
        saved_marks = [dict(vars(mark)) for mark in self.marks]
        response = self.get_report()
        self.assertEqual(response.status_code, 200)
        context = self.captured[-1]
        for key in ('subject_summary', 'division_subject_summary'):
            history = [row for row in context[key] if row['subject'] == 'इतिहास']
            self.assertEqual(len(history), 1)
            self.assertEqual(history[0]['present'], 52)
            self.assertEqual(history[0]['passed'], 51)
            self.assertEqual(history[0]['failed'], 1)
            self.assertEqual(history[0]['unentered'], 1)
            self.assertFalse(any(row['subject'] == 'SOCIOLOGY'
                                 for row in context[key]))
        self.assertEqual(context['totals']['passed'], previous_passed - 1)
        self.assertEqual(context['rank_summary'][0]['rank1_students'][0]['max_score'], 40)
        self.assertEqual(saved_marks, [dict(vars(mark)) for mark in self.marks])
        self.assertEqual(self.source_before, (
            self.original.student_json_data, self.other.student_json_data))

    def test_college_sociology_is_not_renamed_to_history(self):
        for record in (self.original, self.other):
            record.standard = '11th'
            record.division = 'COLLEGE'
            record.class_name = '11th COLLEGE'
        for subject in self.model_globals['Subject'].query.rows:
            subject.standard = '11th'
            subject.division = 'COLLEGE'
            subject.name = 'SOCIOLOGY'
        for mark in self.marks:
            mark.standard = '11th'
            mark.division = 'COLLEGE'
            mark.subject = 'Sociology'
        response = self.client.get(
            '/school-reports/department-summary-preview?exam=ghatak_1&group=college',
            base_url='https://report-test.invalid')
        self.assertEqual(response.status_code, 200)
        for key in ('subject_summary', 'division_subject_summary'):
            self.assertEqual(
                [row['subject'] for row in self.captured[-1][key]], ['SOCIOLOGY'])

    def test_signatures_on_every_page_and_report_card_only_in_administration(self):
        response = self.get_report()
        html = response.get_data(as_text=True)
        page_count = self.captured[-1]['total_report_pages']
        self.assertEqual(html.count('<div class="signature">मुख्याध्यापक</div>'),
                         page_count)
        self.assertEqual(html.count('<div class="signature">उपमुख्याध्यापक</div>'),
                         page_count)
        self.assertIn('.page-footer { margin-top: 12mm;', html)
        self.assertNotIn('.page-footer { margin-top: auto;', html)
        dashboard = (ROOT / 'templates/simple_org_dashboard.html').read_text()
        self.assertEqual(dashboard.count('शैक्षणिक घोषवारा रिपोर्ट'), 1)
        self.assertNotIn('educationDepartmentSummaryExam', dashboard)
        self.assertNotIn('educationDepartmentSummaryGroup', dashboard)
        self.assertGreater(dashboard.index('शैक्षणिक घोषवारा रिपोर्ट'),
                           dashboard.index('id="admin" role="tabpanel"'))
        self.assertIn('function openDepartmentSummaryPreview(', dashboard)
        self.assertIn("openDepartmentSummaryPreview('adminDepartmentSummaryExam'", dashboard)

    def test_first_term_keeps_primary_first_term_marks_and_prefers_real_source(self):
        # MES 4th A (FirstTermMarks only) and 5th A (real FirstTermMarks + 1 stray Akarik row)
        roster_4 = SimpleNamespace(
            id=201, teacher_username='t4', class_name='4th A',
            standard='4th', division='A', department='MES', is_active=True,
            file_name='r4.json', student_json_data=json.dumps([
                {'roll_no': '1', 'english_name': 'Student One'},
                {'roll_no': '2', 'english_name': 'Student Two'},
            ]))
        roster_5 = SimpleNamespace(
            id=202, teacher_username='t5', class_name='5th A',
            standard='5th', division='A', department='MES', is_active=True,
            file_name='r5.json', student_json_data=json.dumps([
                {'roll_no': '1', 'english_name': 'Five One'},
                {'roll_no': '2', 'english_name': 'Five Two'},
            ]))
        self.model_globals['StudentData'].query = ReadOnlyQuery([roster_4, roster_5])
        self.model_globals['TeacherLogin'].query = ReadOnlyQuery([
            SimpleNamespace(department='MES', is_active=True, username='t4', class_assigned='4th A'),
            SimpleNamespace(department='MES', is_active=True, username='t5', class_assigned='5th A'),
        ])
        self.model_globals['Subject'].query = ReadOnlyQuery([
            SimpleNamespace(standard='4th', division='A', department='MES', is_active=True,
                            name='English', exam_type='प्रथम सत्र', max_marks=100),
            SimpleNamespace(standard='4th', division='A', department='MES', is_active=True,
                            name='Social Science', exam_type='घटक चाचणी 1', max_marks=25),
            SimpleNamespace(standard='5th', division='A', department='MES', is_active=True,
                            name='English', exam_type='प्रथम सत्र', max_marks=100),
        ])
        self.model_globals['FirstTermMarks'].query = ReadOnlyQuery([
            SimpleNamespace(roll_no='1', name='Student One', standard='4th', division='A',
                            department='MES', subject='English', marks=80, status='', saved_at=datetime(2026, 10, 1)),
            SimpleNamespace(roll_no='2', name='Student Two', standard='4th', division='A',
                            department='MES', subject='English', marks=70, status='', saved_at=datetime(2026, 10, 1)),
            SimpleNamespace(roll_no='1', name='Five One', standard='5th', division='A',
                            department='MES', subject='English', marks=90, status='', saved_at=datetime(2026, 10, 1)),
            SimpleNamespace(roll_no='2', name='Five Two', standard='5th', division='A',
                            department='MES', subject='English', marks=60, status='', saved_at=datetime(2026, 10, 1)),
        ])
        # Stray single row in AkarikSankalitMarks for 5th A must not eclipse 5th A FirstTermMarks.
        AkarikCls = self.model_globals['AkarikSankalitMarks']
        stray = AkarikCls()
        stray.roll_no = '1'
        stray.name = 'Five One'
        stray.standard = '5th'
        stray.division = 'A'
        stray.department = 'MES'
        stray.term = 'first'
        stray.subject = 'English'
        stray.sankalit_total2 = 100
        stray.saved_at = datetime(2026, 10, 2)
        self.model_globals['AkarikSankalitMarks'].query = ReadOnlyQuery([stray])

        with self.client.session_transaction(base_url='https://report-test.invalid') as sess:
            sess['logged_in_department'] = 'MES'
            sess['user_department'] = 'MES'

        response = self.client.get(
            '/school-reports/department-summary-preview?exam=first&lang=en',
            base_url='https://report-test.invalid')
        self.assertEqual(response.status_code, 200)
        context = self.captured[-1]
        by_class = {row['class_name']: row for row in context['summary']}
        self.assertEqual(by_class['4th A']['present'], 2)
        self.assertEqual(by_class['4th A']['passed'], 2)
        self.assertEqual(by_class['5th A']['present'], 2)
        self.assertEqual(by_class['5th A']['passed'], 2)
        # Unit-test subject (Social Science, max 25) must NOT leak into First Term.
        self.assertEqual([r['subject'] for r in context['subject_summary']], ['English'])
        self.assertEqual(context['subject_summary'][0]['max_marks'], 100)
        # English rendering check: no Marathi labels or signatures.
        html = response.get_data(as_text=True)
        self.assertIn('Millennium English School', html)
        self.assertIn('First Term — Summary Report', html)
        self.assertIn('<div class="signature">Principal</div>', html)
        self.assertIn('<div class="signature">Vice Principal</div>', html)
        self.assertNotIn('घोषवारा', html)
        self.assertNotIn('पटसंख्या', html)
        self.assertNotIn('उपमुख्याध्यापक', html)

    def test_mes_unit_test_uses_configured_25_max_marks_and_scssv_english(self):
        roster = SimpleNamespace(
            id=301, teacher_username='ts', class_name='6th C',
            standard='6th', division='C', department='SCSSV', is_active=True,
            file_name='r6c.json', student_json_data=json.dumps([
                {'roll_no': '1', 'english_name': 'Cadet One'},
            ]))
        self.model_globals['StudentData'].query = ReadOnlyQuery([roster])
        self.model_globals['TeacherLogin'].query = ReadOnlyQuery([
            SimpleNamespace(department='SCSSV', is_active=True, username='ts', class_assigned='6th C'),
        ])
        self.model_globals['Subject'].query = ReadOnlyQuery([
            SimpleNamespace(standard='6th', division='C', department='SCSSV', is_active=True,
                            name='English', exam_type='घटक चाचणी 1', max_marks=25),
        ])
        self.model_globals['GhatakMarks'].query = ReadOnlyQuery([
            SimpleNamespace(roll_no='1', name='Cadet One', standard='6th', division='C',
                            department='SCSSV', test_no='चाचणी 1', subject='English',
                            marks=23, status='', saved_at=datetime(2026, 10, 1)),
        ])
        with self.client.session_transaction(base_url='https://report-test.invalid') as sess:
            sess['logged_in_department'] = 'SCSSV'
            sess['user_department'] = 'SCSSV'
        response = self.client.get(
            '/school-reports/department-summary-preview?exam=ghatak_1&lang=en',
            base_url='https://report-test.invalid')
        self.assertEqual(response.status_code, 200)
        context = self.captured[-1]
        self.assertEqual(context['subject_summary'][0]['max_marks'], 25)
        rank1 = context['rank_summary'][0]['rank1_students'][0]
        self.assertEqual(rank1['max_score'], 25)
        self.assertEqual(rank1['percentage'], 92.0)
        html = response.get_data(as_text=True)
        self.assertIn('Rajarshi Shri Chhatrapati Shahu Sainiki Vidyalaya', html)
        self.assertIn('Unit Test 1 — Summary Report', html)
        self.assertNotIn('घोषवारा', html)


if __name__ == '__main__':
    unittest.main()
