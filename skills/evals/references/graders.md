# Choosing a grader

Updated: 2026-12-22

Use the strictest one that fits. Grade what came out, not the road the
AI took: a right answer found another way is still right.

## 1. Exact

| Type | Passes when |
| --- | --- |
| `equals` | the value is exactly `value` |
| `one_of` | it is one of `values` |
| `contains`, `not_contains` | text holds `value` (any case), or a list holds that item |
| `regex` | the text matches `value` |
| `count` | the list has `value` items |
| `has_keys` | the object has every key in `value` |

`path` picks a part of the answer: `"rows.0.name"`. Leave it out for the
whole answer.

## 2. Tolerance

| Type | Passes when |
| --- | --- |
| `near` | the number is within `within`, or `within_percent` |
| `table` | at least `min_match` (0 to 1) of the cells match, row by row |

Set the range from what the user can live with, before seeing results.

## 3. The project's own check

`{"type": "command", "command": "python3 evals/graders/plan_is_valid.py"}`
gets `{"case": ..., "output": ...}` as JSON. Exit 0 passes, exit 1 fails
with the last printed line as the reason. Use it for things code can
prove: the SQL runs, the file opens, the order is really in the
database.

## 4. A judge, for free text only

`{"type": "judge", "question": "Does the reply say the refund takes 5 days?"}`

- One yes or no question per grader, about one thing. Never a score out
  of ten.
- Yes must mean good. Anything but yes fails.
- Let it answer `unknown`, so it never has to guess.
- A different model family from the one under test.
- It runs only after the cheaper graders passed.

The judge command in `evals.json` gets
`{"question", "input", "expected", "output"}` and prints
`{"output": {"answer": "yes", "reason": "..."}, "cost_usd": 0.001}`.

## Trusting a judge

Have the human label at least 20 answers yes or no (5 or more of each) in
`evals/judge_labels.json`, then run `check_judge.py`. Under 90%
agreement, rewrite the question, not the labels. The bad answers it lets
through matter most. Check again when the judge's model or question
changes.
