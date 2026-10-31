import unittest

from hostel_fee_details import build_hostel_fee_details
from student_fee_summary import student_fee_summary


class HostelFeeDetailMatchingTests(unittest.TestCase):
    def setUp(self):
        self.resident = {
            "id": 12,
            "department": "SCSHS",
            "name": "Student One",
            "student_class": "9th",
            "division": "A",
            "admission_number": "A-1001",
            "mobile": "9000000001",
        }
        self.source = {
            "source": "feedesk",
            "name": "Student One",
            "gr_no": "A-1001",
            "standard": "9th A",
            "division": "A",
            "mobile": "9000000001",
            "fee_paid": "200",
            "fee_remaining": "50",
        }
        self.fee_rows = [{"department": "SCSHS", "students": [self.source]}]
        self.summary = lambda student: {
            "total_fee": 250.0,
            "paid": 200.0,
            "remaining": 50.0,
            "receipt_numbers": ["R-001"],
            "fee_items": {"type-1": {"name": "Regular", "total": 250.0}},
        }

    def test_matches_exact_gr_number_in_same_department_and_preserves_source(self):
        result = build_hostel_fee_details(
            [self.resident], self.fee_rows, self.summary)
        self.assertEqual(result[0]["fee_summary"]["receipt_numbers"], ["R-001"])
        self.assertTrue(result[0]["fee_details_available"])
        self.assertEqual(self.source["fee_paid"], "200")
        self.assertEqual(self.resident["admission_number"], "A-1001")

    def test_unique_gr_matches_even_when_fee_snapshot_prefers_another_name_script(self):
        source = {
            **self.source,
            "name": "विद्यार्थ्याचे मराठी नाव",
            "marathi_name": "विद्यार्थ्याचे मराठी नाव",
            "english_name": "A Different English Variant",
        }
        result = build_hostel_fee_details(
            [self.resident], [{"department": "SCSHS", "students": [source]}],
            self.summary)
        self.assertTrue(result[0]["fee_details_available"])

    def test_name_fallback_checks_all_source_name_aliases(self):
        resident = {**self.resident, "admission_number": "", "mobile": ""}
        source = {
            **self.source,
            "name": "विद्यार्थ्याचे मराठी नाव",
            "marathi_name": "विद्यार्थ्याचे मराठी नाव",
            "english_name": "Student One",
        }
        result = build_hostel_fee_details(
            [resident], [{"department": "SCSHS", "students": [source]}],
            self.summary)
        self.assertTrue(result[0]["fee_details_available"])

    def test_never_matches_student_from_another_department(self):
        rows = [{"department": "SCSSV", "students": [self.source]}]
        result = build_hostel_fee_details([self.resident], rows, self.summary)
        self.assertIsNone(result[0]["fee_summary"])

    def test_ambiguous_duplicate_admission_does_not_attach_wrong_fee(self):
        duplicate = {**self.source, "fee_paid": "999"}
        rows = [{"department": "SCSHS", "students": [self.source, duplicate]}]
        result = build_hostel_fee_details([self.resident], rows, self.summary)
        self.assertIsNone(result[0]["fee_summary"])

    def test_exact_duplicate_rows_choose_unique_breakdown_reconciled_to_hostel_snapshot(self):
        resident = {**self.resident, "fee_paid": "200", "fee_remaining": "50"}
        legacy = {**self.source, "fee_items_available": False}
        detailed = {
            **self.source,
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
        }
        result = build_hostel_fee_details(
            [resident],
            [{"department": "SCSHS", "students": [legacy, detailed]}],
            student_fee_summary,
        )
        self.assertTrue(result[0]["fee_details_available"])
        self.assertEqual(result[0]["fee_summary_source"], "class_fee")
        self.assertEqual(result[0]["fee_summary"]["total_fee"], 250.0)

    def test_unmatched_student_shows_hostel_snapshot_without_claiming_detail_match(self):
        resident = {**self.resident, "fee_paid": "200.00", "fee_remaining": "50.00"}
        result = build_hostel_fee_details([resident], [], self.summary)
        self.assertFalse(result[0]["fee_details_available"])
        self.assertEqual(result[0]["fee_summary_source"], "hostel_snapshot")
        self.assertEqual(result[0]["fee_summary"]["total_fee"], 250.0)
        self.assertEqual(result[0]["fee_summary"]["paid"], 200.0)
        self.assertEqual(result[0]["fee_summary"]["remaining"], 50.0)
        self.assertFalse(result[0]["fee_summary"]["breakdown_available"])
        self.assertEqual(result[0]["fee_summary"]["receipt_numbers"], [])

    def test_ambiguous_duplicate_gr_rows_fall_back_to_snapshot_without_attaching_fee(self):
        resident = {
            **self.resident,
            "mobile": "",
            "fee_paid": "200",
            "fee_remaining": "50",
        }
        other_mobile = {**self.source, "mobile": "9000000002"}
        result = build_hostel_fee_details(
            [resident],
            [{"department": "SCSHS", "students": [self.source, other_mobile]}],
            self.summary,
        )
        self.assertFalse(result[0]["fee_details_available"])
        self.assertEqual(result[0]["fee_summary_source"], "hostel_snapshot")
        self.assertEqual(result[0]["fee_summary"]["paid"], 200.0)

    def test_name_class_and_division_fallback_requires_unique_student(self):
        resident = {**self.resident, "admission_number": "", "mobile": ""}
        result = build_hostel_fee_details(
            [resident], self.fee_rows, self.summary)
        self.assertTrue(result[0]["fee_details_available"])
        duplicate = {**self.source, "gr_no": "OTHER"}
        rows = [{"department": "SCSHS", "students": [self.source, duplicate]}]
        result = build_hostel_fee_details([resident], rows, self.summary)
        self.assertIsNone(result[0]["fee_summary"])

    def test_ignores_non_feedesk_students(self):
        local = {**self.source, "source": "teacher"}
        result = build_hostel_fee_details(
            [self.resident], [{"department": "SCSHS", "students": [local]}],
            self.summary)
        self.assertIsNone(result[0]["fee_summary"])


if __name__ == "__main__":
    unittest.main()
