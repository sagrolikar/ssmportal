import ast
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import openpyxl


ROOT = Path(__file__).resolve().parents[1]


def load_workbook_builder():
    tree = ast.parse((ROOT / "organization_app.py").read_text(encoding="utf-8"))
    helper = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "_build_hr_vacancy_processing_excel"
    )
    namespace = {"openpyxl": openpyxl, "datetime": datetime}
    exec(compile(ast.Module(body=[helper], type_ignores=[]), "organization_app.py", "exec"), namespace)
    return namespace[helper.name]


def test_vacancy_excel_contains_department_and_interview_fields():
    build = load_workbook_builder()
    row = SimpleNamespace(
        department="SCSHS",
        candidate_name="Test Candidate",
        candidate_position="Teacher",
        designation="",
        interview_marks="82",
        interview_date="2026-12-31",
        interview_time="10:30",
        interview_location="Sagroli",
        interviewer_name="Central HR",
        interview_type="व्यक्तिगत",
        selection_status="निवड",
        interview_other_info="Experience: 3 years",
        interview_remarks="Approved",
    )

    output = build([row], "ALL")
    workbook = openpyxl.load_workbook(output, data_only=True)
    sheet = workbook["मुलाखत प्रक्रिया"]

    assert sheet["A1"].value.startswith("संस्कृती संवर्धन मंडळ")
    assert sheet["B5"].value == "SCSHS"
    assert sheet["C5"].value == "Test Candidate"
    assert sheet["E5"].value == "82"
    assert sheet["M5"].value == "Approved"
    assert sheet.freeze_panes == "A5"
    assert sheet.page_setup.orientation == "landscape"


def test_export_endpoint_is_central_hr_only_and_limited_to_submitted_rows():
    tree = ast.parse((ROOT / "organization_app.py").read_text(encoding="utf-8"))
    route = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "hr_export_vacancy_processing"
    )
    source = ast.unparse(route)

    assert "if not is_admin" in source
    assert "filter_by(status='interview_submitted')" in source
    assert "filter_by(department=department)" in source
    assert "HRVacancyRequirement.id.in_(selected_ids)" in source
