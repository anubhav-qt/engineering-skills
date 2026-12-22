# Running and comparing

Updated: 2026-12-22

## evals.json

```json
{
  "command": "node evals/answer.mjs",
  "judge": "node evals/judge.mjs",
  "runs": 3,
  "timeout": 120,
  "paid": true
}
```

- `command` runs from the folder above `evals/`. It gets the case's
  `input` as JSON on stdin and prints
  `{"output": <the answer>, "cost_usd": 0.012}`.
- It must call the app's real code path, with the same model, prompt and
  tools as production. An eval of a copied prompt proves the copy.
- Each run starts clean: no shared chat, cache or leftover files.
- Work out `cost_usd` from the tokens the API reports and the model's
  current price. Look the price up; never guess it.
- `paid: false` only when no call costs money (a local model, saved
  answers).

## What counts

- A case passes when most of its runs pass. `shaky` means some did not:
  worth a look, not a block.
- The score is the share of cases that pass.
- `NOT RUN` means a crash, a timeout or the cost cap. Such a run cannot
  be compared: fix the cause and run it again.
- Several runs go at once (`--jobs`), so a run can pass the cap by the
  cost of those few.

## Several fixes possible

Try every cheap one before asking anything. Run each on the same few
cases, save each with `--out`, compare them side by side, and bring the
human the winner with its numbers.

## The baseline

`evals/baseline.json` holds the last full results on the main branch.
Update it only in a change that passed the comparison. A new model or a
new price is a change like any other: run, compare, then update.

## In CI

`assets/evals-ci.yml` runs the set when AI files change, compares with
main's baseline and fails the check when blocked. CI does not have this
skill, so copy `run_evals.py`, `compare_evals.py`, `eval_files.py`,
`graders.py` and `ask.py` into `evals/scripts/`. Pull
requests from forks get no secrets, so the check does not run there: say
so instead of calling it passed.
