"""Read/write identities for unit-test marks when source roster rolls repeat.

The source roster is never changed. Existing marks keep their stored identity;
only a new marks row for a duplicated source roll needs a separate key.
"""
import hashlib
import re


def name_key(value):
    cleaned = re.sub(r'[^0-9A-Za-z\u0900-\u097F]+', ' ',
                     str(value or '').casefold()).strip()
    return ' '.join(sorted(cleaned.split()))


def roster_key(student, index=0):
    return f"{student.get('roll_no', '')}::{student.get('_storage_index', index)}"


def unit_marks_identity(student, roster):
    roll = str(student.get('roll_no', ''))
    if sum(str(row.get('roll_no', '')) == roll for row in roster) <= 1:
        return roll
    # Stable across display sorting and surname-first/surname-last rendering.
    name = student.get('english_name') or student.get('_report_name') or student.get('name')
    seed = f"{roll}\0{name_key(name)}"
    return 'u' + hashlib.sha256(seed.encode('utf-8')).hexdigest()[:19]


def prepare_unit_marks_save(incoming, roster, existing, resolved_info):
    """Validate the whole batch before any writes and preserve old identities."""
    by_key = {roster_key(row, i): row for i, row in enumerate(roster)}
    by_name = {}
    for key, row in by_key.items():
        for field in ('_report_name', 'english_name', 'marathi_name', 'name',
                      'display_name'):
            normalized = name_key(row.get(field))
            if normalized:
                by_name.setdefault(normalized, {})[key] = row
    existing_by_key = {}
    for mark in existing:
        info = resolved_info.get(str(mark.roll_no), {})
        if info.get('roster_key'):
            existing_by_key[info['roster_key']] = mark

    prepared = []
    seen = set()
    for item in incoming:
        if item.get('marks') in (None, ''):
            continue
        matches = by_name.get(name_key(item.get('name')), {})
        key = item.get('roster_key')
        if key:
            if key not in by_key or key not in matches:
                raise ValueError('विद्यार्थी यादी बदलली आहे. पान Refresh करून पुन्हा गुण भरा.')
        elif len(matches) == 1:
            key = next(iter(matches))
        else:
            raise ValueError('विद्यार्थ्याची खात्रीशीर ओळख मिळाली नाही. पान Refresh करा.')
        student = by_key[key]
        roll = str(student.get('roll_no', ''))
        duplicate = sum(str(row.get('roll_no', '')) == roll for row in roster) > 1
        if duplicate and not item.get('roster_key'):
            raise ValueError('समान रोल नंबर आढळला. पान Refresh करून गुण पुन्हा तपासा व जतन करा.')
        if key in seen:
            raise ValueError('एका विद्यार्थ्याचे गुण दोनदा आले आहेत. पान Refresh करा.')
        seen.add(key)
        old = existing_by_key.get(key)
        identity = str(old.roll_no) if old else unit_marks_identity(student, roster)
        if any(str(mark.roll_no) == identity and
               resolved_info.get(str(mark.roll_no), {}).get('roster_key') != key
               for mark in existing):
            raise ValueError('गुणांची ओळख दुसऱ्या विद्यार्थ्याशी जुळते. कोणतेही गुण बदलले नाहीत.')
        if any(row['roll_no'] == identity for row in prepared):
            raise ValueError('दोन विद्यार्थ्यांची ओळख समान आहे. कोणतेही गुण बदलले नाहीत.')
        prepared.append(dict(item, roll_no=identity))
    return prepared
