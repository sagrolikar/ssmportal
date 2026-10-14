"""Refresh aggregate-only school preview data without any live DB writes.

Run from the workspace root:
    python scripts/refresh_report_preview_snapshot.py --exam ghatak_1
"""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import types
from datetime import datetime, timedelta, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from flask import session, template_rendered

import organization_app as module
from report_summary_utils import report_calculation_hash

COUNTS = {'students', 'present', 'absent', 'unentered', 'passed', 'failed', 'percentage'}


def aggregate_rows(rows, identity_fields):
    """Only explicit aggregate fields may be persisted; no student identities."""
    allowed = COUNTS | set(identity_fields)
    result = []
    for row in rows:
        if set(row) - allowed:
            raise RuntimeError('Unexpected snapshot fields; capture not saved')
        item = {key: row[key] for key in allowed if key in row}
        if any(not isinstance(item[key], (int, float)) for key in COUNTS if key in item):
            raise RuntimeError('Invalid aggregate value; capture not saved')
        result.append(item)
    return result


class ReadOnlyModel:
    def __init__(self, model, database_session, year):
        self.model = model
        self.query = database_session.query(model)
        if hasattr(model, 'academic_year'):
            self.query = self.query.filter(model.academic_year == year)

    def __getattr__(self, attribute):
        return getattr(self.model, attribute)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exam', choices=[f'ghatak_{i}' for i in range(1, 5)],
                        default='ghatak_1')
    parser.add_argument('--year', default='2026-27')
    parser.add_argument('--dry-run', action='store_true',
                        help='Audit source aggregates without replacing the preview snapshot')
    args = parser.parse_args()
    if not re.fullmatch(r'\d{4}-\d{2}', args.year):
        parser.error('Invalid academic year')
    source = os.environ.get('NEON_DATABASE_URL')
    if not source:
        raise SystemExit('Live snapshot source is not configured')
    if source.startswith('postgres://'):
        source = source.replace('postgres://', 'postgresql://', 1)
    # Never replace DATABASE_URL: startup/migrations retain the workspace DB.
    engine = create_engine(
        source, connect_args={'options': '-c default_transaction_read_only=on'})
    try:
        with Session(engine) as live:
            globals_copy = module.department_summary_preview.__globals__.copy()
            for name in ('StudentData', 'TeacherLogin', 'GhatakMarks',
                         'Subject', 'Department'):
                globals_copy[name] = ReadOnlyModel(getattr(module, name), live, args.year)
            report = types.FunctionType(
                module.department_summary_preview.__code__, globals_copy)
            captured = []

            def collect(sender, template, context, **extra):
                captured.append(context)

            with module.app.test_request_context(
                    f'/school-reports/department-summary-preview?exam={args.exam}&group=school',
                    base_url='https://snapshot-source.invalid'):
                session['logged_in_department'] = 'SCSHS'
                session['report_year'] = args.year
                with template_rendered.connected_to(collect, module.app):
                    report()
                context = captured[-1]
            if context.get('roster_issues'):
                raise RuntimeError('Unresolved source classes; incomplete snapshot not saved')
            # Only aggregate rows leave memory. No roster, roll, name, or mark
            # identity is written into the snapshot.
            for row in (context['summary'] + context['subject_summary'] +
                        context['division_subject_summary'] + [context['totals']]):
                if (row['students'] != row['present'] + row['absent'] + row['unentered']
                        or row['present'] != row['passed'] + row['failed']):
                    raise RuntimeError('Report reconciliation failed; snapshot not saved')
            snapshot = {
                'department': 'SCSHS', 'academic_year': args.year,
                'exam': args.exam, 'group': 'school',
                'captured_at': datetime.now(timezone(timedelta(hours=5, minutes=30))).isoformat(timespec='minutes'),
                'calculation_hash': report_calculation_hash(module.department_summary_preview),
                'summary': aggregate_rows(context['summary'], {'class_name'}),
                'subject_summary': aggregate_rows(
                    context['subject_summary'], {'subject', 'max_marks'}),
                'division_subject_summary': aggregate_rows(
                    context['division_subject_summary'],
                    {'class_name', 'standard', 'division', 'subject', 'max_marks'}),
                'totals': aggregate_rows([context['totals']], set())[0],
            }
            if args.dry_run:
                print('Read-only report audit:', snapshot['academic_year'],
                      snapshot['totals'])
                print('Classes:', len(snapshot['summary']),
                      'Classes with passes:', sum(
                          row['passed'] > 0 for row in snapshot['summary']))
                print('Subject aggregates:', snapshot['subject_summary'])
                print('Rank coverage (no student identities):', [
                    {'class': row['class_name'],
                     'rank1': len(row['rank1_students']),
                     'rank2': len(row['rank2_students']),
                     'rank3': len(row['rank3_students'])}
                    for row in context['rank_summary']])
                return
            path = Path(module.app.root_path) / (
                '.local/dev-data/'
                f'school_report_snapshot_{args.year}_{args.exam}.json')
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_suffix('.tmp')
            temporary.write_text(json.dumps(snapshot, ensure_ascii=False), encoding='utf-8')
            temporary.replace(path)
            print('Aggregate preview snapshot refreshed:', snapshot['totals'])
    finally:
        engine.dispose()


if __name__ == '__main__':
    main()
