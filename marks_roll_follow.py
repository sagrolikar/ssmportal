"""Keep saved marks attached to the student when a roster roll or name changes.

Aadhaar (from FeeDesk) is the student's identity; each marks row stores it.
Old rows without it, and students without it, fall back to roll + full name.
Nothing here deletes rows.
"""
import json
import re
from difflib import SequenceMatcher

from sqlalchemy import text

from unit_test_identity import name_key

MARKS_TABLES = {
    'ghatak_marks': ('test_no', 'subject'),
    'first_term_marks': ('subject',),
    'second_term_marks': ('subject',),
    'akarik_sankalit_marks': ('subject', 'term'),
}
_NAME_FIELDS = ('marathi_name', 'english_name', 'name')


def _roll(student):
    return str(student.get('roll_no') or student.get('roll_number') or '').strip()


def _norm_roll(value):
    value = str(value or '').strip()
    return str(int(value)) if value.isdigit() else value


def _names(student):
    keys = (name_key(student.get(field)) for field in _NAME_FIELDS)
    # A single word is too weak to identify one student.
    return {key for key in keys if ' ' in key}


def aadhaar_of(student):
    digits = re.sub(r'\D', '', str(student.get('aadhar') or ''))
    return digits if len(digits) == 12 else ''


def _unique_aadhaars(students):
    """Aadhaars that belong to exactly one student name in this roster."""
    owners = {}
    for student in students:
        if aadhaar_of(student):
            owners.setdefault(aadhaar_of(student), set()).add(
                frozenset(_names(student)))
    return {number for number, names in owners.items() if len(names) == 1}


def plan_changes(old_students, new_students):
    """Return students whose roll or name changed, matched without guessing."""
    old_students = [s for s in old_students or [] if isinstance(s, dict)]
    new_students = [s for s in new_students or [] if isinstance(s, dict)]

    reliable = _unique_aadhaars(old_students) & _unique_aadhaars(new_students)

    def aadhaar(student):
        return {aadhaar_of(student)} & reliable

    def index(students, getter):
        found = {}
        for position, student in enumerate(students):
            for key in getter(student):
                found.setdefault(key, set()).add(position)
        return found

    matched = {}
    for getter in (aadhaar, _names, lambda s: {str(s.get('gr_no') or '').strip()} - {''}):
        old_index, new_index = index(old_students, getter), index(new_students, getter)
        for key, positions in old_index.items():
            targets = new_index.get(key, set())
            if len(positions) == 1 and len(targets) == 1:
                old_pos, new_pos = next(iter(positions)), next(iter(targets))
                first = aadhaar_of(old_students[old_pos])
                second = aadhaar_of(new_students[new_pos])
                if first and second and first != second:
                    continue  # different Aadhaar is never the same student
                if old_pos not in matched and new_pos not in matched.values():
                    matched[old_pos] = new_pos

    changes = []
    for old_pos, new_pos in matched.items():
        old, new = old_students[old_pos], new_students[new_pos]
        old_roll, new_roll = _roll(old), _roll(new)
        renamed = any(
            str(old.get(f) or '') != str(new.get(f) or '') for f in _NAME_FIELDS)
        if old_roll and new_roll and (old_roll != new_roll or renamed):
            changes.append({
                'old_roll': old_roll, 'new_roll': new_roll,
                'aadhaar': next(iter({aadhaar_of(old), aadhaar_of(new)}
                                     & reliable), ''),
                'old_names': _names(old),
                'new_names': [str(new.get(f) or '').strip() for f in _NAME_FIELDS],
                'new_keys': _names(new),
            })
    return changes


def apply_changes(connection, changes, department, standard, division, year):
    """Move (and rename) matching marks. Handles swapped roll numbers."""
    scope = {'department': department, 'standard': standard,
             'division': division, 'year': year}
    where = ('department=:department AND standard=:standard '
             'AND division=:division AND academic_year=:year')
    moved_total = 0
    for table, extra in MARKS_TABLES.items():
        rows = [dict(row._mapping) for row in connection.execute(text(
            f"SELECT id, roll_no, name, student_aadhaar, {', '.join(extra)} FROM {table} "
            f"WHERE {where}"), scope)]
        moves = {}
        for change in changes:
            for row in rows:
                key = name_key(row['name'])
                if row['student_aadhaar']:
                    if row['student_aadhaar'] != change['aadhaar']:
                        continue
                elif (_norm_roll(row['roll_no']) != _norm_roll(change['old_roll'])
                        or key not in change['old_names']):
                    continue
                # Keep the saved name unless that spelling was actually edited.
                name = row['name']
                if key in change['old_names'] and key not in change['new_keys']:
                    name = next((n for n in change['new_names'] if n), name)
                roll = row['roll_no']
                if _norm_roll(change['new_roll']) != _norm_roll(roll):
                    roll = change['new_roll']
                number = row['student_aadhaar'] or change['aadhaar'] or None
                if (roll, name, number) != (
                        row['roll_no'], row['name'], row['student_aadhaar']):
                    moves[row['id']] = (row, roll, name, number)

        # Never collide with a row that is staying where it is.
        def slot(row, roll):
            return (str(roll),) + tuple(row[column] for column in extra)

        while True:
            staying = {slot(r, r['roll_no']) for r in rows if r['id'] not in moves}
            taken, blocked = set(), []
            for row_id, (row, roll, _name, _number) in moves.items():
                target = slot(row, roll)
                if target in staying or target in taken:
                    blocked.append(row_id)
                taken.add(target)
            if not blocked:
                break
            for row_id in blocked:
                del moves[row_id]

        for row_id in moves:
            connection.execute(text(f"UPDATE {table} SET roll_no=:roll WHERE id=:id"),
                               {'roll': f'~mv{row_id}', 'id': row_id})
        for row_id, (_row, roll, name, number) in moves.items():
            connection.execute(
                text(f"UPDATE {table} SET roll_no=:roll, name=:name, "
                     "student_aadhaar=:number WHERE id=:id"),
                {'roll': roll, 'name': name, 'number': number, 'id': row_id})
        moved_total += len(moves)
    return moved_total


