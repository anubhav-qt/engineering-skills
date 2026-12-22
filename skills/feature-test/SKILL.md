---
name: feature-test
description: Prove one feature or bug fix works before calling it done, checking only what the change touches. Tests the changed code, tries every changed input and button in the browser, profiles when speed matters, reviews the diff for real bugs and proves each one, then plants bugs in risky code to check the tests catch them. Use when finishing a feature or bug fix, or when the human asks to test, verify or prove a change works. The whole suite, full type check, build and key journeys run once per PR in full-test.
---

# Feature test

"Done" means proven, not believed. For every claim you make, you ran
something that showed it, and can name it when asked.

This skill checks only what the change touches, so it stays fast. The
whole test suite, the full type check, the production build and the key
user journeys run once per PR, in full-test.

## Steps

1. Find what changed. Read the diff (`git diff`, plus new files) and work
   out what a user can now do, or what bug is now gone. Put it next to
   what was asked, and to the agreed design: every part is there, or is
   named in the report as missing. Then match the effort to the risk:
   - only looks changed (a color, a space, an icon, a word): look at it
     in the browser at phone and desktop width, then go to step 9;
   - anything else: every step below.

2. Make sure tests cover it, following `references/testing.md`. For a bug
   fix, the new test must fail on the old code first. Watch it fail.

3. Run the tests related to the change, as `references/related-tests.md`
   says. If something fails, fix the code, never the test (unless the
   test itself is wrong, and then say so in the report).

4. Lint the changed files, and type check them if the project's type
   checker can check single files with the project's settings. If it can
   only check a whole app, check only the touched app, with a cache that
   stays (`npx tsc --noEmit --incremental --tsBuildInfoFile
   node_modules/.cache/feature-test.tsbuildinfo`). Still slow: leave it
   to full-test and say so.

5. If anything a user sees changed, test it in the browser as
   `references/ui.md` says: every changed input and button, every edge
   case.

6. If the change touches a loop, a query, big data, startup, or anything
   on a hot path, profile it as `references/profiling.md` says. Otherwise
   skip it and say why in the report.

7. Review the diff for real bugs, as `references/review.md` says: find,
   prove, rank, act. Fix what is proven, with a failing test first.

   If the change touches an AI feature (a prompt, a model, a tool, what
   the model is sent), tests cannot prove it: hand off to the evals skill.

8. Plant bugs, one at a time, only in changed code where a mistake would
   hurt: money, access, saved data, limits, parsing, tricky logic. Follow
   `references/planted-bugs.md`, with the related tests from step 3 as
   the test command. Nothing like that changed: skip it.

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/plant_bugs.py" \
     --bugs <bugs.json> --test "<test command>" --root <project folder>
   ```

   Every bug must be caught. For each survivor, add the missing test and
   run the script again, or explain why that bug changes nothing.

9. Report to the human, within the reply length the project asks for:
   - what works now, in their words;
   - anything asked for that is missing or different;
   - the one decision they must make, if any;
   - anything not run, marked "not checked yet".
   Leave out test counts, planted bugs and command lists unless asked.

## Gotchas

- Never edit, skip, loosen or delete a test to make it pass, and never
  special-case test inputs in the code. If a test is wrong, say so.
- A test you never saw fail proves nothing. Planting bugs is how you see
  it fail.
- "Tests pass" is a claim. Read the output before you say it.
- Do long runs in the background and say what you are waiting for.
- Picking tests by file misses changes to config, dependencies, test
  setup, data files and shared helpers. When the change touches any of
  those, or the related set is unclear, run the whole suite.
- If the tests already fail before you start, stop and tell the human;
  the planted-bug script will refuse to run anyway.
- If the script says an earlier run did not finish, a file may still hold
  a planted bug. Compare it with the `.plant-bugs.bak` file next to it,
  restore it if needed, delete the backup, then go on.
