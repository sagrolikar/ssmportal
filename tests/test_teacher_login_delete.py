"""Regression tests for department-safe teacher login deletion."""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace

from flask import Flask, jsonify, request, session


class FakeQuery:
    def __init__(self, rows):
        self.rows = rows

    def filter_by(self, **filters):
        return FakeQuery([
            row for row in self.rows
            if all(getattr(row, key, None) == value for key, value in filters.items())
        ])

    def first(self):
        return self.rows[0] if self.rows else None


class FakeDatabaseSession:
    def __init__(self, fail_commit=False):
        self.fail_commit = fail_commit
        self.deleted = []
        self.committed = False
        self.rolled_back = False

    def delete(self, row):
        self.deleted.append(row)

    def commit(self):
        if self.fail_commit:
            raise RuntimeError("database constraint detail")
        self.committed = True

    def rollback(self):
        self.rolled_back = True


def build_delete_app(department="SCSSV", fail_commit=False, master_admin=False):
    source = Path("organization_app.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    fn = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "delete_teacher_login"
    )
    fn.decorator_list = []

    row = SimpleNamespace(id=9, name="Test Teacher", department="SCSSV")
    db_session = FakeDatabaseSession(fail_commit=fail_commit)
    app = Flask("teacher-login-delete-test")
    app.secret_key = "test-only"
    namespace = {
        "request": request,
        "session": session,
        "jsonify": jsonify,
        "TeacherLogin": SimpleNamespace(query=FakeQuery([row])),
        "db": SimpleNamespace(session=db_session),
        "app": app,
        "_master_admin_password_matches": lambda candidate: candidate == "master-test-value",
    }
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "organization_app.py", "exec"), namespace)
    app.add_url_rule("/delete", view_func=namespace["delete_teacher_login"], methods=["POST"])
    client = app.test_client()
    with client.session_transaction() as sess:
        if department:
            sess["logged_in_department"] = department
        if master_admin:
            sess["master_admin_access"] = True
    return client, row, db_session


class TeacherLoginDeleteTests(unittest.TestCase):
    def test_master_password_comparison_uses_constant_time_comparison(self):
        tree = ast.parse(Path("organization_app.py").read_text(encoding="utf-8"))
        helper = next(
            node for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "_master_admin_password_matches"
        )
        namespace = {"MASTER_ADMIN_PASSWORD": "fixture-master-pass"}
        exec(
            compile(ast.Module(body=[helper], type_ignores=[]), "organization_app.py", "exec"),
            namespace,
        )
        matches = namespace["_master_admin_password_matches"]
        self.assertTrue(matches("fixture-master-pass"))
        self.assertFalse(matches("incorrect"))
        self.assertFalse(matches(""))
        self.assertFalse(matches(None))

    def test_password_input_is_masked_and_no_master_credential_is_in_template(self):
        template = Path("templates/simple_org_dashboard.html").read_text(encoding="utf-8")
        self.assertIn('type="password" class="form-control" id="teacherDeleteMasterPassword"', template)
        self.assertIn("master_password: masterPassword", template)
        self.assertNotIn("MASTER_ADMIN_PASSWORD", template)

    def test_deletes_only_the_login_in_the_current_department(self):
        client, row, db_session = build_delete_app()
        response = client.post(
            "/delete",
            json={"teacher_id": 9, "master_password": "master-test-value"},
            headers={"Referer": "https://ssmportal.net/scssv-dashboard"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["success"])
        self.assertEqual(db_session.deleted, [row])
        self.assertTrue(db_session.committed)
        self.assertFalse(db_session.rolled_back)

    def test_wrong_master_password_never_deletes_the_login(self):
        client, _, db_session = build_delete_app()
        response = client.post(
            "/delete",
            json={"teacher_id": 9, "master_password": "wrong-test-value"},
            headers={"Referer": "https://ssmportal.net/scssv-dashboard"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(response.get_json()["success"])
        self.assertEqual(db_session.deleted, [])
        self.assertFalse(db_session.committed)

    def test_rejects_department_mismatch_without_deleting(self):
        client, _, db_session = build_delete_app(department="SCSHS")
        response = client.post(
            "/delete",
            json={"teacher_id": 9, "master_password": "master-test-value"},
            headers={"Referer": "https://ssmportal.net/scssv-dashboard"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(db_session.deleted, [])

    def test_master_admin_session_can_delete_from_the_open_department_dashboard(self):
        client, row, db_session = build_delete_app(
            department="MASTER_ADMIN", master_admin=True
        )
        response = client.post(
            "/delete",
            json={"teacher_id": 9, "master_password": "master-test-value"},
            headers={"Referer": "https://ssmportal.net/scssv-dashboard"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(db_session.deleted, [row])

    def test_database_failure_rolls_back_and_does_not_expose_database_details(self):
        client, row, db_session = build_delete_app(fail_commit=True)
        response = client.post(
            "/delete",
            json={"teacher_id": 9, "master_password": "master-test-value"},
            headers={"Referer": "https://ssmportal.net/scssv-dashboard"},
        )
        self.assertEqual(response.status_code, 500)
        self.assertFalse(response.get_json()["success"])
        self.assertNotIn("database constraint detail", response.get_json()["message"])
        self.assertEqual(db_session.deleted, [row])
        self.assertTrue(db_session.rolled_back)

    def test_requires_department_context_and_valid_id(self):
        client, _, db_session = build_delete_app(department="")
        no_department = client.post("/delete", json={"teacher_id": 9})
        invalid_id = client.post(
            "/delete",
            json={"teacher_id": "not-an-id"},
            headers={"Referer": "https://ssmportal.net/scssv-dashboard"},
        )
        self.assertEqual(no_department.status_code, 403)
        self.assertEqual(invalid_id.status_code, 400)
        self.assertEqual(db_session.deleted, [])


if __name__ == "__main__":
    unittest.main()
