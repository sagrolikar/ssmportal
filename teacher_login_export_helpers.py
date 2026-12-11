"""Small, read-only helpers for teacher-login Excel export contacts."""

import re
import unicodedata


_HONORIFICS = {
    "श्री", "श्रीमती", "श्रीमान", "सौ", "कु", "कुमारी", "डॉ",
    "mr", "mrs", "ms", "dr",
}
_EMPTY_MOBILE_VALUES = {"n/a", "na", "none", "null", "-"}


def teacher_export_name_key(value):
    tokens = re.findall(
        r"[a-z0-9\u0900-\u097f]+",
        unicodedata.normalize("NFKC", str(value or "")).casefold(),
    )
    while tokens and tokens[0] in _HONORIFICS:
        tokens.pop(0)
    return " ".join(tokens)


def build_hr_mobile_index(employee_rows):
    """Index active, approved HR contacts by normalized name.

    `employee_rows` must already be restricted to the current department.
    A list is retained for each name so duplicate identities stay ambiguous.
    """
    contacts_by_name = {}
    for name, contact, is_active, employment_status, approval_status in employee_rows:
        if is_active is not None and not bool(is_active):
            continue
        if (approval_status or "approved").strip().lower() != "approved":
            continue
        if (employment_status or "active").strip().lower() not in ("active", ""):
            continue

        key = teacher_export_name_key(name)
        if not key:
            continue

        mobile = str(contact or "").strip()
        if mobile.casefold() in _EMPTY_MOBILE_VALUES:
            mobile = ""
        contacts_by_name.setdefault(key, []).append(mobile)

    return contacts_by_name


def resolve_teacher_export_mobile(login_mobile, teacher_name, hr_mobile_index):
    """Prefer the teacher-login number; fall back only to a unique HR match."""
    mobile = str(login_mobile or "").strip()
    if mobile.casefold() not in _EMPTY_MOBILE_VALUES and mobile:
        return mobile

    candidates = hr_mobile_index.get(teacher_export_name_key(teacher_name), [])
    if len(candidates) == 1 and candidates[0]:
        return candidates[0]
    return "N/A"
