"""Read a captured snapshot, dry-run the roll repair, or compare two snapshots.

    python scripts/marks_snapshot.py dry-run  <before_dir>
    python scripts/marks_snapshot.py compare <before_dir> <after_dir>

Snapshot files are read-only CSV exports of the live data (private, not in Git).
Nothing here connects to or changes any database.
"""
import csv
import glob
import json
import sys
from collections import Counter

sys.path.insert(0, '.')
csv.field_size_limit(10 ** 9)
TABLES = ('first_term_marks', 'ghatak_marks', 'akarik_sankalit_marks')


def read(folder, label):
    rows = []
    for path in sorted(glob.glob(f'{folder}/{label}_[0-9]*.csv')):
        with open(path, newline='', encoding='utf-8') as handle:
            rows += list(csv.DictReader(handle))
    return rows


def marks(folder):
    """{(table, id): (class, roll, name, exam/subject, value)}"""
    found = {}
    for table in TABLES:
        for group in read(folder, table):
            cls = (group['department'], group['standard'], group['division'])
            for item in group['items'].split('|'):
                row_id, exam, *value = item.split('~')
                found[table, int(row_id)] = (
                    cls, group['roll_no'], group['name'], exam, '~'.join(value))
    return found


def compare(before_dir, after_dir):
    before, after = marks(before_dir), marks(after_dir)
    result = Counter()
    for key, old in before.items():
        new = after.get(key)
        if new is None:
            result['MARKS DELETED'] += 1
            continue
        for index, label in ((4, 'MARKS VALUE CHANGED'), (1, 'roll changed'),
                             (2, 'name changed'), (3, 'subject changed')):
            if old[index] != new[index]:
                result[label] += 1
                print(label, key, old[0], old[1:4], '->', new[1:4])
    result['new mark rows'] = len(set(after) - set(before))

    def students(folder):
        return {(s['department'], s['class_name'],
                 s['aadhaar_hash'] or (s['english_name'] or s['marathi_name']),
                 s['english_name'] or s['marathi_name']): s['roll']
                for s in read(folder, 'students')}

    old_students, new_students = students(before_dir), students(after_dir)
    for key, roll in old_students.items():
        if key not in new_students:
            result['student missing or renamed'] += 1
            print('student missing/renamed', key[:2], key[3], roll)
        elif new_students[key] != roll:
            result['student roll changed'] += 1
            print('student roll changed', key[:2], key[3], roll, '->', new_students[key])

    def checksums(folder):
        with open(f'{folder}/checksums.csv', newline='', encoding='utf-8') as handle:
            return {(r['t'], r['department'], r['academic_year'], r['standard'],
                     r['division']): r['checksum'] for r in csv.DictReader(handle)}

    old_sums, new_sums = checksums(before_dir), checksums(after_dir)
    for key in sorted(old_sums):
        if old_sums[key] != new_sums.get(key):
            print('class checksum changed', key)
            result['class checksum changed'] += 1
    print(dict(result))


def dry_run(folder):
    from sqlalchemy import create_engine, text
    from marks_roll_follow import MARKS_TABLES, repair_orphaned_marks

    db = create_engine('sqlite://').connect()
    db.execute(text('CREATE TABLE student_data (department TEXT, class_name TEXT,'
                    ' student_json_data TEXT, academic_year TEXT, is_active INTEGER)'))
    for table in MARKS_TABLES:
        db.execute(text(
            f'CREATE TABLE {table} (id INTEGER PRIMARY KEY, roll_no TEXT, name TEXT,'
            ' test_no TEXT, subject TEXT, term TEXT, standard TEXT, division TEXT,'
            ' department TEXT, academic_year TEXT, marks TEXT, student_aadhaar TEXT,'
            ' previous_roll_no TEXT, saved_at TEXT)'))
    rosters = {}
    for s in read(folder, 'students'):
        if s['is_active'].lower() not in ('t', 'true'):
            continue
        number = (str(int(s['aadhaar_hash'], 16) % 10 ** 12).zfill(12)
                  if s['aadhaar_hash'] else '')  # stand-in, same equality
        rosters.setdefault((s['department'], s['class_name'], s['sid']), []).append({
            'roll_no': s['roll'], 'marathi_name': s['marathi_name'],
            'english_name': s['english_name'], 'name': s['name'], 'aadhar': number})
    for (department, class_name, _sid), students in rosters.items():
        db.execute(text("INSERT INTO student_data VALUES (:d,:c,:j,'2026-27',1)"),
                   {'d': department, 'c': class_name, 'j': json.dumps(students)})
    rows = marks(folder)
    for (table, row_id), (cls, roll, name, exam, value) in rows.items():
        first, _, subject = exam.rpartition('/')
        db.execute(text(
            f"INSERT INTO {table} (id,roll_no,name,test_no,term,subject,department,"
            "standard,division,academic_year,marks,saved_at) VALUES "
            "(:i,:r,:n,:t,:t,:s,:d,:st,:dv,'2026-27',:m,'2026-12-24')"),
            dict(i=row_id, r=roll, n=name, t=first, s=subject or exam, d=cls[0],
                 st=cls[1], dv=cls[2], m=value))

    def state():
        return {(t, r[0]): tuple(r[1:]) for t in TABLES for r in db.execute(text(
            f'SELECT id, marks, name, subject, roll_no FROM {t}'))}

    before = state()
    moved = repair_orphaned_marks(db, '2026-27')
    after = state()
    assert before.keys() == after.keys(), 'rows lost'
    assert all(before[k][:3] == after[k][:3] for k in before), 'marks changed'
    by_class = Counter()
    for (department, standard, division, _table), count in moved.items():
        by_class[f'{department} {standard} {division}'] += count
    for name, count in sorted(by_class.items()):
        print(f'{name}: {count}')
    print(f'checked {len(before)} mark rows; rows lost 0; values changed 0; '
          f'would move {sum(moved.values())}')


if __name__ == '__main__':
    {'dry-run': dry_run, 'compare': compare}[sys.argv[1]](*sys.argv[2:])
