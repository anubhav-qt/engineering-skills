# Commits, push and the pull request

Updated: 2026-12-22. Commands checked with gh 2.102.1.

## Commits

- Public repo? `gh repo view --json visibility --jq .visibility`.
- Leave out what `git_state.py` marks FAIL (env files, keys, junk) and
  anything that is not part of this work. Ask when you cannot tell.
- Small commits, one idea each, in the project's style. Stage by name:
  `git add <path> ...`.
- Docs, README, AGENTS.md and cleanup go in the commit of the code they
  belong to, never in one of their own.
- Check each message first:

  ```bash
  python3 "${CLAUDE_SKILL_DIR}/scripts/git_state.py" --repo <project> --check-message "<message>"
  ```

## Push

`git push -u origin <branch>`. A rejected push means someone else pushed:
fetch, merge their work in, test, push again. A failing hook is a failing
check: fix the cause.

## The pull request

- Is there one? `gh pr view --json number,state,url,author`.
- The project's own template wins: `.github/pull_request_template.md`,
  `.github/PULL_REQUEST_TEMPLATE/`, or one in `docs/` or the root. Keep
  its headings and order.
- No template: match the last merged ones
  (`gh pr list --state merged --limit 3 --json title,body`), else use
  `assets/pr-body.md`.
- The title follows the project's commit style.
- Say only what is true: what you ran and saw, and what was not checked.

```bash
gh pr create --base <base> --title "<title>" --body-file <temp file>
```

Already open: push onto it, and bring the text up to date with
`gh pr edit <number> --body-file <temp file>`.

## Not on GitHub

The steps are the same; the tools differ (`glab` on GitLab). The watch
script only reads GitHub. Elsewhere push the branch, give the human the
link the server prints, and say the watch is not running.
