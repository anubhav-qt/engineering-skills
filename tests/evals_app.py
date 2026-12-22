"""Shared helpers for the evals skill's tests: script loading and a tiny evals folder."""

import contextlib
import importlib
import io
import json
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL = REPO_ROOT / "skills" / "evals"
SCRIPTS = SKILL / "scripts"

# The scripts import each other by name, as they do when run from their folder.
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def load(name):
    return importlib.import_module(name)


def run_main(module, argv):
    """(exit code, everything printed)."""
    output = io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
        code = module.main(argv)
    return code, output.getvalue()


# Answers from a script. It counts its calls in calls.txt, so tests can
# prove when no model would have been called.
MODEL = '''
import json, pathlib, sys
question = json.load(sys.stdin)
calls = pathlib.Path("calls.txt")
number = 1
if calls.exists():
    number = len(calls.read_text()) + 1
with calls.open("a") as file:
    file.write("x")
{body}
'''


def make_project(test, cases, body, **config):
    """A project with an evals folder. body sets `answer` and may use `question` and `number`."""
    temp = tempfile.TemporaryDirectory()
    test.addCleanup(temp.cleanup)
    root = Path(temp.name)
    (root / "evals" / "cases").mkdir(parents=True)
    (root / "model.py").write_text(MODEL.format(body=body), encoding="utf-8")
    settings = {"command": f'"{sys.executable}" model.py', "paid": False}
    settings.update(config)
    write_json(root / "evals" / "evals.json", settings)
    write_json(root / "evals" / "cases" / "cases.json", cases)
    return root


def write_json(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


def calls_made(root):
    path = root / "calls.txt"
    if not path.exists():
        return 0
    return len(path.read_text())


def result_case(passes=3, graded=3, errors=0, skipped=0, reason="wrong"):
    tries = []
    for number in range(graded):
        failures = []
        if number >= passes:
            failures = [reason]
        tries.append({"output": "x", "seconds": 1.0, "cost_usd": 0.01, "failures": failures})
    return {
        "passed": passes * 2 > graded,
        "passes": passes,
        "graded": graded,
        "errors": errors,
        "skipped": skipped,
        "seconds": 1.0,
        "cost_usd": 0.01 * graded,
        "tries": tries,
    }


def results(cases, partial=False):
    return {"commit": "abc", "partial": partial, "score": 1.0, "cost_usd": 0.1, "cases": cases}
