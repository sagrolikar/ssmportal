"""A FeeDesk export from another year must not overwrite the current roster."""

import ast
import unittest
from pathlib import Path
from types import SimpleNamespace

from flask import Flask, jsonify, request


class FeedeskYearSafetyTest(unittest.TestCase):
    def test_wrong_year_is_rejected_before_any_roster_or_fee_write(self):
        app = Flask(__name__)
        source = ast.parse(Path("organization_app.py").read_text())
        route = next(node for node in source.body
                     if isinstance(node, ast.FunctionDef) and node.name == "feedesk_sync")
        namespace = {
            "app": app, "request": request, "jsonify": jsonify,
            "FEEDESK_SYNC_DEPTS": ("SCSHS",),
            "FeedeskSyncKey": SimpleNamespace(query=SimpleNamespace(
                get=lambda dept: SimpleNamespace(sync_key="test-only"))),
            "cur_report_year": lambda: "2026-27",
        }
        # Intentionally no database models or write functions in this namespace:
        # a request that passes the year guard cannot proceed unnoticed.
        exec(compile(ast.Module(body=[route], type_ignores=[]), "<fee-sync-year>", "exec"), namespace)
        response = app.test_client().post("/api/feedesk-sync", json={
            "department": "SCSHS", "secret": "test-only",
            "academic_year": "2025-26", "students": [],
        })
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json["success"])
        self.assertIn("नोंदी बदललेल्या नाहीत", response.json["message"])