def register_marks_follow_roster(session_class, student_data_model, class_parts):
    """Hook every ORM roster save: edit form, Excel update/upload, FeeDesk sync."""
    from sqlalchemy import event, inspect

    @event.listens_for(session_class, 'before_flush')
    def _marks_follow_roster(session, _context, _instances):
        for record in list(session.dirty):
            if not isinstance(record, student_data_model):
                continue
            if not inspect(record).attrs.student_json_data.history.has_changes():
                continue
            connection = session.connection()
            saved = connection.execute(text(
                'SELECT student_json_data FROM student_data WHERE id=:id'),
                {'id': record.id}).scalar()
            try:
                old = json.loads(saved or '[]')
                new = json.loads(record.student_json_data or '[]')
            except ValueError:
                continue
            changes = plan_changes(old, new)
            if changes:
                standard, division = class_parts(record.class_name)
                apply_changes(connection, changes, record.department,
                              standard, division, record.academic_year)


def student_aadhaar_for(roll, name, students):
    """Aadhaar of the one roster student with this roll and name, else ''."""
    found = {
        aadhaar_of(s) for s in students
        if isinstance(s, dict) and _norm_roll(_roll(s)) == _norm_roll(roll)
        and any(_same_person(s[f], name)
                for f in _NAME_FIELDS + ('_report_name',) if s.get(f))}
    number = next(iter(found)) if len(found) == 1 else ''
    return number if number in _unique_aadhaars(students) else ''


def register_marks_aadhaar_stamp(session_class, student_data_model,
                                 marks_models, class_parts):
    """Store the student's Aadhaar on every marks row that is saved."""
    from sqlalchemy import event

    @event.listens_for(session_class, 'before_flush')
    def _stamp(session, _context, _instances):
        rosters = {}
        for row in list(session.new) + list(session.dirty):
            if not isinstance(row, marks_models) or row.student_aadhaar:
                continue
            year = row.academic_year or marks_models[0].academic_year.default.arg(None)
            key = (row.department or 'SCSHS', row.standard, row.division, year)
            if key not in rosters:
                students = []
                with session.no_autoflush:
                    records = session.query(student_data_model).filter(
                        student_data_model.department == key[0],
                        student_data_model.academic_year == year,
                        student_data_model.is_active == True).all()
                for record in records:
                    if class_parts(record.class_name) == (row.standard, row.division):
                        try:
                            students += json.loads(record.student_json_data or '[]')
                        except ValueError:
                            continue
                rosters[key] = students
            row.student_aadhaar = student_aadhaar_for(
                row.roll_no, row.name, rosters[key]) or None


def _same_person(first, second):
    a, b = name_key(first), name_key(second)
    if a == b:
        return True
    return (len(set(a.split()) & set(b.split())) >= 2
            or SequenceMatcher(None, a, b).ratio() >= 0.8)


def _script(value):
    return bool(re.search(r'[\u0900-\u097F]', str(value or '')))


def belongs_to_another_student(saved_name, incoming_name, roster=(),
                               saved_aadhaar='', incoming_aadhaar=''):
    """True when the saved marks row is clearly some other student's."""
    if saved_aadhaar and incoming_aadhaar:
        return saved_aadhaar != incoming_aadhaar
    if not name_key(saved_name) or not name_key(incoming_name):
        return False
    variants, others = [incoming_name], []
    for student in roster:
        names = [student.get(f) for f in _NAME_FIELDS + ('_report_name',)
                 if student.get(f)]
        if any(name_key(n) == name_key(incoming_name) for n in names):
            variants.extend(names)
        else:
            others.extend(names)
    if any(_same_person(saved_name, v) for v in variants):
        return False
    if any(_script(saved_name) == _script(v) for v in variants):
        return True
    return any(name_key(saved_name) == name_key(n) for n in others)
