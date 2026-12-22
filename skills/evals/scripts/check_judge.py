#!/usr/bin/env python3
"""Check an AI judge against answers a human labeled, before trusting it.

The labels file is a list of
{"question": ..., "input": ..., "expected": ..., "output": ..., "label": "yes" or "no"}.

Exit 0: the judge agrees often enough. Exit 1: it does not. Exit 2: cannot run.
"""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ask
import eval_files

LEAST_LABELS = 20
LEAST_OF_EACH = 5


def load_labels(path):
    labels = eval_files.read_json(Path(path))
    if not isinstance(labels, list):
        raise eval_files.EvalError(f"{path} must be a list")
    counts = {"yes": 0, "no": 0}
    for number, label in enumerate(labels, start=1):
        for key in ("question", "input", "output", "label"):
            if key not in label:
                raise eval_files.EvalError(f"label {number} needs '{key}'")
        if label["label"] not in counts:
            raise eval_files.EvalError(f"label {number} must be yes or no")
        counts[label["label"]] += 1
    if len(labels) < LEAST_LABELS:
        raise eval_files.EvalError(f"{len(labels)} labels; a judge needs at least {LEAST_LABELS}")
    if min(counts.values()) < LEAST_OF_EACH:
        raise eval_files.EvalError(f"needs at least {LEAST_OF_EACH} of each label, got {counts}")
    return labels


def ask_judge(label, config, root):
    question = ask.judge_question(label, label, label["output"])
    return ask.ask(config["judge"], question, root, config["timeout"])


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Check an AI judge against human labels.")
    parser.add_argument("folder", nargs="?", default="evals", help="the evals folder")
    parser.add_argument("--labels", help="labeled answers (default: <folder>/judge_labels.json)")
    parser.add_argument("--least", type=float, default=0.9, help="agreement needed (default 0.9)")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--paid-ok", action="store_true", help="the human said yes to the cost")
    return parser.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    folder = Path(args.folder).resolve()
    labels_path = args.labels
    if labels_path is None:
        labels_path = folder / "judge_labels.json"
    try:
        config = eval_files.load_config(folder)
        if not config["judge"]:
            raise eval_files.EvalError("evals.json has no 'judge' command")
        labels = load_labels(labels_path)
        if config["paid"] and not args.paid_ok:
            raise eval_files.EvalError(f"this makes {len(labels)} paid judge calls: get the human's yes, then pass --paid-ok")
    except eval_files.EvalError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        replies = list(pool.map(lambda label: ask_judge(label, config, folder.parent), labels))
    agreed = 0
    let_through = 0
    for number, (label, reply) in enumerate(zip(labels, replies), start=1):
        if reply.error is not None:
            print(f"error: the judge failed on label {number}: {reply.error}", file=sys.stderr)
            return 2
        verdict, reason = ask.read_verdict(reply)
        if verdict == label["label"]:
            agreed += 1
            continue
        if verdict == "yes":
            let_through += 1
        print(f"differs  label {number}: human {label['label']}, judge {verdict} {reason}".rstrip())
    share = agreed / len(labels)
    print(f"agrees on {agreed} of {len(labels)} ({share:.0%}); let {let_through} bad answers through")
    if share < args.least:
        print(f"do not trust it yet: needs {args.least:.0%}")
        return 1
    print("ok to trust")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
