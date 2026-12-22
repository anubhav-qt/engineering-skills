# Critique

Updated: 2026-12-22

Look at the pictures, not the code. Go through each list for every
screen you changed, at phone and desktop width, in both themes. Write a
finding only for what you can point at in a picture.

## First glance (3 seconds)

- [ ] It is obvious what this screen is for.
- [ ] The eye lands on the most important thing first.
- [ ] The primary action is the strongest thing that is clickable.
- [ ] It looks like the picked mockup, and like the other screens.
- [ ] At a quarter of its size, the main thing still stands out.
- [ ] One thing on it is worth remembering.

## Words

- [ ] No helper text, hint, subtitle or caption is left.
- [ ] Empty states show only the control that fills them.
- [ ] Every icon is clear without its hover name, and none sits next to
      a word that says the same.
- [ ] `scripts/check_ui_words.py` is clean, or each hit is explained.

## Shape and feel

- [ ] Every corner has the picked shape, avatars and focus rings too.
- [ ] Inner corners sit inside outer ones evenly.
- [ ] The motion fits the picked feel, and the page is whole with motion
      turned off.

## Hierarchy and layout

- [ ] At most three levels of emphasis are visible at once.
- [ ] Groups read as groups: space inside smaller than space between.
- [ ] Edges line up; nothing is off by a few pixels.
- [ ] Text lines are 45 to 75 characters; nothing runs edge to edge on
      desktop.
- [ ] Nothing is boxed that does not need a box.

## Type

- [ ] Two families at most; sizes come from the scale.
- [ ] Headings are not wrapped awkwardly (one word alone on a line).
- [ ] Labels are quieter than values; numbers line up.
- [ ] Body text 15 px or more; inputs 16 px.

## Color and contrast

- [ ] `scripts/contrast.py` passes on the tokens, both themes.
- [ ] One accent, used for action and focus.
- [ ] Color is never the only cue.
- [ ] Dark theme is designed: surfaces separate, accents adjusted.

## States and content

- [ ] Empty, loading, error, one, many and long-text versions exist
      for every data view changed.
- [ ] Every interactive part has hover, focus-visible, active and
      disabled.
- [ ] Bad data was tried: very long names, missing pictures, 1000 rows,
      a slow load, a failed load.
- [ ] Copy is short and specific, in the case the product uses.

## Touch, keyboard, motion

- [ ] Targets 44 px on touch layouts.
- [ ] Focus ring visible on every control, in both themes.
- [ ] Motion is short, eases out, and stops under reduced motion.

## Tokens and consistency

- [ ] Every value is a token (`scripts/check_drift.py` is clean, or
      each hit is explained).
- [ ] Repeated parts are instances of one component.
- [ ] `peep_check` (in peep) reports no issues.

## Rating findings

- **Blocker**: it fails the brief or access (contrast, keyboard,
  unreadable, broken at a size).
- **Major**: hierarchy or consistency is wrong; looks generated.
- **Minor**: polish (alignment, a spacing step, a word).

Fix blockers and majors before showing the human. List minors you left.
