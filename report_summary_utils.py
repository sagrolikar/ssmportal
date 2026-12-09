"""Pure selection and attempt rules for department report reconciliation."""
import json
import hashlib
import inspect
import re
from pathlib import Path


def normalize_report_vocational_subject(raw_name):
    """Report-only aliases: MSFC(Vn) and Vn share the same subject identity."""
    compact = re.sub(r"[\s_-]+", "", str(raw_name or "").casefold())
    match = re.fullmatch(r"(?:msfc)?\(?v([123])\)?", compact)
    if not match:
        return None
    number = match.group(1)
    return f"v{number}", f"V{number}"


def report_subject_sort_key(subject):
    """Requested print order; unlisted subjects follow without being omitted."""
    order = (
        "मराठी", "इंग्रजी", "गणित", "विज्ञान", "इतिहास", "भूगोल",
        "हिंदी", "संस्कृत", "V1", "V3", "V2",
    )
    return (order.index(subject) if subject in order else len(order),
            str(subject).casefold())


def report_calculation_hash(report_function):
    """Invalidate aggregate preview snapshots when calculation code changes."""
    source = inspect.getsource(report_function).encode('utf-8')
    return hashlib.sha256(source + Path(__file__).read_bytes()).hexdigest()


def choose_roster(records, assignments):
    """Match the current class teacher; never select an arbitrary legacy row."""
    current = [
        r for r in records
        if (r.teacher_username, r.class_name) in assignments
    ]
    pool = current or [
        r for r in records if (r.file_name or '').startswith('feedesk_')
    ]
    if not pool:
        if len(records) != 1:
            raise ValueError('या वर्गाच्या अनेक विद्यार्थी याद्या आहेत; चालू वर्गशिक्षकाची यादी निश्चित नाही.')
        pool = records
    if current and len(current) > 1:
        versions = {
            json.dumps(json.loads(r.student_json_data or '[]'), sort_keys=True)
            for r in current
        }
        if len(versions) > 1:
            raise ValueError('एकाच वर्गाच्या चालू शिक्षकांच्या विद्यार्थी याद्या वेगळ्या आहेत.')
    return max(pool, key=lambda r: r.id or 0)

def choose_report_roster(records, assignments, mark_rows, name_key):
    """Read-only council/admin fallback for a saved class after teacher changes.

    Teacher-facing selection stays strict. With no current owner, a historical
    roster is usable only when it uniquely covers every named assessed student
    in the selected exam. Never infer this from roll numbers or roster size.
    """
    records = list(records)
    try:
        return choose_roster(records, assignments)
    except ValueError as error:
        if any((r.teacher_username, r.class_name) in assignments for r in records):
            raise
        assessed_names = set()
        for row in mark_rows:
            value = getattr(row, 'marks', getattr(row, 'sankalit_total2', None))
            state, _ = subject_attempt([{'value': value}])
            identity = name_key(getattr(row, 'name', ''))
            if state in ('present', 'absent') and identity:
                assessed_names.add(identity)
        if not assessed_names:
            raise error
        matches = []
        for record in records:
            try:
                students = json.loads(record.student_json_data or '[]')
                if not isinstance(students, list):
                    continue
                identities = {
                    name_key(student.get(field))
                    for student in students if isinstance(student, dict)
                    for field in ('name', 'english_name', 'marathi_name', 'display_name')
                    if name_key(student.get(field))
                }
                if assessed_names <= identities:
                    matches.append(record)
            except (TypeError, ValueError):
                continue
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            versions = {
                json.dumps(json.loads(r.student_json_data), sort_keys=True)
                for r in matches
            }
            if len(versions) == 1:
                return max(matches, key=lambda r: r.id or 0)
        raise error


def subject_attempt(marks):
    """Collapse aliases once; distinguish actual absence from missing entry.

    Storage uses -1/A for absence and 0/None for not entered. Preserve the
    report's existing positive-alias maximum policy.
    """
    values = [m.get('value') for m in marks]
    positives = [v for v in values if isinstance(v, (int, float)) and v > 0]
    if positives:
        return 'present', max(positives)
    if any((isinstance(v, (int, float)) and v < 0) or
           (isinstance(v, str) and v.strip().upper() == 'A') for v in values):
        return 'absent', None
    return 'unentered', None


def overall_attempt(attempts):
    """One student is counted once; a partial subject absence prevents a pass."""
    present = [a for a in attempts if a['state'] == 'present']
    if present:
        failed = any(a['state'] == 'absent' or
                     (a['state'] == 'present' and a['value'] < a['threshold'])
                     for a in attempts)
        return 'failed' if failed else 'passed'
    if any(a['state'] == 'absent' for a in attempts):
        return 'absent'
    return 'unentered'


