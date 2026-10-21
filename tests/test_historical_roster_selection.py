"""A different-school copy must be proven, never guessed from teacher or size."""
from copy import deepcopy
import json
from types import SimpleNamespace
import unittest

from historical_roster_selection import exclude_proven_department_copies


def record(dept='SCSHS', owner='foreign-owner', size=3):
    return SimpleNamespace(
        id=1, department=dept, teacher_username=owner, class_name='9th A',
        academic_year='2025-26', file_name=f'students_{owner}_9th_A.json',
        student_json_data=json.dumps([
            dict(roll_no=str(i), student_id=str(100 + i), gr_no=str(200 + i),
                 english_name=f'Child Family{i} Parent')
            for i in range(size)]))


class HistoricalRosterSelectionTests(unittest.TestCase):
    def test_proven_copy_removed_without_changing_any_source(self):
        legacy = record()
        correct = record(owner='old-class-teacher', size=5)
        foreign = record(dept='SCSSV', size=4)
        before = deepcopy(vars(legacy)), deepcopy(vars(correct)), deepcopy(vars(foreign))
        result = exclude_proven_department_copies(
            [legacy, correct], [foreign], {'foreign-owner': 'SCSSV'})
        self.assertEqual(result, [correct])
        self.assertIs(result[0], correct)
        self.assertEqual(before, (vars(legacy), vars(correct), vars(foreign)))

    def test_case_and_name_order_are_not_false_ambiguity(self):
        legacy, foreign = record(), record(dept='SCSSV')
        rows = json.loads(foreign.student_json_data)
        for row in rows:
            row['english_name'] = ' '.join(reversed(row['english_name'].upper().split()))
        foreign.student_json_data = json.dumps(rows)
        self.assertEqual(exclude_proven_department_copies(
            [legacy], [foreign], {'foreign-owner': 'SCSSV'}), [])

    def test_every_student_must_match_name_and_stable_id_not_roll(self):
        for field, value in (('english_name', 'Unrelated Child Person'),
                             ('student_id', '98765')):
            legacy, foreign = record(), record(dept='SCSSV')
            rows = json.loads(foreign.student_json_data)
            rows[0][field] = value
            if field == 'student_id':
                rows[0]['gr_no'] = '87654'
            foreign.student_json_data = json.dumps(rows)
            self.assertEqual(exclude_proven_department_copies(
                [legacy], [foreign], {'foreign-owner': 'SCSSV'}), [legacy])

    def test_teacher_transfer_alone_does_not_exclude_historical_data(self):
        legacy = record()
        self.assertEqual(exclude_proven_department_copies(
            [legacy], [], {'foreign-owner': 'SCSSV'}), [legacy])

    def test_profiles_without_ids_need_matching_birth_and_parent_details(self):
        for mismatch in (False, True):
            legacy, foreign = record(), record(dept='SCSSV')
            for row in (legacy, foreign):
                payload = json.loads(row.student_json_data)
                payload[0].update(student_id='', gr_no='', date_of_birth='2011-03-02',
                                  father_name_english='Parent')
                if row is foreign and mismatch:
                    payload[0]['date_of_birth'] = '2011-04-02'
                row.student_json_data = json.dumps(payload)
            self.assertEqual(exclude_proven_department_copies(
                [legacy], [foreign], {'foreign-owner': 'SCSSV'}),
                [legacy] if mismatch else [])

    def test_different_year_class_or_file_cannot_exclude(self):
        for field, value in (('academic_year', '2026-27'),
                             ('class_name', '9th B'),
                             ('file_name', 'a_different_archive.json'),
                             ('teacher_username', 'another-owner')):
            legacy, foreign = record(), record(dept='SCSSV')
            setattr(foreign, field, value)
            self.assertEqual(exclude_proven_department_copies(
                [legacy], [foreign], {'foreign-owner': 'SCSSV'}), [legacy])

    def test_no_current_foreign_assignment_is_not_proof(self):
        legacy, foreign = record(), record(dept='SCSSV')
        for owners in ({}, {'foreign-owner': 'SCSHS'}):
            self.assertEqual(exclude_proven_department_copies(
                [legacy], [foreign], owners), [legacy])

    def test_malformed_empty_or_unidentified_rows_stay_ambiguous(self):
        for payload in ('bad json', '[]', '{}', '[{"roll_no":"1","name":"Child Person"}]'):
            legacy, foreign = record(), record(dept='SCSSV')
            legacy.student_json_data = payload
            self.assertEqual(exclude_proven_department_copies(
                [legacy], [foreign], {'foreign-owner': 'SCSSV'}), [legacy])


if __name__ == '__main__':
    unittest.main()
