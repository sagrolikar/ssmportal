"""Integration tests for the read-only hostel fee API and tenant/year limits."""
import ast
import json
import re
import unittest
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

from flask import Flask, jsonify, make_response, render_template, request
from flask_sqlalchemy import SQLAlchemy

from hostel_fee_details import build_hostel_fee_details
from student_fee_summary import student_fee_summary


class SanthaHostelFeeRouteTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(
            __name__, template_folder=str(Path("templates").resolve()))
        self.app.root_path = str(Path.cwd())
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

        class HealthBillingRecord(db.Model):
            id = db.Column(db.Integer, primary_key=True)
            student_id = db.Column(db.Integer)
            student_name = db.Column(db.String(200), nullable=False)
            hostel_name = db.Column(db.String(120), nullable=False)
            bill_date = db.Column(db.String(10), nullable=False)
            academic_year = db.Column(db.String(20), nullable=False)
            amount = db.Column(db.Numeric(12, 2), nullable=False)
            is_paid = db.Column(db.Boolean, nullable=False, default=False)
            note = db.Column(db.Text)

        self.HostelStudent = HostelStudent
        self.StudentData = StudentData
        self.HealthBillingRecord = HealthBillingRecord
        self.authorized = True
        self.namespace = {
            "app": self.app,
            "request": request,
            "jsonify": jsonify,
            "make_response": make_response,
            "render_template": render_template,
            "datetime": datetime,
            "HostelStudent": HostelStudent,
            "StudentData": StudentData,
            "HealthBillingRecord": HealthBillingRecord,
            "_santha_hostel_authorized": lambda: self.authorized,
            "_health_billing_academic_year": self.valid_year,
            "_health_billing_normalize_identity": lambda value: " ".join(
                str(value or "").split()).casefold(),
            "CANONICAL_HOSTELS": ("सरदार वसतीगृह", "समर्थ वसतीगृह"),
            "_normalize_hostel_name": lambda value: value,
            "_hostel_money": lambda value: float(str(value or "0").replace(",", "").strip() or 0),
            "cur_report_year": lambda: "2026-27",
            "build_hostel_fee_details": build_hostel_fee_details,
            "student_fee_summary": student_fee_summary,
            "_hostel_money": lambda value: float(
                str(value or "0").replace(",", "").strip() or 0),
            "_hostel_format_currency": self.format_currency,
            "json": json,
        }
        source = ast.parse(Path("organization_app.py").read_text())
        selected = [
            node for node in source.body
            if isinstance(node, ast.FunctionDef)
            and node.name in {
                "api_santha_hostel_fee_details",
                "_santha_hostel_fee_details_payload",
                "_health_billing_roster_identity_map",
                "download_santha_hostel_no_dues_certificates",
            }
        ]
        exec(compile(ast.Module(body=selected, type_ignores=[]),
                     "<santha-hostel-fee-routes>", "exec"), self.namespace)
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

    @staticmethod
    def format_currency(value):
        if value is None:
            return "—"
        whole, decimals = f"{float(value):.2f}".split(".")
        if len(whole) > 3:
            prefix, last_three = whole[:-3], whole[-3:]
            groups = []
            while prefix:
                groups.insert(0, prefix[-2:])
                prefix = prefix[:-2]
            whole = ",".join(groups + [last_three])
        return f"{whole}.{decimals}"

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

    def test_certificate_pdf_contains_only_selected_hostel_students_and_changes_no_rows(self):
        import sys
        from types import ModuleType
        from unittest.mock import patch

        rendered = {}

        class FakeHtml:
            def __init__(self, string, base_url):
                rendered["html"] = string
                rendered["base_url"] = base_url

            def write_pdf(self):
                return b"%PDF-certificate-test"

        fake_weasyprint = ModuleType("weasyprint")
        fake_weasyprint.HTML = FakeHtml
        before_count = self.HostelStudent.query.count()
        before_fee_json = self.StudentData.query.filter_by(
            department="SCSHS").first().student_json_data

        with patch.dict(sys.modules, {"weasyprint": fake_weasyprint}):
            response = self.client.get(
                "/santha/hostel-no-dues-certificate.pdf",
                query_string={
                    "hostel": "सरदार वसतीगृह",
                    "year": "2026-27",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, "application/pdf")
        self.assertIn("attachment;", response.headers["Content-Disposition"])
        self.assertEqual(response.data, b"%PDF-certificate-test")
        self.assertIn("Student One", rendered["html"])
        self.assertIn("Unmatched Hostel Student", rendered["html"])
        self.assertNotIn("Other Hostel Student", rendered["html"])
        self.assertEqual(rendered["html"].count('class="certificate"'), 2)
        self.assertIn("फीची बाकी रक्कम देय आहे", rendered["html"])
        self.assertIn("बाकी रक्कम", rendered["html"])
        self.assertIn(
            "पुन्हा वसतिगृहात प्रवेश घेताना एकूण भरावयाची फी (FeeDesk बाकी): 50.00 भरूनच प्रवेश घ्यावा.",
            rendered["html"],
        )
        self.assertNotIn("FeeDesk व वसतिगृह sync मधील उपलब्ध नोंदीनुसार", rendered["html"])
        self.assertNotIn("हे प्रमाणपत्र शैक्षणिक वर्ष", rendered["html"])
        self.assertIn(
            "© Shitalkumar Joshi | @ssmportal.net | CVR Lab, SSM",
            rendered["html"],
        )
        self.assertIn("html, body { margin: 0; padding: 0; }", rendered["html"])
        self.assertEqual(self.HostelStudent.query.count(), before_count)
        self.assertEqual(
            self.StudentData.query.filter_by(department="SCSHS").first().student_json_data,
            before_fee_json,
        )

    def test_certificate_includes_matched_health_bill_totals_and_combined_due_read_only(self):
        import sys
        from types import ModuleType
        from unittest.mock import patch

        other_hostel = self.HostelStudent.query.filter_by(
            name="Other Hostel Student").one()
        self.db.session.add_all([
            self.HostelStudent(
                academic_year="2026-27", hostel_name="सरदार वसतीगृह",
                department="SCSHS", name="Ambiguous Bill Student",
                student_class="8th", division="C",
                admission_number="AMB-1", mobile="9000000011"),
            self.HostelStudent(
                academic_year="2026-27", hostel_name="सरदार वसतीगृह",
                department="SCSHS", name="Ambiguous Bill Student",
                student_class="8th", division="D",
                admission_number="AMB-2", mobile="9000000012"),
            self.HealthBillingRecord(
                student_id=self.resident.id,
                student_name="Student One",
                hostel_name="सरदार वसतीगृह",
                bill_date="2026-10-14",
                academic_year="2026-27",
                amount=Decimal("100.00"),
                is_paid=True,
                note="TEST_PRIVATE_NOTE",
            ),
            self.HealthBillingRecord(
                student_id=self.resident.id,
                student_name="Student One",
                hostel_name="सरदार वसतीगृह",
                bill_date="2026-10-15",
                academic_year="2026-27",
                amount=Decimal("50.00"),
                is_paid=False,
            ),
            self.HealthBillingRecord(
                student_id=other_hostel.id,
                student_name="Other Hostel Student",
                hostel_name="समर्थ वसतीगृह",
                bill_date="2026-10-16",
                academic_year="2026-27",
                amount=Decimal("999.00"),
                is_paid=False,
            ),
            self.HealthBillingRecord(
                student_name="Unmatched Hostel Student",
                hostel_name="सरदार वसतीगृह",
                bill_date="2026-10-17",
                academic_year="2026-27",
                amount=Decimal("25.00"),
                is_paid=False,
            ),
            self.HealthBillingRecord(
                student_name="Not In Hostel Roster",
                hostel_name="सरदार वसतीगृह",
                bill_date="2026-10-18",
                academic_year="2026-27",
                amount=Decimal("900.00"),
                is_paid=False,
            ),
            self.HealthBillingRecord(
                student_name="Ambiguous Bill Student",
                hostel_name="सरदार वसतीगृह",
                bill_date="2026-10-19",
                academic_year="2026-27",
                amount=Decimal("888.00"),
                is_paid=False,
            ),
        ])
        self.db.session.commit()
        before_count = self.HealthBillingRecord.query.count()

        rendered = {}

        class FakeHtml:
            def __init__(self, string, base_url):
                rendered["html"] = string

            def write_pdf(self):
                return b"%PDF-health-billing-certificate-test"

        fake_weasyprint = ModuleType("weasyprint")
        fake_weasyprint.HTML = FakeHtml
        with patch.dict(sys.modules, {"weasyprint": fake_weasyprint}):
            response = self.client.get(
                "/santha/hostel-no-dues-certificate.pdf",
                query_string={
                    "hostel": "सरदार वसतीगृह",
                    "year": "2026-27",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn("एकूण बिल (2 नोंदी)", rendered["html"])
        self.assertIn("भरलेले बिल</td><td>100.00", rendered["html"])
        self.assertIn("बाकी बिल</td><td>50.00", rendered["html"])
        self.assertIn(
            "FeeDesk व संजीवनी बिल बाकी): 100.00 भरूनच प्रवेश घ्यावा.",
            rendered["html"],
        )
        self.assertIn("Unmatched Hostel Student", rendered["html"])
        self.assertNotIn("Other Hostel Student", rendered["html"])
        self.assertNotIn("999.00", rendered["html"])
        self.assertNotIn("900.00", rendered["html"])
        self.assertNotIn("888.00", rendered["html"])
        self.assertNotIn("TEST_PRIVATE_NOTE", rendered["html"])
        self.assertEqual(self.HealthBillingRecord.query.count(), before_count)

    def test_certificate_preview_returns_inline_pdf_without_changing_data(self):
        import sys
        from types import ModuleType
        from unittest.mock import patch

        class FakeHtml:
            def __init__(self, string, base_url):
                pass

            def write_pdf(self):
                return b"%PDF-preview-test"

        fake_weasyprint = ModuleType("weasyprint")
        fake_weasyprint.HTML = FakeHtml
        before_count = self.HostelStudent.query.count()
        before_fee_json = self.StudentData.query.filter_by(
            department="SCSHS").first().student_json_data

        with patch.dict(sys.modules, {"weasyprint": fake_weasyprint}):
            response = self.client.get(
                "/santha/hostel-no-dues-certificate.pdf",
                query_string={
                    "hostel": "सरदार वसतीगृह",
                    "year": "2026-27",
                    "preview": "1",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, "application/pdf")
        self.assertIn("inline;", response.headers["Content-Disposition"])
        self.assertEqual(response.data, b"%PDF-preview-test")
        self.assertEqual(self.HostelStudent.query.count(), before_count)
        self.assertEqual(
            self.StudentData.query.filter_by(department="SCSHS").first().student_json_data,
            before_fee_json,
        )


if __name__ == "__main__":
    unittest.main()
