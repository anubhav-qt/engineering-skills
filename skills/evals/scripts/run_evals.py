#!/usr/bin/env python3
"""Run every golden case a few times, grade it, and save the results.

AI answers vary, so a case runs 3 times and passes when most runs pass.
A command that crashes is an error, not a wrong answer: it is never
counted as a fail.

--plan      says how many model calls a run makes, and makes none.
--regrade   grades saved answers again, with no model calls.

Exit 0: every case ran. Exit 1: some runs errored or the cost cap stopped
the run. Exit 2: cannot start.
"""

import argparse
import datetime
import json
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ask
import eval_files
import graders


class Budget:
    """Adds up what runs cost and says when to stop."""

    def __init__(self, most):
        self.most = most
        self.spent = 0.0
        self.lock = threading.Lock()

    def add(self, cost):
        if cost is None:
            return
        with self.lock:
            self.spent += cost

    def is_used_up(self):
        return self.most is not None and self.spent >= self.most


def current_commit(root):
    def git(*args):
        done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
        if done.returncode != 0:
            return None
        return done.stdout.strip()

    commit = git("rev-parse", "--short", "HEAD")
    if commit is None:
        return "no-git"
    if git("status", "--porcelain"):
        return commit + "-dirty"
    return commit


# Grading one answer


def grade_with_judge(grader, case, output, config, root, budget):
    if budget.is_used_up():
        raise RuntimeError("not judged: the cost cap was reached")
    question = ask.judge_question(grader, case, output)
    reply = ask.ask(config["judge"], question, root, config["timeout"])
    budget.add(reply.cost_usd)
    if reply.error is not None:
        raise RuntimeError(f"judge: {reply.error}")
    verdict, reason = ask.read_verdict(reply)
    if verdict == "yes":
        return None
    return f"judge said {verdict} to '{grader['question']}' {reason}".strip()


def grade_with_command(grader, case, output, config, root):
    """The project's own grader: exit 0 is a pass, exit 1 a fail."""
    done = subprocess.run(
        grader["command"],
        shell=True,
        cwd=root,
        input=json.dumps({"case": case, "output": output}, ensure_ascii=False),
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=config["timeout"],
    )
    if done.returncode == 0:
        return None
    if done.returncode == 1:
        return ask.last_line(done.stdout)
    raise RuntimeError(f"grader command: exit {done.returncode}: {ask.last_line(done.stderr)}")


def grade_answer(case, output, config, root, budget):
    """Reasons it failed; empty for a pass. The judge runs only if the cheaper graders passed."""
    failures = []
    judges = []
    for grader in case["graders"]:
        if grader["type"] == "judge":
            judges.append(grader)
            continue
        if grader["type"] == "command":
            reason = grade_with_command(grader, case, output, config, root)
        else:
            reason = graders.grade(grader, output)
        if reason is not None:
            failures.append(reason)
    if failures:
        return failures
    for grader in judges:
        reason = grade_with_judge(grader, case, output, config, root, budget)
        if reason is not None:
            failures.append(reason)
    return failures


# Running


def finish_try(case, attempt, config, root, budget):
    """Fill in the grade of a try that has an answer."""
    try:
        attempt["failures"] = grade_answer(case, attempt["output"], config, root, budget)
    except (graders.GraderError, RuntimeError, subprocess.TimeoutExpired) as error:
        attempt["error"] = str(error)
    return attempt


def run_try(case, config, root, budget):
    if budget.is_used_up():
        return {"skipped": True}
    reply = ask.ask(config["command"], case["input"], root, config["timeout"])
    budget.add(reply.cost_usd)
    attempt = {"seconds": reply.seconds, "cost_usd": reply.cost_usd}
    if reply.error is not None:
        attempt["error"] = reply.error
        return attempt
    attempt["output"] = reply.output
    return finish_try(case, attempt, config, root, budget)


def did_pass(attempt):
    return attempt.get("failures") == [] and "error" not in attempt


def sum_up_case(attempts):
    graded = [attempt for attempt in attempts if "failures" in attempt and "error" not in attempt]
    passes = sum(1 for attempt in graded if did_pass(attempt))
    seconds = [attempt["seconds"] for attempt in attempts if "seconds" in attempt]
    costs = [attempt["cost_usd"] for attempt in attempts if attempt.get("cost_usd") is not None]
    average_seconds = None
    if seconds:
        average_seconds = round(sum(seconds) / len(seconds), 3)
    return {
        "passed": bool(graded) and passes * 2 > len(graded),
        "passes": passes,
        "graded": len(graded),
        "errors": sum(1 for attempt in attempts if "error" in attempt),
        "skipped": sum(1 for attempt in attempts if attempt.get("skipped")),
        "seconds": average_seconds,
        "cost_usd": round(sum(costs), 6),
        "tries": attempts,
    }


def run_all(cases, config, root, budget, jobs):
    """{case id: its tries}. The first try runs alone, to catch a broken command early."""
    first = run_try(cases[0], config, root, budget)
    if "error" in first:
        raise eval_files.EvalError(f"the first try failed: {first['error']}")
    if config["paid"] and first["cost_usd"] is None:
        raise eval_files.EvalError("a paid command must print 'cost_usd', or the cost cap cannot work")
    waiting = []
    for case in cases:
        waiting.extend([case] * config["runs"])
    waiting = waiting[1:]
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rest = list(pool.map(lambda case: run_try(case, config, root, budget), waiting))
    attempts = {case["id"]: [] for case in cases}
    attempts[cases[0]["id"]].append(first)
    for case, attempt in zip(waiting, rest):
        attempts[case["id"]].append(attempt)
    return attempts


