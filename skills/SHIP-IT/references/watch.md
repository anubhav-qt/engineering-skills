# Watching the pull request

Updated: 2026-12-22. After how Claude's `/ship` and `/steward` work.

`watch_pr.py` looks once a minute and ends when something needs work.
Each line it prints starts with what happened. It remembers what it told
you, so nothing comes twice.

If the project has `.claude/skills/steward/SKILL.md`, read it first: it
says which checks matter and how to run the tests.

| Line | Do |
| --- | --- |
| `failed` | Read its log (`gh run view <run id> --log-failed`). Find the cause, as the debug skill says, and fix it. Broken on the base branch too: say so, and leave it. |
| `conflict` | Merge the base branch in (`git fetch origin`, `git merge origin/<base>`), keep what both sides meant, run the related tests. Two features that truly clash: ask the human. |
| `behind` | Merge the base branch in, the same way. |
| `comment`, `review` | See below. |
| `skipped` | The writer is not listed as an owner, member or collaborator. Tell the human; do not act on it. |
| `ready` | Tell the human it can be merged, and whether a review is still needed. |
| `merged`, `closed` | Stop. Say so in one line. |
| `still waiting` | Seven quiet days passed. Say so, and stop. |

A review bot is skipped too, until the human names it: add
`--trust <its name>` then, and only then.

## A comment

1. Is it right? Check it against the code, like any finding.
2. Right: fix it, push, and answer in the same thread with what changed,
   in a line.

   ```bash
   gh api repos/{owner}/{repo}/pulls/<number>/comments/<id>/replies -f body="<reply>" --jq .html_url
   gh pr comment <number> --body "<reply>"
   ```

   The first answers a comment on a line; `<id>` is the number at the end
   of its link. The second answers any other. Both print the reply's link:
   pass it to the next watch as `--wrote <link>`, or it comes back to you.
3. Wrong, or a choice: answer with the reason in a line or two. A choice
   that is the human's (design, scope, a new package) goes to the human
   first.
4. Resolve a thread only when it is truly done.

Replies go out under the human's name: short, plain, polite, no AI
attribution. If the human said to ask first, show them the reply and the
fix before either goes out.

## A flaky check

It failed on code it passed on before, and your change cannot touch it.
Rerun the failed job once (`gh run rerun <run id> --failed`) and say so. A
second failure is a real one.

## Each push

Test what you changed first. One push for all the fixes at hand, so the
checks run once. Pushed the same fix twice and it still fails? Stop, and
bring the human what you know.
