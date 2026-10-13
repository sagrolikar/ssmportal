import unittest
import json
from datetime import datetime
from types import SimpleNamespace

from jinja2 import Environment, FileSystemLoader
from report_summary_utils import choose_roster, subject_attempt, overall_attempt


def roster(identifier, owner, size, filename='upload.json'):
    return SimpleNamespace(
        id=identifier, teacher_username=owner, class_name='6th C',
        file_name=filename, student_json_data=json.dumps(
            [{'roll_no': str(index + 1)} for index in range(size)]),
        total_students=size,
    )


class RosterSelectionTests(unittest.TestCase):
    def test_current_teacher_wins_over_newer_legacy_record(self):
        old = roster(200, 'old', 17)
        current = roster(100, 'current', 60)
        self.assertIs(choose_roster([old, current], {('current', '6th C')}), current)

    def test_identical_current_broadcasts_are_counted_once(self):
        first, second = roster(1, 'one', 60), roster(2, 'two', 60)
        self.assertIs(choose_roster(
            [first, second], {('one', '6th C'), ('two', '6th C')}), second)

    def test_different_current_rosters_are_not_silently_overwritten(self):
        first, second = roster(1, 'one', 1), roster(2, 'two', 60)
        with self.assertRaises(ValueError):
            choose_roster([first, second], {('one', '6th C'), ('two', '6th C')})

    def test_only_feedesk_is_used_as_multirow_fallback(self):
        old, synced = roster(3, 'old', 17), roster(2, 'feedesk', 60, 'feedesk_students.json')
        self.assertIs(choose_roster([old, synced], set()), synced)

    def test_ambiguous_manual_rosters_fail_explicitly(self):
        with self.assertRaises(ValueError):
            choose_roster([roster(1, 'one', 17), roster(2, 'two', 60)], set())


class AttemptTests(unittest.TestCase):
    def test_unentered_is_not_absent(self):
        for marks in ([], [{'value': None}], [{'value': 0}]):
            self.assertEqual(subject_attempt(marks), ('unentered', None))

    def test_explicit_absence(self):
        for value in (-1, 'A'):
            self.assertEqual(subject_attempt([{'value': value}]), ('absent', None))

    def test_aliases_count_as_one_attempt(self):
        self.assertEqual(subject_attempt(
            [{'value': 9}, {'value': 12}, {'value': -1}]), ('present', 12))

    def test_partial_absence_cannot_be_overall_pass(self):
        attempts = [
            {'state': 'present', 'value': 12, 'threshold': 7},
            {'state': 'absent', 'value': None, 'threshold': 7},
        ]
        self.assertEqual(overall_attempt(attempts), 'failed')
        self.assertEqual(overall_attempt(attempts[:1]), 'passed')
        self.assertEqual(overall_attempt(attempts[1:]), 'absent')
        self.assertEqual(overall_attempt([]), 'unentered')

    def test_merged_report_is_two_pages_and_does_not_claim_zero_geography_attendance(self):
        subject = dict(subject='भूगोल', max_marks=20, students=55, present=0,
                       absent=0, unentered=55, passed=0, failed=0, percentage=0)
        total = dict(students=55, present=0, absent=0, unentered=55,
                     passed=0, failed=0, percentage=0)
        row = dict(total, class_name='7th D')
        template = Environment(loader=FileSystemLoader('templates')).get_template(
            'department_summary_preview.html')
        html = template.render(
            exam_title='घटक चाचणी 1', school_title='शाळा', school_address='',
            report_group_title='SCSHS', academic_year='2026-27',
            summary=[row], subject_summary=[subject], totals=total,
            generated_at=datetime.now())
        self.assertEqual(html.count('<section class="page'), 2)
        self.assertIn('मुख्याध्यापक', html)
        self.assertIn('उपमुख्याध्यापक', html)
        self.assertIn('गुण नोंद नाही', html)
        self.assertIn('<td>55</td><td>—</td><td>—</td><td>55</td>', html)


if __name__ == '__main__':
    unittest.main()
