
### AI features

- Every AI feature or change (a model call, prompt, agent, tool list or
  trained model) ships with a golden set in `evals/`, explained in
  `docs/evals.md`.
- A case is an input, the right answer, and a grader that says pass or
  fail. Start with 30 to 50 real cases: easy, tricky, and everything that
  ever broke.
- Every AI bug found by hand becomes a case before it is fixed.
- Strictest grader first: exact checks, then a tolerance, then a yes/no
  judge from a different model family, for free text only.
- One script runs each case 3 times and records pass rate, cost and
  speed. Do not merge when a case that passed on the main branch now
  fails, or the score drops.
- Ask before any run that costs money, with the price. Gather every fix
  first, and grade saved answers again instead of asking the model again.
