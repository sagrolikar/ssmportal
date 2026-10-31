import unittest

from hostel_fee_details import build_hostel_fee_details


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
