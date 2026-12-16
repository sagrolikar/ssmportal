import unittest
from report_summary_utils import (
    report_rank_name, report_subject_maximum, paginate_rank_rows,
    teacher_report_attempt, combine_term_subject_marks)


class ReportScaleAndNameTests(unittest.TestCase):
    def test_tied_rank_entries_continue_without_losing_any_student_or_score(self):
        students = [
            dict(name=f'Student Example {i}', score=75, max_score=100,
                 percentage=75, rank=3)
            for i in range(35)]
        row = dict(class_name='5th D', standard='5th', division='D',
                   rank1_students=[], rank2_students=[], rank3_students=students)
        pages = paginate_rank_rows([row])
        self.assertGreater(len(pages), 1)
        flattened = [student for page in pages for item in page
                     for student in item['rank3_students']]
        self.assertEqual(flattened, students)
        self.assertEqual(row['rank3_students'], students)
        self.assertTrue(all(len(item['rank3_students']) <= 8
                            for page in pages for item in page))
        self.assertEqual(paginate_rank_rows([]), [[]])

    def test_ghatak_is_20_even_if_annual_subject_max_is_100(self):
        self.assertEqual(report_subject_maximum('ghatak', 100, 20), 20)
        self.assertEqual(report_subject_maximum('first', 100, 30), 100)
        self.assertEqual(report_subject_maximum('second', None, 30), 30)

    def test_rank_uses_source_name_not_double_rotated_display(self):
        self.assertEqual(report_rank_name({
            'english_name': 'Deshmukh Amit Ramesh',
            'father_name_english': 'Deshmukh Ramesh Shankar',
            '_report_name': 'Deshmukh Amit Ramesh',
        }), 'Deshmukh Amit Ramesh')
        self.assertEqual(report_rank_name({
            'english_name': 'Amit Ramesh Deshmukh',
            'father_name_english': 'Deshmukh Ramesh Shankar',
            '_report_name': 'Deshmukh Amit Ramesh',
        }), 'Deshmukh Amit Ramesh')
        self.assertEqual(report_rank_name({
            'english_name': 'Amit Ramesh Deshmukh',
            'father_name_english': 'Ramesh',
        }), 'Deshmukh Amit Ramesh')
        self.assertEqual(report_rank_name({
            'english_name': 'Deshmukh Amit Ramesh',
            'father_name_english': 'Ramesh',
        }), 'Deshmukh Amit Ramesh')
        self.assertEqual(report_rank_name({
            'english_name': 'Unconfirmed Source Name',
            '_report_name': 'Name Unconfirmed Source',
        }), 'Name Unconfirmed Source')
import json
from datetime import datetime
from types import SimpleNamespace

from jinja2 import Environment, FileSystemLoader
from report_summary_utils import (
    choose_roster, choose_report_roster, subject_attempt, overall_attempt,
    top_three_complete_students, paginate_division_subject_rows,
)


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

    def test_admin_historical_report_uses_full_exam_name_match_not_newest_or_largest(self):
        correct = roster(45, 'former_teacher', 53)
        wrong = roster(96, 'another_teacher', 60)
        correct.student_json_data = json.dumps([
            {'roll_no': str(i), 'english_name': f'Original {i}'}
            for i in range(53)])
        wrong.student_json_data = json.dumps([
            {'roll_no': str(i), 'english_name': f'Different {i}'}
            for i in range(60)])
        originals = [r.student_json_data for r in (correct, wrong)]
        marks = [SimpleNamespace(name=f'Original {i}', marks=12) for i in range(52)]
        selected = choose_report_roster(
            [correct, wrong], set(), marks, lambda name: str(name or '').casefold())
        self.assertIs(selected, correct)
        self.assertEqual(originals, [r.student_json_data for r in (correct, wrong)])
        with self.assertRaises(ValueError):
            choose_roster([correct, wrong], set())

    def test_admin_historical_report_does_not_guess_from_roll_numbers_or_unentered_marks(self):
        first, second = roster(1, 'old1', 10), roster(2, 'old2', 20)
        for marks in ([], [SimpleNamespace(name='Unknown', marks=12)],
                      [SimpleNamespace(name='Unknown', marks=0)]):
            with self.assertRaises(ValueError):
                choose_report_roster(
                    [first, second], set(), marks, lambda name: str(name or '').casefold())

    def test_two_different_rosters_covering_same_exam_remain_unresolved(self):
        first, second = roster(1, 'old1', 2), roster(2, 'old2', 3)
        first.student_json_data = json.dumps([{'name': 'One'}, {'name': 'Two'}])
        second.student_json_data = json.dumps(
            [{'name': 'One'}, {'name': 'Two'}, {'name': 'Three'}])
        with self.assertRaises(ValueError):
            choose_report_roster(
                [first, second], set(),
                [SimpleNamespace(name='One', marks=12)],
                lambda name: str(name or '').casefold())


