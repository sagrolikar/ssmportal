import ast
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ProgressReportSubjectFilterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tree = ast.parse((ROOT / 'organization_app.py').read_text())
        helper = next(
            node for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == '_progress_report_should_show_subject'
        )
        namespace = {}
        exec(compile(ast.Module(body=[helper], type_ignores=[]),
                     str(ROOT / 'organization_app.py'), 'exec'), namespace)
        cls.should_show = staticmethod(
            namespace['_progress_report_should_show_subject']
        )

    def test_izest_print_shows_only_saved_marks_and_keeps_zero_or_absent(self):
        marks = {
            'Physics': 0,
            'Chemistry': -1,
            'Biology': 42,
            'Mathematics': None,
        }
        self.assertTrue(self.should_show('IZEST', marks, 'Physics'))
        self.assertTrue(self.should_show('IZEST', marks, 'Chemistry'))
        self.assertTrue(self.should_show('IZEST', marks, 'Biology'))
        self.assertFalse(self.should_show('IZEST', marks, 'Mathematics'))
        self.assertFalse(self.should_show('IZEST', marks, 'Information Technology'))
        self.assertFalse(self.should_show('IZEST', None, 'Physics'))

    def test_akarik_mark_dictionary_is_supported(self):
        self.assertTrue(
            self.should_show('IZEST', {'Physics': {'marks': 0, 'grade': 'A'}}, 'Physics')
        )
        self.assertFalse(
            self.should_show('IZEST', {'Physics': {'marks': None}}, 'Physics')
        )

    def test_other_departments_keep_existing_subject_visibility(self):
        self.assertTrue(self.should_show('SCSHS', {}, 'Unentered subject'))


if __name__ == '__main__':
    unittest.main()
