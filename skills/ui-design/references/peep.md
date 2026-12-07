# Working in peep

Updated: 2026-12-07

peep is a local design tool with an MCP server
(`http://127.0.0.1:4100/mcp`). The human sketches on a whiteboard,
edits screens and tokens, and chats; you read and change the same
design through the `peep_*` tools. Everything you do shows up live in
their app.

Connect once from the project folder:

```bash
claude mcp add --transport http peep http://127.0.0.1:4100/mcp
```

## Start of a session

1. `peep_projects`: which project is open in the app. Work in that one
   unless the human names another.
2. `peep_get_design`: tokens, text styles, components, style guide, and
   every frame's node tree. Read it before changing anything.
3. `peep_references`: the session's style guide and references. If
   there is one, it is the direction (`references/style-reference.md`).
4. `peep_get_selection` when the human says "this" or "here";
   `peep_get_sketch` when they drew something.

## Talking in peep

When the human wants to talk inside peep, not in the terminal:

- `peep_wait_for_message` waits for their next message (with the
  selection). Do what it asks, answer with `peep_reply`, then wait
  again. Keep replies to a line or two; the design is the answer.
- `peep_ask` puts a question with two or three picks at the top of
  their screen. Use it for the one decision that matters most; the
  answer arrives through `peep_wait_for_message`.
- `peep_show` brings a frame or node into view on their board.
- `peep_draw` draws on the sketch board (Board Script) to explain a
  layout idea or mark something up.

## Making things

- Tokens first: `peep_set_tokens` (colors with light and dark values,
  fonts, text styles, space, radius, shadows).
- Screens: `peep_create_frame` with a device (phone, tablet, laptop,
  desktop) and a root tree. Root boxes use tokens:
  `var(--color-bg)`, `var(--space-4)`, text styles by name.
- Changes: `peep_add_node`, `peep_update_node`, `peep_replace_node`,
  `peep_move_node`, `peep_delete`. Prefer small changes over replacing
  a whole frame the human has edited.
- Components: `peep_make_component` from a node, or
  `peep_create_component` from a new tree; then place instances.
- Style from a site: `peep_add_reference` with a URL, then
  `peep_set_style_guide` with the direction sentence, rules and tokens.

## Checking

- `peep_screenshot` after every change you want to talk about. Look at
  it before saying anything about the screen.
- `peep_check` for broken references, unknown tokens, missing labels
  and contrast; fix what it lists.

## Building it

`peep_export` gives the design as Svelte, React or HTML files (tokens
CSS, base CSS, one file per screen), or writes them into a folder. It is
a starting point for `references/handoff.md`, not code to paste as-is.

## Respect the human's edits

The human edits the same document by hand. Read the design again
before a change if time has passed, never replace a frame wholesale
after they touched it, and ask before undoing anything they did.
