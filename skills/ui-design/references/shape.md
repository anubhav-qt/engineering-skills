# Corners

Updated: 2026-12-22

One shape for the whole product: buttons, inputs, cards, dialogs, menus,
pictures, avatars, toggles, chips, focus rings. One round button among
squircles looks like a mistake.

## The question

Ask once: "Which corners?" with these picks, each shown as a small
picture or on the mockup when you can.

| Pick | Looks | Good for |
| --- | --- | --- |
| Squircles (default) | smooth, like an iPhone icon | almost everything |
| Sharp | pointed rectangles and squares | editorial, brutalist, dense tools |
| Barely rounded | 2 to 4 px | documents, tables, serious tools |
| Cut corners | a small diagonal cut | games, hardware, sci-fi |

The human may name something else: circles and pills, or blobs. Follow it
everywhere the same way.

## Squircles in CSS

A squircle needs about 1.4 times the radius of a round corner to look
the same size. Give both, so a browser without `corner-shape` still gets
a good corner:

```css
:root {
  --corner-sm: 8px;
  --corner-md: 10px;
  --corner-lg: 14px;
  --corner-xl: 20px;
}

@supports (corner-shape: squircle) {
  :root {
    --corner-sm: 11px;
    --corner-md: 14px;
    --corner-lg: 20px;
    --corner-xl: 28px;
  }
  *, ::before, ::after {
    corner-shape: squircle;
  }
}
```

- Works in Chrome and Edge 139+ and Safari 27.3+. Not in Firefox: it
  gets the round corner. Do not add a script to fake it.
- Borders, outlines, shadows and `overflow: hidden` follow the shape.
- `corner-shape` does nothing without a `border-radius`.
- Avatars, icon buttons and toggles: `border-radius: 50%` with the
  squircle on gives a full squircle, not a circle.
- Only things that turn or measure stay true circles: spinners, progress
  rings, clock faces.
- `clip-path` with an SVG path only when Firefox must match too; it cuts
  off borders and shadows.

Inner corner = outer corner minus the padding between them, never below
the smallest size.

## Elsewhere

- SwiftUI: `RoundedRectangle(cornerRadius: 14, style: .continuous)`.
- Sharp: set every corner token to 0, and keep the tokens.
- Cut: `corner-shape: bevel`, 6 to 12 px, with small round corners for
  browsers without it.
