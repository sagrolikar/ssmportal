"""Regression tests for Akarik marks saving with long/duplicate roll_no values."""
import ast
from datetime import datetime
import re
import unittest
from pathlib import Path

from flask import Flask, jsonify, request, session
from flask_sqlalchemy import SQLAlchemy


ROOT = Path(__file__).resolve().parents[1]
db = SQLAlchemy()


class AkarikMarkFixture(db.Model):
    __tablename__ = 'akarik_sankalit_marks'
    id = db.Column(db.Integer, primary_key=True)
    roll_no = db.Column(db.String(100), nullable=False)
    name = db.Column(db.String(100))
    standard = db.Column(db.String(20), nullable=False)
    division = db.Column(db.String(20), nullable=False)
    subject = db.Column(db.String(50), nullable=False)
    term = db.Column(db.String(20), nullable=False)
    department = db.Column(db.String(20), nullable=False, default='SCSHS')
    nirikshan = db.Column(db.Integer, default=0)
    tondi_kam = db.Column(db.Integer, default=0)
    pratyaksh_prayog = db.Column(db.Integer, default=0)
    upkram_kruti = db.Column(db.Integer, default=0)
    prakalp = db.Column(db.Integer, default=0)
    chachani = db.Column(db.Integer, default=0)
    swadhyay = db.Column(db.Integer, default=0)
    itar = db.Column(db.Integer, default=0)
    akarik_total = db.Column(db.Integer, default=0)
    tondi = db.Column(db.Integer, default=0)
    pratyakshik = db.Column(db.Integer, default=0)
    pariksha = db.Column(db.Integer, default=0)
    lekhi = db.Column(db.Integer, default=0)
    sankalit_total1 = db.Column(db.Integer, default=0)
    sankalit_total2 = db.Column(db.Integer, default=0)
    grade = db.Column(db.String(10))
    rank = db.Column(db.Integer)
    saved_at = db.Column(db.DateTime, default=datetime.utcnow)
    academic_year = db.Column(db.String(20), nullable=False, default='2026-27')
    __table_args__ = (
        db.UniqueConstraint(
            'roll_no', 'standard', 'division', 'subject', 'term',
            'department', 'academic_year', name='_akarik_unique_fixture'
        ),
    )


class SaveAkarikMarksTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask('save-akarik-tests')
        self.app.secret_key = 'test-only'
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite://'
        db.init_app(self.app)
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

        source = (ROOT / 'organization_app.py').read_text(encoding='utf-8')
        tree = ast.parse(source)
        fn = next(
            node for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == 'save_akarik_marks'
        )
        fn.decorator_list = []
        ns = {
            'session': session,
            'request': request,
            'jsonify': jsonify,
            're': re,
            'datetime': datetime,
            'db': db,
            'AkarikSankalitMarks': AkarikMarkFixture,
            '_other_students_marks_error': lambda pairs: None,
        }
        exec(compile(ast.Module(body=[fn], type_ignores=[]), 'organization_app.py', 'exec'), ns)
        self.app.add_url_rule('/api/save-akarik-marks', view_func=ns['save_akarik_marks'], methods=['POST'])
        self.client = self.app.test_client()
        with self.client.session_transaction() as sess:
            sess['teacher_logged_in'] = True
            sess['teacher_department'] = 'SCSSV'

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_marks_models_widen_roll_no_to_100_chars(self):
        source = (ROOT / 'organization_app.py').read_text(encoding='utf-8')
        tree = ast.parse(source)
        expected = {'GhatakMarks', 'FirstTermMarks', 'SecondTermMarks', 'AkarikSankalitMarks'}
        found = {}
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name in expected:
                for stmt in node.body:
                    if (isinstance(stmt, ast.Assign)
                            and any(isinstance(t, ast.Name) and t.id == 'roll_no' for t in stmt.targets)):
                        found[node.name] = ast.unparse(stmt.value)
        self.assertEqual(set(found.keys()), expected)
        for cls_name, expr in found.items():
            self.assertIn('db.String(100)', expr, f'{cls_name}.roll_no should be String(100)')

    def test_save_akarik_marks_accepts_long_rolls_and_deduplicates_batch(self):
        payload = {
            'marks': [
                {
                    'roll_no': 'GADE SHRIKAR LAXMIKANT',
                    'name': 'GADE SHRIKAR LAXMIKANT',
                    'class': '5th A', 'subject': 'Marathi', 'term': 'first',
                    'akarik_total': 18, 'sankalit_total1': 30, 'sankalit_total2': 48,
                    'grade': 'क 2', 'rank': 0,
                },
                {
                    'roll_no': 'KATKAMWAR MAYURESH DATTATRYA',
                    'name': 'KATKAMWAR MAYURESH DATTATRYA',
                    'class': '5th A', 'subject': 'Marathi', 'term': 'first',
                    'akarik_total': 20, 'sankalit_total1': 35, 'sankalit_total2': 55,
                    'grade': 'क 1', 'rank': 0,
                },
                # Duplicate roll_no with trailing whitespace in same POST batch
                {
                    'roll_no': 'KHAMSURE CHANDRASHEKHAR ',
                    'name': 'KHAMSURE CHANDRASHEKHAR',
                    'class': '5th A', 'subject': 'Marathi', 'term': 'first',
                    'akarik_total': 15, 'sankalit_total1': 20, 'sankalit_total2': 35,
                    'grade': 'नापास', 'rank': 0,
                },
                {
                    'roll_no': 'KHAMSURE CHANDRASHEKHAR',
                    'name': 'KHAMSURE CHANDRASHEKHAR',
                    'class': '5th A', 'subject': 'Marathi', 'term': 'first',
                    'akarik_total': 19, 'sankalit_total1': 25, 'sankalit_total2': 44,
                    'grade': 'क 2', 'rank': 0,
                },
            ]
        }
        resp = self.client.post('/api/save-akarik-marks', json=payload)
        self.assertEqual(resp.status_code, 200, resp.get_json())
        self.assertTrue(resp.get_json()['success'])
        self.assertEqual(resp.get_json()['saved_count'], 3)
        rows = {r.roll_no: r for r in AkarikMarkFixture.query.all()}
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows['KATKAMWAR MAYURESH DATTATRYA'].sankalit_total2, 55)
        self.assertEqual(rows['KHAMSURE CHANDRASHEKHAR'].sankalit_total2, 44)

    def test_mes_akarik_marks_accept_lkg_and_ukg_classes(self):
        with self.client.session_transaction() as sess:
            sess['teacher_department'] = 'MES'
        response = self.client.post('/api/save-akarik-marks', json={
            'marks': [
                {
                    'roll_no': 'MES-LKG-1', 'name': 'LKG Student',
                    'class': 'LKG A', 'subject': 'English', 'term': 'first',
                    'akarik_total': 12, 'sankalit_total2': 12,
                },
                {
                    'roll_no': 'MES-UKG-1', 'name': 'UKG Student',
                    'class': 'UKG A', 'subject': 'English', 'term': 'second',
                    'akarik_total': 14, 'sankalit_total2': 14,
                },
            ]
        })
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()['saved_count'], 2)
        rows = {row.standard: row for row in AkarikMarkFixture.query.all()}
        self.assertEqual(set(rows), {'LKG', 'UKG'})
        self.assertEqual(rows['LKG'].department, 'MES')
        self.assertEqual(rows['UKG'].term, 'second')

    def test_kg_akarik_marks_are_not_saved_for_other_departments(self):
        response = self.client.post('/api/save-akarik-marks', json={
            'marks': [{
                'roll_no': 'JBS-KG-1', 'name': 'KG Student',
                'class': 'UKG A', 'subject': 'English', 'term': 'first',
                'akarik_total': 10, 'sankalit_total2': 10,
            }]
        })
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()['saved_count'], 0)
        self.assertEqual(AkarikMarkFixture.query.count(), 0)

    def test_akarik_class_availability_is_school_and_term_scoped(self):
        source = (ROOT / 'organization_app.py').read_text(encoding='utf-8')
        tree = ast.parse(source)
        fn = next(
            node for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == '_akarik_enabled_for_class'
        )
        ns = {'re': re}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), 'organization_app.py', 'exec'), ns)
        enabled = ns['_akarik_enabled_for_class']

        for standard in ('LKG', 'UKG'):
            self.assertTrue(enabled('MES', standard, 'first'), standard)
            self.assertTrue(enabled('MES', standard, 'second'), standard)
        for standard in ('1st', '2nd', '3rd', '4th'):
            self.assertTrue(enabled('JBS', standard, 'first'), standard)
            self.assertTrue(enabled('JBS', standard, 'second'), standard)
            self.assertTrue(enabled('MES', standard, 'first'), standard)
            self.assertTrue(enabled('MES', standard, 'second'), standard)
        self.assertTrue(enabled('MES', '5th', 'first'))
        self.assertFalse(enabled('MES', '5th', 'second'))
        self.assertFalse(enabled('SCSHS', '4th', 'first'))
        self.assertFalse(enabled('JBS', 'UKG', 'first'))

    def test_scssv_display_name_strips_legacy_vidyarthi_prefix_only(self):
        source = (ROOT / 'organization_app.py').read_text(encoding='utf-8')
        tree = ast.parse(source)
        fn = next(
            node for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == '_scssv_display_name'
        )
        ns = {}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), 'organization_app.py', 'exec'), ns)
        disp = ns['_scssv_display_name']
        self.assertEqual(
            disp({'english_name': '', 'marathi_name': 'विद्यार्थी GADAMBE RIVA RAMESH'}),
            'GADAMBE RIVA RAMESH',
        )
        self.assertEqual(
            disp({'english_name': 'Riva Gadambe Ramesh'}),
            'Gadambe Ramesh Riva',
        )
        self.assertEqual(
            disp({'english_name': '', 'marathi_name': 'विद्यार्थी 5'}),
            '5 विद्यार्थी',
        )

    def test_scssv_nda_stream_maps_to_science_only_for_scssv(self):
        source = (ROOT / 'organization_app.py').read_text(encoding='utf-8')
        tree = ast.parse(source)
        needed = {'_feedesk_norm_standard', '_feedesk_norm_division',
                  '_feedesk_stream_key', '_feedesk_student_stream', '_feedesk_class_matches'}
        ns = {'_FEEDESK_DIV_MAP': {'अ': 'A', 'ब': 'B'}}
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name in needed:
                exec(compile(ast.Module(body=[node], type_ignores=[]), 'organization_app.py', 'exec'), ns)
        # Verify the SCSSV NDA -> SCIENCE rule is present and department-gated
        self.assertIn("dept == 'SCSSV' and std_norm in ('11th', '12th') and stream_key == 'NDA'", source)
        self.assertTrue(ns['_feedesk_class_matches']('11th SCIENCE', '11th', 'NDA', 'SCIENCE'))
        self.assertTrue(ns['_feedesk_class_matches']('12th SCIENCE', '12th', 'NDA', 'SCIENCE'))
        self.assertFalse(ns['_feedesk_class_matches']('11th SCIENCE', '11th', 'NDA', 'NDA'))

    def test_progress_report_and_bulk_cards_combine_evs_roman_parts(self):
        source = (ROOT / 'organization_app.py').read_text(encoding='utf-8')
        self.assertIn("('EVSI', 'EVS1')", source)
        self.assertIn("('EVSII', 'EVS2')", source)
        self.assertIn("if evs_1_data and evs_2_data:", source)
        self.assertIn("_evs_norm in ('EVS1', 'EVSI')", source)
        self.assertIn("_evs_norm in ('EVS2', 'EVSII')", source)


if __name__ == '__main__':
    unittest.main()
