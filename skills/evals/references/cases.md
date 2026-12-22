# Collecting cases

Updated: 2026-12-22

A case is one input, the right answer, and how to grade it. Two people
who know the job, reading the same case, must agree on pass or fail. If
they would not, the case is not ready.

## Where they come from, in this order

1. Everything that ever broke: bug reports, fixes in the git history,
   chats where a user corrected the answer.
2. What someone already checks by hand before a release.
3. Real inputs from logs, picked for variety, not at random.
4. Tricky ones written by hand: empty, very long, another language, two
   requests in one, a question it must refuse, instructions hidden in the
   input.

Never let the model under test write its own right answers.

## The mix

- 30 to 50 to start. Fewer real cases beat many invented ones.
- About a third easy, a third tricky, a third that once broke.
- Both sides of every behavior. If some cases check that it searches,
  others must check that it does not search when it should not.
- Tag each one (`easy`, `tricky`, `broke`, `held-out`, and the feature),
  so a few can be run alone.

## The file

`evals/cases/*.json`, each file one case or a list. Group them by
feature, so a diff reads well.

```json
{
  "id": "invoice-two-currencies",
  "tags": ["tricky", "totals"],
  "why": "added the euro line to the dollar total, 2026-12-03",
  "input": {"file": "evals/files/invoice-14.txt"},
  "expected": "Two totals, one per currency",
  "graders": [
    {"type": "count", "path": "totals", "value": 2},
    {"type": "near", "path": "totals.0.amount", "value": 118.4, "within": 0.01}
  ]
}
```

- `id` never changes: it is how two runs are compared.
- `why` says what this case guards.
- `expected` is for people and the judge; only graders decide.

## A bug found by hand

1. Add the case with the input that went wrong.
2. Run only that case and watch it fail.
3. Fix it, and watch it pass.
4. Keep it forever.
