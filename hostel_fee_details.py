"""Read-only matcher for FeeDesk fee rows shown on the SANTHA hostel page."""

import re
from decimal import Decimal, InvalidOperation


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


def _snapshot_amount(value):
    if value is None or str(value).strip() == "":
        return None
    try:
        amount = Decimal(str(value).replace(",", "").strip())
    except InvalidOperation:
        return None
    if not amount.is_finite() or amount < 0:
        return None
    return amount


def _summary_matches_snapshot(summary, resident):
    paid = _snapshot_amount(resident.get("fee_paid"))
    remaining = _snapshot_amount(resident.get("fee_remaining"))
    if paid is None or remaining is None:
        return False
    try:
        summary_paid = Decimal(str(summary.get("paid")))
        summary_remaining = Decimal(str(summary.get("remaining")))
    except (InvalidOperation, TypeError, ValueError):
        return False
    return (
        summary_paid.is_finite()
        and summary_remaining.is_finite()
        and abs(summary_paid - paid) <= Decimal("0.01")
        and abs(summary_remaining - remaining) <= Decimal("0.01")
    )


def _same_source_identity(rows):
    identities = set()
    for student in rows:
        identities.add((
            tuple(sorted(_student_names(student))),
            _key(student.get("gr_no")),
            _class_key(student.get("standard") or student.get("student_class")),
            _key(student.get("division")),
            _key(student.get("mobile")),
        ))
    return len(identities) == 1


def _hostel_snapshot_summary(resident):
    paid = _snapshot_amount(resident.get("fee_paid"))
    remaining = _snapshot_amount(resident.get("fee_remaining"))
    if paid is None or remaining is None:
        return None
    total = paid + remaining
    return {
        "regular_total": None,
        "regular_remaining": None,
        "regular_paid": None,
        "skill_total": None,
        "skill_remaining": None,
        "skill_paid": None,
        "total_fee": float(total),
        "total": float(total),
        "paid": float(paid),
        "remaining": float(remaining),
        "receipt_numbers": [],
        "fee_items": {},
        "fee_items_available": False,
        "is_fully_paid": total > 0 and remaining <= 0,
        "breakdown_available": False,
    }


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
        selected_summary = None
        summary_cache = {}

        def get_summary(student):
            key = id(student)
            if key not in summary_cache:
                try:
                    summary_cache[key] = summarize(student)
                except (TypeError, ValueError, ArithmeticError):
                    summary_cache[key] = None
            return summary_cache[key]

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
                compatible_gr_matches = [
                    student for student in gr_matches if compatible(student)
                ]
                if len(compatible_gr_matches) == 1:
                    matches = compatible_gr_matches
                elif (compatible_gr_matches
                      and _same_source_identity(compatible_gr_matches)):
                    # Some FeeDesk versions repeat the same student's row:
                    # one duplicate carries the complete itemized breakdown,
                    # while another contains only a partial/legacy snapshot.
                    # Use the detailed row only when its totals reconcile with
                    # the independent hostel snapshot.
                    reconciled = []
                    for student in compatible_gr_matches:
                        candidate_summary = get_summary(student)
                        if (candidate_summary
                                and candidate_summary.get("fee_items_available")
                                and candidate_summary.get("breakdown_available")
                                and _summary_matches_snapshot(candidate_summary, resident)):
                            reconciled.append((student, candidate_summary))
                    if len(reconciled) == 1:
                        matches = [reconciled[0][0]]
                        selected_summary = reconciled[0][1]
                    # If no unique, reconciled detail row exists, leave the
                    # itemized fee unmatched rather than guessing.
                else:
                    matches = compatible_gr_matches
        if not matches and name:
            matches = [
                student
                for _, student in same_dept
                if name in _student_names(student)
                and compatible(student, require_mobile=bool(mobile))
            ]
        if len(matches) == 1:
            summary = selected_summary or get_summary(matches[0])
        else:
            summary = None

        details_available = summary is not None
        summary_source = "class_fee" if details_available else None
        if summary is None:
            summary = _hostel_snapshot_summary(resident)
            if summary is not None:
                summary_source = "hostel_snapshot"

        result.append({
            **resident,
            "fee_summary": summary,
            "fee_details_available": details_available,
            "fee_summary_source": summary_source,
        })
    return result
