import unittest

from teacher_login_export_helpers import (
    build_hr_mobile_index,
    build_schedule_mobile_index,
    resolve_teacher_export_mobile,
)


class TeacherLoginExportMobileTests(unittest.TestCase):
    def test_hr_fallback_matches_honorifics_and_preserves_login_mobile(self):
        contacts = build_hr_mobile_index([
            ("नवनाथ माने", "9876543210", True, "Active", "approved"),
        ])

        self.assertEqual(
            resolve_teacher_export_mobile("", "श्री. नवनाथ माने", contacts),
            "9876543210",
        )
        self.assertEqual(
            resolve_teacher_export_mobile("9123456789", "श्री. नवनाथ माने", contacts),
            "9123456789",
        )

    def test_ambiguous_or_inactive_hr_matches_do_not_supply_a_number(self):
        duplicate_contacts = build_hr_mobile_index([
            ("सुलभा सोमपुरे", "9876543210", True, "Active", "approved"),
            ("श्रीमती सुलभा सोमपुरे", "9876543211", True, "Active", "approved"),
        ])
        self.assertEqual(
            resolve_teacher_export_mobile("", "सुलभा सोमपुरे", duplicate_contacts),
            "N/A",
        )

        inactive_contacts = build_hr_mobile_index([
            ("नवनाथ माने", "9876543210", False, "Active", "approved"),
            ("अशोक जाधव", "9876543211", True, "Inactive", "approved"),
            ("रमेश वर्मा", "9876543212", True, "Active", "pending"),
        ])
        self.assertEqual(
            resolve_teacher_export_mobile("", "नवनाथ माने", inactive_contacts),
            "N/A",
        )
        self.assertEqual(
            resolve_teacher_export_mobile("", "अशोक जाधव", inactive_contacts),
            "N/A",
        )
        self.assertEqual(
            resolve_teacher_export_mobile("", "रमेश वर्मा", inactive_contacts),
            "N/A",
        )

    def test_timetable_number_is_used_and_duplicate_assignments_are_deduplicated(self):
        schedule_contacts = build_schedule_mobile_index([
            {"teacher_name": "नवनाथ माने", "mobile_number": "9876543210"},
            {"teacher_name": "श्री. नवनाथ माने", "mobile_number": "9876543210"},
        ])
        self.assertEqual(
            resolve_teacher_export_mobile(
                "", "नवनाथ माने", {}, schedule_contacts
            ),
            "9876543210",
        )

    def test_ambiguous_timetable_match_uses_unique_hr_or_stays_unavailable(self):
        schedule_contacts = build_schedule_mobile_index([
            {"teacher_name": "नवनाथ माने", "mobile_number": "9876543210"},
            {"teacher_name": "श्री. नवनाथ माने", "mobile_number": "9876543211"},
        ])
        hr_contacts = build_hr_mobile_index([
            ("नवनाथ माने", "9123456789", True, "Active", "approved"),
        ])
        self.assertEqual(
            resolve_teacher_export_mobile(
                "", "नवनाथ माने", hr_contacts, schedule_contacts
            ),
            "9123456789",
        )
        self.assertEqual(
            resolve_teacher_export_mobile(
                "", "नवनाथ माने", {}, schedule_contacts
            ),
            "N/A",
        )


if __name__ == "__main__":
    unittest.main()
