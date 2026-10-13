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