class AttemptTests(unittest.TestCase):
    def test_teacher_result_attempt_is_shared_for_term_and_unit_reports(self):
        self.assertEqual(teacher_report_attempt([35, 0], 'first'), 'passed')
        self.assertEqual(teacher_report_attempt([34, 80], 'second'), 'failed')
        self.assertEqual(teacher_report_attempt([18, 25], 'first', is_college=True), 'passed')
        self.assertEqual(teacher_report_attempt([17, 25], 'first', is_college=True), 'failed')
        self.assertEqual(teacher_report_attempt([7], 'ghatak'), 'passed')
        self.assertEqual(teacher_report_attempt([6], 'ghatak'), 'failed')
        self.assertEqual(teacher_report_attempt(['A', 0], 'first'), 'absent')
        self.assertEqual(teacher_report_attempt([0, None], 'second'), 'unentered')

    def test_combine_term_subject_marks_merges_two_part_subjects_like_ahwal(self):
        raw_pass = {
            'मराठी': [{'value': 60}],
            'इंग्लिश': [{'value': 45}],
            'गणित भाग १': [{'value': 22}],
            'गणित भाग २': [{'value': 15}],
            'विज्ञान भाग १': [{'value': 18}],
            'विज्ञान भाग २': [{'value': 20}],
            'इतिहास': [{'value': 17}],
            'भूगोल': [{'value': 21}],
            'हिंदी': [{'value': 50}],
            'कला': [{'value': 10}],
        }
        combined = combine_term_subject_marks(raw_pass, standard='10th', division='C', department='SCSHS')
        self.assertEqual(combined['गणित'], [{'value': 37}])
        self.assertEqual(combined['विज्ञान'], [{'value': 38}])
        self.assertEqual(combined['सा. शास्त्र'], [{'value': 38}])
        self.assertEqual(combined['हिंदी/संस्कृत'], [{'value': 50}])
        self.assertNotIn('गणित भाग १', combined)
        self.assertNotIn('कला', combined)
        all_vals = [a['value'] for vals in combined.values() for a in vals]
        self.assertEqual(teacher_report_attempt(all_vals, 'first'), 'passed')

        raw_fail = dict(raw_pass, **{'गणित भाग १': [{'value': 20}], 'गणित भाग २': [{'value': 14}]})
        combined_fail = combine_term_subject_marks(raw_fail, standard='10th', division='C', department='SCSHS')
        self.assertEqual(combined_fail['गणित'], [{'value': 34}])
        fail_vals = [a['value'] for vals in combined_fail.values() for a in vals]
        self.assertEqual(teacher_report_attempt(fail_vals, 'first'), 'failed')

        raw_absent_pair = {'गणित भाग १': [{'value': -1}], 'गणित भाग २': [{'value': -1}]}
        combined_abs = combine_term_subject_marks(raw_absent_pair, standard='10th', division='C', department='SCSHS')
        self.assertEqual(combined_abs['गणित'], [{'value': -1}])

        raw_eng = {
            'Maths I': [{'value': 19}], 'Maths II': [{'value': 18}],
            'Science I': [{'value': 20}], 'Science II': [{'value': 16}],
            'History': [{'value': 15}], 'Geography': [{'value': 22}],
        }
        combined_eng = combine_term_subject_marks(raw_eng, standard='9th', division='A', department='SCSSV')
        self.assertEqual(combined_eng['Mathematics'], [{'value': 37}])
        self.assertEqual(combined_eng['Science'], [{'value': 36}])
        self.assertEqual(combined_eng['Social Science'], [{'value': 37}])

        raw_5th = {'परिसर अ.१': [{'value': 20}], 'परिसर अ.२': [{'value': 25}], 'मराठी': [{'value': 40}]}
        combined_5th = combine_term_subject_marks(raw_5th, standard='5th', division='A', department='SCSHS')
        self.assertEqual(combined_5th['सा. शास्त्र'], [{'value': 45}])
        self.assertNotIn('परिसर अ.१', combined_5th)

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

    def test_division_subject_pagination_keeps_every_row_without_blank_tail_pages(self):
        rows = [{'row': index} for index in range(74)]
        pages = paginate_division_subject_rows(rows, rows_per_page=36)
        self.assertEqual([len(page) for page in pages], [36, 36, 2])
        self.assertEqual([row for page in pages for row in page], rows)
        self.assertEqual(paginate_division_subject_rows([], rows_per_page=36), [[]])
        full_details = [{'row': index} for index in range(168)]
        compact_pages = paginate_division_subject_rows(full_details)
        self.assertEqual([len(page) for page in compact_pages], [50, 50, 50, 18])
        self.assertEqual([row for page in compact_pages for row in page], full_details)
        with self.assertRaises(ValueError):
            paginate_division_subject_rows(rows, rows_per_page=0)

    def test_rank_table_uses_complete_subjects_and_keeps_ties(self):
        roster_rows = [
            {'roll_no': str(index), '_storage_index': index, '_report_name': name}
            for index, name in enumerate(('अ', 'ब', 'क', 'ड', 'इ'))
        ]
        marks = {
            '0::0': {'Math': {'value': 90}, 'English': {'value': 90}},
            '1::1': {
                'MATH': {'value': 88}, 'Mathematics': {'value': 92},
                'English': {'value': 88},
            },
            '2::2': {'Math': {'value': 80}, 'English': {'value': 85}},
            '3::3': {'Math': {'value': 100}, 'English': {'value': -1}},
            '4::4': {'Math': {'value': 95}},
        }
        ranked = top_three_complete_students(
            roster_rows, marks, {'math': 100, 'english': 100},
            subject_key=lambda name: (
                'math' if name.casefold() in {'math', 'mathematics'}
                else name.casefold()),
        )
        self.assertEqual(
            [(row['rank'], row['name']) for row in ranked],
            [(1, 'अ'), (1, 'ब'), (2, 'क')],
        )

    def test_tied_second_rank_does_not_skip_third_distinct_score(self):
        roster = [
            dict(roll_no=str(i), _storage_index=i, name=f'Example {i}')
            for i in range(5)]
        marks = {
            f'{i}::{i}': {'Math': {'value': score}}
            for i, score in enumerate((20, 19, 19, 18, 17))}
        ranked = top_three_complete_students(
            roster, marks, {'math': 20},
            subject_key=lambda name: name.casefold())
        self.assertEqual([row['rank'] for row in ranked], [1, 2, 2, 3])
        self.assertEqual(ranked[-1]['score'], 18)
        self.assertEqual(ranked[-1]['percentage'], 90)

    def test_report_has_class_division_rank_page(self):
        subject = dict(subject='भूगोल', max_marks=20, students=55, present=0,
                       absent=0, unentered=55, passed=0, failed=0, percentage=0)
        total = dict(students=55, present=0, absent=0, unentered=55,
                     passed=0, failed=0, percentage=0)
        row = dict(total, class_name='7th D')
        rank_group = {
            'class_name': '7th D',
            'rank1_names': 'अ',
            'rank2_names': 'ब',
            'rank3_names': 'क',
            'rank1_students': [dict(name='अ', score=20, max_score=20,
                                   percentage=100, rank=1)],
            'rank2_students': [dict(name='ब', score=19, max_score=20,
                                   percentage=95, rank=2)],
            'rank3_students': [dict(name='क', score=18, max_score=20,
                                   percentage=90, rank=3)],
        }
        division_subject = dict(
            class_name='7th D', standard='7th', division='D',
            subject='भूगोल', max_marks=20, students=55,
            present=30, absent=2, unentered=23, passed=28, failed=2,
            percentage=93.33,
        )
        template = Environment(loader=FileSystemLoader('templates')).get_template(
            'department_summary_preview.html')
        html = template.render(
            exam_title='घटक चाचणी 1', school_title='शाळा', school_address='',
            report_group_title='SCSHS', academic_year='2026-27',
            summary=[row], subject_summary=[subject], totals=total,
            generated_at=datetime.now(), rank_summary=[rank_group],
            division_subject_summary=[division_subject],
            division_subject_pages=[[division_subject]],
            total_report_pages=4,
            preview_snapshot_at=None, development_preview=False)
        self.assertEqual(html.count('<section class="page'), 4)
        self.assertIn('पान ३ — वर्ग व विभागनिहाय प्रथम तीन क्रमांक', html)
        self.assertIn('<span class="rank-student-name">अ</span>', html)
        self.assertIn('20 / 20 गुण · 100.00%', html)
        self.assertIn('पान ४ — वर्ग-विभागनिहाय विषयवार तक्ता', html)
        self.assertIn('<th style="width:9%">गुण नोंद बाकी</th>', html)
        self.assertIn('<th>भूगोल</th>', html)
        self.assertIn('मुख्याध्यापक', html)
        self.assertIn('उपमुख्याध्यापक', html)
        self.assertIn('गुण नोंद नाही', html)
        self.assertIn('<td>55</td><td>—</td><td>—</td><td>55</td>', html)

    def test_division_subject_details_continue_with_repeated_headers(self):
        first = dict(
            standard='5th', division='A', subject='मराठी', max_marks=20,
            students=40, present=39, absent=1, unentered=0,
            passed=38, failed=1, percentage=97.44,
        )
        second = dict(first, standard='5th', division='B', subject='गणित')
        template = Environment(loader=FileSystemLoader('templates')).get_template(
            'department_summary_preview.html')
        html = template.render(
            exam_title='घटक चाचणी 1', school_title='शाळा', school_address='',
            report_group_title='SCSHS', academic_year='2026-27',
            summary=[], subject_summary=[], totals=dict(
                students=0, present=0, absent=0, unentered=0,
                passed=0, failed=0, percentage=0),
            generated_at=datetime.now(), rank_summary=[],
            division_subject_pages=[[first], [second]], total_report_pages=5,
            preview_snapshot_at=None, development_preview=False)
        self.assertEqual(html.count('<section class="page'), 5)
        self.assertIn('विषयवार तक्ता — पुढील भाग 2', html)
        self.assertEqual(html.count('विषयवार विभागनिहाय तपशील'), 2)
        self.assertIn('पान 5 / 5', html)
        self.assertIn('मराठी', html)
        self.assertIn('गणित', html)

    def test_development_preview_never_displays_names_or_stale_detail_rows(self):
        private_rank = {
            'standard': '5th', 'division': 'A',
            'rank1_names': 'PRIVATE STUDENT NAME',
            'rank2_names': '', 'rank3_names': '',
        }
        detail_row = dict(
            standard='5th', division='A', subject='PRIVATE SUBJECT',
            max_marks=20, students=40, present=40, absent=0,
            unentered=0, passed=39, failed=1, percentage=97.5,
        )
        template = Environment(loader=FileSystemLoader('templates')).get_template(
            'department_summary_preview.html')
        html = template.render(
            exam_title='घटक चाचणी 1', school_title='शाळा', school_address='',
            report_group_title='SCSHS', academic_year='2026-27',
            summary=[], subject_summary=[], totals=dict(
                students=0, present=0, absent=0, unentered=0,
                passed=0, failed=0, percentage=0),
            generated_at=datetime.now(), rank_summary=[private_rank],
            division_subject_pages=[[detail_row]], total_report_pages=4,
            preview_snapshot_at=None,
            preview_snapshot_warning='गणना बदलली आहे.',
            development_preview=True)
        self.assertNotIn('PRIVATE STUDENT NAME', html)
        self.assertNotIn('PRIVATE SUBJECT', html)
        self.assertIn('Development previewमध्ये विद्यार्थी नावे दाखवली जात नाहीत', html)
        self.assertIn('ताजा वर्ग-विभागनिहाय विषय snapshot उपलब्ध नाही', html)

    def test_unresolved_roster_stays_inline_without_new_dashboard_buttons(self):
        template = Environment(loader=FileSystemLoader('templates')).get_template(
            'department_summary_preview.html')
        html = template.render(
            exam_title='घटक चाचणी 1', academic_year='2025-26',
            school_title='शाळा', school_address='', report_group_title='SCSHS',
            summary=[], subject_summary=[], rank_summary=[],
            totals=dict(students=0, present=0, absent=0, unentered=0,
                        passed=0, failed=0, percentage=0),
            generated_at=datetime.now(), division_subject_pages=[[]],
            total_report_pages=4, development_preview=False,
            roster_issues=[{'class_name': '8th A', 'reason': 'यादी संदिग्ध आहे.'}])
        self.assertEqual(html.count('<section class="page'), 4)
        self.assertIn('अहवाल अपूर्ण:', html)
        self.assertIn('8th A', html)
        self.assertNotIn('href="/school-reports"', html)
        self.assertNotIn('घोषवारा सुरक्षिततेसाठी थांबवला', html)
        self.assertEqual(html.count('<button'), 1)

    def test_5th_parisar_abhyas_1_and_2_combine_like_parisar_short_names(self):
        from report_summary_utils import (
            combine_term_subject_marks,
            is_parisar_part1_subject,
            is_parisar_part2_subject,
        )
        self.assertTrue(is_parisar_part1_subject('परिसर अभ्यास १'))
        self.assertTrue(is_parisar_part1_subject('परिसर अ.१'))
        self.assertTrue(is_parisar_part2_subject('परिसर अभ्यास २'))
        self.assertTrue(is_parisar_part2_subject('परिसर अ.२'))
        self.assertFalse(is_parisar_part1_subject('परिसर अ.१ व २'))
        self.assertFalse(is_parisar_part2_subject('परिसर अ.१ व २'))

        combined = combine_term_subject_marks(
            {
                'मराठी': [{'value': 80}],
                'परिसर अभ्यास १': [{'value': 48}],
                'परिसर अभ्यास २': [{'value': 34}],
            },
            standard='5th',
            division='A',
            department='SCSHS',
        )
        self.assertNotIn('परिसर अभ्यास १', combined)
        self.assertNotIn('परिसर अभ्यास २', combined)
        self.assertEqual(combined['सा. शास्त्र'], [{'value': 82}])
        self.assertEqual(combined['मराठी'], [{'value': 80}])


if __name__ == '__main__':
    unittest.main()
