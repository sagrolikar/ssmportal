"""Build a minimal code-only update from the user's supplied FeeDesk v1.15 ZIP.

No application import, database access, or settings changes are performed.
"""

import argparse
import ast
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def build(source_path, output_path):
    with ZipFile(source_path) as source:
        original = source.read("feedesk_v1.15/app.py").decode("utf-8")
    start = original.index("@app.route('/sync-to-portal', methods=['POST'])")
    end = original.find("\n@app.route", start + 1)
    if end == -1:
        raise ValueError("Cannot locate the end of the FeeDesk sync route")
    route = original[start:end]

    replacements = [
        ("    import ssl\n", "    import ssl\n    from fee_report_payload import build_student_fee_payload\n"),
        (
            "        total_assigned = sum(rte_net_amount(a.assigned_amount, s.is_rte) for a in assignments)\n"
            "        total_paid = sum(r.total_amount for r in s.receipts)\n"
            "        remaining = max(0, total_assigned - total_paid)\n",
            "        fee_snapshot = build_student_fee_payload(\n"
            "            assignments, s.receipts, s.fee_payments, s.is_rte, rte_net_amount)\n"
            "        total_paid = float(fee_snapshot['fee_paid'])\n"
            "        remaining = float(fee_snapshot['fee_remaining'])\n",
        ),
        (
            "            'fee_paid': f\"{total_paid:.2f}\",\n"
            "            'fee_remaining': f\"{remaining:.2f}\",\n",
            "            **fee_snapshot,\n",
        ),
        (
            "            'standard': s.standard,\n",
            "            'standard': s.standard,\n            'academic_year': year,\n",
        ),
        (
            "        'department': _department,\n",
            "        'department': _department,\n        'academic_year': year,\n",
        ),
    ]
    for old, new in replacements:
        if old not in route:
            raise ValueError("The supplied FeeDesk sync code does not match v1.15")
        route = route.replace(old, new, 1)
    updated = original[:start] + route + original[end:]
    ast.parse(updated)

    helper = Path("fee_report_payload.py").read_text()
    ast.parse(helper)
    instructions = """FeeDesk v1.15 — Portal fee report sync update

हा फक्त code update आहे. यात database, instance folder किंवा settings नाहीत.

1. FeeDesk पूर्णपणे बंद करा.
2. चालू FeeDesk folder ची वेगळी पूर्ण backup copy घ्या.
3. ZIP मधील app.py चालू FeeDesk folder मधील app.py वर replace करा.
4. fee_report_payload.py त्याच folder मध्ये copy करा. दोन्ही files आवश्यक आहेत.
5. instance/database/settings/delete/restore यांमध्ये कोणताही बदल करू नका.
6. पोर्टलची नवीन आवृत्ती Publish झाल्यावर FeeDesk नेहमीप्रमाणे सुरू करा.
7. योग्य शैक्षणिक वर्ष निवडून Sync to Portal करा.
8. पोर्टलवरील Student Fee पान पुन्हा उघडा.

या बदलाने मूळ assigned fee, payment किंवा receipt records बदलत नाहीत.
नियमित फीचे प्रकार, कौशल्य फी, एकूण/भरलेली/बाकी रक्कम आणि सर्व उपलब्ध
पावती क्रमांक पोर्टलला पाठवले जातात. रकमा जुळत नसल्यास अंदाजे विभागणी
पाठवली जात नाही; मूळ एकत्रित रकमा व पावती क्रमांक कायम राहतात.
इतर वर्षातील डेटा चालू वर्षात चुकून सिंक होऊ नये म्हणून वर्ष जुळणे आवश्यक आहे.
"""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output_path, "w", ZIP_DEFLATED) as output:
        output.writestr("feedesk_v1.15/app.py", updated)
        output.writestr("feedesk_v1.15/fee_report_payload.py", helper)
        output.writestr("feedesk_v1.15/UPDATE_FEE_REPORT.txt", instructions)
    print(f"Created code-only update: {output_path}")
    print("Includes only app.py, fee_report_payload.py, and update instructions.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("output")
    args = parser.parse_args()
    build(args.source, args.output)
