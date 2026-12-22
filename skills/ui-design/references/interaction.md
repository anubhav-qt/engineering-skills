# Interaction, forms and access

Updated: 2026-12-22

Rules that make an interface work for everyone, with any input. Most
are invisible when done right and painful when missed.

## Keyboard and focus

- Everything that works with a pointer works with a keyboard, in a
  sensible order (the visual order).
- Focus is always visible (`:focus-visible`), never hidden behind a
  sticky header, never removed with `outline: none` without a
  replacement.
- Dialogs and menus trap focus while open and return it when closed.
  Escape closes them.
- Skip link to the main content on pages with long navigation.

## Pointer and touch

- Targets 44 by 44 px on touch (the visible part can be smaller; pad
  the hit area). 24 px minimum on dense desktop UI, with space around.
- Never rely on hover to reveal something essential: touch has no
  hover.
- `touch-action: manipulation` on controls to remove the double-tap
  delay; disable text selection only on drag handles.
- Drag always has a non-drag way too (buttons, a menu).

## Forms

- Labels above fields, visible always, one or two words. No hints
  under fields; no instructions in placeholders.
- One column. Group related fields; mark optional fields, not
  required ones, when most are required.
- The right input: `type="email"`, `inputmode="numeric"`,
  `autocomplete="one-time-code"`, `autocomplete` on every personal
  field. Paste always works.
- Validate on blur or submit, not on every key. Errors next to the
  field, in words that say how to fix it, and summarised at the top on
  submit. Keep what the user typed.
- The submit button stays enabled; on click it shows loading and
  blocks double submits. With something missing, a click moves to that
  field and shakes it.
- Enter submits single-line forms; Ctrl/Cmd+Enter submits text areas.

## Feedback

- Every action answers within 100 ms: a pressed state, a spinner, an
  optimistic update.
- A failed request is tried again by the app, a few times, waiting
  longer each time. Old content stays on the screen meanwhile. Never a
  "Try again" button.
- A spinner waits 150 to 300 ms before it shows, then stays at least
  300 ms, so fast answers never flash.
- What can be shared or reopened lives in the URL: tab, filter, page.
- Prefer undo to confirmation dialogs. Confirm only what cannot be
  undone, and name the thing ("Delete 3 invoices?").
- Status messages in a polite live region; errors that block in an
  assertive one, sparingly.

## Semantics and names

- Native elements first: `button` for actions, `a` for navigation,
  `label` for fields, headings in order, lists for lists, `table` for
  tables. ARIA only to fill gaps, and then follow its pattern fully.
- Icon-only buttons have an accessible name; decorative images have
  empty `alt`; meaningful images say what they show.
- Color is never the only signal: add an icon, text or pattern.
- Page language set; text resizes to 200% without loss; nothing breaks
  at 320 px wide.

## Content

- As few words as possible (`references/no-helper-text.md`). Buttons
  say what happens, in one or two words. Errors say what to do.
- Use the user's words, not the system's (no "null", "invalid
  payload", "Error 422").
- Numbers, dates and currencies in the user's locale.
