import unittest

from descriptive_notes_utils import (
    DESCRIPTIVE_NOTE_GROUPS,
    normalize_descriptive_note_items,
    normalize_descriptive_note_sentences,
)


class DescriptiveNoteValidationTests(unittest.TestCase):
    def test_sentence_sets_accept_four_or_five_unique_sentences(self):
        self.assertEqual(DESCRIPTIVE_NOTE_GROUPS, ('अ', 'ब', 'क', 'ड'))
        self.assertEqual(
            normalize_descriptive_note_sentences([
                ' वाक्य १ ', 'वाक्य २', 'वाक्य ३', 'वाक्य ४', 'वाक्य ४',
            ]),
            ['वाक्य १', 'वाक्य २', 'वाक्य ३', 'वाक्य ४'],
        )
        self.assertEqual(
            len(normalize_descriptive_note_sentences([
                'एक', 'दोन', 'तीन', 'चार', 'पाच',
            ])),
            5,
        )

    def test_sentence_sets_reject_oversized_or_invalid_values(self):
        with self.assertRaises(ValueError):
            normalize_descriptive_note_sentences(['x' * 301])
        with self.assertRaises(ValueError):
            normalize_descriptive_note_sentences(['पहिले', 2])
        with self.assertRaises(ValueError):
            normalize_descriptive_note_sentences(['एक', 'दोन', 'तीन', 'चार', 'पाच', 'सहा'])

    def test_student_note_rows_are_scoped_and_unique_by_roll_and_subject(self):
        normalized = normalize_descriptive_note_items([{
            'roll_no': '007',
            'student_name': 'विद्यार्थी एक',
            'subject': 'मराठी',
            'group': 'अ',
            'sentence': 'सुंदर वाचन करतो.',
        }])
        self.assertEqual(normalized[0]['roll_no'], '007')
        self.assertEqual(normalized[0]['subject'], 'मराठी')
        self.assertEqual(normalized[0]['group_code'], 'अ')
        self.assertEqual(normalized[0]['sentence'], 'सुंदर वाचन करतो.')
        self.assertEqual(len(normalized[0]['student_key']), 64)
        with self.assertRaises(ValueError):
            normalize_descriptive_note_items([
                {'roll_no': '7', 'student_name': 'एक', 'subject': 'मराठी', 'group': 'अ', 'sentence': 'पहिले'},
                {'roll_no': '7', 'student_name': 'एक', 'subject': 'मराठी', 'group': 'ब', 'sentence': 'दुसरे'},
            ])
        duplicates = normalize_descriptive_note_items([
            {'roll_no': '7', 'student_name': 'एक', 'subject': 'मराठी', 'group': 'अ', 'sentence': 'पहिले'},
            {'roll_no': '7', 'student_name': 'दोन', 'subject': 'मराठी', 'group': 'ब', 'sentence': 'दुसरे'},
        ])
        self.assertEqual(len(duplicates), 2)
        with self.assertRaises(ValueError):
            normalize_descriptive_note_items([{
                'roll_no': '7',
                'student_name': 'विद्यार्थी',
                'subject': 'unknown',
                'group': 'अ',
                'sentence': 'नोंद',
            }])


if __name__ == '__main__':
    unittest.main()
