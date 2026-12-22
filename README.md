<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/flow-dark.svg">
  <img src="docs/flow-light.svg" width="100%" alt="kickoff leads to your code, built with ui-design and logger. feature-test and evals check it, and a failure goes to debug and back. Then full-test, security and visibility-handling, and SHIP-IT at the end">
</picture>

**Engineering habits for coding agents.** Ten skills that plan first, build
simply, prove the work, and get it ready to merge. For Claude Code, Codex
and Antigravity.

```
/plugin marketplace add anubhav-qt/engineering-skills
/plugin install software-engineering@anubhav-qt
```

## Skills

| | |
| --- | --- |
| **Plan** | |
| `kickoff` | Asks one decision at a time, then sets up `AGENTS.md`, the plan and the docs. Writes no code. |
| **Build** | |
| `ui-design` | Asks for corners and feel, shows mockups to pick from, then builds screens that need no helper text. |
| `evals` | Gives an AI feature a golden set, and blocks the merge when an answer that was right goes wrong. |
| `logger` | Adds logs, metrics and traces where someone would use them, and proves secrets stay out. |
| `debug` | Reproduces the bug, finds the cause, and leaves a test that fails without the fix. |
| `feature-test` | Proves one change: its tests, every input and button in a browser, and a review for real bugs. |
| **Check** | |
| `full-test` | Tests the whole pull request in a throwaway copy merged onto the latest main branch. |
| `security` | Attacks your own app on your machine, and keeps only the holes a request can show. |
| `visibility-handling` | Checks what search engines, AI crawlers and people using a keyboard or screen reader get. |
| **Ship** | |
| `SHIP-IT` | Opens the pull request, reviews it, then fixes failing checks, conflicts and comments until you can merge. |

`kickoff` and `SHIP-IT` run only when you call them, as in
`/software-engineering:kickoff`. The agent starts the others when the work
calls for them, or you can by name.

## What it looks like

A prompt change that looked fine, stopped by `evals`:

```
BROKE    late-and-wants-refund: wanted refund, got delivery
score    100.0% -> 75.0% on the cases both have
BLOCKED
```

Tests that passed while missing two real bugs, found by `feature-test`:

```
SURVIVED  cart.py: off by one on the top limit
SURVIVED  cart.py: let small negative percents through
caught    cart.py: skip the first price
```

## Habits every skill keeps

- One question at a time, with a recommendation.
- Nothing is called done until something ran and showed it. The rest is
  reported as "not checked yet".
- Every finding is proven before it is reported.
- It asks before it spends money or touches a live app. Merging is yours.
- Short reports: what works now, and what you need to decide.

## Other agents

<details>
<summary>Codex</summary>

```bash
git clone https://github.com/anubhav-qt/engineering-skills.git
mkdir -p ~/.agents/skills
cp -R engineering-skills/skills/* ~/.agents/skills/
```

For one project, copy into `<project>/.agents/skills/` instead.

</details>

<details>
<summary>Antigravity</summary>

```bash
git clone https://github.com/anubhav-qt/engineering-skills.git
mkdir -p ~/.gemini/config/skills
cp -R engineering-skills/skills/* ~/.gemini/config/skills/
```

For one project, copy into `<project>/.agents/skills/` instead.

</details>

Skills call their scripts as `${CLAUDE_SKILL_DIR}/scripts/...`. Outside
Claude Code, that is the `scripts/` folder next to each `SKILL.md`.

## Work on it

Each skill is a folder: `SKILL.md` holds the steps, `scripts/` the parts
that must be exact, `references/` the detail read only when needed, and
`assets/` the templates. The scripts need Python 3.9 and nothing else.

```bash
claude --plugin-dir .
python3 -m unittest discover tests
claude plugin validate .
uv run docs/flow.py
```

The last one redraws the picture above, and needs
[uv](https://docs.astral.sh/uv/). What comes next is in
[docs/todo.md](docs/todo.md).

[MIT](LICENSE)
