# Tokens

Updated: 2026-12-22

Tokens are the named values every screen and component uses. Set them
before screens: changing a token later changes everything at once, and
a design with no tokens cannot be built faithfully.

## Colors, by role

Name colors by what they do, never by what they look like
(`accent`, not `blue-500`). A good minimum set:

| Role | Used for |
| --- | --- |
| `bg` | the page |
| `surface` | cards, panels, inputs on a tinted page |
| `text` | body and headings |
| `muted` | secondary text, placeholders, icons at rest |
| `border` | hairlines, input borders, dividers |
| `accent` | the next action, links, focus ring, selection |
| `on-accent` | text and icons on accent |
| `danger` | destructive actions, errors |

Add `success`, `warning`, `accent-soft` (tinted backgrounds) only when
a screen needs them.

Each role has a light and a dark value. Dark is its own design, not an
inversion:

- pick pure black or a lifted dark (#0a0a0b to #1d1c19) on purpose:
  black for pictures, books and OLED screens, lifted for tools with many
  layers. Surfaces get lighter as they rise;
- long text on black is off-white (#ece6da), to cut glare;
- accents get lighter and less saturated so they keep contrast without
  vibrating;
- shadows mostly disappear; use lighter surfaces or borders for depth.

## Contrast, checked

WCAG 2.2 AA, in both themes:

- body text on its background: 4.5:1;
- large text (24 px, or 18.7 px bold) and UI parts (borders of inputs,
  icons that carry meaning, focus rings): 3:1;
- placeholder text is text: 4.5:1 if it says anything needed.

```bash
python3 "<skill dir>/scripts/contrast.py" tokens.css
```

reads a list of `{name, light, dark}` colors (peep's token format, or
any JSON in that shape) or a CSS file with custom properties, checks
the usual pairs (text on bg, muted on bg, text on surface, on-accent on
accent, accent on bg, danger on bg) and any `--pair fg:bg:ratio` you
add. It exits 1 if a pair fails.

## Type

- A scale from a ratio: 1.2 (minor third) for dense apps, 1.25 for most
  products, 1.333 or more for editorial and marketing.

  ```bash
  python3 "<skill dir>/scripts/type_scale.py" --base 16 --ratio 1.25 --steps -2 6
  ```

  prints sizes rounded to whole pixels, with a suggested line height
  for each (tighter as size grows).
- Name text styles by role: `display`, `title`, `heading`, `body`,
  `label`, `caption`, `code`. Each has a family, size, line height,
  weight and tracking.
- Body 15 to 18 px on the web, 16 px minimum on inputs (iOS zooms
  below that). Line length 45 to 75 characters.
- Tighten tracking on large display sizes (-0.01 to -0.03 em); open it
  slightly on small uppercase labels (0.04 to 0.08 em).
- Tabular numbers (`font-variant-numeric: tabular-nums`) wherever
  numbers line up.

## Space, corners, depth, motion

- Spacing on a 4 px grid: 4, 8, 12, 16, 24, 32, 48, 64, 96. Name them
  (`space-1` ...) and use only these.
- Corners: three or four sizes, in the shape the human picked;
  squircles unless they said otherwise. `references/shape.md` has the
  values and the fallback.
- Shadows: two or three, each with a light and dark value. Prefer one
  soft shadow plus a 1 px border over heavy shadows.
- Motion: two or three durations (120, 200, 320 ms) and one ease-out
  curve. `references/motion.md` says when.

## In code

Tokens become CSS custom properties, one block per theme:

```css
:root { --color-bg: #fcfcfa; --color-text: #16181d; --space-4: 16px; }
:root[data-theme="dark"] { --color-bg: #121316; --color-text: #eceef2; }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) { --color-bg: #121316; --color-text: #eceef2; }
}
```

Tailwind projects map them in the theme config; component libraries
through their theme provider. One source of truth either way.
