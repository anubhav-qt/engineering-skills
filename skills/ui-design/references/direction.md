# A visual direction

Updated: 2026-12-22

Generic interfaces come from defaults: the framework's font, a blue
button, a gradient, cards in a grid. A direction replaces the defaults
on purpose and is applied everywhere.

## Show it, do not describe it

People cannot pick a look from words. Build it:

1. Take the one screen that matters most, with its real content.
2. Make two or three versions of it that differ in kind (layout, type,
   density, color), not in shade: one safe, one bold, one unexpected.
   All of them keep the corners and feel already picked.
3. Put them on one throwaway page with a small switcher, or in peep.
   They must work: hover, press, both themes, phone width.
4. Look at each yourself first and fix what is off.
5. Show the pictures, one line on what each is best at, and ask which.
   Mix two only if the human asks.
6. Delete the page and the versions that lost. Write the winner in
   `docs/design.md` as one sentence.

If the project already has a look, make one mockup in that look and
change only what the request needs.

## The sentence

It names a tone and what follows from it:

- "Quiet black and white: the interface has no color, so the books do."
- "Paper tool: warm white, ink blue, a monospace for labels, hairlines."
- "Dense instrument: small type, tight grid, color only for status."
- "Editorial: a serif display face, big size jumps, wide margins."

When a later choice is not covered, extend the sentence.

## Where a good idea comes from

- **The subject.** What does this thing look like in the real world? A
  music app has keys, strings and dots; a reader has paper and spines.
  Start there, not from other apps' screens.
- **Three peers.** Look at three good products for the same people. Note
  what they all do (keep it: people know it) and what none does (your
  chance).
- **One bold thing.** One element people remember. Everything around it
  stays quiet.

## Matching an audience

| Audience and use | Lean towards |
| --- | --- |
| Experts, all day | density, small type, keyboard, quiet color |
| First time, once | calm, large type, one action per screen |
| Money, health, legal | sober color, clear numbers |
| Children, games, hobbies | color, shape and motion with character |
| Developers | monospace accents, real code |

## Type and color

- The display face is the voice: choose it first. The body face must
  read well at 14 to 17 px. Two families at most.
- Skip the faces every generated UI uses (Inter, Roboto, Arial, plain
  system-ui) unless the product already has them.
- Pure black, pure white, warm paper or cool gray: each is fine as a
  choice, none as a default.
- One accent with a job. More colors only for status or for the content.
