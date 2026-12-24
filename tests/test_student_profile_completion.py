import unittest

from organization_app import _student_profile_completion


class StudentProfileCompletionTests(unittest.TestCase):
    def test_reports_only_requested_edit_form_fields_and_excludes_fees(self):
        result = _student_profile_completion([{
            'roll_no': '7',
            'class': '5th',
            'division': 'A',
            'gr_no': '5b-265',
            'student_id': '',
            'admission_date': '15-06-2026',
            'academic_year': '2026-27',
            'hostel': '',
            'is_rte': 'नाही',
            'marathi_name': 'विद्यार्थी नाव',
            'english_name': 'Student Name',
            'father_name_marathi': 'वडील',
            'father_name_english': 'Father',
            'mother_name_marathi': 'आई',
            'mother_name_english': '',
            'date_of_birth': '11/04/2016',
            'gender': 'स्त्री',
            'mobile': '9970647457',
            'email_id': '',
            'aadhar': '',
            'address': 'गावातील पत्ता',
            'village': 'गाव',
            'taluka': 'तालुका',
            'district': '',
            'pin_code': '431717',
            'caste': 'जात',
            'sub_caste': '-',
            'religion': 'हिंदू',
            'category': 'विमुक्त',
            'bank_name': 'बँक',
            'account_no': '',
            'ifsc': 'ABCD0123456',
            'previous_school': '',
            'remarks': 'फी प्रकार: फीची माहिती',
            'custom_fields': {
                'पर्यायी माहिती': 'भरले',
                'दुसरे': '',
                'Fee detail': 'फी फील्ड मोजू नका',
            },
            # These values are explicitly excluded from the requested report.
            'deposit_fee': '1000',
            'balance_fee': '500',
            'fee_paid': '1000',
            'fee_remaining': '500',
            'fee_category': 'शुल्क प्रकार',
        }])

        self.assertEqual(result['students'], 1)
        self.assertEqual(result['filled_fields'], 25)
        self.assertEqual(result['total_fields'], 36)
        self.assertEqual(result['percent'], 69)
        self.assertEqual(
            [(item['name'], item['filled_fields'], item['total_fields'])
             for item in result['sections']],
            [
                ('मूलभूत माहिती', 7, 9),
                ('नावे', 5, 6),
                ('वैयक्तिक माहिती', 4, 7),
                ('पत्ता माहिती', 4, 5),
                ('श्रेणी माहिती', 3, 4),
                ('बँक माहिती', 2, 3),
                ('अतिरिक्त माहिती', 0, 2),
            ],
        )
        self.assertEqual(
            result['incomplete_sections'],
            [
                'मूलभूत माहिती', 'नावे', 'वैयक्तिक माहिती', 'पत्ता माहिती',
                'श्रेणी माहिती', 'बँक माहिती', 'अतिरिक्त माहिती',
            ],
        )

    def test_full_form_and_custom_fields_are_counted_without_returning_values(self):
        result = _student_profile_completion([{
            'roll_number': '1',
            'standard': '8th',
            'division': 'C',
            'admission_number': 'GR1',
            'student_id': 'S1',
            'admission_date': '2026-06-15',
            'academic_year': '2026-27',
            'hostel': 'नाही',
            'is_rte': 'नाही',
            'marathi_name': 'पूर्ण विद्यार्थी',
            'english_name': 'Complete Student',
            'father_name': 'Father English',
            'father_name_marathi': 'वडील',
            'father_name_english': 'Father',
            'mother_name': 'आई',
            'mother_name_marathi': 'आई',
            'mother_name_english': 'Mother',
            'date_of_birth': '01/01/2015',
            'gender': 'Male',
            'mobile_number': '9876543210',
            'email_id': 'student@example.test',
            'aadhar': 'hidden',
            'address': 'Address',
            'village': 'Village',
            'taluka': 'Taluka',
            'district': 'District',
            'pin_code': '431717',
            'caste': 'Caste',
            'sub_caste': 'Sub-caste',
            'religion': 'Religion',
            'category': 'OBC',
            'bank_name': 'Bank',
            'account_no': '12345',
            'ifsc': 'ABCD0123456',
            'previous_school': 'School',
            'remarks': 'Note',
            'custom_fields': {'Extra': 'Value'},
        }])

        self.assertEqual(result['percent'], 100)
        self.assertEqual(result['incomplete_sections'], [])
        self.assertEqual(result['sections'][2]['total_fields'], 6)
        self.assertNotIn('hidden', repr(result))
        self.assertNotIn('student@example.test', repr(result))

    def test_empty_or_malformed_roster_has_no_completion_percent(self):
        self.assertEqual(
            _student_profile_completion([]),
            {
                'students': 0,
                'filled_fields': 0,
                'total_fields': 0,
                'percent': 0,
                'sections': [
                    {'name': 'मूलभूत माहिती', 'filled_fields': 0, 'total_fields': 0, 'percent': 0},
                    {'name': 'नावे', 'filled_fields': 0, 'total_fields': 0, 'percent': 0},
                    {'name': 'वैयक्तिक माहिती', 'filled_fields': 0, 'total_fields': 0, 'percent': 0},
                    {'name': 'पत्ता माहिती', 'filled_fields': 0, 'total_fields': 0, 'percent': 0},
                    {'name': 'श्रेणी माहिती', 'filled_fields': 0, 'total_fields': 0, 'percent': 0},
                    {'name': 'बँक माहिती', 'filled_fields': 0, 'total_fields': 0, 'percent': 0},
                    {'name': 'अतिरिक्त माहिती', 'filled_fields': 0, 'total_fields': 0, 'percent': 0},
                ],
                'incomplete_sections': [],
            },
        )
        self.assertEqual(_student_profile_completion([None, 'bad'])['percent'], 0)


if __name__ == '__main__':
    unittest.main()
