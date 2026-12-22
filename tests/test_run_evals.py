"""Tests for skills/evals/scripts/run_evals.py and eval_files.py.

Run from the repo root: python3 -m unittest discover tests
"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evals_app import calls_made, load, make_project, run_main, write_json

run_evals = load("run_evals")

SAY_FOUR = 'print(json.dumps({"output": 4, "cost_usd": 0.5}))'


def case(case_id="sum", value=4, **extra):
    found = {"id": case_id, "input": {"a": 2}, "graders": [{"type": "equals", "value": value}]}
    found.update(extra)
    return found


def run(root, *flags):
    out = root / "out.json"
    code, text = run_main(run_evals, [str(root / "evals"), "--out", str(out), *flags])
    results = None
    if out.exists():
        results = json.loads(out.read_text(encoding="utf-8"))
    return code, text, results


class RunTest(unittest.TestCase):
    def test_runs_each_case_three_times(self):
        root = make_project(self, [case(), case("other", value=5)], SAY_FOUR)
        code, text, results = run(root)
        self.assertEqual(code, 0, text)
        self.assertEqual(calls_made(root), 6)
        self.assertTrue(results["cases"]["sum"]["passed"])
        self.assertFalse(results["cases"]["other"]["passed"])
        self.assertEqual(results["score"], 0.5)
        self.assertEqual(results["cost_usd"], 3.0)
        self.assertIn("wanted 5, got 4", text)

    def test_most_runs_decide(self):
        body = 'print(4 if number != 2 else 9)'
        root = make_project(self, [case()], body)
        code, text, results = run(root, "--jobs", "1")
        self.assertEqual(results["cases"]["sum"]["passes"], 2)
        self.assertTrue(results["cases"]["sum"]["passed"])
        self.assertIn("shaky", text)

    def test_half_is_not_most(self):
        root = make_project(self, [case()], 'print(4 if number == 1 else 9)')
        results = run(root, "--jobs", "1", "--runs", "2")[2]
        self.assertFalse(results["cases"]["sum"]["passed"])

    def test_the_command_gets_the_input_and_plain_text_works(self):
        cases = [case(value="a is 2")]
        root = make_project(self, cases, 'print("a is", question["a"])')
        self.assertTrue(run(root)[2]["cases"]["sum"]["passed"])

    def test_a_crash_is_an_error_not_a_fail(self):
        root = make_project(self, [case()], 'print(4 if number == 1 else sys.exit("no network"))')
        code, text, results = run(root, "--jobs", "1")
        self.assertEqual(code, 1)
        self.assertEqual(results["cases"]["sum"]["errors"], 2)
        self.assertEqual(results["cases"]["sum"]["graded"], 1)
        self.assertIn("NOT RUN", text)
        self.assertIn("no network", text)

    def test_a_broken_command_stops_after_one_call(self):
        root = make_project(self, [case(), case("b")], 'sys.exit("bad key")')
        code, text, results = run(root)
        self.assertEqual(code, 2)
        self.assertEqual(calls_made(root), 1)
        self.assertIsNone(results)
        self.assertIn("bad key", text)

    def test_a_slow_answer_is_an_error(self):
        root = make_project(self, [case()], "import time; time.sleep(5)", timeout=0.3)
        self.assertIn("no answer in 0.3 seconds", run(root)[1])


class MoneyTest(unittest.TestCase):
    def test_a_paid_run_needs_a_cap(self):
        root = make_project(self, [case()], SAY_FOUR, paid=True)
        code, text, _ = run(root)
        self.assertEqual(code, 2)
        self.assertIn("--max-cost", text)
        self.assertEqual(calls_made(root), 0)

    def test_paid_is_the_default(self):
        root = make_project(self, [case()], SAY_FOUR)
        write_json(root / "evals" / "evals.json", {"command": "echo 4"})
        self.assertIn("costs money", run(root)[1])

    def test_the_cap_stops_new_runs(self):
        root = make_project(self, [case(), case("b")], SAY_FOUR, paid=True)
        code, text, results = run(root, "--max-cost", "1", "--jobs", "1")
        self.assertEqual(code, 1)
        self.assertEqual(calls_made(root), 2)
        self.assertEqual(results["cases"]["b"]["skipped"], 3)
        self.assertIn("cost cap", text)

    def test_a_paid_command_must_say_its_cost(self):
        root = make_project(self, [case()], "print(4)", paid=True)
        code, text, _ = run(root, "--max-cost", "1")
        self.assertEqual(code, 2)
        self.assertEqual(calls_made(root), 1)
        self.assertIn("cost_usd", text)

    def test_plan_makes_no_calls(self):
        root = make_project(self, [case(), case("b")], SAY_FOUR, paid=True)
        code, text, _ = run(root, "--plan")
        self.assertEqual(code, 0)
        self.assertIn("2 cases x 3 runs = 6 calls", text)
        self.assertIn("not known yet", text)
        self.assertEqual(calls_made(root), 0)

    def test_plan_uses_the_last_cost(self):
        root = make_project(self, [case(), case("b")], SAY_FOUR, paid=True)
        run(root, "--max-cost", "9", "--case", "sum")
        text = run(root, "--plan", str(root / "out.json"))[1]
        self.assertIn("about $3.00", text)


class RegradeTest(unittest.TestCase):
    def test_grades_saved_answers_with_no_calls(self):
        root = make_project(self, [case(value=5)], SAY_FOUR, paid=True)
        run(root, "--max-cost", "9")
        self.assertEqual(calls_made(root), 3)
        write_json(root / "evals" / "cases" / "cases.json", [case(value=4)])
        saved = root / "saved.json"
        (root / "out.json").rename(saved)
        code, text, results = run(root, "--regrade", str(saved))
        self.assertEqual(code, 0, text)
        self.assertEqual(calls_made(root), 3)
        self.assertTrue(results["cases"]["sum"]["passed"])

    def test_a_paid_judge_still_needs_a_cap(self):
        judged = case(graders=[{"type": "judge", "question": "Is it right?"}])
        root = make_project(self, [judged], SAY_FOUR, paid=True, judge="echo yes")
        run(root, "--max-cost", "9")
        code, text, _ = run(root, "--regrade", str(root / "out.json"))
        self.assertEqual(code, 2)
        self.assertIn("--max-cost", text)


class JudgeTest(unittest.TestCase):
    def judged(self, judge, value=4):
        graders = [{"type": "judge", "question": "Is it kind?"}, {"type": "equals", "value": value}]
        root = make_project(self, [case(graders=graders)], SAY_FOUR, judge=judge)
        return run(root, "--runs", "1")

    def test_yes_passes_and_no_or_unknown_fails(self):
        self.assertTrue(self.judged("echo Yes.")[2]["cases"]["sum"]["passed"])
        self.assertFalse(self.judged("echo no")[2]["cases"]["sum"]["passed"])
        code, text, results = self.judged("echo 'maybe so'")
        self.assertFalse(results["cases"]["sum"]["passed"])
        self.assertIn("unknown", text)

    def test_the_judge_is_not_asked_when_a_cheap_grader_failed(self):
        text = self.judged("echo asked; exit 1", value=5)[1]
        self.assertIn("wanted 5", text)
        self.assertNotIn("judge", text)

    def test_a_broken_judge_is_an_error(self):
        code, text, _ = self.judged("echo 'no key' >&2; exit 3")
        self.assertEqual(code, 2)
        self.assertIn("judge: exit 3: no key", text)


class CommandGraderTest(unittest.TestCase):
    def graded(self, command):
        root = make_project(self, [case(graders=[{"type": "command", "command": command}])], SAY_FOUR)
        return run(root, "--runs", "1")

    def test_exit_codes(self):
        self.assertTrue(self.graded("exit 0")[2]["cases"]["sum"]["passed"])
        code, text, results = self.graded("echo 'two rows off'; exit 1")
        self.assertFalse(results["cases"]["sum"]["passed"])
        self.assertIn("two rows off", text)
        self.assertEqual(self.graded("exit 7")[0], 2)

    def test_it_gets_the_case_and_the_answer(self):
        check = f'''"{sys.executable}" -c "import json,sys; d=json.load(sys.stdin); sys.exit(d['output'] + d['case']['input']['a'] != 6)"'''
        self.assertTrue(self.graded(check)[2]["cases"]["sum"]["passed"])


class ChoosingTest(unittest.TestCase):
    def test_by_id_and_by_tag_is_a_partial_run(self):
        cases = [case(), case("b", tags=["tricky"]), case("c")]
        root = make_project(self, cases, SAY_FOUR)
        results = run(root, "--case", "sum", "--tag", "tricky")[2]
        self.assertEqual(sorted(results["cases"]), ["b", "sum"])
        self.assertTrue(results["partial"])
        self.assertFalse(run(root)[2]["partial"])

    def test_unknown_names_are_errors(self):
        root = make_project(self, [case()], SAY_FOUR)
        self.assertIn("nope", run(root, "--case", "nope")[1])
        self.assertIn("nope", run(root, "--tag", "nope")[1])


class BadFilesTest(unittest.TestCase):
    def message(self, cases, **config):
        root = make_project(self, cases, SAY_FOUR, **config)
        code, text, _ = run(root)
        self.assertEqual(code, 2, text)
        self.assertEqual(calls_made(root), 0)
        return text

    def test_each_problem_names_itself(self):
        self.assertIn("no cases", self.message([]))
        self.assertIn("needs an 'id'", self.message([{"input": 1, "graders": []}]))
        self.assertIn("at least one grader", self.message([case(graders=[])]))
        self.assertIn("needs an 'input'", self.message([{"id": "a", "graders": [{"type": "equals"}]}]))
        self.assertIn("unknown grader", self.message([case(graders=[{"type": "vibes"}])]))
        self.assertIn("no 'judge' command", self.message([case(graders=[{"type": "judge", "question": "ok?"}])]))
        self.assertIn("case id 'sum' is in", self.message([case(), case()]))
        self.assertIn("'runs' must be", self.message([case()], runs=0))
        self.assertIn("needs a 'command'", self.message([case()], command=""))

    def test_broken_json_and_no_folder(self):
        root = make_project(self, [case()], SAY_FOUR)
        (root / "evals" / "cases" / "bad.json").write_text("{", encoding="utf-8")
        self.assertIn("bad.json is not valid JSON", run(root)[1])
        self.assertEqual(run_main(run_evals, [str(root / "nowhere")])[0], 2)

    def test_bad_flags(self):
        for flags in (["--runs", "0"], ["--jobs", "0"], ["--max-cost", "0"]):
            with self.assertRaises(SystemExit):
                run_main(run_evals, ["evals", *flags])


class SavingTest(unittest.TestCase):
    def test_results_go_to_the_results_folder_by_default(self):
        root = make_project(self, [case()], SAY_FOUR)
        run_main(run_evals, [str(root / "evals")])
        self.assertTrue((root / "evals" / "results" / "no-git.json").exists())


if __name__ == "__main__":
    unittest.main()
