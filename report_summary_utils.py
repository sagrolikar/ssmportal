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
    order = {
        "मराठी": 0, "marathi": 0,
        "इंग्रजी": 1, "english": 1,
        "गणित": 2, "mathematics": 2,
        "विज्ञान": 3, "science": 3,
        "इतिहास": 4, "history": 4,
        "भूगोल": 5, "geography": 5,
        "हिंदी": 6, "hindi": 6,
        "संस्कृत": 7, "sanskrit": 7,
        "v1": 8, "v3": 9, "v2": 10,
    }
    key = str(subject or "").strip().casefold()
    return (order.get(key, len(order)), key)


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


def teacher_report_attempt(values, exam_type, is_college=False):
    """Return the existing teacher result-print outcome for saved mark values.

    Education Council aggregates these outcomes; it must not derive a separate
    cutoff from Subject.max_marks. Zero/None remain unentered, and a wholly
    absent record stays separate from students who appeared.
    """
    if exam_type == 'ghatak':
        threshold = 7
    elif is_college:
        threshold = 18
    else:
        threshold = 35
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


_MATHS_PART1_VARIANTS = frozenset(
    ('Maths I', 'Math -1', 'Maths 1', 'Math 1', 'Math-1', 'Maths-1')
)
_MATHS_PART2_VARIANTS = frozenset(
    ('Maths II', 'Math -2', 'Maths 2', 'Math 2', 'Math-2', 'Maths-2')
)
_SCIENCE_PART1_VARIANTS = frozenset(
    ('Science I', 'Science -1', 'Science 1', 'Science-1')
)
_SCIENCE_PART2_VARIANTS = frozenset(
    ('Science II', 'Science -2', 'Science 2', 'Science-2')
)
_GRADE_ONLY_9_10_SUBJECTS = frozenset(
    ('कला', 'कार्यानुभव', 'शा. शिक्षण', 'शारीरिक शिक्षण')
)
_VOCATIONAL_PART_MARKERS = ('लेखी', 'प्रात्याक्षिक', 'प्रत्याक्षिक', 'प्रात्य.')


_PARISAR_1_TOKENS = ('परिसर अ.१', 'परिसर अ.1', 'परिसर अभ्यास १', 'परिसर अभ्यास 1')
_PARISAR_2_TOKENS = ('परिसर अ.२', 'परिसर अ.2', 'परिसर अभ्यास २', 'परिसर अभ्यास 2')
_PARISAR_COMBINED_NAMES = (
    'परिसर अ.१ व २', 'परिसर अ.1 व 2', 'परिसर अभ्यास १ व २', 'परिसर अभ्यास 1 व 2',
)


def is_parisar_combined_subject(name):
    return str(name or '').strip() in _PARISAR_COMBINED_NAMES


def is_parisar_part1_subject(name):
    text = str(name or '').strip()
    if not text or is_parisar_combined_subject(text) or 'व २' in text or 'व 2' in text:
        return False
    return any(tok in text for tok in _PARISAR_1_TOKENS)


def is_parisar_part2_subject(name):
    text = str(name or '').strip()
    if not text or is_parisar_combined_subject(text) or 'व २' in text or 'व 2' in text:
        return False
    return any(tok in text for tok in _PARISAR_2_TOKENS)


def _grade_number_from_standard(standard):
    digits = ''.join(ch for ch in str(standard or '') if ch.isdigit())
    return int(digits) if digits else 0


def _combine_part_attempts(part_attempt_lists):
    """Combine split-subject parts (e.g. भाग १ + भाग २) into one subject."""
    positive_total = 0
    has_present = False
    has_absent = False
    for attempts in part_attempt_lists:
        if not attempts:
            continue
        state, val = subject_attempt(attempts)
        if state == 'present' and val is not None:
            has_present = True
            positive_total += val
        elif state == 'absent':
            has_absent = True
    if has_present:
        return [{'value': positive_total}]
    if has_absent:
        return [{'value': -1}]
    return []


