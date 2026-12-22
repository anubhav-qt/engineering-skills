"""Tests for skills/evals/scripts/compare_evals.py and check_judge.py.

Run from the repo root: python3 -m unittest discover tests
"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evals_app import load, make_project, result_case, results, run_main, write_json

compare_evals = load("compare_evals")
check_judge = load("check_judge")

PASS = result_case(3)
FAIL = result_case(0, reason="total is off by 2")


class CompareTest(unittest.TestCase):
    def compare(self, base, new, *flags, partial=False):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        write_json(root / "base.json", results(base))
        write_json(root / "new.json", results(new, partial=partial))
        return run_main(compare_evals, [str(root / "base.json"), str(root / "new.json"), *flags])

    def test_same_results_are_ok(self):
        code, text = self.compare({"a": PASS, "b": FAIL}, {"a": PASS, "b": FAIL})
        self.assertEqual(code, 0, text)
        self.assertIn("ok to merge", text)

    def test_a_broken_case_blocks_even_when_the_score_holds(self):
        code, text = self.compare({"a": PASS, "b": FAIL}, {"a": FAIL, "b": PASS})
        self.assertEqual(code, 1)
        self.assertIn("BROKE    a: total is off by 2", text)
        self.assertIn("fixed    b", text)
        self.assertIn("50.0% -> 50.0%", text)

    def test_removing_a_passing_case_blocks(self):
        code, text = self.compare({"a": PASS, "b": PASS}, {"a": PASS})
        self.assertEqual(code, 1)
        self.assertIn("REMOVED  b", text)

    def test_removing_a_failing_case_is_fine(self):
        self.assertEqual(self.compare({"a": PASS, "b": FAIL}, {"a": PASS})[0], 0)

    def test_a_new_failing_case_does_not_block(self):
        code, text = self.compare({"a": PASS}, {"a": PASS, "b": FAIL})
        self.assertEqual(code, 0, text)
        self.assertIn("new      b: fails", text)

    def test_shaky_is_said_but_does_not_block(self):
        code, text = self.compare({"a": PASS}, {"a": result_case(2)})
        self.assertEqual(code, 0)
        self.assertIn("shaky    a: now 2 of 3", text)

    def test_as_shaky_as_before_is_not_news(self):
        self.assertNotIn("shaky", self.compare({"a": result_case(2)}, {"a": result_case(2)})[1])

    def test_an_unfinished_main_run_cannot_be_judged(self):
        self.assertEqual(self.compare({"a": result_case(0, graded=0, errors=3)}, {"a": FAIL})[0], 2)

    def test_cases_that_did_not_run_cannot_be_judged(self):
        self.assertEqual(self.compare({"a": PASS}, {"a": result_case(3, errors=1)})[0], 2)
        self.assertEqual(self.compare({"a": PASS}, {"a": result_case(3, skipped=1)})[0], 2)

    def test_a_partial_run_needs_the_flag(self):
        base = {"a": PASS, "b": PASS}
        self.assertEqual(self.compare(base, {"a": PASS}, partial=True)[0], 2)
        self.assertEqual(self.compare(base, {"a": PASS}, "--shared-only", partial=True)[0], 0)
        self.assertEqual(self.compare(base, {"a": FAIL}, "--shared-only", partial=True)[0], 1)

    def test_unreadable_files(self):
        self.assertEqual(run_main(compare_evals, ["/nowhere/a.json", "/nowhere/b.json"])[0], 2)


class CheckJudgeTest(unittest.TestCase):
    def check(self, labels, judge="", *flags, **config):
        # This judge says yes to every answer that is "good".
        body = 'print("yes" if question["output"] == "good" else "no")'
        root = make_project(self, [], body, **config)
        if not judge:
            judge = f'"{sys.executable}" model.py'
        settings = {"command": "echo", "paid": False, "judge": judge}
        settings.update(config)
        write_json(root / "evals" / "evals.json", settings)
        write_json(root / "evals" / "judge_labels.json", labels)
        return run_main(check_judge, [str(root / "evals"), *flags])

    def labels(self, good=10, bad=10, wrong=0):
        found = []
        for number in range(good + bad):
            output = "good"
            label = "yes"
            if number >= good:
                output = "bad"
                label = "no"
            if number >= good + bad - wrong:
                output = "good"
            found.append({"question": "ok?", "input": number, "output": output, "label": label})
        return found

    def test_a_judge_that_agrees_is_trusted(self):
        code, text = self.check(self.labels())
        self.assertEqual(code, 0, text)
        self.assertIn("agrees on 20 of 20", text)

    def test_the_edge_of_enough(self):
        self.assertEqual(self.check(self.labels(wrong=2))[0], 0)
        code, text = self.check(self.labels(wrong=3))
        self.assertEqual(code, 1)
        self.assertIn("let 3 bad answers through", text)

    def test_too_few_or_one_sided_labels(self):
        self.assertIn("at least 20", self.check(self.labels(10, 9))[1])
        self.assertIn("of each label", self.check(self.labels(16, 4))[1])

    def test_a_paid_judge_needs_a_yes(self):
        code, text = self.check(self.labels(), paid=True)
        self.assertEqual(code, 2)
        self.assertIn("20 paid judge calls", text)
        self.assertEqual(self.check(self.labels(), "", "--paid-ok", paid=True)[0], 0)

    def test_a_judge_that_fails_is_an_error(self):
        code, text = self.check(self.labels(), judge="exit 4")
        self.assertEqual(code, 2)
        self.assertIn("label 1", text)


if __name__ == "__main__":
    unittest.main()
