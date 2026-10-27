"""FeeDesk category splits must reconcile, and legacy totals must not be split."""

import copy
import unittest

from student_fee_summary import normalized_fee_metadata, student_fee_summary


class StudentFeeSummaryTest(unittest.TestCase):
    def test_new_breakdown_uses_actual_category_amounts_without_writing_source(self):
        source = {
            'fee_paid': '2,500', 'fee_remaining': '500', 'fee_total': '3000',
            'fee_category': 'पॅकेज फी',
            'fee_breakdown': {
                'regular': {'total': '1000', 'paid': '700', 'remaining': '300'},
                'skill': {'total': '2000', 'paid': '1800', 'remaining': '200'},
            },
            'receipt_numbers': ['NIY0001', 'PKG0001'],
        }
        before = copy.deepcopy(source)
        summary = student_fee_summary(source)
        self.assertEqual(summary['regular_total'], 1000)
        self.assertEqual(summary['skill_total'], 2000)
        self.assertEqual(summary['total_fee'], 3000)
        self.assertEqual(summary['paid'], 2500)
        self.assertEqual(summary['remaining'], 500)
        self.assertTrue(summary['breakdown_available'])
        self.assertEqual(summary['receipt_numbers'], ['NIY0001', 'PKG0001'])
        self.assertEqual(source, before)

    def test_legacy_package_amounts_are_combined_and_categories_unknown(self):
        summary = student_fee_summary({
            'fee_category': 'पॅकेज फी', 'fee_paid': '2800', 'fee_remaining': '600',
        })
        self.assertIsNone(summary['regular_total'])
        self.assertIsNone(summary['skill_total'])
        self.assertEqual(summary['total_fee'], 3400)
        self.assertFalse(summary['breakdown_available'])

    def test_legacy_regular_only_sender_remains_supported(self):
        summary = student_fee_summary({
            'fee_category': 'नियमित फी', 'fee_paid': '2000', 'fee_remaining': '0',
        })
        self.assertEqual(summary['regular_total'], 2000)
        self.assertEqual(summary['skill_total'], 0)
        self.assertTrue(summary['is_fully_paid'])

    def test_inconsistent_breakdown_is_not_presented_as_truth(self):
        source = {
            'fee_category': 'पॅकेज फी', 'fee_paid': '900', 'fee_remaining': '100',
            'fee_breakdown': {
                'regular': {'total': '500', 'paid': '400', 'remaining': '100'},
                'skill': {'total': '600', 'paid': '600', 'remaining': '0'},
            },
        }
        summary = student_fee_summary(source)
        self.assertFalse(summary['breakdown_available'])
        self.assertEqual(summary['total_fee'], 1000)
        self.assertEqual(summary['paid'], 900)

    def test_legacy_sync_explicitly_invalidates_older_metadata(self):
        metadata = normalized_fee_metadata({'fee_paid': '500', 'fee_remaining': '0'})
        self.assertEqual(metadata, {'fee_total': None, 'fee_breakdown': None, 'fee_items': None})

    def test_inconsistent_component_details_do_not_override_category_or_source_totals(self):
        source = {
            'fee_total': '3000', 'fee_paid': '1500', 'fee_remaining': '1500',
            'fee_breakdown': {
                'regular': {'total': '1000', 'paid': '1000', 'remaining': '0'},
                'skill': {'total': '2000', 'paid': '500', 'remaining': '1500'},
            },
            'fee_items': [
                {'key': '1', 'name': 'Incorrect detail', 'total': '900',
                 'paid': '900', 'remaining': '0'},
            ],
        }
        summary = student_fee_summary(source)
        self.assertTrue(summary['breakdown_available'])
        self.assertFalse(summary['fee_items_available'])
        self.assertEqual(summary['regular_total'], 1000)
        self.assertEqual(summary['total_fee'], 3000)

    def test_old_package_alias_is_accepted_but_new_metadata_uses_skill(self):
        metadata = normalized_fee_metadata({
            'fee_total': '200', 'fee_paid': '100', 'fee_remaining': '100',
            'fee_breakdown': {
                'regular': {'total': '100', 'paid': '100', 'remaining': '0'},
                'package': {'total': '100', 'paid': '0', 'remaining': '100'},
            },
        })
        self.assertEqual(metadata['fee_breakdown']['skill']['total'], '100')

    def test_explicit_assigned_total_can_represent_overpayment(self):
        summary = student_fee_summary({
            'fee_total': '1000', 'fee_paid': '1100', 'fee_remaining': '0',
            'fee_breakdown': {
                'regular': {'total': '1000', 'paid': '1100', 'remaining': '0'},
                'skill': {'total': '0', 'paid': '0', 'remaining': '0'},
            },
        })
        self.assertTrue(summary['breakdown_available'])
        self.assertEqual(summary['total_fee'], 1000)
        self.assertTrue(summary['is_fully_paid'])

    def test_malformed_or_non_finite_source_totals_fail_explicitly(self):
        for bad in ('nan', 'Infinity', '-5', 'not money'):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                student_fee_summary({'fee_paid': bad})
