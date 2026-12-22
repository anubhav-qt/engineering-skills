"""Reads and checks a project's evals folder: evals.json and cases/*.json."""

import json
from pathlib import Path

import graders

OTHER_KINDS = ("command", "judge")
DEFAULTS = {"runs": 3, "timeout": 120, "paid": True, "judge": None}


class EvalError(Exception):
    """The evals folder is wrong; the message says where."""


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as error:
        raise EvalError(f"cannot read {path}: {error}") from error
    except json.JSONDecodeError as error:
        raise EvalError(f"{path} is not valid JSON: {error}") from error


def load_config(folder):
    config = dict(DEFAULTS)
    path = folder / "evals.json"
    found = read_json(path)
    if not isinstance(found, dict):
        raise EvalError(f"{path} must be an object")
    config.update(found)
    if not config.get("command"):
        raise EvalError(f"{path} needs a 'command' that answers one case")
    if not isinstance(config["runs"], int) or config["runs"] < 1:
        raise EvalError(f"{path}: 'runs' must be 1 or more")
    return config


def check_grader(grader, where, config):
    if not isinstance(grader, dict):
        raise EvalError(f"{where}: a grader must be an object")
    kind = grader.get("type")
    if kind not in graders.GRADERS and kind not in OTHER_KINDS:
        raise EvalError(f"{where}: unknown grader type {kind!r}")
    if kind == "command" and not grader.get("command"):
        raise EvalError(f"{where}: a command grader needs 'command'")
    if kind == "judge":
        if not grader.get("question"):
            raise EvalError(f"{where}: a judge grader needs a yes or no 'question'")
        if not config["judge"]:
            raise EvalError(f"{where}: uses a judge, but evals.json has no 'judge' command")


def check_case(case, where, config):
    if not isinstance(case, dict):
        raise EvalError(f"{where}: a case must be an object")
    if not isinstance(case.get("id"), str) or not case["id"]:
        raise EvalError(f"{where}: a case needs an 'id'")
    where = f"{where} ({case['id']})"
    if "input" not in case:
        raise EvalError(f"{where}: needs an 'input'")
    if not isinstance(case.get("graders"), list) or not case["graders"]:
        raise EvalError(f"{where}: needs at least one grader")
    for grader in case["graders"]:
        check_grader(grader, where, config)


def load_cases(folder, config):
    """Every case in cases/*.json. A file holds one case or a list of them."""
    cases = []
    seen = {}
    for path in sorted((folder / "cases").glob("*.json")):
        found = read_json(path)
        if not isinstance(found, list):
            found = [found]
        for case in found:
            check_case(case, path.name, config)
            if case["id"] in seen:
                raise EvalError(f"case id '{case['id']}' is in {seen[case['id']]} and {path.name}")
            seen[case["id"]] = path.name
            cases.append(case)
    if not cases:
        raise EvalError(f"no cases in {folder / 'cases'}")
    return cases


def choose_cases(cases, ids, tags):
    """Keep the cases named by id or tag; keep all when neither is given."""
    if not ids and not tags:
        return cases
    known = {case["id"] for case in cases}
    for wanted in ids:
        if wanted not in known:
            raise EvalError(f"no case with id '{wanted}'")
    chosen = []
    for case in cases:
        has_tag = bool(set(tags) & set(case.get("tags", [])))
        if case["id"] in ids or has_tag:
            chosen.append(case)
    if not chosen:
        raise EvalError("no case has the tags " + ", ".join(tags))
    return chosen


def load_results(path):
    results = read_json(Path(path))
    if not isinstance(results, dict) or not isinstance(results.get("cases"), dict):
        raise EvalError(f"{path} is not a results file")
    return results
