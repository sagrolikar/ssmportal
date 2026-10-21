"""Conservative identification of legacy copies saved under the wrong school."""
import json
import re
import unicodedata
from datetime import datetime


def _name_key(value, minimum_words=2):
    name = unicodedata.normalize('NFKC', str(value or '')).casefold()
    if name.strip() in ('', 'nan', 'none', 'n/a', 'unknown', '0', '-'):
        return ''
    name = re.sub(r'[^0-9A-Za-z\u0900-\u097f]+', ' ', name)
    parts = name.split()
    return ' '.join(sorted(parts)) if len(parts) >= minimum_words else ''


def _birth_key(value):
    value = str(value or '').strip()
    try:
        return datetime.fromisoformat(value).date().isoformat()
    except ValueError:
        pass
    for fmt in ('%d/%m/%Y', '%d-%m-%Y'):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return ''


def _student_keys(student):
    if not isinstance(student, dict):
        return set()
    names = set()
    for field in ('english_name', 'marathi_name', 'name', 'student_name'):
        name = _name_key(student.get(field))
        if name:
            names.add(name)
    identifiers = set()
    for field in ('student_id', 'gr_no'):
        value = str(student.get(field) or '').strip().casefold()
        if re.fullmatch(r'\d+\.0', value):
            value = value[:-2]
        if value and value not in ('0', 'nan', 'none', 'n/a'):
            identifiers.add((field, value))
    if not identifiers:
        # Some genuine old profiles have neither school ID nor GR number.
        # Require a valid DOB AND a parent name as well as the full child name;
        # neither name-only nor reused roll numbers are sufficient evidence.
        birth = _birth_key(student.get('date_of_birth') or student.get('dob'))
        for field in ('father_name_english', 'father_name_marathi', 'father_name'):
            parent = _name_key(student.get(field), minimum_words=1)
            if birth and parent:
                identifiers.add(('birth_parent', (birth, parent)))
    return {(field, value, name)
            for field, value in identifiers for name in names}


def _roster_keys(record):
    try:
        students = json.loads(record.student_json_data)
    except (ValueError, TypeError):
        return None
    if not isinstance(students, list) or not students:
        return None
    groups = [_student_keys(student) for student in students]
    return groups if all(groups) else None


def exclude_proven_department_copies(records, counterparts, owner_departments):
    """Return original row objects, never merge, copy, edit, or rank cohorts.

    Exclude a candidate only when its owner is assigned to a different school,
    that school has the SAME owner/file/class/year source, and EVERY candidate
    student matches a stable ID plus full name (or full name/DOB/parent when
    IDs are missing). Teacher moves, roll numbers, sizes and timestamps alone
    are not evidence of a bad copy.
    """
    remaining = []
    for candidate in records:
        groups = _roster_keys(candidate)
        is_copy = False
        if groups:
            for other in counterparts:
                if (other.department == candidate.department
                        or other.teacher_username != candidate.teacher_username
                        or other.file_name != candidate.file_name
                        or other.class_name != candidate.class_name
                        or other.academic_year != candidate.academic_year
                        or owner_departments.get(candidate.teacher_username)
                        != other.department):
                    continue
                other_groups = _roster_keys(other)
                if not other_groups:
                    continue
                other_keys = set().union(*other_groups)
                if all(keys & other_keys for keys in groups):
                    is_copy = True
                    break
        if not is_copy:
            remaining.append(candidate)
    return remaining
