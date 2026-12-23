"""Presentation-only Excel order and group mapping for iZest science rosters.

This crosswalk was derived by uniquely matching the 2026-27 class rosters to
the user-provided science lists. Unknown identities intentionally remain
unclassified; stored roll numbers and student records are never changed.
"""

_XI_ROLL_SERIAL_PAIRS = """
1842:1 368:2 038:3 029:5 6:6 025:7 010:8 041:9 016:10
014:11 008:13 144:14 281:15 013:16 009:17 1019:18 222:19
40:20 026:21 208:22 040:23 150:24 221:25 035:26 63:28
1147:29 1832:30 006:31 704:32 1146:33 007:34 037:35
1947:36 1025:37 1649:38 1022:39 710:40 030:42 015:43
224:44 027:45 034:46 012:47 011:48 143:49 1282:50
706:51 142:52 039:53 1099:54 705:55 1021:56 147:57
031:58 1228:59 1024:60 530:61 024:62 1020:63 148:64
708:65 033:66 028:67 41:68 68:69 709:70 005:71 036:72
"""

_XII_ROLL_SERIAL_PAIRS = """
2:1 3:2 4:3 5:4 6:5 7:6 8:7 9:8 11:10 12:11
13:12 14:13 15:14 16:15 17:16 18:17 19:18 20:19
21:20 22:21 23:22 24:23 26:25 27:26 28:27 29:28
30:29 31:30 32:31 33:32 34:33 35:34 36:35 44:36
37:37 38:38 39:39 40:40 42:42 43:43 45:44 46:45
49:48 51:50 52:51 53:52 54:53 55:54 56:55 57:56
58:57 59:58 60:59 61:60 50:61 62:62 63:63 64:64
65:65 66:66 67:67 68:68 69:69 70:70 71:71 72:72
73:73 74:74 75:75 77:77 78:78 79:79
"""


def _parse_pairs(value):
    pairs = {}
    serials = set()
    for token in value.split():
        roll, serial = token.split(':', 1)
        if roll in pairs or serial in serials:
            raise ValueError('iZest science crosswalk contains a duplicate')
        pairs[roll] = int(serial)
        serials.add(serial)
    return pairs


_ROLL_TO_SERIAL = {
    ('11th SCIENCE', '2026-27'): _parse_pairs(_XI_ROLL_SERIAL_PAIRS),
    ('12th A', '2026-27'): _parse_pairs(_XII_ROLL_SERIAL_PAIRS),
}

_GROUP_RANGES = {
    '11th SCIENCE': (
        (1, 27, 'GEN'),
        (28, 48, 'CROP'),
        (49, 72, 'IT'),
    ),
    '12th A': (
        (1, 23, 'GEN'),
        (24, 45, 'CROP'),
        (46, 79, 'IT'),
    ),
}

VALID_SCIENCE_GROUPS = ('GEN', 'CROP', 'IT')
_GROUP_ORDER = {label: idx for idx, label in enumerate(VALID_SCIENCE_GROUPS)}


def _science_class_key(class_name):
    normalized = ' '.join(str(class_name or '').strip().upper().split())
    if normalized in ('11TH SCIENCE', '11TH SCIENCE A'):
        return '11th SCIENCE'
    # In the current iZest roster, this Science list is stored as 12th A.
    # Never include the distinct 12th ART roster.
    if normalized == '12TH A':
        return '12th A'
    return None


def is_izest_science_class(class_name, department, academic_year):
    """Return True when the class uses iZest Science GEN/CROP/IT grouping."""
    if str(department or '').strip().upper() != 'IZEST':
        return False
    class_key = _science_class_key(class_name)
    return (class_key, str(academic_year or '')) in _ROLL_TO_SERIAL


def _group_for_serial(class_key, serial):
    if serial is None:
        return None
    for first, last, label in _GROUP_RANGES.get(class_key, ()):
        if first <= serial <= last:
            return label
    return None


def order_izest_science_roster(students, class_name, department, academic_year):
    """Return presentation rows in confirmed Excel group/serial order.

    Rows with a teacher-assigned ``science_group_override`` (GEN/CROP/IT) are
    placed into that group without modifying stored roll identities. Rows with
    neither a unique crosswalk nor an assigned group remain at the end under
    "गट तपासा"; no student is omitted.
    """
    if str(department or '').strip().upper() != 'IZEST':
        return students

    class_key = _science_class_key(class_name)
    roll_to_serial = _ROLL_TO_SERIAL.get((class_key, str(academic_year or '')))
    if not roll_to_serial or not isinstance(students, list):
        return students

    ordered = []
    for original_index, student in enumerate(students):
        if not isinstance(student, dict):
            continue
        row = dict(student)
        stored_roll = str(
            row.get('roll_no') or row.get('roll_number') or ''
        ).strip()
        override_raw = str(row.get('science_group_override') or '').strip().upper()
        override_group = override_raw if override_raw in _GROUP_ORDER else None
        serial = roll_to_serial.get(stored_roll)
        excel_group = _group_for_serial(class_key, serial)
        group = override_group or excel_group
        effective_serial = (
            None if (override_group and override_group != excel_group) else serial
        )
        row['science_excel_serial'] = effective_serial
        row['science_group'] = group or 'गट तपासा'
        row['science_group_unmatched'] = group is None
        row['science_group_manual'] = bool(override_group)
        if effective_serial is not None:
            row['display_roll'] = effective_serial
        elif group and stored_roll:
            row['display_roll'] = stored_roll
        else:
            row['display_roll'] = '—'
        ordered.append((original_index, row))

    ordered.sort(key=lambda item: (
        item[1]['science_group_unmatched'],
        _GROUP_ORDER.get(item[1]['science_group'], 99),
        item[1]['science_excel_serial'] is None,
        item[1]['science_excel_serial'] or 0,
        item[0],
    ))

    previous_group = None
    result = []
    for _, row in ordered:
        group = row['science_group']
        row['science_group_sep'] = group != previous_group
        previous_group = group
        result.append(row)
    return result
