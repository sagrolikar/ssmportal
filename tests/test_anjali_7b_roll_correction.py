import json
import unittest

from sqlalchemy import create_engine, text

from anjali_7b_roll_correction import apply_roll_correction, name_hash


class RollCorrectionTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        with self.engine.begin() as conn:
            conn.execute(text(
                "CREATE TABLE student_data (teacher_username, class_name, "
                "department, academic_year, student_json_data)"))
            for table in ("akarik_sankalit_marks", "ghatak_marks"):
                conn.execute(text(
                    f"CREATE TABLE {table} (id INTEGER PRIMARY KEY, roll_no, name, "
                    "standard, division, department, academic_year, mark)"))
            conn.execute(text(
                "INSERT INTO student_data VALUES ('anjali7b','7th B','SCSHS','2026-27',:j)"
            ), {"j": json.dumps([{"roll_no": "34", "name": "Test Pupil One"},
                                 {"roll_no": "35", "name": "Test Pupil Two"}])})
        self.moves = (
            ("238", "34", name_hash("One Test Pupil"), name_hash("Test Pupil One")),
            ("091", "35", name_hash("Test Pupil Two"), name_hash("Test Pupil Two")),
        )

    def add(self, table, roll, name, mark, year="2026-27", division="B"):
        with self.engine.begin() as conn:
            conn.execute(text(
                f"INSERT INTO {table} (roll_no,name,standard,division,department,"
                "academic_year,mark) VALUES (:r,:n,'7th',:d,'SCSHS',:y,:m)"
            ), {"r": roll, "n": name, "d": division, "y": year, "m": mark})

    def rows(self, table):
        with self.engine.connect() as conn:
            return [tuple(r) for r in conn.execute(text(
                f"SELECT roll_no, mark FROM {table} ORDER BY id"))]

    def test_moves_only_scope_and_is_repeatable(self):
        self.add("akarik_sankalit_marks", "238", "One Test Pupil", 70)
        self.add("ghatak_marks", "238", "One Test Pupil", 18)
        self.add("akarik_sankalit_marks", "238", "One Test Pupil", 50, year="2025-26")
        self.add("akarik_sankalit_marks", "238", "One Test Pupil", 60, division="A")
        self.assertEqual(apply_roll_correction(self.engine, self.moves), (["238"], []))
        self.assertEqual(self.rows("akarik_sankalit_marks"),
                         [("34", 70), ("238", 50), ("238", 60)])
        self.assertEqual(self.rows("ghatak_marks"), [("34", 18)])
        self.assertEqual(apply_roll_correction(self.engine, self.moves), ([], []))

    def test_skips_wrong_name_or_occupied_roll(self):
        self.add("akarik_sankalit_marks", "238", "Somebody Else", 70)
        self.add("akarik_sankalit_marks", "091", "Test Pupil Two", 80)
        self.add("ghatak_marks", "35", "Test Pupil Two", 19)
        self.assertEqual(apply_roll_correction(self.engine, self.moves),
                         ([], ["238", "091"]))
        self.assertEqual(self.rows("akarik_sankalit_marks"),
                         [("238", 70), ("091", 80)])


if __name__ == "__main__":
    unittest.main()
