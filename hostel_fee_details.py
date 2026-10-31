"""Read-only matcher for FeeDesk fee rows shown on the SANTHA hostel page."""

import re


def _key(value):
    return " ".join(str(value or "").split()).casefold()


def _class_key(value):
    match = re.search(r"\d+", str(value or ""))
    return match.group(0) if match else _key(value)


def _student_names(student):
    """All source-name aliases; hostel and class rosters may prefer different scripts."""
    return {
        _key(student.get(field))
        for field in ("name", "marathi_name", "english_name")
        if _key(student.get(field))
    }


def _class_matches(resident, candidate):
    resident_class = _class_key(resident.get("student_class"))
    candidate_class = _class_key(
        candidate.get("standard") or candidate.get("student_class")
    )
    if resident_class and candidate_class and resident_class != candidate_class:
        return False
    resident_division = _key(resident.get("division"))
    candidate_division = _key(candidate.get("division"))
    return not (
        resident_division
        and candidate_division
        and resident_division != candidate_division
    )


def build_hostel_fee_details(residents, fee_rows, summarize):
    """Attach fee details only on an unambiguous, same-department identity match.

    GR number is preferred. If it is missing or ambiguous, exact name + class /
    division and matching mobile (when present) must identify a single row.
    Ambiguous or stale matches deliberately return fee_summary=None.
    """
    candidates = []
    for row in fee_rows:
        department = _key(row.get("department"))
        students = row.get("students")
        if not department or not isinstance(students, list):
            continue
        for student in students:
            if isinstance(student, dict) and student.get("source") == "feedesk":
                candidates.append((department, student))

    result = []
    for resident in residents:
        dept = _key(resident.get("department"))
        name = _key(resident.get("name"))
        gr_no = _key(resident.get("admission_number"))
        mobile = _key(resident.get("mobile"))
        same_dept = [(d, s) for d, s in candidates if d == dept]

        def compatible(student, require_mobile=False):
            source_names = _student_names(student)
            if name and source_names and name not in source_names:
                return False
            if not _class_matches(resident, student):
                return False
            source_mobile = _key(student.get("mobile"))
            if mobile and source_mobile and mobile != source_mobile:
                return False
            if require_mobile and (not mobile or mobile != source_mobile):
                return False
            return True

        matches = []
        if gr_no:
            gr_matches = [
                student
                for _, student in same_dept
                if _key(student.get("gr_no")) == gr_no
            ]
            if len(gr_matches) == 1:
                # A unique GR/admission number in this department and year is
                # authoritative; name spelling and class labels can differ
                # between FeeDesk's hostel and fee snapshots.
                matches = gr_matches
            elif len(gr_matches) > 1:
                # Reused GRs are not safe by themselves: require a unique
                # secondary identity match before attaching fees.
                matches = [student for student in gr_matches if compatible(student)]
        if not matches and name:
            matches = [
                student
                for _, student in same_dept
                if name in _student_names(student)
                and compatible(student, require_mobile=bool(mobile))
            ]
        if len(matches) == 1:
            try:
                summary = summarize(matches[0])
            except (TypeError, ValueError, ArithmeticError):
                summary = None
        else:
            summary = None

        result.append({
            **resident,
            "fee_summary": summary,
            "fee_details_available": summary is not None,
        })
    return result
