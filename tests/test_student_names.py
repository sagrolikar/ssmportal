"""Historical source names display uniformly without modifying marks or rosters."""
import ast
import copy
import json
from pathlib import Path
import re
import subprocess
from types import SimpleNamespace
import unittest

from student_name_utils import surname_first_student_name


class StudentNameTests(unittest.TestCase):
    def test_three_source_orders_have_the_same_surname_first_display(self):
        for name in ('Deshmukh Amit Ramesh', 'Amit Ramesh Deshmukh',
                     'Ramesh Deshmukh Amit'):
            student = dict(english_name=name,
                           father_name_english='Deshmukh Ramesh Shankar')
            before = copy.deepcopy(student)
            self.assertEqual(surname_first_student_name(student),
                             'Deshmukh Amit Ramesh')
            self.assertEqual(student, before)

    def test_marathi_and_single_parent_name_evidence(self):
        for name in ('जाधव आर्या मोहन', 'आर्या मोहन जाधव', 'मोहन जाधव आर्या'):
            self.assertEqual(surname_first_student_name(dict(
                marathi_name=name, father_name_marathi='जाधव मोहन माधव')),
                'जाधव आर्या मोहन')
        for name in ('Deshmukh Amit Ramesh', 'Amit Ramesh Deshmukh'):
            self.assertEqual(surname_first_student_name(dict(
                english_name=name, father_name_english='Ramesh')),
                'Deshmukh Amit Ramesh')

    def test_father_first_parent_metadata_and_short_names(self):
        self.assertEqual(surname_first_student_name(dict(
            english_name='Deshmukh Amit Ramesh',
            father_name_english='Ramesh Deshmukh')),
            'Deshmukh Amit Ramesh')
        self.assertEqual(surname_first_student_name(dict(
            english_name='Amit Deshmukh')), 'Deshmukh Amit')
        self.assertEqual(surname_first_student_name(dict(name='आर्या')), 'आर्या')
        self.assertEqual(surname_first_student_name({}), '')

    def test_canonical_roster_preserves_source_and_marks_identity(self):
        source = Path('organization_app.py').read_text()
        names = {
            '_surname_first', '_first_name_first', '_strip_ku_jbs',
            '_scssv_display_name', '_report_disp_name', '_student_is_hostel', '_student_report_sort_key',
            '_canonical_report_roster', '_student_name_identity_key',
            '_resolve_marks_entries_to_roster', '_progress_report_marks_by_roster',
            '_display_index_to_storage_index',
        }
        functions = [node for node in ast.parse(source).body
                     if isinstance(node, ast.FunctionDef) and node.name in names]
        namespace = {
            '_KU_RE': re.compile(r'(?:(?<=\s)|^)कु\.?(?=\s|$)'),
            '_recover_shifted_excel_student_name': lambda _student: '',
            'cur_report_year': lambda: '2026-27',
        }
        exec(compile(ast.Module(body=functions, type_ignores=[]),
                     'organization_app.py', 'exec'), namespace)
        for name in ('Deshmukh Amit Ramesh', 'Amit Ramesh Deshmukh',
                     'Ramesh Deshmukh Amit'):
            student = dict(roll_no='001', english_name=name,
                           father_name_english='Deshmukh Ramesh Shankar',
                           marathi_name='जाधव आर्या मोहन',
                           father_name_marathi='जाधव मोहन माधव')
            original = copy.deepcopy(student)
            roster = namespace['_canonical_report_roster']([student], 'MES')
            self.assertEqual(roster[0]['_report_name'], 'Deshmukh Amit Ramesh')
            self.assertEqual(roster[0]['_english_display_name'],
                             'Deshmukh Amit Ramesh')
            self.assertEqual(roster[0]['_marathi_display_name'], 'जाधव आर्या मोहन')
            self.assertEqual(roster[0]['roll_no'], '001')
            mark = SimpleNamespace(
                roll_no='001', name='Ramesh Deshmukh Amit',
                subject='मराठी', marks=17, saved_at=None)
            resolved, info = namespace['_resolve_marks_entries_to_roster'](
                [mark], roster)
            self.assertEqual(resolved, [mark])
            self.assertEqual(info['001']['roster_key'], '001::0')
            self.assertEqual(mark.marks, 17)
        self.assertEqual(
            namespace['_progress_report_marks_by_roster'](
                [mark], roster, lambda row: row.marks),
            {'001::0': {'मराठी': 17}})
        self.assertEqual(student, original)
        # Reusing an already canonical row must not rotate it again.
        again = namespace['_canonical_report_roster'](roster, 'MES')
        self.assertEqual(again[0]['_report_name'], roster[0]['_report_name'])
        students = [
            dict(roll_no='22', english_name='Zade Asha Kiran',
                 father_name_english='Zade Kiran Madhav'),
            dict(roll_no='03', english_name='Amit Ramesh Deshmukh',
                 father_name_english='Deshmukh Ramesh Shankar')]
        sorted_roster = namespace['_canonical_report_roster'](students, 'MES')
        self.assertEqual([row['roll_no'] for row in sorted_roster], ['03', '22'])
        self.assertEqual([row['display_roll'] for row in sorted_roster], [1, 2])
        self.assertEqual(namespace['_display_index_to_storage_index'](
            students, 1, 'MES'), 1)
        self.assertEqual(namespace['_display_index_to_storage_index'](
            students, 2, 'MES'), 0)
        jbs_row = namespace['_canonical_report_roster']([dict(
            roll_no='1', marathi_name='कु. जाधव आर्या मोहन',
            father_name_marathi='जाधव मोहन माधव')], 'JBS')[0]
        self.assertEqual(jbs_row['_report_name'], 'जाधव आर्या मोहन')
        self.assertEqual(jbs_row['_marathi_display_name'], 'जाधव आर्या मोहन')
        self.assertEqual(jbs_row['marathi_name'], 'कु. जाधव आर्या मोहन')

        izest_sci = namespace['_canonical_report_roster']([dict(
            roll_no='12', english_name='Anushka Anil Yadlod',
            marathi_name='अनुष्का अनिल यदलोड',
            standard='11th SCIENCE', source='feedesk')], 'IZEST')[0]
        self.assertEqual(izest_sci['_report_name'], 'Yadlod Anushka Anil')
        self.assertEqual(izest_sci['_english_display_name'],
                         'Yadlod Anushka Anil')
        self.assertEqual(izest_sci['_marathi_display_name'],
                         'यदलोड अनुष्का अनिल')
        self.assertEqual(izest_sci['english_name'],
                         'Anushka Anil Yadlod')
        izest_art = namespace['_canonical_report_roster']([dict(
            roll_no='13', english_name='Yogesh Vitthal Ingale',
            standard='11th ART', source='feedesk')], 'IZEST')[0]
        self.assertEqual(izest_art['_report_name'], 'Ingale Yogesh Vitthal')
        izest_12th_art = namespace['_canonical_report_roster']([dict(
            roll_no='14', english_name='Samrudhi Maroti Ambatwad',
            standard='12th ART', source='feedesk')], 'IZEST')[0]
        self.assertEqual(izest_12th_art['_report_name'],
                         'Ambatwad Samrudhi Maroti')
        izest_recovered = namespace['_canonical_report_roster']([dict(
            roll_no='15', english_name='Mahajan Shaurya Abhijit',
            standard='Mahajan Shaurya Abhijit A',
            _izest_recovered_name=True)], 'IZEST')[0]
        self.assertEqual(izest_recovered['_report_name'],
                         'Mahajan Shaurya Abhijit')
        self.assertEqual(izest_recovered['_english_display_name'],
                         'Mahajan Shaurya Abhijit')

    def test_scssv_uses_requested_name_order_without_changing_any_records(self):
        source = Path('organization_app.py').read_text()
        names = {
            '_surname_first', '_first_name_first', '_strip_ku_jbs',
            '_scssv_display_name', '_report_disp_name', '_student_is_hostel',
            '_student_report_sort_key', '_canonical_report_roster',
        }
        functions = [node for node in ast.parse(source).body
                     if isinstance(node, ast.FunctionDef) and node.name in names]
        namespace = {
            '_KU_RE': re.compile(r'(?:(?<=\s)|^)कु\.?(?=\s|$)'),
            '_student_name_identity_key': lambda value: str(value or '').casefold(),
            '_recover_shifted_excel_student_name': lambda _student: '',
        }
        exec(compile(ast.Module(body=functions, type_ignores=[]),
                     'organization_app.py', 'exec'), namespace)
        student = dict(
            roll_no='151', english_name='Chandrakant Panchal Virendra',
            marathi_name='चंद्रकांत पांचाळ वीरेंद्र',
            father_name_english='Chandrakant Panchal',
            father_name_marathi='चंद्रकांत पांचाळ')
        original = copy.deepcopy(student)
        roster = namespace['_canonical_report_roster']([student], 'SCSSV')

        self.assertEqual(roster[0]['_report_name'],
                         'Panchal Virendra Chandrakant')
        self.assertEqual(roster[0]['_english_display_name'],
                         'Panchal Virendra Chandrakant')
        self.assertEqual(roster[0]['_marathi_display_name'],
                         'पांचाळ वीरेंद्र चंद्रकांत')
        self.assertEqual(roster[0]['roll_no'], '151')
        self.assertEqual(student, original)
        again = namespace['_canonical_report_roster'](roster, 'SCSSV')
        self.assertEqual(again[0]['_report_name'],
                         'Panchal Virendra Chandrakant')

        other_school = namespace['_canonical_report_roster'](
            [dict(english_name='Chandrakant Panchal Virendra')], 'MES')
        self.assertEqual(other_school[0]['_report_name'],
                         'Virendra Chandrakant Panchal')

    def test_reused_roll_resolves_to_unique_matching_student_name(self):
        source = Path('organization_app.py').read_text()
        names = {
            '_surname_first', '_first_name_first', '_strip_ku_jbs',
            '_scssv_display_name', '_report_disp_name', '_student_is_hostel', '_student_report_sort_key',
            '_canonical_report_roster', '_student_name_identity_key',
            '_resolve_marks_entries_to_roster', '_progress_report_marks_by_roster',
        }
        functions = [node for node in ast.parse(source).body
                     if isinstance(node, ast.FunctionDef) and node.name in names]
        namespace = {
            '_KU_RE': re.compile(r'(?:(?<=\s)|^)कु\.?(?=\s|$)'),
            '_recover_shifted_excel_student_name': lambda _student: '',
        }
        exec(compile(ast.Module(body=functions, type_ignores=[]),
                     'organization_app.py', 'exec'), namespace)

        roster = namespace['_canonical_report_roster']([
            dict(roll_no='30', english_name='Patel Riya Suresh'),
            dict(roll_no='245', english_name='Pinjari Mohammad Asif'),
        ], 'SCSHS')
        saved_mark = SimpleNamespace(
            roll_no='30', name='Asif Pinjari Mohammad',
            subject='Marathi', marks=12, saved_at=None)
        resolved, info = namespace['_resolve_marks_entries_to_roster'](
            [saved_mark], roster)

        self.assertEqual(resolved, [saved_mark])
        self.assertEqual(info['30']['roll_no'], '245')
        self.assertEqual(
            namespace['_progress_report_marks_by_roster'](
                [saved_mark], roster, lambda row: row.marks),
            {'245::1': {'Marathi': 12}})
        self.assertEqual(saved_mark.marks, 12)

    def test_exact_roll_is_kept_when_mark_name_has_no_unique_roster_match(self):
        source = Path('organization_app.py').read_text()
        names = {
            '_surname_first', '_first_name_first', '_strip_ku_jbs',
            '_scssv_display_name', '_report_disp_name', '_student_is_hostel', '_student_report_sort_key',
            '_canonical_report_roster', '_student_name_identity_key',
            '_resolve_marks_entries_to_roster',
        }
        functions = [node for node in ast.parse(source).body
                     if isinstance(node, ast.FunctionDef) and node.name in names]
        namespace = {
            '_KU_RE': re.compile(r'(?:(?<=\s)|^)कु\.?(?=\s|$)'),
            '_recover_shifted_excel_student_name': lambda _student: '',
        }
        exec(compile(ast.Module(body=functions, type_ignores=[]),
                     'organization_app.py', 'exec'), namespace)

        roster = namespace['_canonical_report_roster']([
            dict(roll_no='30', english_name='Patel Riya Suresh'),
            dict(roll_no='245', english_name='Pinjari Mohammad Asif'),
        ], 'SCSHS')
        saved_mark = SimpleNamespace(
            roll_no='30', name='Legacy spelling unknown',
            subject='Marathi', marks=12, saved_at=None)
        resolved, info = namespace['_resolve_marks_entries_to_roster'](
            [saved_mark], roster)

        self.assertEqual(resolved, [saved_mark])
        self.assertEqual(info['30']['roll_no'], '30')

    def test_edit_without_name_change_preserves_legacy_storage(self):
        template = Path('templates/report_students.html').read_text()
        functions = [
            re.search(r'function ' + name + r'\([^)]*\) \{.*?\n        \}',
                      template, re.S).group(0)
            for name in ('firstNameFirstJS', 'studentNameForSave')]
        code = '\n'.join(functions) + """
const field = {value: 'Deshmukh Amit Ramesh',
 dataset: {displayName: 'Deshmukh Amit Ramesh',
           originalName: 'Deshmukh Amit Ramesh'}};
global.document = {getElementById: () => field};
const unchanged = [
 'Deshmukh Amit Ramesh', 'Amit Ramesh Deshmukh', 'Ramesh Deshmukh Amit'
].map(original => {
 field.dataset.originalName = original;
 return studentNameForSave('test');
});
field.value = 'Deshmukh Amita Ramesh';
const changed = studentNameForSave('test');
console.log(JSON.stringify({unchanged, changed}));
"""
        result = subprocess.run(
            ['node', '-e', code], check=True, capture_output=True, text=True)
        self.assertEqual(json.loads(result.stdout), {
            'unchanged': ['Deshmukh Amit Ramesh', 'Amit Ramesh Deshmukh',
                          'Ramesh Deshmukh Amit'],
            'changed': 'Amita Ramesh Deshmukh'})


if __name__ == '__main__':
    unittest.main()
