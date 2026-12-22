"""Exact and tolerance graders: each one says pass or fail for one answer.

A grader is a small dict in a case, like
{"type": "near", "path": "total", "value": 12.5, "within": 0.01}.
`path` picks a part of the answer ("rows.0.name"); leave it out to use
the whole answer.
"""

import json
import re

MISSING = object()


class GraderError(Exception):
    """The grader itself is written wrong."""


def pick(answer, path):
    """The part of the answer at a dotted path, or MISSING."""
    if path is None:
        return answer
    current = answer
    for step in path.split("."):
        if isinstance(current, dict) and step in current:
            current = current[step]
            continue
        if isinstance(current, list) and step.isdigit() and int(step) < len(current):
            current = current[int(step)]
            continue
        return MISSING
    return current


def as_text(value):
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def short(value):
    text = as_text(value)
    if len(text) > 120:
        return text[:117] + "..."
    return text


def same(wanted, got):
    """Equal in value and kind: true is not 1, but 2 is 2.0."""
    if isinstance(wanted, bool) != isinstance(got, bool):
        return False
    return wanted == got


def need(grader, key):
    if key not in grader:
        raise GraderError(f"grader '{grader.get('type')}' needs '{key}'")
    return grader[key]


# Each grader returns None for a pass, or a short reason for a fail.


def grade_equals(grader, got):
    wanted = need(grader, "value")
    if same(wanted, got):
        return None
    return f"wanted {short(wanted)}, got {short(got)}"


def grade_one_of(grader, got):
    wanted = need(grader, "values")
    for value in wanted:
        if same(value, got):
            return None
    return f"wanted one of {short(wanted)}, got {short(got)}"


def grade_contains(grader, got):
    wanted = need(grader, "value")
    if isinstance(got, list):
        for item in got:
            if same(wanted, item):
                return None
        return f"{short(wanted)} is not in the list"
    if as_text(wanted).lower() in as_text(got).lower():
        return None
    return f"does not contain {short(wanted)}"


def grade_not_contains(grader, got):
    if grade_contains(grader, got) is None:
        return f"must not contain {short(grader['value'])}"
    return None


def grade_regex(grader, got):
    pattern = need(grader, "value")
    try:
        found = re.search(pattern, as_text(got))
    except re.error as error:
        raise GraderError(f"bad regex {pattern!r}: {error}") from error
    if found:
        return None
    return f"does not match {pattern!r}"


def grade_count(grader, got):
    wanted = need(grader, "value")
    if not isinstance(got, (list, dict)):
        return f"wanted a list of {wanted}, got {short(got)}"
    if len(got) == wanted:
        return None
    return f"wanted {wanted} items, got {len(got)}"


def grade_has_keys(grader, got):
    wanted = need(grader, "value")
    if not isinstance(got, dict):
        return f"wanted an object, got {short(got)}"
    missing = []
    for key in wanted:
        if key not in got:
            missing.append(key)
    if missing:
        return "missing keys: " + ", ".join(missing)
    return None


def grade_near(grader, got):
    wanted = need(grader, "value")
    if not is_number(got):
        return f"wanted a number near {wanted}, got {short(got)}"
    if "within_percent" in grader:
        allowed = abs(wanted) * grader["within_percent"] / 100
    else:
        allowed = need(grader, "within")
    # A hair of slack, so 0.1 + 0.2 is within 0 of 0.3.
    if abs(got - wanted) <= allowed + 1e-9:
        return None
    return f"wanted {wanted} within {allowed:g}, got {got}"


def cells_match(wanted, got, within):
    if is_number(wanted) and is_number(got):
        return abs(wanted - got) <= within + 1e-9
    return as_text(wanted).strip().lower() == as_text(got).strip().lower()


def row_at(table, number):
    """One row as a list of cells; an empty row past the end."""
    if number >= len(table):
        return []
    row = table[number]
    if isinstance(row, list):
        return row
    return [row]


def grade_table(grader, got):
    """Share of cells that match, row by row. Extra or missing cells count as wrong."""
    wanted = need(grader, "value")
    least = need(grader, "min_match")
    within = grader.get("within", 0)
    if not isinstance(got, list):
        return f"wanted a table, got {short(got)}"
    total = 0
    matched = 0
    for row_number in range(max(len(wanted), len(got))):
        wanted_row = row_at(wanted, row_number)
        got_row = row_at(got, row_number)
        total += max(len(wanted_row), len(got_row))
        for wanted_cell, got_cell in zip(wanted_row, got_row):
            if cells_match(wanted_cell, got_cell, within):
                matched += 1
    if total == 0:
        return None
    share = matched / total
    if share >= least:
        return None
    return f"{matched} of {total} cells match ({share:.0%}), needs {least:.0%}"


GRADERS = {
    "equals": grade_equals,
    "one_of": grade_one_of,
    "contains": grade_contains,
    "not_contains": grade_not_contains,
    "regex": grade_regex,
    "count": grade_count,
    "has_keys": grade_has_keys,
    "near": grade_near,
    "table": grade_table,
}


def grade(grader, answer):
    """None for a pass, or the reason it failed."""
    kind = grader.get("type")
    if kind not in GRADERS:
        raise GraderError(f"unknown grader type {kind!r}")
    got = pick(answer, grader.get("path"))
    if got is MISSING:
        if kind == "not_contains":
            return None
        return f"the answer has no '{grader['path']}'"
    return GRADERS[kind](grader, got)
