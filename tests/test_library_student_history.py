import ast
import json
import re
import unittest
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, request, session
from flask_sqlalchemy import SQLAlchemy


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
            or (isinstance(node, ast.FunctionDef) and node.name in {
                "_library_dept",
                "_library_guard",
                "_library_search_normalize",
                "_library_student_identity",
                "library_search_students",
                "library_stats",
                "library_issue_book",
                "library_return_book",
                "library_list_transactions",
                "library_student_history",
            })
        ]
        exec(compile(ast.Module(body=selected, type_ignores=[]),
                     "<library-student-history>", "exec"), self.namespace)
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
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


if __name__ == "__main__":
    unittest.main()
