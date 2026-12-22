# Motion

Updated: 2026-12-22

Motion explains change: where something came from, what it became,
that an action was received. If it explains nothing, leave it out.

This page is about the UI itself, in every product. The big moments of a
cinematic page follow `references/feel.md` on top of it.

Before adding one, say its purpose in a word (from, became, received,
busy, no) and how often people will see it. A hundred times a day: none.

## When to animate

- Yes: something appears, disappears or moves (menus, dialogs, toasts,
  list items added or removed), a state changes (toggle, tab), an
  action is received (press).
- No: things the user does a hundred times a day by keyboard (command
  palettes, fast navigation) should feel instant; skip or shorten the
  animation there.
- Never: to decorate, to make waiting feel longer, or on large areas
  of text.

## How it should feel

- Short: 120 to 200 ms for small UI (buttons, menus, tooltips), 200 to
  320 ms for larger moves (dialogs, sheets, page transitions). Over
  400 ms feels slow in a UI.
- Ease out for things entering or responding
  (`cubic-bezier(0.23, 1, 0.32, 1)` or similar): fast start, soft
  landing. Ease in only for things leaving for good. Linear only for
  continuous motion (spinners, progress).
- Start close: scale from 0.95 to 0.98, not from 0; move 4 to 8 px, not
  across the screen. Fade together with the move.
- Grow from where it came from: a menu opens from its button
  (`transform-origin` at the trigger); a dialog can grow from center.
- Press feedback: `scale(0.97)` on `:active`, about 100 ms.
- Exits faster than entries.

## Make it cheap and interruptible

- Animate `transform` and `opacity` only; not `width`, `height`, `top`,
  `left` or `box-shadow` on large areas.
- Prefer CSS transitions for state changes: they reverse cleanly when
  interrupted. Keyframes restart from the beginning.
- Name what changes: `transition: transform 160ms`, never
  `transition: all`.
- Never block input while something animates.
- Stagger lists by 20 to 40 ms per item, capped (the 10th item should
  not wait half a second).

## Respect the user

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

Keep opacity fades if they help understanding; remove movement,
parallax, zooms and auto-playing motion.

## Meaning

One motion, one meaning, across the product: breathing is busy, a shake
says no, growing from a button belongs to that button.

## Tokens

Two or three durations (`fast` 120, `base` 200, `slow` 320) and one
easing (`ease-out`) as tokens. A new curve or duration is a design
decision, not a tweak.
