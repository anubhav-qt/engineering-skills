"""Tests for skills/evals/scripts/graders.py.

Run from the repo root: python3 -m unittest discover tests
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evals_app import load

graders = load("graders")


def grade(answer, **grader):
    return graders.grade(grader, answer)


class PickTest(unittest.TestCase):
    def test_paths_walk_objects_and_lists(self):
        answer = {"rows": [{"name": "bolt"}, {"name": "nut"}]}
        self.assertEqual(graders.pick(answer, "rows.1.name"), "nut")
        self.assertEqual(graders.pick(answer, None), answer)

    def test_a_missing_path_fails_with_its_name(self):
        for path in ("total", "rows.0", "rows.5", "rows.name"):
            reason = grade({"rows": []}, type="equals", path=path, value=1)
            self.assertIn(path, reason)

    def test_a_missing_path_passes_not_contains(self):
        self.assertIsNone(grade({}, type="not_contains", path="notes", value="x"))


class ExactTest(unittest.TestCase):
    def test_equals(self):
        self.assertIsNone(grade({"n": 2}, type="equals", path="n", value=2.0))
        self.assertIsNotNone(grade({"n": 3}, type="equals", path="n", value=2))

    def test_near_forgives_how_computers_add(self):
        self.assertIsNone(grade(0.1 + 0.2, type="near", value=0.3, within=0))

    def test_true_is_not_one(self):
        self.assertIsNotNone(grade(True, type="equals", value=1))
        self.assertIsNotNone(grade(1, type="one_of", values=[True]))

    def test_one_of(self):
        self.assertIsNone(grade("b", type="one_of", values=["a", "b"]))
        self.assertIsNotNone(grade("c", type="one_of", values=["a", "b"]))

    def test_contains_ignores_case_in_text(self):
        self.assertIsNone(grade("Paid in FULL", type="contains", value="full"))
        self.assertIsNotNone(grade("Paid", type="contains", value="full"))

    def test_contains_in_a_list_needs_a_whole_item(self):
        self.assertIsNone(grade(["bolt", "nut"], type="contains", value="nut"))
        self.assertIsNotNone(grade(["bolts"], type="contains", value="bolt"))

    def test_not_contains(self):
        self.assertIsNone(grade("all good", type="not_contains", value="sorry"))
        self.assertIsNotNone(grade("Sorry!", type="not_contains", value="sorry"))

    def test_regex(self):
        self.assertIsNone(grade("INV-042", type="regex", value=r"^INV-\d+$"))
        self.assertIsNotNone(grade("INV", type="regex", value=r"^INV-\d+$"))

    def test_count_and_keys(self):
        self.assertIsNone(grade([1, 2], type="count", value=2))
        self.assertIsNotNone(grade([1, 2, 3], type="count", value=2))
        self.assertIsNotNone(grade("ab", type="count", value=2))
        self.assertIsNone(grade({"a": 1, "b": 2}, type="has_keys", value=["a"]))
        self.assertIn("c", grade({"a": 1}, type="has_keys", value=["a", "c"]))


class NearTest(unittest.TestCase):
    def test_edge_of_the_range(self):
        self.assertIsNone(grade(10.5, type="near", value=10, within=0.5))
        self.assertIsNotNone(grade(10.51, type="near", value=10, within=0.5))
        self.assertIsNone(grade(9.5, type="near", value=10, within=0.5))

    def test_percent(self):
        self.assertIsNone(grade(-98, type="near", value=-100, within_percent=2))
        self.assertIsNotNone(grade(-97, type="near", value=-100, within_percent=2))

    def test_text_and_true_are_not_numbers(self):
        self.assertIsNotNone(grade("10", type="near", value=10, within=1))
        self.assertIsNotNone(grade(True, type="near", value=1, within=1))


class TableTest(unittest.TestCase):
    WANTED = [["bolt", 4], ["nut", 8]]

    def test_share_of_cells(self):
        got = [["Bolt ", 4], ["nut", 9]]
        self.assertIsNone(grade(got, type="table", value=self.WANTED, min_match=0.75))
        self.assertIn("3 of 4", grade(got, type="table", value=self.WANTED, min_match=0.8))

    def test_numbers_may_be_close(self):
        got = [["bolt", 4.01], ["nut", 8]]
        self.assertIsNone(grade(got, type="table", value=self.WANTED, min_match=1, within=0.05))
        self.assertIsNotNone(grade(got, type="table", value=self.WANTED, min_match=1))

    def test_extra_and_missing_rows_count_as_wrong(self):
        extra = self.WANTED + [["washer", 1]]
        self.assertIn("4 of 6", grade(extra, type="table", value=self.WANTED, min_match=1))
        self.assertIn("2 of 4", grade(self.WANTED[:1], type="table", value=self.WANTED, min_match=1))

    def test_not_a_table(self):
        self.assertIsNotNone(grade("bolt", type="table", value=self.WANTED, min_match=0.1))


class WrongGraderTest(unittest.TestCase):
    def test_a_badly_written_grader_is_an_error_not_a_fail(self):
        for grader in (
            {"type": "equal", "value": 1},
            {"type": "equals"},
            {"type": "near", "value": 1},
            {"type": "regex", "value": "("},
        ):
            with self.assertRaises(graders.GraderError):
                graders.grade(grader, 1)


if __name__ == "__main__":
    unittest.main()
