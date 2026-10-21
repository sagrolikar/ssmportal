"""Presentation-only language selection for individual school mark memos."""
from copy import deepcopy
import re
from urllib.parse import urlencode

from unidecode import unidecode
from student_name_utils import surname_first_student_name


SUBJECT_ENGLISH = {
    'इतिहास व नागरिकशास्त्र': 'History and Civics',
    'इतिहास व भूगोल': 'History and Geography',
    'इतिहास/भूगोल': 'History and Geography',
    'विज्ञान व तंत्रज्ञान': 'Science and Technology',
    'आरोग्य व शारीरिक शिक्षण': 'Health and Physical Education',
    'शारीरिक शिक्षण': 'Physical Education',
    'शा. शिक्षण': 'Physical Education',
    'शा.शिक्षण': 'Physical Education',
    'परिसर अभ्यास १': 'Environmental Studies I',
    'परिसर अभ्यास २': 'Environmental Studies II',
    'परिसर अभ्यास 1': 'Environmental Studies I',
    'परिसर अभ्यास 2': 'Environmental Studies II',
    'परिसर अभ्यास': 'Environmental Studies',
    'परिसर अ.': 'Environmental Studies',
    'माहिती तंत्रज्ञान': 'Information Technology',
    'सामाजिक शास्त्र': 'Social Science',
    'सामान्य विज्ञान': 'General Science',
    'व्यवसाय शिक्षण': 'Vocational Education',
    'कौशल्य विकास': 'Skill Development',
    'मराठी': 'Marathi', 'इंग्रजी': 'English', 'हिंदी': 'Hindi',
    'हिन्दी': 'Hindi', 'संस्कृत': 'Sanskrit', 'गणित': 'Mathematics',
    'विज्ञान': 'Science', 'इतिहास': 'History', 'भूगोल': 'Geography',
    'नागरिकशास्त्र': 'Civics', 'कार्यानुभव': 'Work Experience',
    'चित्रकला': 'Drawing', 'कला': 'Art', 'संगणक': 'Computer Science',
    'पर्यावरण': 'Environment', 'संरक्षणशास्त्र': 'Defence Studies',
    'कृषी': 'Agriculture',
}


def english_text(value):
    """Use Roman script for proper names/addresses, never invent missing data."""
    text = '' if value is None else str(value)
    # Confirmed historical signature spelling, not an edit to stored profiles.
    if text == 'श्री. मुकुंद महाराज':
        return 'Shri. Mukund Maharaj'
    for source, target in (
            ('प्राचार्य', 'Principal'), ('शिक्षक', 'Teacher'),
            ('श्रीमती', 'Mrs.'), ('श्री', 'Shri'), ('सौ.', 'Mrs.')):
        text = text.replace(source, target)
    return unidecode(text)


def english_subject(value):
    text = re.sub(r'\s+', ' ', str(value or '')).strip()
    # Replace longest labels first; preserve suffixes such as I/II and V1/V3.
    for source in sorted(SUBJECT_ENGLISH, key=len, reverse=True):
        text = text.replace(source, SUBJECT_ENGLISH[source])
    return english_text(text)


def markmemo_options(path, args):
    """Language is local to this URL, not the teacher's session or saved data."""
    language = str(args.get('lang', 'mr')).lower()
    if language not in ('mr', 'en'):
        language = 'mr'
    params = dict(args)
    params.pop('download', None)
    urls = {}
    for code in ('mr', 'en'):
        urls[code] = path + '?' + urlencode(dict(params, lang=code))
    pdf_url = path + '?' + urlencode(dict(params, lang=language, download='pdf'))
    return dict(memo_language=language, memo_language_urls=urls, memo_pdf_url=pdf_url)


def english_school_name(department):
    return {
        'JBS': 'Shri Chhatrapati Shivaji Junior Basic School',
        'SCSSV': 'Rajarshi Shri Chhatrapati Shahu Sainiki Vidyalay',
    }.get(department, 'Shri Chhatrapati Shivaji Highschool & Jr. College')


def localize_markmemo(student, source, language):
    """Return a display copy. Marks, rank, identity and raw exam keys stay intact."""
    result = deepcopy(student)
    if language != 'en':
        return result
    source = source or {}

    def preferred(*keys, fallback=''):
        return next((str(source[key]).strip() for key in keys
                     if str(source.get(key) or '').strip()
                     and str(source[key]).strip().lower() not in ('nan', 'none', 'n/a')),
                    fallback)

    if preferred('english_name'):
        result['name'] = surname_first_student_name(source, 'english_name')
    result['father_name'] = preferred(
        'father_name_english', fallback=result.get('father_name', ''))
    result['mother_name'] = preferred(
        'mother_name_english', fallback=result.get('mother_name', ''))
    result['address'] = preferred('address_english', fallback=result.get('address', ''))
    for key in ('name', 'father_name', 'mother_name', 'address', 'dob',
                'dob_word', 'standard', 'teacher_name', 'principal_name',
                'school_name', 'school_address'):
        if key in result:
            result[key] = english_text(result[key])
    for key in ('pass_fail_result', 'division_result'):
        value = str(result.get(key) or '')
        for source_text, target in (
                ('अनुत्तीर्ण', 'FAIL'), ('उत्तीर्ण', 'PASS'),
                ('अनुपस्थित', 'Absent'), ('प्रथम', 'First'),
                ('द्वितीय', 'Second'), ('तृतीय', 'Third')):
            value = value.replace(source_text, target)
        if key in result:
            result[key] = english_text(value)
    for subject in result.get('subjects', []):
        subject['name'] = english_subject(subject.get('name', ''))
    return result
