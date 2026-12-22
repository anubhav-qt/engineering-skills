# engineering-skills

Open-source agent skills, shipped as one Claude Code plugin named
`software-engineering` (marketplace `anubhav-qt`). Commands look like
`/software-engineering:<skill>`.

## Layout

- `skills/<name>/`: `SKILL.md` (steps and gotchas, under 500 lines),
  `scripts/` (tested Python), `references/` (detail, each with an
  `Updated:` date), `assets/` (templates, browser JS).
- Skills: kickoff, ui-design, evals, logger, debug, feature-test,
  full-test, security, visibility-handling, SHIP-IT.
- `review.md` lives in feature-test and full-test, and must stay the same
  in both (a test checks).
- SHIP-IT works like Claude's `/ship`: pull request, review, watch. It
  never merges or deploys.
- `tests/`: unittest for every script; `*_app.py` are shared local test
  servers.
- `docs/flow.py` draws the README picture, `flow-dark.svg` and
  `flow-light.svg`. Run `uv run docs/flow.py` after adding or renaming a
  skill.
- `docs/todo.md`: roadmap and small todos. `docs/*-research.md`: research
  and dated decisions per skill (kept uncommitted).
- `.claude-plugin/`: plugin and marketplace manifests.

## Rules

- Scripts: Python 3.9, standard library only, plain readable code.
- Every skill: web research, decisions one at a time, build, tests,
  planted bugs, a live run. Names are final only once a skill is done.
- Skill reports to the human: what works, what to decide. No test counts,
  planted-bug results or command lists.
- Planted bugs only for risky code. Never add text to a UI to explain it.
- kickoff never names other skills; the others may hand off to each
  other (for example to feature-test after a fix).

## Checks

```bash
python3 -m unittest discover tests
claude plugin validate .
```
