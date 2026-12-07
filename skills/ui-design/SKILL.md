---
name: ui-design
description: Design user interfaces for websites and apps that look made by a careful designer, not generated. Starts from who uses it and what they came to do, picks one clear visual direction (or reads one from a reference site or screenshot), sets tokens first (color in light and dark with checked contrast, a type scale, spacing, corners, shadows, motion), then builds screens and components with every state, looks at the result, critiques it against a checklist, and iterates one decision at a time. Ends by building the agreed design into the project's framework (Svelte, React, Vue, plain HTML) with the same tokens. Works on its own, or through the peep MCP server (peep_* tools) when it is connected. Use when the human asks for a UI, a screen, a page, a component, a design system, a restyle or a redesign, gives a site or screenshot to design like, or asks why a UI looks off.
---

# UI design

Good interfaces come from decisions, not decoration: who it is for, what
matters most on each screen, and one look applied without exceptions.
This skill makes those decisions in order, shows its work, and never
ships a screen it has not looked at.

This skill's folder is `${CLAUDE_SKILL_DIR}`. The references write it
as `<skill dir>`: use this same path there.

## Where the design lives

- **peep connected** (the `peep_*` tools are listed): design in peep.
  The human sketches, picks and edits there; you read and write the same
  document. Read `references/peep.md` first.
- **No peep**: design straight in the project's code, in a throwaway
  route or a story file, and look at it in the built-in browser.

Either way the steps are the same.

## Steps

1. Brief. Find out, from the request, AGENTS.md, the README or the code,
   and ask only what is missing, one question at a time
   (`references/brief.md`):
   - who uses it, on what device, how often, and in what mood;
   - the one job each screen exists for;
   - the real content (names, numbers, lengths), never lorem ipsum;
   - the framework and any design system already in the code;
   - light, dark or both (default: both).

2. Direction. One look, said in a sentence, before any pixel
   (`references/direction.md`):
   - a reference site or screenshot from the human is the direction for
     this whole session: read it as `references/style-reference.md`
     says, and make every new part match it;
   - an existing design system in the code wins over taste: extend it;
   - otherwise propose two or three distinct directions in one line
     each, and let the human pick.

3. Tokens before screens (`references/tokens.md`):
   - colors by role (bg, surface, text, muted, border, accent,
     on-accent, danger, ...), each with a light and a dark value; never
     pure #000 or #fff as a page background unless the direction asks;
   - check every text pair:

     ```bash
     python3 "${CLAUDE_SKILL_DIR}/scripts/contrast.py" tokens.json
     ```

     Body text 4.5:1, large text and UI parts 3:1, in both themes. Fix
     the token, not the screen.
   - a type scale with a reason (`scripts/type_scale.py`), two families
     at most, line heights per size;
   - a 4 px spacing grid, three or four corner sizes, two or three
     shadows, two or three durations with one easing.

4. Structure. Content and hierarchy first, style second
   (`references/layout-type.md`): what the eye hits first, second,
   third; one primary action per screen; group by meaning with space
   before lines and boxes. Rough it out in grey if the screen is new;
   in peep, read the human's sketch first (`peep_get_sketch`).

5. Build. Screens from components, components from tokens. Every
   value comes from a token; a one-off value is a finding. For each
   component, design every state in `references/components.md`:
   default, hover, focus-visible, active, disabled, loading, empty,
   error, long text, many items, one item. Follow
   `references/interaction.md` for forms, focus, touch targets and
   keyboard use, and `references/motion.md` for anything that moves.

6. Look at it. Take a picture of every screen you changed
   (`peep_screenshot`, or a browser screenshot) at the sizes that
   matter (phone 390, tablet 834, desktop 1440) and in both themes.
   Never describe a screen you have not looked at.

7. Critique. Go through `references/critique.md` and
   `references/anti-patterns.md` against the pictures. Fix what fails,
   look again. Say what you fixed; say what is left and why.

8. Show the human, one decision at a time: the screen, what you chose
   and the one question that most changes the result (in peep,
   `peep_ask` with two or three picks). Apply the answer, look again.

9. Build it into the product, only when the human says the design is
   right (`references/handoff.md`):
   - tokens become the project's CSS variables or theme file first;
   - components next, in the project's framework and conventions, with
     the same names as the design;
   - then the screens, from those components;
   - look at the built page next to the design picture, at the same
     sizes and themes, and fix any difference before calling it done.

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/check_drift.py" src/ --tokens tokens.css
   ```

   lists hard-coded colors, sizes and font stacks the tokens do not
   name. Each one is a token you forgot, or a value to replace.

10. Hand off to the feature-test skill on what you built, if it is
    installed: browser edge cases, keyboard, both themes.

## Rules that hold every time

- Real content. Long names, empty lists, errors and 0 / 1 / 1000 items
  are part of the design, not an afterthought.
- One accent, used for what to do next. Color never carries meaning
  alone.
- Everything from tokens. A new value means a new token, said out loud.
- Both themes, every time, checked by picture, not by assumption.
- Touch targets 44 px (24 px minimum on dense desktop UI), visible
  focus on everything that takes a key.
- Motion is short (under 300 ms for UI), eases out, never blocks input
  and stops under `prefers-reduced-motion`.
- Ask before changing the brand, the direction or the human's own
  edits. Never undo an edit the human made by hand without asking.
- No fake proof: no invented testimonials, logos, numbers or reviews in
  a design meant to ship. Placeholders say they are placeholders.

## Reply

Short: what changed, the pictures (or where they are), the open
decision. The reasoning lives in the design notes, not the chat.
