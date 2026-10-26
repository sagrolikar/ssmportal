"""Exercise actual demand routes with an isolated database, not live demands."""
import ast
from pathlib import Path
import unittest

from flask import Flask, jsonify, render_template, request, session
from flask_sqlalchemy import SQLAlchemy


class EnvDemandSubmissionTest(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__, template_folder=str(Path('templates').resolve()))
        self.app.config.update(SECRET_KEY='isolated-test', SQLALCHEMY_DATABASE_URI='sqlite://')
        self.db = SQLAlchemy(self.app)
        db = self.db

        class Project(db.Model):
            id = db.Column(db.Integer, primary_key=True)
            name = db.Column(db.String(150))

        class Demand(db.Model):
            __tablename__ = 'demand_requests'
            id = db.Column(db.Integer, primary_key=True)
            item_name = db.Column(db.String(200))
            department = db.Column(db.String(120))
            estimated_amount = db.Column(db.Float)
            description = db.Column(db.Text)
            priority = db.Column(db.String(20))
            required_date = db.Column(db.Date)
            requested_by = db.Column(db.String(120))
            status = db.Column(db.String(20))
            qc_meeting_date = db.Column(db.Date)
            qc_mudda_kramank = db.Column(db.String(100))
            qc_meeting_link = db.Column(db.Text)
            contractor_details = db.Column(db.Text)

        self.Demand = Demand
        namespace = dict(app=self.app, db=db, session=session, request=request,
                         jsonify=jsonify, render_template=render_template,
                         EnvProjectDept=Project, DemandRequest=Demand,
                         ENV_DEFAULT_PROJECT_DEPT='पर्यावरण व ग्रामीण विकास विभाग')
        source = ast.parse(Path('organization_app.py').read_text())
        for node in source.body:
            if isinstance(node, ast.FunctionDef) and node.name in (
                    'env_direct', 'submit_department_demand'):
                exec(compile(ast.Module(body=[node], type_ignores=[]), '<routes>', 'exec'),
                     namespace)
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        db.session.add(Project(name='Test ENV Project'))
        db.session.commit()
        self.client = self.app.test_client()
        self.payload = dict(dept_code='ENV', dept_name='Test ENV Project',
                            item_name='Seed', estimated_cost='2000', usage_info='Planting',
                            priority='medium', requester='Project Office',
                            demand_date='2026-10-26', required_date='2026-10-28',
                            qc_meeting_date='2026-10-21', qc_mudda_kramank='02',
                            qc_meeting_link='https://example.org/qc', contractor='Vendor')

    def tearDown(self):
        self.db.session.remove()
        self.db.drop_all()
        self.ctx.pop()

    def open_form(self):
        response = self.client.get('/env-direct')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'env_demand_token:', response.data)
        with self.client.session_transaction() as state:
            self.payload['env_demand_token'] = state['env_demand_token']
            self.assertNotIn('logged_in_department', state)

    def test_public_env_form_saves_project_and_qc_without_login(self):
        self.open_form()
        response = self.client.post('/api/submit-department-demand', json=self.payload)
        self.assertTrue(response.json['success'])
        row = self.Demand.query.one()
        self.assertEqual(row.department, 'Test ENV Project')
        self.assertEqual(row.status, 'pending')
        self.assertEqual(row.qc_mudda_kramank, '02')
        self.assertEqual(row.contractor_details, 'Vendor')
        self.assertEqual(row.estimated_amount, 2000)

    def test_missing_wrong_or_other_session_token_cannot_bypass_login(self):
        for token in (None, 'wrong'):
            self.payload['env_demand_token'] = token
            self.assertEqual(self.client.post(
                '/api/submit-department-demand', json=self.payload).status_code, 401)
        self.open_form()
        other = self.app.test_client()
        self.assertEqual(other.post('/api/submit-department-demand',
                                    json=self.payload).status_code, 401)
        self.assertEqual(self.Demand.query.count(), 0)

    def test_env_token_cannot_submit_as_other_department(self):
        self.open_form()
        for code in ('SCSHS', 'HEALTH', 'CONSTRUCTION', 'SANTHA_HOSTEL'):
            self.payload['dept_code'] = code
            self.assertEqual(self.client.post(
                '/api/submit-department-demand', json=self.payload).status_code, 401)
        self.assertEqual(self.Demand.query.count(), 0)

    def test_unknown_project_rejected(self):
        self.open_form()
        self.payload['dept_name'] = 'Unregistered Department'
        self.assertEqual(self.client.post('/api/submit-department-demand',
                                         json=self.payload).status_code, 400)
        self.assertEqual(self.Demand.query.count(), 0)

    def test_other_logged_in_department_is_not_changed_by_env_visit(self):
        with self.client.session_transaction() as state:
            state['logged_in_department'] = 'SCSHS'
        self.open_form_without_session_assertion()
        result = self.client.post('/api/submit-department-demand', json=self.payload)
        self.assertTrue(result.json['success'])
        self.assertEqual(self.Demand.query.one().department, 'Test ENV Project')
        with self.client.session_transaction() as state:
            self.assertEqual(state['logged_in_department'], 'SCSHS')
        self.payload.pop('env_demand_token')
        result = self.client.post('/api/submit-department-demand', json=self.payload)
        self.assertTrue(result.json['success'])
        self.assertEqual(self.Demand.query.order_by(self.Demand.id.desc()).first().department,
                         'SCSHS')

    def open_form_without_session_assertion(self):
        self.assertEqual(self.client.get('/env-direct').status_code, 200)
        with self.client.session_transaction() as state:
            self.payload['env_demand_token'] = state['env_demand_token']


if __name__ == '__main__':
    unittest.main()
