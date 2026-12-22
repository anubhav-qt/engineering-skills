# Components and their states

Updated: 2026-12-22

A component is finished when every state is designed, not when the
default looks good. Build components from tokens, name them like the
code will (`Button`, `TextField`, `AppointmentRow`), and give them
props for what changes (label, icon, tone, size).

## States every interactive part has

| State | What it shows |
| --- | --- |
| default | at rest |
| hover | pointer over it (desktop only, never the only cue) |
| focus-visible | keyboard focus: a 2 px ring in the accent, offset 2 px, on every theme |
| active / pressed | while pressed: slightly darker or scaled 0.97 |
| disabled | avoid it: hide what cannot be used, or keep it on and let a press shake and point at what is missing |
| loading | keeps its size; breathes or spins, input blocked |
| selected / on | for toggles, tabs, rows: more than color alone |

## States every data view has

- empty: only the control that fills it, big and in the middle (a
  dashed tile with a plus, or two large icons for add and browse). No
  text, no sad picture;
- loading: skeletons the shape of the content, not a centered spinner
  on a blank page;
- error: the app tries again by itself and keeps what it has on the
  screen. If that fails, a few plain words where the content would be.
  Keep the user's input;
- one item, many items, too many (pagination or virtual scroll);
- long text: 40-letter names, long words, other languages.

## The common set, and what makes each good

- **Button**: verb first ("Save changes", not "OK"); 40 to 48 px tall
  on touch; primary, secondary, quiet, danger; icon optional on the
  left; width from content, full width only in narrow forms.
- **Text field**: one or two word label, always visible; no hint; error
  below in danger color with an icon, 16 px text, 44 px tall, the right
  `type`, `autocomplete` and `inputmode`. Accept every sensible format
  instead of explaining one.
- **Select, combobox**: native `select` unless search or rich options
  are needed; keyboard and screen reader behavior from the ARIA
  pattern if custom.
- **Checkbox, radio, switch**: the label is part of the hit area;
  switches act at once, checkboxes wait for a submit.
- **Card**: one idea, one primary link (the whole card clickable only
  if there is just one action); no shadows on shadows.
- **List row, table row**: consistent heights, hover tint, the main
  value strongest, actions on the right, revealed on hover on desktop
  but always reachable by keyboard and on touch.
- **Navigation**: the current place is marked, labels short, the most
  used items first; on phones, a bottom bar for 3 to 5 top places.
- **Dialog**: for decisions that block; the title says the decision and
  no line under it repeats it; close (X) always in the same corner; the
  height does not jump between its tabs; the
  safe button is the default, Escape closes, focus is trapped and
  returns to where it came from.
- **Toast**: for news that needs no action; never the only place an
  error appears; polite live region; undo instead of "are you sure"
  where possible.
- **Tabs, segmented control**: for views of the same thing; arrow keys
  move between them.
- **Tooltip**: the control's name, one to three words, on hover and
  focus. Never an explanation (`references/no-helper-text.md`).
- **Chip, tag**: only when it can be pressed or removed. A plain word
  does not need a box around it.

## Making a component in peep

Build it once in a screen, then `peep_make_component` (text inside
becomes props) or `peep_create_component` from a fresh tree. Place
instances, not copies. Show the component's states side by side in a
frame named after it, so the human can review them together.
