# Designing like a reference

Updated: 2026-12-07

The human gives a site URL or a screenshot and says "like this". The
reference becomes the style guide for the whole session: every new
screen and component should look like it belongs to that product, not
like a copy of its pages.

## Reading a site

1. In peep: `peep_add_reference` with the URL. It returns the colors,
   fonts, corner sizes, shadows and CSS variables it found, and a
   picture.
2. Without peep: open the site in the built-in browser and read the
   computed styles of real elements (body, h1, h2, p, a, button,
   input, card-like boxes, nav) with `javascript_tool`:
   `getComputedStyle(el)` for `color`, `background-color`,
   `font-family`, `font-size`, `font-weight`, `line-height`,
   `letter-spacing`, `border-radius`, `box-shadow`, `padding`, `gap`.
   Also read `:root` custom properties: many sites name their tokens.
3. Take a picture of the page at desktop and phone width.

## Reading a screenshot

Look at it closely and write down, with your best estimate:

- background, surface, text, muted text, border, accent colors (pick
  pixel values when you can zoom; say "estimated" when you cannot);
- type: serif or sans or mono, x-height, weight contrast, the size
  ratio between headings and body, letter spacing on labels;
- shape: corner sizes (sharp, 4, 8, 12, 16, pill), borders or not;
- depth: flat, hairline, soft shadow, hard offset shadow;
- density: spacing between blocks relative to text size;
- details: icon style (stroke width, fill), image treatment,
  dividers, how buttons and inputs are drawn.

## From what you read to tokens

- Map what you found to roles (bg, surface, text, muted, border,
  accent, on-accent, danger), not to the site's own variable names.
- Make the dark (or light) twin yourself if the reference has only one
  theme: same hue and character, recomputed lightness, contrast
  checked.
- Fonts: use the same family if it is free to use (Google Fonts, open
  licence); otherwise the closest free face, and say which.
- Write the style guide: a one-sentence direction and 5 to 10 rules
  ("buttons are 40 px tall, pill-shaped, sentence case", "cards have a
  1 px border and no shadow"). In peep: `peep_set_style_guide`.

## Cohesion, not copying

- New components follow the rules: a date picker for a site that has
  none is drawn with its corners, borders, type and spacing.
- Never copy the reference's logo, illustrations, photos, copy or
  brand name into the design. The look is a reference; the content is
  the human's.
- When a rule and the brief disagree (the reference uses 12 px gray
  body text and the brief is for older readers), the brief wins: say so.
