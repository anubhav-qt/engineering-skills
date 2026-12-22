# Reviewing a diff for real bugs

Updated: 2026-12-22

Tests show what you thought of. A review looks for what nobody thought
of. Read as if someone else wrote it, and report only what you can prove.
Find, prove, rank, act: in that order, never mixed.

## 1. Know the rules

Read `REVIEW.md` in the root if there is one, then the AGENTS.md or
CLAUDE.md in the folder of each changed file and in every folder above
it. A rule counts only when you can quote it.

## 2. Find

Go over the diff once per question, not once for everything. Write each
suspect down with `file:line`. Open the whole function around every
change: a diff hides what is next to it.

1. **Each new line**: a wrong condition, off by one, an empty or missing
   value, the wrong variable, a missing `await`, mixed units or time
   zones, something opened and never closed.
2. **Each removed line**: what did it protect? Is that still protected?
3. **Everyone who calls it**: when a function's inputs, result or errors
   changed, open every caller. Look for a twin of the changed code that
   needed the same change.
4. **Failures that hide**: an empty catch, a catch so wide that any
   mistake lands in it, an error only printed, a default that looks like
   real data, `?.` that skips over a value that must exist, a retry that
   gives up quietly.
5. **Data that crosses a line**: do the database, the API, the types and
   the screen agree? What about data saved before this change, and an old
   version still running?
6. **Two at once**: two clicks, two tabs, two servers, an answer that
   comes back after the user moved on.
7. **Missing tests**: which error path, edge or "must not" has none?
   Rank them by the harm if it breaks, not by count.
8. **Needless code**: a helper that exists already, a branch that can
   never run, work done again in a loop, a fix at the wrong level.

## 3. Prove

For each suspect, write the failure as a story: this input or state, then
this wrong result. Then try to prove yourself wrong:

- Is it stopped earlier, by a check, a type, or the framework? Open that
  code and see.
- Can it be shown? A failing test or a real run is the best proof.
- Is it on purpose? Look at the request, the commit and the comments.

No story, no finding. A suspect you can neither prove nor clear is "not
checked yet", and is said so.

## 4. Drop

- what the linter, type checker or CI already catches;
- taste, with no written rule behind it;
- a line that a comment already excuses;
- "could be a problem if someone later...";
- the same cause a second time: one finding, with every place it shows.

## 5. Rank

- **Important**: this change breaks something, or makes it worse.
- **Nit**: true, but nobody would be hurt by it.
- **Old**: it was there before this change.

## 6. Act

- Important and clear: a failing test first, then the fix.
- Important, with a real choice in it: bring the human the story and your
  pick.
- Nit: fix it if it is one line in code you already changed. Else drop
  it.
- Old: a line in `docs/todo.md`. Say it out loud only if it loses data,
  money or privacy.

Then review your fixes the same way, only the new lines. Stop when a pass
finds nothing important.
