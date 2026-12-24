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
    'ghatak_marks': ('test_no', 'subject', 'marks_box'),
    'first_term_marks': ('subject', 'marks_box'),
    'second_term_marks': ('subject', 'marks_box'),
    'akarik_sankalit_marks': ('subject', 'term', 'marks_box'),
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

    # FeeDesk corrected a student's Aadhaar: same roll and same name.
    for old_pos, old in enumerate(old_students):
        for new_pos, new in enumerate(new_students):
            if (old_pos not in matched and new_pos not in matched.values()
                    and aadhaar_of(old) and aadhaar_of(new)
                    and aadhaar_of(old) != aadhaar_of(new)
                    and _norm_roll(_roll(old)) == _norm_roll(_roll(new))
                    and _names(old) == _names(new)):
                matched[old_pos] = new_pos

    changes = []
    for old_pos, new_pos in matched.items():
        old, new = old_students[old_pos], new_students[new_pos]
        old_roll, new_roll = _roll(old), _roll(new)
        renamed = any(
            str(old.get(f) or '') != str(new.get(f) or '') for f in _NAME_FIELDS)
        previous = aadhaar_of(old)
        corrected = bool(previous and aadhaar_of(new) and previous != aadhaar_of(new))
        if old_roll and new_roll and (old_roll != new_roll or renamed or corrected):
            changes.append({
                'old_roll': old_roll, 'new_roll': new_roll,
                'aadhaar': (
                    aadhaar_of(new)
                    if corrected and aadhaar_of(new) in _unique_aadhaars(new_students)
                    else next(iter({aadhaar_of(new), aadhaar_of(old)} & reliable), '')),
                'old_aadhaar': previous if corrected else '',
                'old_names': _names(old),
                'new_names': [str(new.get(f) or '').strip() for f in _NAME_FIELDS],
                'new_keys': _names(new),
            })
    return changes


def apply_changes(connection, changes, department, standard, division, year,
                  box=''):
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
            # A trade's roster only ever moves that trade's marks.
            scoped = [r for r in rows if division != VOCATIONAL
                      or r['marks_box'] in (box, '')]
            for row in scoped:
                key = name_key(row['name'])
                corrected = bool(change['old_aadhaar']) and (
                    row['student_aadhaar'] == change['old_aadhaar'])
                if row['student_aadhaar'] and not corrected:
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
                number = ((None if corrected else row['student_aadhaar'])
                          or change['aadhaar'] or None)
                if (roll, name, number) != (
                        row['roll_no'], row['name'], row['student_aadhaar']):
                    moves[row['id']] = (row, roll, name, number)

        _drop_collisions(rows, extra, moves)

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
                              standard, division, record.academic_year,
                              record.teacher_username)


REPAIR_CUTOFF = '2026-12-26'


def plan_repair(rows, extra, students):
    """Moves for marks left on an old roll. Only exact, unambiguous full names."""
    students = [s for s in students if isinstance(s, dict)]
    reliable = _unique_aadhaars(students)
    by_name, roll_owners = {}, {}
    for student in students:
        roll = _norm_roll(_roll(student))
        for key in _names(student):
            by_name.setdefault(key, []).append(student)
            roll_owners.setdefault(roll, []).append(_names(student))

    moves = {}
    for row in rows:
        found = by_name.get(name_key(row['name']), [])
        rolls = {_norm_roll(_roll(s)) for s in found}
        numbers = {aadhaar_of(s) for s in found} - {''}
        if len(rolls) != 1 or '' in rolls or len(numbers) > 1:
            continue
        roll = next(iter(rolls))
        # The destination roll must belong to this one student only.
        if any(not (names & _names(found[0])) for names in roll_owners[roll]):
            continue
        if _norm_roll(row['roll_no']) == roll or row.get('previous_roll_no'):
            continue
        number = next(iter(numbers), '')
        if row['student_aadhaar'] and row['student_aadhaar'] != number:
            continue
        number = row['student_aadhaar'] or (number if number in reliable else None)
        moves[row['id']] = (row, _roll(found[0]), row['name'], number)
    _drop_collisions(rows, extra, moves)
    return moves


def _drop_collisions(rows, extra, moves):
    """Never move onto a row that is staying where it is."""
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
            return
        for row_id in blocked:
            del moves[row_id]


def _class_parts(class_name):
    standard, _, division = str(class_name or '').strip().partition(' ')
    division = division.strip() or 'A'
    if division.replace(' ', '_').upper() == 'HSC_VOCATIONAL':
        division = 'HSC_VOCATIONAL'
    return standard or '5th', division


