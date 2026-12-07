# Critique

Updated: 2026-12-07

Look at the pictures, not the code. Go through each list for every
screen you changed, at phone and desktop width, in both themes. Write a
finding only for what you can point at in a picture.

## First glance (3 seconds)

- [ ] It is obvious what this screen is for.
- [ ] The eye lands on the most important thing first.
- [ ] The primary action is the strongest thing that is clickable.
- [ ] It looks like the direction sentence, and like the other screens.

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
- [ ] Dark theme is designed: lifted surfaces, no pure black, accents
      adjusted.

## States and content

- [ ] Empty, loading, error, one, many and long-text versions exist
      for every data view changed.
- [ ] Every interactive part has hover, focus-visible, active and
      disabled.
- [ ] Copy is specific, in sentence case, with real content.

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
