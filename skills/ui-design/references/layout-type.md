# Layout, hierarchy and type

Updated: 2026-12-22

## Hierarchy first

Before styling, rank what is on the screen: what the eye should hit
first, second, third, and what can wait. Then spend contrast in that
order. Every means of emphasis (size, weight, color, position, space)
is a budget: if everything is bold, nothing is.

- One primary action per screen, visibly the strongest. Secondary
  actions quieter (outline or plain text), destructive ones apart.
- Headings say what the section is for, in words the user would use.
- De-emphasise with color (muted) before size; emphasise with weight
  before size.
- Labels are quieter than the values they label.

## Space does the grouping

- Related things closer together than unrelated things (proximity
  beats boxes). Space inside a group smaller than space between groups,
  by at least one step on the scale.
- Prefer space, then a hairline, then a background tint, then a border,
  then a shadow. Each step is louder.
- Do not box everything: cards inside cards inside panels is noise.

## Grids and alignment

- Align to a few strong edges. Left-aligned text for anything longer
  than a line; centered only for short, single blocks.
- Content width: 640 to 720 px for reading, wider for tables and
  dashboards. Let tables scroll inside their box on phones; do not
  shrink text to fit.
- Use CSS grid for page structure, flex for rows of things, `gap`
  instead of margins between siblings.

## Responsive, on purpose

- Design the phone and the widest screen; check the sizes between.
  Breakpoints come from where the content breaks, not from devices.
- On phones: one column, primary action reachable by thumb, nav
  collapses to what is used most, side panels become tabs or sheets.
- Use `dvh` for full-height layouts (mobile browser bars), and respect
  safe areas (`env(safe-area-inset-*)`).

## Type in use

- One case for headings, buttons and labels: the one the product
  already uses, or sentence case when new. No ALL CAPS lines above
  headings.
- Avoid widows in headings (`text-wrap: balance`) and orphans in
  paragraphs (`text-wrap: pretty`).
- Truncate with an ellipsis only where the full text is reachable
  (tooltip, detail view). Never truncate the thing users scan for.
- Numbers: tabular in tables, right-aligned when compared, units close
  to the number, thousands separated.
- Use real punctuation: curly quotes, en dashes for ranges, the
  ellipsis character, a non-breaking space between a number and its
  unit.

## Images and icons

- One icon set, one stroke width, one size grid (16, 20, 24).
- An icon or a word, never both for the same thing. An icon earns its
  place on a control everyone knows by its picture (close, search, play)
  or where a word does not fit. Names, menus, cards, headings and
  diagram boxes are words alone.
- An icon alone has an accessible name and shows that name on hover.
- Images have a fixed aspect ratio box so layout does not jump, and a
  designed empty or loading state.
