
### UI

- Every UI component lives in `{{components_dir}}/`. Reuse one before
  making a new one.
- `docs/design.md` holds the look: corners, feel, and every rule the
  human gave. Follow it, and add each new correction to it.
- A new screen starts as a mockup the human can look at. Write its real
  code after they pick.
- No helper text anywhere: no hints, subtitles, captions, tips or text in
  empty states. The UI explains itself with icons, shape, place and
  motion. Errors are the exception: a few words, next to the problem.
- No icon next to a word that already says it.
- Every icon button has an `aria-label`, and shows its short name on
  hover.
- The app tries a failed request again by itself. No "Try again" button.
- Test every input field and button yourself in a browser, with every
  edge case you can think of: empty, too long, odd characters, double
  clicks, disabled states, fast repeats. Use your own built-in browser
  first if you have one. Only if you do not, use an outside real browser.
