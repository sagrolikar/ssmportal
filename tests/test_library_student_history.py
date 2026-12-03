import ast
import json
import re
import unittest
from datetime import datetime
from io import BytesIO
from pathlib import Path

from flask import Flask, jsonify, request, send_file, session
from flask_sqlalchemy import SQLAlchemy
from openpyxl import Workbook


class LibraryStudentHistoryTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.secret_key = "library-test-secret"
        self.app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite://"
        self.app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
        self.db = SQLAlchemy(self.app)
        db = self.db

        class StudentData(db.Model):
            id = db.Column(db.Integer, primary_key=True)
            department = db.Column(db.String(20))
            academic_year = db.Column(db.String(20))
            is_active = db.Column(db.Boolean)
            class_name = db.Column(db.String(30))
            student_json_data = db.Column(db.Text)

        self.StudentData = StudentData
        self.namespace = {
            "app": self.app,
            "db": db,
            "StudentData": StudentData,
            "request": request,
            "jsonify": jsonify,
            "session": session,
            "send_file": send_file,
            "datetime": datetime,
            "json": json,
            "re": re,
            "cur_report_year": lambda: "2026-27",
        }
        source = ast.parse(Path("organization_app.py").read_text())
        selected = [
            node for node in source.body
            if (isinstance(node, ast.ClassDef)
                and node.name in {"LibraryBook", "LibraryTransaction"})
            or (isinstance(node, ast.ClassDef) and node.name == "LibraryStaff")
            or (isinstance(node, ast.FunctionDef) and node.name in {
                "_library_dept",
                "_library_guard",
                "_lib_clip",
                "_library_search_normalize",
                "_library_staff_identity",
                "_library_student_identity",
                "library_staff_template",
                "library_search_staff",
                "library_parse_staff_excel",
                "library_search_students",
                "library_stats",
                "library_issue_book",
                "library_return_book",
                "library_list_transactions",
                "library_student_history",
            })
            or (isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name)
                        and target.id == "LIBRARY_STAFF_IMPORT_COLS"
                        for target in node.targets))
        ]
        exec(compile(ast.Module(body=selected, type_ignores=[]),
                     "<library-student-history>", "exec"), self.namespace)
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        self.LibraryStaff = self.namespace["LibraryStaff"]
        self.client = self.app.test_client()
        with self.client.session_transaction() as saved_session:
            saved_session["logged_in_department"] = "SCSSV"
        self.roster = StudentData(
            department="SCSSV",
            academic_year="2026-27",
            is_active=True,
            class_name="9th A",
            student_json_data=json.dumps([{
                "first_name": "Aarav",
                "father_name": "Ramesh",
                "surname": "Patil",
                "name": "Aarav Ramesh Patil",
                "aadhar": "1234 5678 9012",
                "admission_number": "GR-9001",
            }, {
                "name": "Neha Sunil Jadhav",
                "father_name": "Sunil",
                "surname": "Jadhav",
                "aadhar": "999988887777",
            }]),
        )
        db.session.add_all([
            self.roster,
            StudentData(
                department="SCSSV", academic_year="2025-26", is_active=True,
                class_name="8th A",
                student_json_data=json.dumps([{
                    "name": "Old Year Student", "aadhar": "222233334444",
                }])),
            StudentData(
                department="SCSHS", academic_year="2026-27", is_active=True,
                class_name="9th B",
                student_json_data=json.dumps([{
                    "name": "Other Department Student",
                    "aadhar": "333344445555",
                }])),
        ])
        self.book = self.namespace["LibraryBook"](
            department="SCSSV", book_no="B-1", title="Marathi Grammar",
            quantity=1, available=1,
        )
        db.session.add(self.book)
        db.session.commit()

    def _staff_excel(self, records):
        wb = Workbook()
        ws = wb.active
        ws.append(self.namespace["LIBRARY_STAFF_IMPORT_COLS"])
        for record in records:
            ws.append(record)
        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        return buf

    def tearDown(self):
        self.db.session.remove()
        self.db.drop_all()
        self.ctx.pop()

    def test_searches_all_active_classes_by_name_parts_or_aadhaar(self):
        father = self.client.get("/api/library/students?q=Ramesh")
        first = self.client.get("/api/library/students?q=Aarav")
        surname = self.client.get("/api/library/students?q=Patil")
        aadhaar = self.client.get("/api/library/students?q=9012")

        self.assertEqual(father.status_code, 200)
        self.assertEqual(father.json["total"], 1)
        self.assertEqual(father.json["students"][0]["name"], "Aarav Ramesh Patil")
        self.assertEqual(father.json["students"][0]["class_name"], "9th A")
        self.assertEqual(first.json["students"][0]["student_ref"],
                         father.json["students"][0]["student_ref"])
        self.assertEqual(surname.json["students"][0]["student_ref"],
                         father.json["students"][0]["student_ref"])
        self.assertEqual(aadhaar.json["students"][0]["aadhaar_masked"], "•••• 9012")
        self.assertNotIn("123456789012", json.dumps(aadhaar.json))
        self.assertEqual(
            self.client.get("/api/library/students?q=Old Year").json["total"], 0)
        self.assertEqual(
            self.client.get("/api/library/students?q=Other Department").json["total"], 0)

    def test_issue_return_report_and_student_history_are_linked(self):
        selected = self.client.get(
            "/api/library/students?q=123456789012").json["students"][0]
        self.db.session.add(self.namespace["LibraryTransaction"](
            department="SCSSV",
            book_id=self.book.id,
            book_title=self.book.title,
            book_no=self.book.book_no,
            borrower_name=selected["name"],
            borrower_info="ID: GR-9001, 9th A",
            issue_date="2025-08-10",
            due_date="2025-08-20",
            return_date="2025-08-18",
            status="returned",
        ))
        self.db.session.commit()
        issued = self.client.post("/api/library/issue", json={
            "book_id": self.book.id,
            "borrower_name": selected["name"],
            "borrower_info": "वर्ग: 9th A | प्रवेश क्र.: GR-9001",
            "borrower_identity_key": selected["student_ref"],
            "issue_date": "2026-11-01",
            "due_date": "2026-11-15",
            "issue_notes": "Exam reading",
        })
        self.assertEqual(issued.status_code, 200)
        self.assertEqual(issued.json["transaction"]["borrower_name"], "Aarav Ramesh Patil")
        open_report = self.client.get(
            "/api/library/transactions?status=issued&q=Aarav")
        self.assertEqual(open_report.json["total"], 1)

        returned = self.client.post("/api/library/return", json={
            "transaction_id": issued.json["transaction"]["id"],
            "return_date": "2026-11-10",
            "condition": "चांगली",
            "fine_amount": "5.50",
            "return_notes": "Returned in good condition",
        })
        self.assertEqual(returned.status_code, 200)
        self.assertEqual(returned.json["transaction"]["return_date"], "2026-11-10")
        self.assertEqual(returned.json["transaction"]["return_condition"], "चांगली")
        self.assertEqual(returned.json["transaction"]["fine_amount"], 5.5)

        report = self.client.get("/api/library/transactions?page=1&page_size=1")
        self.assertEqual(report.json["total"], 2)
        self.assertEqual(report.json["pages"], 2)
        self.assertEqual(report.json["transactions"][0]["status"], "returned")

        history = self.client.get(
            f"/api/library/transactions/{issued.json['transaction']['id']}/student-history")
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.json["summary"], {
            "times_borrowed": 2,
            "returned": 2,
            "currently_issued": 0,
            "different_books": 1,
        })
        self.assertEqual(history.json["transactions"][0]["book_title"], "Marathi Grammar")
        self.assertEqual(history.json["transactions"][0]["return_notes"],
                         "Returned in good condition")

    def test_report_can_filter_current_issue_by_selected_student(self):
        selected = self.client.get(
            "/api/library/students?q=Patil").json["students"][0]
        issued = self.client.post("/api/library/issue", json={
            "book_id": self.book.id,
            "borrower_name": selected["name"],
            "borrower_info": "वर्ग: 9th A",
            "borrower_identity_key": selected["student_ref"],
        })
        self.assertEqual(issued.status_code, 200)
        filtered = self.client.get(
            "/api/library/transactions?status=issued&student_ref="
            + selected["student_ref"]
            + "&student_name=Aarav%20Ramesh%20Patil&class_name=9th%20A")
        self.assertEqual(filtered.json["total"], 1)
        self.assertEqual(filtered.json["transactions"][0]["status"], "issued")

    def test_employee_excel_upload_is_department_scoped_and_upserts_without_deleting(self):
        template = self.client.get("/api/library/staff-template")
        self.assertEqual(template.status_code, 200)
        from openpyxl import load_workbook
        template_book = load_workbook(BytesIO(template.data), read_only=True)
        self.assertEqual(
            [cell.value for cell in template_book.active[1]],
            self.namespace["LIBRARY_STAFF_IMPORT_COLS"],
        )

        upload = self.client.post(
            "/api/library/parse-staff-excel",
            data={"file": (self._staff_excel([
                ["T-01", "Ramesh Patil", "Teacher", "Marathi"],
                ["", "Suresh Jadhav", "Clerk", "Office"],
            ]), "staff.xlsx")},
            content_type="multipart/form-data",
        )
        self.assertEqual(upload.status_code, 200)
        self.assertEqual(upload.json["added"], 2)
        self.assertEqual(self.LibraryStaff.query.filter_by(department="SCSSV").count(), 2)

        updated = self.client.post(
            "/api/library/parse-staff-excel",
            data={"file": (self._staff_excel([
                ["T-01", "Ramesh Patil", "Senior Teacher", "Marathi"],
            ]), "staff.xlsx")},
            content_type="multipart/form-data",
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json["added"], 0)
        self.assertEqual(updated.json["updated"], 1)
        self.assertEqual(self.LibraryStaff.query.filter_by(department="SCSSV").count(), 2)

        search = self.client.get("/api/library/staff?q=T-01")
        self.assertEqual(search.status_code, 200)
        self.assertEqual(search.json["total"], 1)
        self.assertEqual(search.json["staff"][0]["designation"], "Senior Teacher")
        self.assertEqual(
            self.client.get("/api/library/staff?q=Office").json["staff"][0]["name"],
            "Suresh Jadhav",
        )

        other_dept = self.LibraryStaff(
            department="SCSHS", staff_code="T-01", name="Other Department",
            designation="Teacher", unit="Campus", active=True)
        self.db.session.add(other_dept)
        self.db.session.commit()
        self.assertEqual(self.client.get("/api/library/staff?q=Other Department").json["total"], 0)
        rejected = self.client.post("/api/library/issue", json={
            "book_id": self.book.id,
            "borrower_type": "staff",
            "staff_id": other_dept.id,
        })
        self.assertEqual(rejected.status_code, 400)

    def test_staff_issue_return_and_history_stay_separate_from_student_history(self):
        upload = self.client.post(
            "/api/library/parse-staff-excel",
            data={"file": (self._staff_excel([
                ["T-22", "Aarav Ramesh Patil", "Teacher", "Library"],
            ]), "staff.xlsx")},
            content_type="multipart/form-data",
        )
        self.assertEqual(upload.status_code, 200)
        staff = self.client.get("/api/library/staff?q=T-22").json["staff"][0]

        self.db.session.add(self.namespace["LibraryTransaction"](
            department="SCSSV",
            book_id=self.book.id,
            book_title=self.book.title,
            borrower_name="Aarav Ramesh Patil",
            borrower_info="वर्ग: 9th A",
            borrower_identity_key="a" * 64,
            borrower_type="student",
            status="returned",
        ))
        self.db.session.commit()
        issued = self.client.post("/api/library/issue", json={
            "book_id": self.book.id,
            "borrower_type": "staff",
            "staff_id": staff["staff_id"],
        })
        self.assertEqual(issued.status_code, 200)
        self.assertEqual(issued.json["transaction"]["borrower_type"], "staff")
        self.assertEqual(issued.json["transaction"]["borrower_name"], "Aarav Ramesh Patil")

        filtered = self.client.get(
            "/api/library/transactions?borrower_type=staff&status=issued&student_ref="
            + staff["staff_ref"])
        self.assertEqual(filtered.json["total"], 1)
        self.assertEqual(filtered.json["transactions"][0]["borrower_type"], "staff")
        history = self.client.get(
            f"/api/library/transactions/{issued.json['transaction']['id']}/student-history")
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.json["borrower"]["type"], "staff")
        self.assertEqual(history.json["summary"]["times_borrowed"], 1)

        returned = self.client.post("/api/library/return", json={
            "transaction_id": issued.json["transaction"]["id"],
            "return_date": "2026-12-03",
            "condition": "चांगली",
        })
        self.assertEqual(returned.status_code, 200)
        final_history = self.client.get(
            f"/api/library/transactions/{issued.json['transaction']['id']}/student-history")
        self.assertEqual(final_history.json["summary"]["returned"], 1)
        self.assertEqual(final_history.json["summary"]["times_borrowed"], 1)


if __name__ == "__main__":
    unittest.main()
