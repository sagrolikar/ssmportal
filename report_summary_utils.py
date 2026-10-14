"""Pure selection and attempt rules for department report reconciliation."""
import json
import hashlib
import inspect
from pathlib import Path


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
            'name': (
                student.get('_report_name') or student.get('name') or
                student.get('display_name') or 'विद्यार्थीचे नाव उपलब्ध नाही'),
            'score': total,
            'max_score': max_total,
            'percentage': round(total * 100 / max_total, 2),
            'roster_order': roster_order,
        })

    candidates.sort(key=lambda row: (-row['score'], row['roster_order']))
    ranked = []
    previous_score = None
    current_rank = 0
    for position, candidate in enumerate(candidates, start=1):
        if previous_score is None or candidate['score'] != previous_score:
            current_rank = position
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


def paginate_division_subject_rows(rows, rows_per_page=36):
    """Split the division-wise subject table into printable A4-sized chunks."""
    if rows_per_page < 1:
        raise ValueError('rows_per_page must be positive')
    rows = list(rows or [])
    return [
        rows[offset:offset + rows_per_page]
        for offset in range(0, len(rows), rows_per_page)
    ] or [[]]