def repair_orphaned_marks(connection, year, class_parts=_class_parts):
    """One-time, reversible: move marks to the student's current roll.

    Changes only roll_no/student_aadhaar, keeps the old roll in
    previous_roll_no, and never touches marks saved after the cutoff.
    HSC Vocational is excluded because its trades share roll numbers.
    """
    classes = {}
    for department, class_name, data in connection.execute(text(
            'SELECT department, class_name, student_json_data FROM student_data '
            'WHERE academic_year=:year AND is_active'), {'year': year}):
        standard, division = class_parts(class_name)
        if division == 'HSC_VOCATIONAL':
            continue
        try:
            classes.setdefault((department, standard, division), []).extend(
                json.loads(data or '[]'))
        except ValueError:
            continue
    totals = {}
    for (department, standard, division), students in classes.items():
        for table, extra in MARKS_TABLES.items():
            rows = [dict(row._mapping) for row in connection.execute(text(
                f"SELECT id, roll_no, name, student_aadhaar, previous_roll_no, "
                f"{', '.join(extra)} FROM {table} WHERE department=:department "
                "AND standard=:standard AND division=:division "
                "AND academic_year=:year AND saved_at < :cutoff"),
                {'department': department, 'standard': standard,
                 'division': division, 'year': year, 'cutoff': REPAIR_CUTOFF})]
            # Newer rows still occupy their slots, so include them as fixed.
            newer = [dict(row._mapping) for row in connection.execute(text(
                f"SELECT id, roll_no, {', '.join(extra)} FROM {table} WHERE "
                "department=:department AND standard=:standard "
                "AND division=:division AND academic_year=:year "
                "AND saved_at >= :cutoff"),
                {'department': department, 'standard': standard,
                 'division': division, 'year': year, 'cutoff': REPAIR_CUTOFF})]
            moves = plan_repair(rows, extra, students)
            _drop_collisions(rows + newer, extra, moves)
            if not moves:
                continue
            for row_id, (row, _new, _name, _number) in moves.items():
                connection.execute(text(
                    f"UPDATE {table} SET previous_roll_no=:old, roll_no=:temp "
                    "WHERE id=:id"),
                    {'old': row['roll_no'], 'temp': f'~mv{row_id}', 'id': row_id})
            for row_id, (_row, roll, _name, number) in moves.items():
                connection.execute(text(
                    f"UPDATE {table} SET roll_no=:roll, student_aadhaar=:number "
                    "WHERE id=:id"),
                    {'roll': roll, 'number': number, 'id': row_id})
            totals[(department, standard, division, table)] = len(moves)
    return totals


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
            if row.marks_box is None:
                row.marks_box = current_marks_box(row.division)
            box = row.marks_box
            key = (row.department or 'SCSHS', row.standard, row.division, year, box)
            if key not in rosters:
                students = []
                with session.no_autoflush:
                    records = session.query(student_data_model).filter(
                        student_data_model.department == key[0],
                        student_data_model.academic_year == year,
                        student_data_model.is_active == True).all()
                for record in records:
                    if (class_parts(record.class_name) == (row.standard, row.division)
                            and (not box or record.teacher_username == box)):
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


# ── FeeDesk sync protection ────────────────────────────────────────────
SYNC_KEEPS_EXISTING = ('roll_no', 'marathi_name', 'english_name')


def saved_work_checker(connection, year, class_parts=_class_parts):
    """has_work(student, department, class_name): marks or teacher edits exist."""
    cache = {}

    def has_work(student, department, class_name):
        if student.get('teacher_locked'):
            return True
        standard, division = class_parts(class_name)
        key = (department, standard, division)
        if key not in cache:
            rows = []
            for table in MARKS_TABLES:
                rows += connection.execute(text(
                    f"SELECT roll_no, name, student_aadhaar FROM {table} "
                    "WHERE department=:d AND standard=:s AND division=:v "
                    "AND academic_year=:y"),
                    {'d': department, 's': standard, 'v': division, 'y': year})
            cache[key] = [tuple(row) for row in rows]
        number, names = aadhaar_of(student), _names(student)
        return any(
            (number and saved == number)
            or name_key(name) in names
            for _roll_no, name, saved in cache[key])

    return has_work


def covered_by(student, others):
    """True when another entry holds the same roll and name (a real duplicate)."""
    return any(
        other is not student
        and _norm_roll(_roll(other)) == _norm_roll(_roll(student))
        and _names(other) & _names(student)
        for other in others)


def give_new_students_free_rolls(students, first_new):
    """A newly synced student must not reuse an existing student's roll."""
    used = {_norm_roll(_roll(s)) for s in students[:first_new]}
    numbers = [int(_norm_roll(_roll(s))) for s in students
               if _norm_roll(_roll(s)).isdigit()]
    highest = max(numbers, default=0)
    for student in students[first_new:]:
        roll = _norm_roll(_roll(student))
        if roll and roll in used:
            highest += 1
            student['roll_no'] = str(highest)
            roll = str(highest)
        used.add(roll)