def regrade_all(cases, saved, config, root, budget):
    attempts = {}
    for case in cases:
        if case["id"] not in saved["cases"]:
            continue
        attempts[case["id"]] = []
        for old in saved["cases"][case["id"]]["tries"]:
            attempt = {"seconds": old.get("seconds", 0), "cost_usd": old.get("cost_usd")}
            if "output" not in old:
                attempts[case["id"]].append(old)
                continue
            attempt["output"] = old["output"]
            attempts[case["id"]].append(finish_try(case, attempt, config, root, budget))
    if not attempts:
        raise eval_files.EvalError("the saved results hold none of these cases")
    return attempts


def build_results(attempts, commit, is_partial, spent):
    cases = {}
    for case_id, tries in attempts.items():
        cases[case_id] = sum_up_case(tries)
    passed = sum(1 for case in cases.values() if case["passed"])
    return {
        "commit": commit,
        "created": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "partial": is_partial,
        "score": round(passed / len(cases), 4),
        "cost_usd": round(spent, 6),
        "cases": cases,
    }


# Printing


def first_failure(case):
    for attempt in case["tries"]:
        if "error" in attempt:
            return "error: " + attempt["error"]
    for attempt in case["tries"]:
        if attempt.get("failures"):
            return attempt["failures"][0]
    return ""


def case_status(case):
    if case["errors"] or case["skipped"]:
        return "NOT RUN"
    if not case["passed"]:
        return "FAIL"
    if case["passes"] < case["graded"]:
        return "shaky"
    return "pass"


def print_results(results):
    for case_id, case in results["cases"].items():
        status = case_status(case)
        line = f"{status:<8} {case_id}  {case['passes']}/{case['graded']}"
        if case["seconds"] is not None:
            line += f"  {case['seconds']:.1f}s"
        line += f"  ${case['cost_usd']:.4f}"
        if status != "pass":
            line += "  " + first_failure(case)
        print(line)
    passed = sum(1 for case in results["cases"].values() if case["passed"])
    print(f"{passed} of {len(results['cases'])} cases passed, score {results['score']:.1%}, cost ${results['cost_usd']:.4f}")


def is_whole(results):
    for case in results["cases"].values():
        if case["errors"] or case["skipped"]:
            return False
    return True


def count_judges(cases):
    count = 0
    for case in cases:
        for grader in case["graders"]:
            if grader["type"] == "judge":
                count += 1
    return count


def average_cost(saved):
    """What one run of one case cost last time, or None."""
    tries = 0
    cost = 0.0
    for case in saved["cases"].values():
        tries += case["graded"]
        cost += case["cost_usd"]
    if tries == 0:
        return None
    return cost / tries


def print_plan(cases, config, saved):
    judged = count_judges(cases)
    print(f"{len(cases)} cases x {config['runs']} runs = {len(cases) * config['runs']} calls")
    print(f"at most {judged * config['runs']} judge calls on top")
    average = None
    if saved is not None:
        average = average_cost(saved)
    if average is None:
        print("cost: not known yet; run 2 or 3 cases first (--case) to measure it")
        return
    print(f"cost: about ${average * len(cases) * config['runs']:.2f}, going by the last results")


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Run a project's golden set evals.")
    parser.add_argument("folder", nargs="?", default="evals", help="the evals folder")
    parser.add_argument("--root", help="where commands run (default: the folder above evals)")
    parser.add_argument("--case", action="append", default=[], help="run only this case id (repeatable)")
    parser.add_argument("--tag", action="append", default=[], help="run only cases with this tag (repeatable)")
    parser.add_argument("--runs", type=int, help="runs per case, instead of the number in evals.json")
    parser.add_argument("--jobs", type=int, default=4, help="runs at the same time (default 4)")
    parser.add_argument("--max-cost", type=float, help="stop starting new runs once this many US dollars are spent")
    parser.add_argument("--out", help="where to save results (default: <folder>/results/<commit>.json)")
    parser.add_argument("--plan", nargs="?", const="", metavar="RESULTS", help="say what a run would do, and stop")
    parser.add_argument("--regrade", metavar="RESULTS", help="grade these saved answers again")
    args = parser.parse_args(argv)
    if args.runs is not None and args.runs < 1:
        parser.error("--runs must be 1 or more")
    if args.jobs < 1:
        parser.error("--jobs must be 1 or more")
    if args.max_cost is not None and args.max_cost <= 0:
        parser.error("--max-cost must be more than 0")
    return args


def main(argv):
    args = parse_args(argv)
    folder = Path(args.folder).resolve()
    root = folder.parent
    if args.root:
        root = Path(args.root).resolve()
    budget = Budget(args.max_cost)
    try:
        config = eval_files.load_config(folder)
        if args.runs is not None:
            config["runs"] = args.runs
        all_cases = eval_files.load_cases(folder, config)
        cases = eval_files.choose_cases(all_cases, args.case, args.tag)
        if args.plan is not None:
            saved = None
            if args.plan:
                saved = eval_files.load_results(args.plan)
            print_plan(cases, config, saved)
            return 0
        costs_money = config["paid"]
        if args.regrade:
            costs_money = config["paid"] and count_judges(cases) > 0
        if costs_money and args.max_cost is None:
            raise eval_files.EvalError("this eval costs money: get the human's yes, then pass --max-cost")
        if args.regrade:
            attempts = regrade_all(cases, eval_files.load_results(args.regrade), config, root, budget)
        else:
            attempts = run_all(cases, config, root, budget, args.jobs)
    except eval_files.EvalError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    commit = current_commit(root)
    results = build_results(attempts, commit, len(attempts) < len(all_cases), budget.spent)
    out = folder / "results" / f"{commit}.json"
    if args.out:
        out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print_results(results)
    print(f"saved to {out}")
    if budget.is_used_up():
        print(f"stopped: the cost cap of ${args.max_cost:g} was reached")
    if not is_whole(results):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
