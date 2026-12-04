"""Language switching exercises the real memo rendering/PDF tails, without DB IO."""
import ast
from copy import deepcopy
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
import re
import unittest
from urllib.parse import parse_qs, urlsplit

from flask import Flask, render_template, request
from pypdf import PdfReader

from markmemo_language import (
    english_subject, localize_markmemo, markmemo_options)


ROOT = Path(__file__).resolve().parents[1]
SUBJECTS = ['मराठी', 'इंग्रजी', 'हिंदी', 'गणित', 'विज्ञान',
            'इतिहास व भूगोल', 'संस्कृत', 'कार्यानुभव', 'शा. शिक्षण']
STUDENT = dict(
    name='देशमुख अनया अरुण', father_name='अरुण देशमुख', mother_name='माया देशमुख',
    address='सगरोळी, नांदेड', standard='8th A', roll_no='22', display_roll=19,
    child_id='1234', aadhar_no='XXXX-XXXX-1234', dob='24/10/2011',
    dob_word='Twenty Fourth October Two Thousand Eleven', rank=2,
    teacher_name='श्री वर्गशिक्षक', principal_name='श्री मुख्याध्यापक',
    academic_year='2025-26', exam_type='प्रथम सत्र परीक्षा',
    subjects=[dict(name=name, marks=90, max_marks=100, grade='A2',
                   is_grade_only=False) for name in SUBJECTS],
    total_marks=810, max_total=900, percentage=90.0,
    pass_fail_result='PASS', division_result='First', grade='A2',
)
SOURCE = dict(
    english_name='Anaya Arun Deshmukh', father_name_english='Arun Deshmukh',
    mother_name_english='Maya Deshmukh', address_english='Sagroli, Nanded')


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ('style', 'script'):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ('style', 'script'):
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


class MarkMemoLanguageTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask('memo-language-tests', template_folder=str(ROOT / 'templates'))
        # Execute only the new rendering tails from both actual routes. Their
        # unchanged data/marks-loading code is deliberately not invoked here.
        parsed = ast.parse((ROOT / 'organization_app.py').read_text())
        ns = dict(deepcopy=deepcopy, STUDENT=STUDENT, SOURCE=SOURCE,
                  request=request, render_template=render_template)
        for route_name, path in (
                ('progress_report_card', '/single/<roll_no>'),
                ('progress_report_card_both', '/both/<roll_no>')):
            original = next(n for n in parsed.body if
                            isinstance(n, ast.FunctionDef) and n.name == route_name)
            start = next(i for i, node in enumerate(original.body)
                         if isinstance(node, ast.ImportFrom)
                         and node.module == 'markmemo_language')
            prefix = ast.parse("""
student = deepcopy(STUDENT)
student_first = deepcopy(STUDENT)
student_second = dict(deepcopy(STUDENT), exam_type='द्वितीय सत्र परीक्षा')
student_data = deepcopy(SOURCE)
common_info = deepcopy(STUDENT)
dept_code = 'SCSHS'
school_name_marathi = 'श्री छत्रपती शिवाजी हायस्कूल व ज्युनिअर कॉलेज'
school_inst_name = 'Shri Chhatrapati Shivaji Highschool & Jr. College'
school_location = 'Sagroli, Nanded 431731'
school_address = school_inst_name + ' ' + school_location
current_time = '21/10/2026, 2:00 pm'
""").body
            original.body = prefix + original.body[start:]
            original.decorator_list = []
            exec(compile(ast.fix_missing_locations(ast.Module(
                body=[original], type_ignores=[])), 'organization_app.py', 'exec'), ns)
            self.app.add_url_rule(path, view_func=ns[route_name])
        self.client = self.app.test_client()

    def visible(self, html):
        parser = VisibleText()
        parser.feed(html)
        return ' '.join(parser.parts)

    def test_default_marathi_format_and_language_dropdown_on_both_views(self):
        for path in ('/single/22', '/both/22'):
            html = self.client.get(path).get_data(as_text=True)
            self.assertIn('<html lang="mr">', html)
            self.assertIn('id="markmemoLanguage"', html)
            self.assertIn('संस्कृती संवर्धन मंडळ', self.visible(html))
            self.assertIn('शाळा सुरू दिनांक', self.visible(html))
            self.assertIn('Marathi</option>', html)
            self.assertIn('English</option>', html)

    def test_progress_report_title_uses_selected_academic_year(self):
        student = deepcopy(STUDENT)
        student['academic_year'] = '2026-27'
        with self.app.test_request_context('/single/22'):
            html = render_template(
                'progress_report_card.html',
                student=student,
                current_time='04/12/2026, 12:00 pm',
                school_address='Sagroli, Nanded',
                school_name_marathi='School',
                **markmemo_options('/single/22', {}),
            )
        self.assertIn('PROGRESS REPORT: 2026-27', self.visible(html))
        self.assertNotIn('PROGRESS REPORT: 2025-26', self.visible(html))

    def test_english_translates_all_printed_content_in_both_views(self):
        for path in ('/single/22?exam_type=second&lang=en', '/both/22?lang=en'):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            html = response.get_data(as_text=True)
            self.assertIn('<html lang="en">', html)
            text = self.visible(html)
            self.assertNotRegex(text, r'[\u0900-\u097f]')
            for expected in ('Sanskruti Samvardhan Mandal', 'Deshmukh Anaya Arun',
                             'Arun Deshmukh', 'Maya Deshmukh', 'Mathematics',
                             'History and Geography', 'Physical Education',
                             'School Reopening Date', '15 June 2026',
                             'Previous Class Outstanding Fee', 'Total Fee Payable'):
                self.assertIn(expected, text)
            self.assertIn('810', text)
            self.assertIn('90.0%', text)

    def test_url_changes_preserve_exam_and_year_and_pdf_language(self):
        options = markmemo_options('/single/22', {
            'exam_type': 'second', 'year': '2025-26', 'lang': 'en', 'download': 'pdf'})
        english = parse_qs(urlsplit(options['memo_language_urls']['en']).query)
        self.assertEqual(english['exam_type'], ['second'])
        self.assertEqual(english['year'], ['2025-26'])
        self.assertNotIn('download', english)
        pdf = parse_qs(urlsplit(options['memo_pdf_url']).query)
        self.assertEqual(pdf['lang'], ['en'])
        self.assertEqual(pdf['download'], ['pdf'])
        self.assertEqual(markmemo_options('/both/22', {'lang': 'invalid'})['memo_language'], 'mr')

    def test_data_marks_and_absence_sentinel_are_not_modified(self):
        student = deepcopy(STUDENT)
        student['subjects'][0]['marks'] = 'A'
        before = deepcopy(student)
        source_before = deepcopy(SOURCE)
        english = localize_markmemo(student, SOURCE, 'en')
        self.assertEqual(student, before)
        self.assertEqual(SOURCE, source_before)
        self.assertEqual(english['subjects'][0]['marks'], 'A')
        for key in ('roll_no', 'child_id', 'aadhar_no', 'rank', 'grade',
                    'max_total', 'total_marks', 'percentage', 'academic_year'):
            self.assertEqual(english[key], student[key])
        self.assertEqual(localize_markmemo(student, SOURCE, 'mr'), student)

    def test_missing_english_personal_fields_use_roman_script_without_inventing_values(self):
        english = localize_markmemo(STUDENT, {}, 'en')
        self.assertTrue(english['name'])
        self.assertTrue(english['address'])
        self.assertNotRegex(str(english['father_name']), r'[\u0900-\u097f]')
        self.assertNotRegex(str(english['address']), r'[\u0900-\u097f]')
        self.assertEqual(localize_markmemo({'name': '', 'address': ''}, {}, 'en')['address'], '')
        self.assertEqual(english_subject('परिसर अभ्यास १'), 'Environmental Studies I')
        self.assertEqual(english_subject('हिंदी/संस्कृत'), 'Hindi/Sanskrit')

    def test_english_pdf_contains_translated_content_and_fits_one_a4_page(self):
        for path in ('/single/22?exam_type=second&lang=en&download=pdf',
                     '/both/22?lang=en&download=pdf'):
            response = self.client.get(path)
            self.assertEqual(response.mimetype, 'application/pdf',
                             response.get_data()[:150])
            pdf = PdfReader(BytesIO(response.get_data()))
            self.assertEqual(len(pdf.pages), 1)
            text = pdf.pages[0].extract_text()
            self.assertIn('School Reopening Date', text)
            self.assertIn('History and Geography', text)
            self.assertIn('Deshmukh Anaya Arun', text)
            self.assertNotRegex(text, r'[\u0900-\u097f]')
            self.assertNotIn('PDF Download', text)

    def test_combined_english_pdf_result_values_are_inside_each_card(self):
        from weasyprint import HTML
        # Extracted PDF text also includes clipped glyphs. Verify the actual
        # print-layout boxes, including all result values and fee-table text.
        for standard in ('8th A', '9th A'):
            student = localize_markmemo(deepcopy(STUDENT), SOURCE, 'en')
            student['standard'] = standard
            if standard == '9th A':
                student['subjects'] = student['subjects'][:6]
            with self.app.test_request_context('/both/22?lang=en'):
                html = render_template(
                    'progress_report_card_combined.html',
                    student_first=student, student_second=deepcopy(student),
                    school_name_marathi='Shri Chhatrapati Shivaji Highschool & Jr. College',
                    school_inst_name='Shri Chhatrapati Shivaji Highschool & Jr. College',
                    school_location='Sagroli, Nanded', current_time='21/10/2026',
                    is_pdf=True, **markmemo_options('/both/22', {'lang': 'en'}))
            document = HTML(string=html).render()
            self.assertEqual(len(document.pages), 1)
            cards = [box for box in document.pages[0]._page_box.descendants()
                     if box.element is not None
                     and box.element.get('class') == 'report-card'
                     and box.__class__.__name__ == 'FlexBox']
            self.assertEqual(len(cards), 2)
            for card in cards:
                section = next(box for box in card.descendants()
                               if box.element is not None
                               and box.element.get('class') == 'result-section')
                texts = [box for box in section.descendants()
                         if box.__class__.__name__ == 'TextBox']
                for expected in ('PASS', 'First', '90.0%', '2'):
                    self.assertTrue(any(box.text == expected for box in texts))
                for box in texts:
                    self.assertGreaterEqual(box.position_x, card.content_box_x())
                    self.assertLessEqual(
                        box.position_x + box.width,
                        card.content_box_x() + card.width - 4,
                        f'{standard}: clipped text {box.text!r}')


if __name__ == '__main__':
    unittest.main()