# ── HSC Vocational: each trade (teacher login) has its own marks box ──────
VOCATIONAL = 'HSC_VOCATIONAL'
BOXES_SINCE_YEAR = '2026-27'  # older years were never separated


def current_marks_box(division=VOCATIONAL):
    """The logged-in trade teacher's box, or '' for everyone else."""
    from flask import has_request_context, session
    if division != VOCATIONAL or not has_request_context():
        return ''
    class_name = str(session.get('teacher_class') or '').upper()
    username = str(session.get('teacher_username') or '').strip()
    if 'VOCATIONAL' not in class_name or username == '2554':
        return ''
    return username


def register_vocational_marks_scope(session_class, marks_models):
    """A trade teacher reads, updates and deletes only that trade's marks."""
    from sqlalchemy import event, or_
    from sqlalchemy.orm import with_loader_criteria

    @event.listens_for(session_class, 'do_orm_execute')
    def _scope(state):
        if state.is_column_load or state.is_relationship_load:
            return
        if not (state.is_select or state.is_update or state.is_delete):
            return
        box = current_marks_box()
        if not box:
            return
        state.statement = state.statement.options(*[
            with_loader_criteria(model, or_(
                model.division != VOCATIONAL,
                model.marks_box == box,
                # Not yet assigned: stays visible so nothing seems to vanish.
                model.marks_box == '',
                model.academic_year < BOXES_SINCE_YEAR), include_aliases=True)
            for model in marks_models])


def assign_vocational_boxes(connection, year, department='SCSHS'):
    """Put unboxed marks in their trade's box when exactly one trade fits.

    Only marks_box changes. A box whose teacher login no longer exists is
    re-assigned the same way. Uncertain rows are left exactly as they are.
    """
    active = {row[0] for row in connection.execute(text(
        'SELECT username FROM teacher_logins WHERE is_active AND department=:d'),
        {'d': department})}
    rosters = {}
    for class_name, username, data in connection.execute(text(
            'SELECT class_name, teacher_username, student_json_data FROM student_data '
            'WHERE department=:d AND academic_year=:y AND is_active'),
            {'d': department, 'y': year}):
        standard, division = _class_parts(class_name)
        if division == VOCATIONAL and username in active:
            rosters.setdefault((standard, username), []).extend(
                json.loads(data or '[]'))
    assigned = 0
    for table, extra in MARKS_TABLES.items():
        rows = [dict(row._mapping) for row in connection.execute(text(
            f"SELECT id, roll_no, name, student_aadhaar, standard, "
            f"{', '.join(extra)} FROM {table} WHERE department=:d "
            "AND division=:v AND academic_year=:y"),
            {'d': department, 'v': VOCATIONAL, 'y': year})]
        taken = {(r['standard'], r['roll_no'], r['marks_box'])
                 + tuple(r[c] for c in extra[:-1]) for r in rows}
        for row in rows:
            if row['marks_box'] in active:
                continue
            owners = {
                username for (standard, username), students in rosters.items()
                if standard == row['standard'] and any(
                    (row['student_aadhaar']
                     and aadhaar_of(s) == row['student_aadhaar'])
                    or name_key(row['name']) in _names(s)
                    for s in students if isinstance(s, dict))}
            if len(owners) != 1:
                continue
            box = next(iter(owners))
            slot = (row['standard'], row['roll_no'], box) + tuple(
                row[c] for c in extra[:-1])
            if slot in taken:
                continue
            taken.add(slot)
            connection.execute(
                text(f'UPDATE {table} SET marks_box=:box WHERE id=:id'),
                {'box': box, 'id': row['id']})
            assigned += 1
    return assigned


def register_box_follows_username(session_class, teacher_model):
    """Renaming a teacher login keeps that trade's marks with the teacher."""
    from sqlalchemy import event, inspect

    @event.listens_for(session_class, 'before_flush')
    def _rename(session, _context, _instances):
        for teacher in list(session.dirty):
            if not isinstance(teacher, teacher_model):
                continue
            if not inspect(teacher).attrs.username.history.has_changes():
                continue
            connection = session.connection()
            old = connection.execute(text(
                'SELECT username FROM teacher_logins WHERE id=:id'),
                {'id': teacher.id}).scalar()
            if old and old != teacher.username:
                for table in MARKS_TABLES:
                    connection.execute(text(
                        f'UPDATE {table} SET marks_box=:new WHERE marks_box=:old'),
                        {'new': teacher.username, 'old': old})
