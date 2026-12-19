"""Tests for deduplicating legacy shifted 'विद्यार्थी <NAME>' rows during FeeDesk sync."""

import ast
import re
import unittest
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parent.parent


def _load_helpers(*names):
    source = (ROOT / 'organization_app.py').read_text(encoding='utf-8')
    tree = ast.parse(source)
    ns = {'re': re}
    wanted = set(names)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in wanted:
                    exec(compile(ast.Module(body=[node], type_ignores=[]), 'organization_app.py', 'exec'), ns)
        elif isinstance(node, ast.FunctionDef) and node.name in wanted:
            exec(compile(ast.Module(body=[node], type_ignores=[]), 'organization_app.py', 'exec'), ns)
    return ns


class FeedeskShiftedPlaceholderDedupeTests(unittest.TestCase):
    def setUp(self):
        self.ns = _load_helpers(
            '_FEEDESK_PLACEHOLDER_PREFIX_RE',
            '_feedesk_norm_name_for_match',
            '_feedesk_is_shifted_placeholder_row',
            '_feedesk_dedupe_shifted_placeholders',
            '_student_name_identity_key',
            '_resolve_marks_entries_to_roster',
        )

    def test_merges_exact_and_unique_two_word_prefix_placeholders_and_keeps_unmatched(self):
        dedupe = self.ns['_feedesk_dedupe_shifted_placeholders']
        existing = [
            # Exact shifted placeholder (missing GR/mobile/english_name)
            {
                'standard': 'A', 'division': '', 'roll_no': 'GADAMBE RIVA RAMESH',
                'gr_no': '', 'english_name': '', 'marathi_name': 'विद्यार्थी GADAMBE RIVA RAMESH',
                'mobile': '', 'address': 'Sagroli',
            },
            # 2-word shifted placeholder with trailing space -> matches 3-word FeeDesk row with double space
            {
                'standard': 'A', 'division': '', 'roll_no': 'KHAMSURE CHANDRASHEKHAR',
                'gr_no': '', 'english_name': '', 'marathi_name': 'विद्यार्थी KHAMSURE CHANDRASHEKHAR ',
                'mobile': '',
            },
            # Unmatched shifted placeholder (not in FeeDesk) -> must NOT be deleted
            {
                'standard': 'A', 'division': '', 'roll_no': 'PATIL SAMBHAJI DEEPAKKUMAR',
                'gr_no': '', 'english_name': '', 'marathi_name': 'विद्यार्थी PATIL SAMBHAJI DEEPAKKUMAR',
                'mobile': '',
            },
            # Ambiguous 2-word shifted placeholder -> matches TWO FeeDesk students -> must NOT collapse
            {
                'standard': 'A', 'division': '', 'roll_no': 'JADHAV ARJUN',
                'gr_no': '', 'english_name': '', 'marathi_name': 'विद्यार्थी JADHAV ARJUN',
                'mobile': '',
            },
            # Real FeeDesk rows
            {
                'standard': '5th A', 'division': 'A', 'roll_no': '247',
                'gr_no': '5 thB-247', 'english_name': 'GADAMBE RIVA RAMESH',
                'marathi_name': 'GADAMBE RIVA RAMESH', 'mobile': '9730836564',
                'address': '', 'source': 'feedesk',
            },
            {
                'standard': '5th A', 'division': 'A', 'roll_no': '262',
                'gr_no': '5 thB-262', 'english_name': 'KHAMSURE CHANDRASHEKHAR  GANGARAM',
                'marathi_name': 'KHAMSURE CHANDRASHEKHAR  GANGARAM', 'mobile': '7709855929',
                'source': 'feedesk',
            },
            {
                'standard': '5th A', 'division': 'A', 'roll_no': '270',
                'gr_no': '5 thB-270', 'english_name': 'JADHAV ARJUN RAM',
                'marathi_name': 'JADHAV ARJUN RAM', 'mobile': '9000000001',
                'source': 'feedesk',
            },
            {
                'standard': '5th A', 'division': 'A', 'roll_no': '271',
                'gr_no': '5 thB-271', 'english_name': 'JADHAV ARJUN SHYAM',
                'marathi_name': 'JADHAV ARJUN SHYAM', 'mobile': '9000000002',
                'source': 'feedesk',
            },
        ]

        cleaned, merged = dedupe(existing)
        self.assertEqual(merged, 2)
        self.assertEqual(len(cleaned), 6)

        riva = next(r for r in cleaned if r.get('gr_no') == '5 thB-247')
        self.assertEqual(riva['roll_no'], '247')
        self.assertEqual(riva['address'], 'Sagroli')  # supplemental blank field preserved
        self.assertEqual(riva['source'], 'feedesk')

        # Unmatched legacy student and ambiguous 2-word row remain untouched
        names = [r.get('marathi_name') for r in cleaned]
        self.assertIn('विद्यार्थी PATIL SAMBHAJI DEEPAKKUMAR', names)
        self.assertIn('विद्यार्थी JADHAV ARJUN', names)

    def test_real_non_feedesk_row_with_gr_or_mobile_is_not_treated_as_placeholder(self):
        is_placeholder = self.ns['_feedesk_is_shifted_placeholder_row']
        self.assertFalse(is_placeholder({
            'marathi_name': 'विद्यार्थी GADAMBE RIVA RAMESH',
            'english_name': '',
            'gr_no': '101',
            'mobile': '',
        }))
        self.assertFalse(is_placeholder({
            'marathi_name': 'विद्यार्थी 5',
            'english_name': '',
            'gr_no': '',
            'mobile': '',
        }))
        self.assertTrue(is_placeholder({
            'marathi_name': 'विद्यार्थी GADAMBE RIVA RAMESH',
            'english_name': '',
            'gr_no': '',
            'mobile': '',
        }))

    def test_existing_marks_with_legacy_name_as_roll_still_resolve_to_feedesk_row(self):
        resolve = self.ns['_resolve_marks_entries_to_roster']
        canonical_roster = [{
            'roll_no': '247',
            'display_roll': 1,
            '_storage_index': 0,
            'english_name': 'GADAMBE RIVA RAMESH',
            'marathi_name': 'GADAMBE RIVA RAMESH',
            '_report_name': 'RIVA RAMESH GADAMBE',
        }]
        mark_entry = SimpleNamespace(
            roll_no='GADAMBE RIVA RAMESH',
            name='GADAMBE RIVA RAMESH',
            saved_at=None,
        )
        selected, resolved = resolve([mark_entry], canonical_roster)
        self.assertEqual(len(selected), 1)
        self.assertIn('GADAMBE RIVA RAMESH', resolved)
        self.assertEqual(resolved['GADAMBE RIVA RAMESH']['roll_no'], '247')


if __name__ == '__main__':
    unittest.main()