def combine_term_subject_marks(raw_marks, standard='', division='', department=''):
    """Combine split term-exam subjects the same way as the teacher result print.

    `raw_marks` maps raw subject name -> list of attempt dicts (`{'value': ...}`).
    Returns a new dict mapping combined subject name -> list of attempt dicts.
    """
    raw = {str(k or '').strip(): list(v or []) for k, v in (raw_marks or {}).items() if str(k or '').strip()}
    if not raw:
        return {}

    class_number = _grade_number_from_standard(standard)
    combined = {}

    if 1 <= class_number <= 8:
        if class_number == 5:
            p1_keys = [k for k in raw if is_parisar_part1_subject(k)]
            p2_keys = [k for k in raw if is_parisar_part2_subject(k)]
            if p1_keys or p2_keys:
                merged = _combine_part_attempts([raw[k] for k in p1_keys + p2_keys])
                if merged:
                    combined['सा. शास्त्र'] = merged
        elif 6 <= class_number <= 8:
            if 'इतिहास' in raw or 'भूगोल' in raw:
                merged = _combine_part_attempts([raw.get('इतिहास', []), raw.get('भूगोल', [])])
                if merged:
                    combined['सा. शास्त्र'] = merged

        for subject, attempts in raw.items():
            if subject.count('/') >= 2:
                continue
            if class_number == 5:
                if is_parisar_part1_subject(subject) or is_parisar_part2_subject(subject) or 'चित्रकला' in subject:
                    continue
                if department == 'SCSHS' and subject in (
                    'Marathi', 'English', 'Hindi', 'Mathematics', 'Science', 'Social Science'
                ):
                    continue
            elif class_number < 5:
                if is_parisar_part1_subject(subject) or is_parisar_part2_subject(subject):
                    continue
                if '/' in subject and 'संस्कृत' in subject:
                    continue
            elif 6 <= class_number <= 8:
                if subject in ('इतिहास', 'भूगोल'):
                    continue
            combined.setdefault(subject, []).extend(attempts)
        return combined

    # 9th–12th term exams (matches get_class_marks_intelligent + school_reports_ahwal.html)
    if 'इतिहास' in raw or 'भूगोल' in raw:
        merged = _combine_part_attempts([raw.get('इतिहास', []), raw.get('भूगोल', [])])
        if merged:
            combined['सा. शास्त्र'] = merged

    ganit_p1 = raw.get('गणित भाग १') or raw.get('गणित भाग 1') or []
    ganit_p2 = raw.get('गणित भाग २') or raw.get('गणित भाग 2') or []
    ganit_short = False
    if not ganit_p1 and not ganit_p2 and ('गणित' in raw and 'गणित 2' in raw):
        ganit_p1 = raw.get('गणित', [])
        ganit_p2 = raw.get('गणित 2', [])
        ganit_short = True
    if ganit_p1 or ganit_p2:
        merged = _combine_part_attempts([ganit_p1, ganit_p2])
        if merged:
            combined['गणित'] = merged

    vigyan_p1 = raw.get('विज्ञान भाग १') or raw.get('विज्ञान भाग 1') or []
    vigyan_p2 = raw.get('विज्ञान भाग २') or raw.get('विज्ञान भाग 2') or []
    vigyan_short = False
    if not vigyan_p1 and not vigyan_p2 and ('विज्ञान' in raw and 'विज्ञान 2' in raw):
        vigyan_p1 = raw.get('विज्ञान', [])
        vigyan_p2 = raw.get('विज्ञान 2', [])
        vigyan_short = True
    if vigyan_p1 or vigyan_p2:
        merged = _combine_part_attempts([vigyan_p1, vigyan_p2])
        if merged:
            combined['विज्ञान'] = merged

    if 'हिंदी/संस्कृत' in raw:
        merged = _combine_part_attempts([raw['हिंदी/संस्कृत']])
        if merged:
            combined['हिंदी/संस्कृत'] = merged
    elif 'हिंदी' in raw or 'संस्कृत' in raw:
        merged = _combine_part_attempts([raw.get('हिंदी', []), raw.get('संस्कृत', [])])
        if merged:
            combined['हिंदी/संस्कृत'] = merged

    # Vocational V 1 / V1 / V 3 लेखी + प्रात्याक्षिक combining
    vocational_groups = {}
    vocational_part_keys = set()
    for subject, attempts in raw.items():
        low = subject.lower()
        if (('v 1' in low or 'v1' in low or 'v 3' in low)
                and any(marker in subject for marker in _VOCATIONAL_PART_MARKERS)):
            base = (subject
                    .replace(' लेखी', '')
                    .replace(' प्रात्याक्षिक', '')
                    .replace(' प्रत्याक्षिक', '')
                    .replace(' प्रात्य.', '')
                    .strip())
            vocational_groups.setdefault(base, []).append(attempts)
            vocational_part_keys.add(subject)
    for base, part_lists in vocational_groups.items():
        merged = _combine_part_attempts(part_lists)
        if merged:
            combined[base] = merged

    # English-medium split subjects (SCSSV etc.)
    maths_eng_parts = [raw[k] for k in raw if k in _MATHS_PART1_VARIANTS or k in _MATHS_PART2_VARIANTS]
    if maths_eng_parts:
        merged = _combine_part_attempts(maths_eng_parts)
        if merged:
            combined['Mathematics'] = merged

    sci_eng_parts = [raw[k] for k in raw if k in _SCIENCE_PART1_VARIANTS or k in _SCIENCE_PART2_VARIANTS]
    if sci_eng_parts:
        merged = _combine_part_attempts(sci_eng_parts)
        if merged:
            combined['Science'] = merged

    if 'History' in raw or 'Geography' in raw:
        merged = _combine_part_attempts([raw.get('History', []), raw.get('Geography', [])])
        if merged:
            combined['Social Science'] = merged

    is_9_or_10 = class_number in (9, 10)
    for subject, attempts in raw.items():
        if subject in ('इतिहास', 'भूगोल', 'हिंदी', 'संस्कृत', 'हिंदी/संस्कृत'):
            continue
        if 'गणित भाग' in subject or 'विज्ञान भाग' in subject:
            continue
        if subject == 'गणित 2' and 'गणित' in combined:
            continue
        if subject == 'गणित' and (ganit_short or ganit_p1 or ganit_p2):
            continue
        if subject == 'विज्ञान 2' and 'विज्ञान' in combined:
            continue
        if subject == 'विज्ञान' and (vigyan_short or vigyan_p1 or vigyan_p2):
            continue
        if subject in vocational_part_keys:
            continue
        if subject.count('/') >= 2 or 'परिसर' in subject:
            continue
        if subject in _MATHS_PART1_VARIANTS or subject in _MATHS_PART2_VARIANTS:
            continue
        if subject == 'Mathematics' and 'Mathematics' in combined:
            continue
        if subject in _SCIENCE_PART1_VARIANTS or subject in _SCIENCE_PART2_VARIANTS:
            continue
        if subject == 'Science' and 'Science' in combined:
            continue
        if subject in ('History', 'Geography'):
            continue
        if subject == 'Social Science' and 'Social Science' in combined:
            continue
        if is_9_or_10 and subject in _GRADE_ONLY_9_10_SUBJECTS:
            continue
        combined.setdefault(subject, []).extend(attempts)

    return combined


def report_rank_name(student):
    """Ranks use the same surname-first convention as student management."""
    from student_name_utils import surname_first_student_name
    return (student.get('_report_name') or surname_first_student_name(student) or
            'विद्यार्थीचे नाव उपलब्ध नाही')


def report_subject_maximum(exam_type, configured_max, fallback_max):
    """Unit tests use their configured scale (<=50) or 20, ignoring 100-mark annual subjects."""
    if exam_type == 'ghatak':
        if isinstance(configured_max, (int, float)) and 0 < configured_max <= 50:
            return configured_max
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