def teacher_report_attempt(values, exam_type):
    """Return the existing teacher result-print outcome for saved mark values.

    Education Council aggregates these outcomes; it must not derive a separate
    cutoff from Subject.max_marks. Zero/None remain unentered, and a wholly
    absent record stays separate from students who appeared.
    """
    threshold = 7 if exam_type == 'ghatak' else 35
    present = []
    absent = False
    for value in values or []:
        if ((isinstance(value, (int, float)) and value < 0) or
                (isinstance(value, str) and value.strip().upper() == 'A')):
            absent = True
        elif isinstance(value, (int, float)) and value > 0:
            present.append(value)

    if not present:
        return 'absent' if absent else 'unentered'
    if absent or any(value < threshold for value in present):
        return 'failed'
    return 'passed'


def report_rank_name(student):
    """Ranks use the same surname-first convention as student management."""
    from student_name_utils import surname_first_student_name
    return (student.get('_report_name') or surname_first_student_name(student) or
            'विद्यार्थीचे नाव उपलब्ध नाही')


def report_subject_maximum(exam_type, configured_max, fallback_max):
    """Unit tests have a fixed 20-point scale, independent of annual subjects."""
    if exam_type == 'ghatak':
        return 20
    return configured_max or fallback_max


def top_three_complete_students(
        roster, marks_by_student, max_by_subject, subject_key,
        include_subject=lambda _name: True):
    """Rank only roster students with a present mark for every report subject."""
    required_subjects = {
        key: maximum for key, maximum in max_by_subject.items()
        if isinstance(maximum, (int, float)) and maximum > 0
    }
    if not required_subjects:
        return []

    candidates = []
    for roster_order, student in enumerate(roster or []):
        roster_key = (
            f"{student.get('roll_no', '')}::"
            f"{student.get('_storage_index', roster_order)}")
        canonical_marks = {}
        for raw_name, mark in (marks_by_student.get(roster_key) or {}).items():
            if not include_subject(raw_name):
                continue
            canonical_marks.setdefault(subject_key(raw_name), []).append(mark)

        total = 0
        complete = True
        for key in required_subjects:
            state, value = subject_attempt(canonical_marks.get(key, []))
            if state != 'present':
                complete = False
                break
            total += value
        if not complete:
            continue

        max_total = sum(required_subjects.values())
        candidates.append({
            'name': report_rank_name(student),
            'score': total,
            'max_score': max_total,
            'percentage': round(total * 100 / max_total, 2),
            'roster_order': roster_order,
        })

    candidates.sort(key=lambda row: (-row['score'], row['roster_order']))
    ranked = []
    previous_score = None
    current_rank = 0
    for candidate in candidates:
        if previous_score is None or candidate['score'] != previous_score:
            current_rank += 1
        if current_rank > 3:
            break
        ranked.append({
            'rank': current_rank,
            'name': candidate['name'],
            'score': candidate['score'],
            'max_score': candidate['max_score'],
            'percentage': candidate['percentage'],
        })
        previous_score = candidate['score']
    return ranked


def paginate_division_subject_rows(rows, rows_per_page=50):
    """Split the division-wise subject table into printable A4-sized chunks."""
    if rows_per_page < 1:
        raise ValueError('rows_per_page must be positive')
    rows = list(rows or [])
    return [
        rows[offset:offset + rows_per_page]
        for offset in range(0, len(rows), rows_per_page)
    ] or [[]]


def paginate_rank_rows(rows, line_budget=44, students_per_cell=8):
    """Keep tied students with their individual metrics on signed A4 pages.

    Long tie lists are continued, not clipped or truncated to three names.
    The conservative line budget includes name wrapping and row padding.
    """
    import math
    if line_budget < 1 or students_per_cell < 1:
        raise ValueError('Pagination limits must be positive')
    pages, page, used = [], [], 0
    for row in rows or []:
        slots = [row.get(f'rank{rank}_students', []) for rank in (1, 2, 3)]
        count = max(1, max((len(slot) for slot in slots), default=0))
        for offset in range(0, count, students_per_cell):
            segment = dict(row)
            weights = []
            for rank, students in enumerate(slots, 1):
                entries = students[offset:offset + students_per_cell]
                segment[f'rank{rank}_students'] = entries
                segment[f'rank{rank}_names'] = '、'.join(
                    entry['name'] for entry in entries)
                weights.append(sum(
                    max(1, math.ceil(len(entry['name']) / 28)) + 1
                    for entry in entries))
            weight = max(2, max(weights, default=0)) + 1
            if page and used + weight > line_budget:
                pages.append(page)
                page, used = [], 0
            page.append(segment)
            used += weight
    if page:
        pages.append(page)
    return pages or [[]]
