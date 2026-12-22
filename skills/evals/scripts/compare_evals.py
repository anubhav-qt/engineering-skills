#!/usr/bin/env python3
"""Compare eval results with the main branch's and gate the merge.

Blocks when a case that passed now fails, a passing case was removed, or
the overall score dropped. The list of blocked cases is the regression
report.

Exit 0: safe to merge. Exit 1: blocked. Exit 2: cannot judge.
"""

import argparse
import sys

import eval_files


def not_run(results):
    found = []
    for case_id, case in results["cases"].items():
        if case["errors"] or case["skipped"]:
            found.append(case_id)
    return found


def score(cases):
    if not cases:
        return 0.0
    return sum(1 for case in cases if case["passed"]) / len(cases)


def rate(case):
    if case["graded"] == 0:
        return 0.0
    return case["passes"] / case["graded"]


def why_failed(case):
    for attempt in case["tries"]:
        if attempt.get("failures"):
            return attempt["failures"][0]
    return "no reason saved"


def compare(base, new):
    """Lists of case ids by what happened to them."""
    changes = {"broken": [], "fixed": [], "shaky": [], "added": [], "removed": []}
    for case_id, old_case in base["cases"].items():
        if case_id not in new["cases"]:
            if old_case["passed"]:
                changes["removed"].append(case_id)
            continue
        new_case = new["cases"][case_id]
        if old_case["passed"] and not new_case["passed"]:
            changes["broken"].append(case_id)
        elif new_case["passed"] and not old_case["passed"]:
            changes["fixed"].append(case_id)
        elif rate(new_case) < rate(old_case):
            changes["shaky"].append(case_id)
    for case_id in new["cases"]:
        if case_id not in base["cases"]:
            changes["added"].append(case_id)
    return changes


def shared_scores(base, new):
    """Both scores over the cases both runs have, so a new hard case never blocks."""
    shared = [case_id for case_id in base["cases"] if case_id in new["cases"]]
    old_score = score([base["cases"][case_id] for case_id in shared])
    new_score = score([new["cases"][case_id] for case_id in shared])
    return old_score, new_score


def average_seconds(results):
    seconds = [case["seconds"] for case in results["cases"].values() if case["seconds"] is not None]
    if not seconds:
        return 0.0
    return sum(seconds) / len(seconds)


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Compare two eval results and gate the merge.")
    parser.add_argument("base", help="results from the main branch")
    parser.add_argument("new", help="results from this branch")
    parser.add_argument("--shared-only", action="store_true", help="allow a partial run; it never proves the merge safe")
    return parser.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    try:
        base = eval_files.load_results(args.base)
        new = eval_files.load_results(args.new)
    except eval_files.EvalError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    for name, results in ((args.base, base), (args.new, new)):
        missing = not_run(results)
        if missing:
            print(f"error: {name}: some cases did not run: " + ", ".join(missing), file=sys.stderr)
            return 2
        if results.get("partial") and not args.shared_only:
            print(f"error: {name} is a partial run; run every case, or pass --shared-only", file=sys.stderr)
            return 2

    changes = compare(base, new)
    if args.shared_only:
        changes["removed"] = []
    for case_id in changes["broken"]:
        print(f"BROKE    {case_id}: {why_failed(new['cases'][case_id])}")
    for case_id in changes["removed"]:
        print(f"REMOVED  {case_id}: it passed before; a passing case may not be dropped")
    for case_id in changes["shaky"]:
        case = new["cases"][case_id]
        print(f"shaky    {case_id}: now {case['passes']} of {case['graded']} runs pass")
    for case_id in changes["fixed"]:
        print(f"fixed    {case_id}")
    for case_id in changes["added"]:
        if new["cases"][case_id]["passed"]:
            print(f"new      {case_id}: passes")
        else:
            print(f"new      {case_id}: fails")
    old_score, new_score = shared_scores(base, new)
    print(f"score    {old_score:.1%} -> {new_score:.1%} on the cases both have")
    print(f"cost     ${base['cost_usd']:.4f} -> ${new['cost_usd']:.4f}")
    print(f"seconds  {average_seconds(base):.1f} -> {average_seconds(new):.1f} per run")
    if changes["broken"] or changes["removed"] or new_score < old_score:
        print("BLOCKED")
        return 1
    print("ok to merge")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
