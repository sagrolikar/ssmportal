"""Read-only student name presentation across historical source conventions."""


def surname_first_student_name(student, field=None):
    """Return surname/given/father without rewriting any saved name.

    Parent fields corroborate legacy surname-first or father-first sources.
    Without that evidence, retain the existing first/given/family convention.
    """
    if field:
        raw = student.get(field) or ''
    else:
        field = next((key for key in (
            'english_name', 'marathi_name', 'name', 'student_name', 'display_name')
            if student.get(key)), None)
        if not field:
            return str(student.get('_report_name') or '').strip()
        raw = student[field]
    parts = str(raw).strip().split()
    if len(parts) < 2:
        return ' '.join(parts)
    is_marathi = field == 'marathi_name' or any(
        '\u0900' <= char <= '\u097f' for char in str(raw))
    parent_field = ('father_name_marathi' if is_marathi
                    else 'father_name_english')
    father = str(student.get(parent_field) or student.get('father_name') or '')
    father = father.casefold().split()
    folded = [part.casefold() for part in parts]
    if father:
        if len(parts) >= 3:
            # Parent stored surname/father/grandfather.
            if (father[0] == folded[0] and folded[-1] in father[1:]):
                return ' '.join(parts)
            # Parent stored father/surname (optionally grandfather).
            if (father[0] == folded[-1] and folded[0] in father[1:]):
                return ' '.join(parts)
            # Legacy double-rotated source: father/surname/given.
            if (len(parts) == 3 and father[0] == folded[1]
                    and folded[0] in father[1:]):
                return ' '.join(parts[1:] + parts[:1])
            if (len(father) == 1 and father[0] == folded[-1]
                    and father[0] != folded[-2]):
                return ' '.join(parts)
        elif len(father) > 1 and father[0] == folded[0]:
            return ' '.join(parts)
    return ' '.join(parts[-1:] + parts[:-1])
