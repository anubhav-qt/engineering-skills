---
name: ui-design
description: Design user interfaces for websites and apps that explain themselves and look made by a careful designer, not generated. Asks two things first, the corner shape (squircles by default) and the feel (cinematic like Awwwards sites, or calm and accessible like Google and Claude), shows real mockups to pick from, sets tokens, then builds every screen and state with no helper text anywhere. Looks at the result, critiques it, checks contrast, stray values and needless words with scripts, and builds the picked design in the project's framework. Works on its own, or through the peep MCP server (peep_* tools) when it is connected. Use when the human asks for a UI, a screen, a page, a component, a design system, a restyle or a redesign, gives a site or screenshot to design like, or asks why a UI looks off.
---

# UI design

A good interface explains itself. If a screen needs a line of text to
say how it works, the screen is wrong: change the screen.

This skill's folder is `${CLAUDE_SKILL_DIR}`. The references write it
as `<skill dir>`: use this same path there.

## Steps

1. Read before asking (`references/brief.md`): the request, AGENTS.md,
   `docs/design.md`, the code, the screens that exist. Then settle what
   kind of work this is:
   - **refine**: the look stays. Match the nearest existing control and
     skip to step 4;
   - **new or redesign**: go on.

2. Ask the two look questions, one at a time, as options to pick, only
   when nothing above answers them:
   - **Corners** (`references/shape.md`): squircles (default), sharp
     rectangles and squares, barely rounded, or cut corners.
   - **Feel** (`references/feel.md`): cinematic, with smooth transitions
     like the sites on Awwwards, or calm and accessible, like Google,
     Claude and Apple. Put the one that fits the product first.

   Write both answers in the project's `docs/design.md`, so no later
   session asks again. Ask any other missing fact the same way, and
   never one the request already implies.

3. Direction, shown as mockups, never as a list of words
   (`references/direction.md`). Build two or three small working screens
   with the real content, different in kind, and let the human pick by
   looking. A site or screenshot from the human is the direction
   already: read it as `references/style-reference.md` says.

4. Tokens before screens (`references/tokens.md`): colors by role, type,
   space, corners, depth, motion. Check every color pair:

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/contrast.py" tokens.css
   ```

   `scripts/type_scale.py` prints a type scale from a ratio.

5. Structure (`references/layout-type.md`): what the eye hits first,
   second, third; one primary action per screen; space before lines,
   lines before boxes.

6. Build from the tokens, every state included
   (`references/components.md`, `references/interaction.md`,
   `references/motion.md`). No helper text anywhere
   (`references/no-helper-text.md`): icons, shape, place and motion do
   the explaining. A name shows on hover, two or three words at most.

7. Look at it. Take a picture of every screen you changed at phone 390,
   tablet 834 and desktop 1440, in every theme it has. Then try to break
   it with bad data: a 60-letter name, a missing picture, 0, 1 and 1000
   items, a slow and a failed load.

8. Critique the pictures with `references/critique.md` and
   `references/anti-patterns.md`, then run both checks:

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/check_ui_words.py" <changed files>
   python3 "${CLAUDE_SKILL_DIR}/scripts/check_drift.py" <changed files> --tokens <tokens file>
   ```

   The first lists helper text, long labels, retry buttons and icon
   buttons with no name. The second lists colors and sizes that are not
   tokens. Fix, look again.

9. Show the human the picture and the one choice that changes it most.
   In a refine, show it built. Never undo an edit they made by hand.

10. Build the picked design into the product (`references/handoff.md`).
    Build every part of it. A part you cannot build is named to the
    human, never dropped quietly. Compare the built page with the picked
    mockup, side by side.

11. Keep the taste. Write each correction the human makes in
    `docs/design.md` as a rule with its reason. A rule code can check
    becomes a test: a test is never forgotten.

12. Hand off to the feature-test skill, if it is installed.

## peep

When the `peep_*` tools are listed, design in peep: the human sketches,
picks and edits there. Read `references/peep.md` first. The steps stay
the same.

## Rules that hold every time

- What the human asked for wins over every rule here, and what the
  project already does wins over taste.
- No helper text, hints, subtitles, captions under buttons, or text in
  empty states. Errors are the exception: they say what happened, in a
  few words, next to where it happened.
- No icon next to a word that already says it. An icon takes a word's
  place, or it goes.
- The app tries again by itself. No "Try again" button.
- Same meaning, same look, everywhere.
- Real content, never lorem ipsum. No made-up quotes, logos or numbers.
- Whatever the feel: contrast passes, the keyboard works, every icon
  button has an `aria-label`, and motion stops under
  `prefers-reduced-motion`.
- Ask before adding a font, icon set or animation library.

## Reply

Within the length the project asks for: the picture, what changed, the
one open choice. Reasons go in `docs/design.md`.
