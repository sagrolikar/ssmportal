"""Integration tests for the read-only hostel fee API and tenant/year limits."""
import ast
import json
import re
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy

from hostel_fee_details import build_hostel_fee_details
from student_fee_summary import student_fee_summary


class SanthaHostelFeeRouteTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config.update(
            SECRET_KEY="hostel-fee-test",
            SQLALCHEMY_DATABASE_URI="sqlite://",
        )
        self.db = SQLAlchemy(self.app)
        db = self.db

        class HostelStudent(db.Model):
            id = db.Column(db.Integer, primary_key=True)
            academic_year = db.Column(db.String(20))
            hostel_name = db.Column(db.String(120))
            department = db.Column(db.String(20))
            name = db.Column(db.String(200))
            student_class = db.Column(db.String(30))
            division = db.Column(db.String(20))
            admission_number = db.Column(db.String(40))
            mobile = db.Column(db.String(20))
            fee_paid = db.Column(db.String(30))
            fee_remaining = db.Column(db.String(30))

        class StudentData(db.Model):
            id = db.Column(db.Integer, primary_key=True)
            academic_year = db.Column(db.String(20))
            department = db.Column(db.String(20))
            is_active = db.Column(db.Boolean)
            student_json_data = db.Column(db.Text)

        self.HostelStudent = HostelStudent
        self.StudentData = StudentData
        self.authorized = True
        self.namespace = {
            "app": self.app,
            "request": request,
            "jsonify": jsonify,
            "HostelStudent": HostelStudent,
            "StudentData": StudentData,
            "_santha_hostel_authorized": lambda: self.authorized,
            "_health_billing_academic_year": self.valid_year,
            "CANONICAL_HOSTELS": ("सरदार वसतीगृह", "समर्थ वसतीगृह"),
            "_normalize_hostel_name": lambda value: value,
            "_hostel_money": lambda value: float(str(value or "0").replace(",", "").strip() or 0),
            "cur_report_year": lambda: "2026-27",
            "build_hostel_fee_details": build_hostel_fee_details,
            "student_fee_summary": student_fee_summary,
            "json": json,
            "app_logger": None,
        }
        source = ast.parse(Path("organization_app.py").read_text())
        route = next(node for node in source.body
                     if isinstance(node, ast.FunctionDef)
                     and node.name == "api_santha_hostel_fee_details")
        exec(compile(ast.Module(body=[route], type_ignores=[]),
                     "<santha-hostel-fee-route>", "exec"), self.namespace)
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        self.client = self.app.test_client()

        self.resident = HostelStudent(
            academic_year="2026-27",
            hostel_name="सरदार वसतीगृह",
            department="SCSHS",
            name="Student One",
            student_class="9th",
            division="A",
            admission_number="A-1001",
            mobile="9000000001",
            fee_paid="200",
            fee_remaining="50",
        )
        fee_student = {
            "source": "feedesk",
            "name": "Student One",
            "english_name": "Student One",
            "marathi_name": "Student One",
            "gr_no": "A-1001",
            "standard": "9th A",
            "division": "A",
            "mobile": "9000000001",
            "fee_paid": "200",
            "fee_remaining": "50",
            "fee_total": "250",
            "fee_breakdown": {
                "regular": {"total": "200", "paid": "150", "remaining": "50"},
                "skill": {"total": "50", "paid": "50", "remaining": "0"},
            },
            "fee_items": [{
                "key": "type-1",
                "name": "Tuition",
                "total": "200",
                "paid": "150",
                "remaining": "50",
            }],
            "receipt_numbers": ["R-001", "R-002"],
        }
        self.db.session.add_all([
            self.resident,
            HostelStudent(
                academic_year="2026-27", hostel_name="सरदार वसतीगृह",
                department="SCSHS", name="Unmatched Hostel Student",
                student_class="8th", division="B",
                admission_number="A-UNMATCHED", mobile="9000000099",
                fee_paid="80", fee_remaining="20"),
            HostelStudent(
                academic_year="2026-27", hostel_name="समर्थ वसतीगृह",
                department="SCSHS", name="Other Hostel Student",
                student_class="9th", division="A",
                admission_number="A-1002", mobile="9000000002"),
            HostelStudent(
                academic_year="2025-26", hostel_name="सरदार वसतीगृह",
                department="SCSHS", name="Old Year Student",
                student_class="9th", division="A",
                admission_number="OLD-100", mobile="9000000003"),
            StudentData(
                academic_year="2026-27", department="SCSHS", is_active=True,
                student_json_data=json.dumps([fee_student])),
            StudentData(
                academic_year="2026-27", department="SCSSV", is_active=True,
                student_json_data=json.dumps([{
                    **fee_student, "fee_paid": "999", "gr_no": "A-1001",
                }])),
            StudentData(
                academic_year="2025-26", department="SCSHS", is_active=True,
                student_json_data=json.dumps([{
                    **fee_student, "gr_no": "OLD-100",
                }])),
        ])
        self.db.session.commit()

    @staticmethod
    def valid_year(value):
        match = re.fullmatch(r"(20\d{2})-(\d{2})", str(value or ""))
        if not match:
            return None
        start = int(match.group(1))
        return value if 2026 <= start <= 2042 and match.group(2) == f"{(start+1)%100:02d}" else None

    def tearDown(self):
        self.db.session.remove()
        self.db.drop_all()
        self.ctx.pop()

    def test_selected_hostel_and_year_only_return_reconciled_read_only_fee(self):
        before = self.resident.admission_number
        response = self.client.get(
            "/api/santha/hostel-fee-details",
            query_string={"hostel": "सरदार वसतीगृह", "year": "2026-27"},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json
        self.assertEqual(len(payload["students"]), 2)
        student = next(
            row for row in payload["students"]
            if row["admission_number"] == "A-1001")
        self.assertEqual(student["fee_summary"]["total_fee"], 250.0)
        self.assertEqual(student["fee_summary"]["regular_total"], 200.0)
        self.assertEqual(student["fee_summary"]["receipt_numbers"], ["R-001", "R-002"])
        unmatched_student = next(
            row for row in payload["students"]
            if row["admission_number"] == "A-UNMATCHED")
        self.assertFalse(unmatched_student["fee_details_available"])
        self.assertEqual(unmatched_student["fee_summary_source"], "hostel_snapshot")
        self.assertEqual(unmatched_student["fee_summary"]["total_fee"], 100.0)
        self.assertEqual(unmatched_student["fee_summary"]["paid"], 80.0)
        self.assertEqual(unmatched_student["fee_summary"]["remaining"], 20.0)
        self.assertEqual(payload["unmatched_count"], 1)
        self.assertEqual(payload["hostel_totals"], {
            "total": 350.0, "paid": 280.0, "remaining": 70.0})
        self.assertEqual(payload["fee_columns"], [{"key": "type-1", "name": "Tuition"}])
        self.assertEqual(self.resident.admission_number, before)
        self.assertEqual(
            self.StudentData.query.filter_by(department="SCSSV").first()
            .student_json_data.find('"fee_paid": "999"') > -1, True)

    def test_fee_matching_never_reduces_the_hostel_roster_count(self):
        self.db.session.add_all([
            self.HostelStudent(
                academic_year="2026-27",
                hostel_name="सरदार वसतीगृह",
                department="SCSHS",
                name=f"Resident {index}",
                student_class="8th",
                division="B",
                admission_number=f"RES-{index}",
                fee_paid="0",
                fee_remaining="0",
            )
            for index in range(110)
        ])
        self.db.session.commit()

        response = self.client.get(
            "/api/santha/hostel-fee-details",
            query_string={"hostel": "सरदार वसतीगृह", "year": "2026-27"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json["students"]), 112)
        self.assertEqual(response.json["unmatched_count"], 111)

    def test_rejects_invalid_hostel_year_and_unauthorized_requests(self):
        invalid_hostel = self.client.get(
            "/api/santha/hostel-fee-details",
            query_string={"hostel": "इतर", "year": "2026-27"},
        )
        invalid_year = self.client.get(
            "/api/santha/hostel-fee-details",
            query_string={"hostel": "सरदार वसतीगृह", "year": "2025-26"},
        )
        self.assertEqual(invalid_hostel.status_code, 400)
        self.assertEqual(invalid_year.status_code, 400)
        self.authorized = False
        denied = self.client.get(
            "/api/santha/hostel-fee-details",
            query_string={"hostel": "सरदार वसतीगृह", "year": "2026-27"},
        )
        self.assertEqual(denied.status_code, 403)


if __name__ == "__main__":
    unittest.main()
