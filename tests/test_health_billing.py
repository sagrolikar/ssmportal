"""Regression tests for SANTHA health billing; the hostel roster is read-only."""
import ast
from datetime import datetime
from decimal import Decimal
from pathlib import Path
import re
import unittest

from flask import Flask, jsonify, request, session
from flask_sqlalchemy import SQLAlchemy


ROOT = Path(__file__).resolve().parents[1]


class HealthBillingTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask('health-billing-test')
        self.app.config.update(
            SECRET_KEY='test-only',
            SQLALCHEMY_DATABASE_URI='sqlite://',
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
        )
        db = SQLAlchemy(self.app)
        globals_ = {
            'db': db,
            'datetime': datetime,
            'Decimal': Decimal,
            're': re,
            'jsonify': jsonify,
            'request': request,
            'session': session,
            'cur_report_year': lambda: '2026-27',
            'CANONICAL_HOSTELS': ('सरदार वसतीगृह', 'समर्थ वसतीगृह', 'अनुसया मुलींचे वसतीगृह'),
        }
        tree = ast.parse((ROOT / 'organization_app.py').read_text())
        model_nodes = [
            node for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name in ('HostelStudent', 'HealthBillingRecord')
        ]
        function_names = {
            '_santha_health_billing_authorized',
            '_health_billing_academic_year',
            'api_santha_health_billing_login',
            'api_santha_health_billing_logout',
            'api_santha_health_billing',
        }
        route_nodes = [
            node for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name in function_names
        ]
        for node in route_nodes:
            node.decorator_list = []
        exec(compile(ast.Module(body=model_nodes + route_nodes, type_ignores=[]),
                     str(ROOT / 'organization_app.py'), 'exec'), globals_)
        self.db = db
        self.HostelStudent = globals_['HostelStudent']
        self.HealthBillingRecord = globals_['HealthBillingRecord']
        self.app.add_url_rule(
            '/api/santha/health/billing/login', methods=['POST'],
            view_func=globals_['api_santha_health_billing_login'])
        self.app.add_url_rule(
            '/api/santha/health/billing/logout', methods=['POST'],
            view_func=globals_['api_santha_health_billing_logout'])
        self.app.add_url_rule(
            '/api/santha/health/billing', methods=['GET', 'POST', 'PATCH'],
            view_func=globals_['api_santha_health_billing'])
        with self.app.app_context():
            db.create_all()
            self.student = self.HostelStudent(
                department='SCSHS',
                hostel_name='सरदार वसतीगृह',
                name='Vichare Pallavi Akash',
                student_class='5th',
                division='A',
                academic_year='2026-27',
            )
            self.old_year_student = self.HostelStudent(
                department='SCSHS',
                hostel_name='समर्थ वसतीगृह',
                name='Old Year Student',
                student_class='6th',
                division='B',
                academic_year='2025-26',
            )
            db.session.add_all([self.student, self.old_year_student])
            db.session.commit()
            self.student_id = self.student.id
            self.roster_before = (
                self.student.name, self.student.hostel_name,
                self.student.student_class, self.student.division,
                self.student.academic_year,
            )
        self.client = self.app.test_client()
        self.base_url = 'https://health-billing-test.invalid'

    def login(self):
        return self.client.post(
            '/api/santha/health/billing/login',
            json={'password': 'health123'}, base_url=self.base_url)

    def test_login_gates_list_and_logout_revokes_access(self):
        self.assertEqual(self.client.get(
            '/api/santha/health/billing', base_url=self.base_url).status_code, 403)
        rejected = self.client.post(
            '/api/santha/health/billing/login',
            json={'password': 'wrong'}, base_url=self.base_url)
        self.assertEqual(rejected.status_code, 403)
        self.assertTrue(self.login().json['success'])

        response = self.client.get(
            '/api/santha/health/billing', base_url=self.base_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json['students']), 1)
        self.assertEqual(response.json['students'][0]['name'], 'Vichare Pallavi Akash')
        self.assertIn('सरदार वसतीगृह', response.json['hostels'])

        self.client.post('/api/santha/health/billing/logout', base_url=self.base_url)
        self.assertEqual(self.client.get(
            '/api/santha/health/billing', base_url=self.base_url).status_code, 403)
        self.assertEqual(self.client.patch(
            '/api/santha/health/billing', json={'academic_year': '2026-27', 'bill_ids': [1]},
            base_url=self.base_url).status_code, 403)

    def test_report_search_hostel_filter_status_and_twenty_row_pagination(self):
        self.login()
        with self.app.app_context():
            for number in range(25):
                self.db.session.add(self.HealthBillingRecord(
                    student_id=self.student_id,
                    student_name=f'Pallavi Student {number:02d}',
                    hostel_name='सरदार वसतीगृह' if number < 22 else 'समर्थ वसतीगृह',
                    bill_date=f'2026-10-{(number % 28) + 1:02d}',
                    academic_year='2026-27',
                    amount=Decimal('100.00'),
                    is_paid=number % 2 == 0,
                    paid_at=datetime.utcnow() if number % 2 == 0 else None,
                ))
            self.db.session.commit()

        first = self.client.get(
            '/api/santha/health/billing?report=1&year=2026-27&page=1',
            base_url=self.base_url)
        second = self.client.get(
            '/api/santha/health/billing?report=1&year=2026-27&page=2',
            base_url=self.base_url)
        self.assertEqual(first.status_code, 200, first.json)
        self.assertEqual((first.json['total'], first.json['per_page'], first.json['pages']), (25, 20, 2))
        self.assertEqual(len(first.json['bills']), 20)
        self.assertEqual(len(second.json['bills']), 5)

        paid = self.client.get(
            '/api/santha/health/billing?report=1&year=2026-27&status=paid',
            base_url=self.base_url)
        unpaid = self.client.get(
            '/api/santha/health/billing?report=1&year=2026-27&status=unpaid',
            base_url=self.base_url)
        hostel = self.client.get(
            '/api/santha/health/billing?report=1&year=2026-27&hostel='
            '%E0%A4%B8%E0%A4%B0%E0%A4%A6%E0%A4%BE%E0%A4%B0%20'
            '%E0%A4%B5%E0%A4%B8%E0%A4%A4%E0%A5%80%E0%A4%97%E0%A5%83%E0%A4%B9',
            base_url=self.base_url)
        searched = self.client.get(
            '/api/santha/health/billing?report=1&year=2026-27&q=Student%2003',
            base_url=self.base_url)
        self.assertEqual(paid.json['total'], 13)
        self.assertEqual(unpaid.json['total'], 12)
        self.assertEqual(hostel.json['total'], 22)
        self.assertEqual(searched.json['total'], 1)
        self.assertEqual(searched.json['bills'][0]['student_name'], 'Pallavi Student 03')

    def test_selected_bills_can_be_marked_paid_without_touching_roster(self):
        self.login()
        with self.app.app_context():
            bills = [
                self.HealthBillingRecord(
                    student_id=self.student_id,
                    student_name=f'Student {number}',
                    hostel_name='सरदार वसतीगृह',
                    bill_date='2026-10-15',
                    academic_year='2026-27',
                    amount=Decimal('125.50'),
                )
                for number in (1, 2)
            ]
            self.db.session.add_all(bills)
            self.db.session.commit()
            bill_ids = [bill.id for bill in bills]

        response = self.client.patch(
            '/api/santha/health/billing',
            json={'academic_year': '2026-27', 'bill_ids': bill_ids},
            base_url=self.base_url)
        self.assertEqual(response.status_code, 200, response.json)
        self.assertEqual(response.json['updated'], 2)
        with self.app.app_context():
            saved = self.HealthBillingRecord.query.filter(
                self.HealthBillingRecord.id.in_(bill_ids)
            ).all()
            student = self.db.session.get(self.HostelStudent, self.student_id)
            self.assertTrue(all(row.is_paid and row.paid_at and row.paid_by for row in saved))
            self.assertEqual(student.name, self.roster_before[0])
            self.assertEqual(self.HostelStudent.query.count(), 2)

        paid = self.client.get(
            '/api/santha/health/billing?report=1&year=2026-27&status=paid',
            base_url=self.base_url)
        self.assertEqual(paid.json['total'], 2)
        repeated = self.client.patch(
            '/api/santha/health/billing',
            json={'academic_year': '2026-27', 'bill_ids': bill_ids},
            base_url=self.base_url)
        self.assertEqual(repeated.status_code, 409)
        self.assertEqual(self.client.patch(
            '/api/santha/health/billing',
            json={'academic_year': '2026-27', 'bill_ids': [9999]},
            base_url=self.base_url).status_code, 409)

    def test_roster_selection_saves_independent_bill_and_ignores_tampered_labels(self):
        self.login()
        response = self.client.post(
            '/api/santha/health/billing',
            json={
                'student_id': self.student_id,
                'student_name': 'Wrong Client Name',
                'hostel_name': 'Wrong Client Hostel',
                'bill_date': '2026-10-15',
                'amount': '125.50',
            },
            base_url=self.base_url,
        )
        self.assertEqual(response.status_code, 200, response.json)
        self.assertTrue(response.json['success'])
        with self.app.app_context():
            bill = self.HealthBillingRecord.query.one()
            student = self.db.session.get(self.HostelStudent, self.student_id)
            self.assertEqual(bill.student_id, self.student_id)
            self.assertEqual(bill.student_name, 'Vichare Pallavi Akash')
            self.assertEqual(bill.hostel_name, 'सरदार वसतीगृह')
            self.assertEqual(bill.amount, Decimal('125.50'))
            self.assertEqual(
                (student.name, student.hostel_name, student.student_class,
                 student.division, student.academic_year),
                self.roster_before,
            )

    def test_manual_bill_is_separate_and_does_not_create_hostel_student(self):
        self.login()
        response = self.client.post(
            '/api/santha/health/billing',
            json={
                'student_name': 'Manual Student',
                'hostel_name': 'इतर',
                'other_hostel_name': 'नवीन वसतिगृह',
                'bill_date': '2026-10-15',
                'amount': '80',
            },
            base_url=self.base_url,
        )
        self.assertEqual(response.status_code, 200, response.json)
        with self.app.app_context():
            bill = self.HealthBillingRecord.query.one()
            self.assertIsNone(bill.student_id)
            self.assertEqual(bill.student_name, 'Manual Student')
            self.assertEqual(bill.hostel_name, 'नवीन वसतिगृह')
            self.assertEqual(self.HostelStudent.query.count(), 2)

    def test_invalid_amount_date_student_and_hostel_never_create_bill(self):
        self.login()
        invalid_payloads = [
            {'student_id': self.student_id, 'bill_date': '2026-10-15', 'amount': '0'},
            {'student_id': self.student_id, 'bill_date': 'not-a-date', 'amount': '20'},
            {'student_id': 9999, 'bill_date': '2026-10-15', 'amount': '20'},
            {'student_name': 'Manual Student', 'hostel_name': '', 'bill_date': '2026-10-15', 'amount': '20'},
        ]
        for payload in invalid_payloads:
            response = self.client.post(
                '/api/santha/health/billing', json=payload, base_url=self.base_url)
            self.assertEqual(response.status_code, 400, response.json)
        with self.app.app_context():
            self.assertEqual(self.HealthBillingRecord.query.count(), 0)
            self.assertEqual(self.HostelStudent.query.count(), 2)

    def test_only_hostel_tab_supported_academic_years_are_accepted(self):
        self.login()
        bad_year = self.client.get(
            '/api/santha/health/billing?year=2025-26',
            base_url=self.base_url)
        self.assertEqual(bad_year.status_code, 400)
        valid_future_year = self.client.get(
            '/api/santha/health/billing?year=2042-43',
            base_url=self.base_url)
        self.assertEqual(valid_future_year.status_code, 200)
        self.assertEqual(valid_future_year.json['academic_year'], '2042-43')


if __name__ == '__main__':
    unittest.main()
