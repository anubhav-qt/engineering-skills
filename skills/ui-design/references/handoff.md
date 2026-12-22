# Building the design into the product

Updated: 2026-12-22

Only when the human picked the design. The goal is a built page
that matches the design picture at every size and theme, written the
way the project already writes code.

## Order

1. **Read the project.** Framework, styling approach, component
   folder, naming, how existing components take props and emit events,
   how theming works today. Follow it; do not add a new styling system
   or component library without asking.
2. **Tokens.** Write the design's tokens into the project's theme
   source: a `tokens.css` with custom properties, the Tailwind theme,
   or the library's theme object. Keep the design's names. If tokens
   already exist, map and merge; ask before renaming existing ones.
3. **Fonts and icons.** Self-host fonts where the project does
   (`@font-face` with `font-display: swap`), else the provider link;
   one icon set, as components or a sprite.
4. **Components.** One file per design component, same name, props for
   the design's props, every designed state in CSS (`:hover`,
   `:focus-visible`, `:active`, `[disabled]`, `[aria-invalid]`,
   `[aria-busy]`). Native elements first.
5. **Screens.** Compose from the components. Layout with grid and flex,
   `gap`, and the spacing tokens. Real data wiring stays the project's;
   use the design's sample content only where data is not ready, and
   mark it.
6. **Compare.** Open the built page in the built-in browser at the
   design's sizes (390, 834, 1440) and both themes. Put it next to the
   design picture (`peep_screenshot`) and fix every difference you can
   see. Then run `scripts/check_drift.py` on the changed folder.

## Nothing dropped

List the parts of the picked mockup before you start, and tick each one
when it is built and looked at. A part you cannot build, or changed, is
named to the human with the reason. An easier version is a change: ask.

## peep's export

In peep, the Code view (or `peep_export` over MCP) gives a starting
point per framework: tokens CSS, a base CSS and one file per
screen. Use it as a reference for structure and values, then write the
real components in the project's conventions; do not paste generated
screens as-is into a codebase with its own patterns.

## Per framework

- **Svelte 5**: `$props()` for props, `{#snippet}` / `children` for
  slots, scoped `<style>` using the token variables, `class:` for
  states.
- **React**: function components, props typed, `className` with CSS
  modules or the project's approach, `forwardRef` where the project
  does, no inline style objects for design values.
- **Vue**: `<script setup>`, `defineProps`, scoped styles with the
  token variables.
- **Plain HTML**: semantic markup, one stylesheet with tokens, base,
  components, then pages.
- **Tailwind**: tokens in the theme, utility classes that name tokens
  (`bg-surface`, `p-4`), never arbitrary values like `p-[13px]`; extract
  a component when a class list repeats.

## Done means

- The built page matches the design pictures at each size and theme.
- Every state works with mouse, touch and keyboard.
- `check_drift.py` and `check_ui_words.py` are clean, or each hit is
  explained.
- The project's own checks pass (types, lint, tests).
- Hand off to feature-test if it is installed.
