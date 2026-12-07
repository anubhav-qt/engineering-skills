# The brief

Updated: 2026-12-07

A design answers a brief. Without one, every choice is taste, and taste
cannot be checked. Collect it fast, from what exists first, and ask the
human only for what is missing, one question at a time.

## Read first

- The request itself: it often names the audience and the job.
- AGENTS.md, CLAUDE.md, README, docs/plan.md: "who uses it" and "what
  it is for".
- The code: framework, CSS approach (plain CSS, Tailwind, CSS modules,
  a component library), an existing theme or tokens file, fonts loaded,
  icons used.
- Existing screens: the best evidence of the current look.

## The questions, in order of how much they change

1. Who uses it, and how often? A daily tool for experts wants density
   and speed; a one-time sign-up wants calm and guidance.
2. What is the one job of this screen? Name the primary action. If
   there are two, ask which wins.
3. On what? Phone first, desktop first, or both equally. Touch, mouse,
   pen, keyboard.
4. What is the real content? Ask for real data or make realistic data
   with real lengths: a 40-letter name, a 0 balance, 1,248 rows.
5. Is there a look to follow? A brand, a site, a screenshot, an
   existing app.
6. Light, dark, or both? Default both.
7. Where will it be built? Framework and design system.

Stop asking when the answers stop changing the design. Write the brief
down in one short block (in peep: the frame note, or the style guide
summary) so later choices can point at it.

## A brief, written

```
For: clinic receptionists, all day, desktop, mouse and keyboard.
Job: find today's patient fast and check them in.
Content: 30 to 80 appointments a day, names up to 40 letters, statuses.
Look: the clinic's existing site (calm, green, rounded).
Themes: light only (bright front desk).
Built in: SvelteKit, plain CSS, existing tokens.css.
```
