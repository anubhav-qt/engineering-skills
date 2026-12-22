# Todo

Skills for the `software-engineering` plugin, in build order. Names are final only
once a skill is done. Each skill: web research first, then a proposal,
then one decision at a time, then build, test, plant bugs, live run.

## Skills

- [x] kickoff: plan a project one decision at a time, set up AGENTS.md, docs and skills folder.
- [x] test: prove a change works (tests, browser checks, profiling, planted bugs). Renamed to feature-test.
- [x] full-test: test the whole PR before sending it (full suite, type checks, lint, key user journeys, regressions across the app).
- [x] Rename test to feature-test, and narrow it to only what the feature touches (no full suite, no full type check), leaving the rest to full-test.
- [x] security: live attack testing of the running app on this machine, proof for every hole, read-only on a deployed app after a yes.
- [ ] security follow-up: flag typosquatted dependency names (open in docs/security-research.md).
- [x] debug: reproduce first, find the real cause, never patch the symptom, keep a test for it.
- [x] logger: add logs, metrics and traces only where they help, test them, and prove fake secrets stay out.
- [ ] logger follow-up: find_log_calls.py lists log calls inside Python docstring examples (listed, never flagged).
- [x] visibility-handling: SEO, AEO, accessibility and anything that makes the product visible on the web; used only when needed.
- [ ] visibility-handling follow-up: try the submit flow (Search Console, Bing, IndexNow) on a real live site; not run yet.
- [x] ui-design: design screens and components (brief, direction, tokens, states, critique) and build them into the project's framework; works alone or through peep's MCP server.
- [ ] ui-design follow-up: a live run end to end on a real project (brief to built page), and a check that reads peep's export against the built components.
- [ ] ui-design follow-up: corner-shape has no Firefox support yet (checked 2026-12-22); drop the round fallback when it does.
- [x] SHIP-IT: works like Claude's /ship. Commit, push and open the PR, review it, then watch it and push fixes. The human merges. The deploy parts were taken out on 2026-12-22.
- [ ] SHIP-IT follow-up: a full run on a real PR with a failing check and a review comment.
- [x] evals: a golden set for AI features, with a cost cap, a judge check and a merge gate.
- [ ] evals follow-up: a run with a real model and a real judge (costs money), and the CI template on a real repo.
- [x] Review steps from Claude's /code-review in feature-test and full-test (find, prove, rank, act).

## Launch

- [ ] Show HN post.
- [ ] r/ClaudeAI post.
- [ ] Post on X.
- [ ] Submit to hesreallyhim/awesome-claude-code through its web form, by hand, on or after 2026-12-06 (repo must be 14 days old, or have 100 stars).
- [ ] Social preview image for the GitHub repo.
- [ ] Plugin icon (.claude-plugin/icon.png, square PNG, 512 to 2048 px).
