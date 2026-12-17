import unittest

from izest_science_roster import order_izest_science_roster


class IzeStScienceRosterTests(unittest.TestCase):
    def test_11th_science_uses_confirmed_excel_serials_and_group_breaks(self):
        source = [
            {'roll_no': '143', 'display_roll': 1},
            {'roll_no': '032', 'display_roll': 2},
            {'roll_no': '63', 'display_roll': 3},
            {'roll_no': '1842', 'display_roll': 4},
        ]

        result = order_izest_science_roster(
            source, '11th SCIENCE', 'IZEST', '2026-27')

        self.assertEqual(
            [(row['roll_no'], row['science_excel_serial'], row['science_group'])
             for row in result],
            [
                ('1842', 1, 'GEN'),
                ('63', 28, 'CROP'),
                ('143', 49, 'IT'),
                ('032', None, 'गट तपासा'),
            ],
        )
        self.assertEqual(
            [row['science_group_sep'] for row in result],
            [True, True, True, True],
        )
        self.assertEqual([row['display_roll'] for row in result], [1, 28, 49, '—'])
        self.assertEqual([row['roll_no'] for row in source],
                         ['143', '032', '63', '1842'])
        self.assertNotIn('science_group', source[0])

    def test_12th_science_maps_confirmed_roster_ids_without_inventing_missing_rows(self):
        source = [
            {'roll_no': '51'},
            {'roll_no': '25'},
            {'roll_no': '26'},
            {'roll_no': '2'},
        ]

        result = order_izest_science_roster(
            source, '12th A', 'IZEST', '2026-27')

        self.assertEqual(
            [(row['roll_no'], row['science_excel_serial'], row['science_group'])
             for row in result],
            [
                ('2', 1, 'GEN'),
                ('26', 25, 'CROP'),
                ('51', 50, 'IT'),
                ('25', None, 'गट तपासा'),
            ],
        )

    def test_other_departments_classes_and_years_keep_their_roster(self):
        source = [{'roll_no': '1842', 'display_roll': 8}]

        for department, class_name, year in (
            ('SCSHS', '11th SCIENCE', '2026-27'),
            ('IZEST', '12th ART', '2026-27'),
            ('IZEST', '11th SCIENCE', '2025-26'),
        ):
            result = order_izest_science_roster(
                source, class_name, department, year)
            self.assertIs(result, source)
            self.assertNotIn('science_group', source[0])


if __name__ == '__main__':
    unittest.main()
