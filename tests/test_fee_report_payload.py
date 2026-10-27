"""The FeeDesk sync reports real category fees and every available receipt."""

import unittest
from types import SimpleNamespace as Row

from fee_report_payload import build_student_fee_payload


def assignment(category, amount):
    return Row(assigned_amount=amount, fee_type=Row(
        id=1 if category == "नियमित फी" else 2, name=category, category=category))


def payment(category, amount):
    return Row(amount=amount, fee_type=Row(
        id=1 if category == "नियमित फी" else 2, name=category, category=category))


def receipt(number, amount):
    return Row(receipt_number=number, total_amount=amount)


class FeeReportPayloadTest(unittest.TestCase):
    def test_regular_skill_totals_receipts_and_overall_totals_reconcile(self):
        rows = [
            assignment("नियमित फी", 1000),
            assignment("पॅकेज फी", 2000),
        ]
        receipts = [receipt("NIY0001", 800), receipt("PKG0001", 1700)]
        payments = [
            payment("नियमित फी", 800),
            payment("पॅकेज फी", 1700),
        ]
        payload = build_student_fee_payload(rows, receipts, payments, False, lambda amount, rte: amount)
        self.assertEqual(payload, {
            "fee_total": "3000.00",
            "fee_paid": "2500.00",
            "fee_remaining": "500.00",
            "fee_breakdown": {
                "regular": {"total": "1000.00", "paid": "800.00", "remaining": "200.00"},
                "skill": {"total": "2000.00", "paid": "1700.00", "remaining": "300.00"},
            },
            "receipt_numbers": ["NIY0001", "PKG0001"],
            "fee_items": [
                {"key": "1", "name": "नियमित फी", "total": "1000.00",
                 "paid": "800.00", "remaining": "200.00"},
            ],
        })

    def test_unmatched_category_or_mismatched_receipt_total_keeps_source_totals(self):
        payload = build_student_fee_payload(
            [assignment("इतर शुल्क", 1000)],
            [receipt("NIY0001", 700), receipt("NIY0002", 100)],
            [payment("नियमित फी", 800)],
            False,
            lambda amount, rte: amount,
        )
        self.assertEqual(payload["fee_total"], "1000.00")
        self.assertEqual(payload["fee_paid"], "800.00")
        self.assertIsNone(payload["fee_breakdown"])
        self.assertEqual(payload["receipt_numbers"], ["NIY0001", "NIY0002"])

    def test_rte_adjustment_is_reflected_without_changing_source_rows(self):
        rows = [assignment("नियमित फी", 1000), assignment("पॅकेज फी", 500)]
        before = [(row.assigned_amount, row.fee_type.category) for row in rows]
        payload = build_student_fee_payload(
            rows, [receipt("NIY0001", 600)],
            [payment("नियमित फी", 400), payment("पॅकेज फी", 200)],
            True,
            lambda amount, rte: amount * 0.4 if rte else amount,
        )
        self.assertEqual(payload["fee_total"], "600.00")
        self.assertEqual(payload["fee_remaining"], "0.00")
        self.assertEqual(before, [(row.assigned_amount, row.fee_type.category) for row in rows])


if __name__ == "__main__":
    unittest.main()
