# A UI that explains itself

Updated: 2026-12-22

Helper text is any line that explains the UI: hints under fields,
subtitles under titles, captions under buttons, "Click here to...",
"No items yet. Add one to get started.", tips, notes, tours.

Do not write it. Each one marks a place where the design gave up.

## What to do instead

| You want to write | Do this |
| --- | --- |
| "No books yet. Add your first." | one big add tile, dashed, with a plus |
| "Use 8 letters or more" | accept any password; say it only as an error |
| "Format: DD/MM/YYYY" | a date picker, or read whatever is typed |
| "Drag files here to upload" | the drop zone lights up when a file comes near |
| "Saved automatically" | nothing; or a small tick that fades |
| "Press Cmd K to search" | key caps drawn inside the search box |
| "Choose a plan to continue" | the plans; the next button is there after a pick |
| "This cannot be undone" | make it undoable, with Undo right there |
| "Loading your data..." | the shape of the content, breathing |
| "Something went wrong. Try again" | try again quietly; then say what is wrong, briefly |
| a subtitle under a page title | a title that says it, or nothing |

## Show the thing

- Draw it: a piano for sound, key caps for shortcuts, the real color,
  the real font, a tiny version of the page.
- Same meaning, same look, every time. Pick one for each and keep it:
  a dashed tile with a plus adds; the accent means picked; breathing
  means busy; a shake says no; red only removes.
- Put a control next to what it changes, so it needs no name.
- An unclear icon is a wrong icon. Try a better one, then a one-word
  label. Never a sentence.

## Names on hover

- Icon buttons show their name after about 220 ms of rest, and the next
  one at once while the pointer moves along the row.
- One to three words, at most 32 letters, with the shortcut as key caps.
- A press hides it. It shows on keyboard focus too, and never holds
  anything people must know: touch has no hover.

## What stays

- **Labels** on form fields: one or two words, always visible.
- **Errors**: what is wrong and what to do, in a few words, next to it.
- **Names for screen readers**: every icon button has an `aria-label`,
  every field a `label`, every meaningful picture an `alt`. Less text on
  the screen means these matter more. An empty state's add tile is
  called "Add book", even though nobody sees it.
- **What the law or money needs**: the price, the fee, consent.
- **The content itself**: an article, a product, the words on a landing
  page that say what the thing is.

## Before you keep any line

Cover it with your hand. If a new person still knows what to do, delete
it. If not, change the design first, and keep the line only when no
design can say it: `ui-words: ok` in a comment, with the reason.
