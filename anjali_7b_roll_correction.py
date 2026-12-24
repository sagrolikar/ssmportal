"""One-time, user-approved roll-number correction for SCSHS 7th B (2026-27).

Marks of 22 students were saved under roll numbers that the class roster no
longer uses (now 34-55), so reports showed them as blank. Only roll_no is
changed; marks, grades, names and timestamps stay as saved. Safe to run on
every start: once moved there is nothing left to match.
"""
import hashlib
import json

from sqlalchemy import text

# (old roll, new roll, hash of name on the marks, hash of name on the roster)
MOVES = (
    ("1009", "49", "dc1db07291c8e34911f49b0c", "dc1db07291c8e34911f49b0c"),
    ("1210", "42", "b18f8dd4d916ab035fa1f85f", "b18f8dd4d916ab035fa1f85f"),
    ("494", "36", "e0676eca0e83817d8ab909bb", "e0676eca0e83817d8ab909bb"),
    ("1034", "51", "4bf4ce1f986e2f36106457a9", "4bf4ce1f986e2f36106457a9"),
    ("562", "37", "0fe0c60b52759aac861c4686", "0fe0c60b52759aac861c4686"),
    ("673", "54", "623a07ca1a5c9e1d8b59126a", "623a07ca1a5c9e1d8b59126a"),
    ("566", "44", "d077f37c7c86bc97e0b712cb", "d077f37c7c86bc97e0b712cb"),
    ("204", "53", "f82eec462fba41487dbcf123", "f82eec462fba41487dbcf123"),
    ("1008", "38", "1f0c57be3cebafe37f160e03", "1f0c57be3cebafe37f160e03"),
    ("657", "48", "4f6931cd8c7bbbb935fada8e", "4f6931cd8c7bbbb935fada8e"),
    ("091", "55", "11e2fda5a48d3195c44f616a", "11e2fda5a48d3195c44f616a"),
    ("987", "50", "2484c51e249fdb44fa895e6d", "2484c51e249fdb44fa895e6d"),
    ("238", "34", "3659d487231fb6e7449391ad", "3659d487231fb6e7449391ad"),
    ("1044", "39", "de4f63d1597260fc5ef72f03", "de4f63d1597260fc5ef72f03"),
    ("347", "43", "a02a872bac485bd46fc91eaa", "a02a872bac485bd46fc91eaa"),
    ("865", "47", "ce54e2e4fe9f161b0968db6e", "349b498c01982bddaddfc529"),
    ("1065", "41", "8693d3d31b14ecc3a41eb038", "8693d3d31b14ecc3a41eb038"),
    ("096", "45", "83fea12c657c8983c85a7c2a", "83fea12c657c8983c85a7c2a"),
    ("1071", "52", "d59b62993bcdbe01d83635ed", "d59b62993bcdbe01d83635ed"),
    ("1261", "35", "f1b23d7ed34ab36d7091f755", "f1b23d7ed34ab36d7091f755"),
    ("686", "40", "4a703a80c954632eb2141820", "07657fe8662ac016dd26e498"),
    ("633", "46", "36ed255b2fc6306e6d70822d", "07fd18cbb0b83c6d7df133d9"),
)

MARK_TABLES = ("akarik_sankalit_marks", "ghatak_marks")
_SCOPE = ("standard = '7th' AND division = 'B' AND department = 'SCSHS' "
          "AND academic_year = '2026-27'")


def name_hash(name):
    """Word-order independent fingerprint, so student names stay out of code."""
    words = str(name or "").lower().replace(".", " ").replace(",", " ").split()
    return hashlib.sha256(" ".join(sorted(words)).encode("utf-8")).hexdigest()[:24]


def apply_roll_correction(engine, moves=MOVES):
    """Move matching marks to the current roll. Returns (moved, skipped) rolls."""
    moved, skipped = [], []
    with engine.begin() as conn:
        roster_json = conn.execute(text(
            "SELECT student_json_data FROM student_data "
            "WHERE teacher_username = 'anjali7b' AND class_name = '7th B' "
            "AND department = 'SCSHS' AND academic_year = '2026-27'"
        )).scalar()
        if not roster_json:
            return moved, skipped
        roster = {}
        for student in json.loads(roster_json):
            roster.setdefault(str(student.get("roll_no")), []).append(student)

        for old, new, mark_hash, roster_hash in moves:
            found = {}
            for table in MARK_TABLES:
                found[table] = conn.execute(text(
                    f"SELECT id, name FROM {table} WHERE {_SCOPE} AND roll_no = :roll"
                ), {"roll": old}).fetchall()
            if not any(found.values()):
                continue

            entries = roster.get(new, [])
            safe = (
                old not in roster
                and len(entries) == 1
                and roster_hash in {
                    name_hash(entries[0].get(key))
                    for key in ("name", "marathi_name", "english_name")
                }
                and all(name_hash(row.name) == mark_hash
                        for rows in found.values() for row in rows)
                # Never merge into marks already saved under the new roll.
                and not any(conn.execute(text(
                    f"SELECT 1 FROM {table} WHERE {_SCOPE} AND roll_no = :roll LIMIT 1"
                ), {"roll": new}).first() for table in MARK_TABLES)
            )
            if not safe:
                skipped.append(old)
                continue

            for table, rows in found.items():
                for row in rows:
                    conn.execute(text(
                        f"UPDATE {table} SET roll_no = :new WHERE id = :id AND roll_no = :old"
                    ), {"new": new, "old": old, "id": row.id})
            moved.append(old)
    return moved, skipped
