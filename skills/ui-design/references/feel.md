# Feel

Updated: 2026-12-22

The second question: "Which feel?"

- **Cinematic**: smooth, moving, memorable, like the sites on Awwwards.
- **Calm**: quiet, instant, easy for everyone, like Google, Claude,
  Apple.

Put first the one that fits what the screen is for:

| The screen is there to | Put first |
| --- | --- |
| win someone over: landing page, portfolio, launch | cinematic |
| be an experience: a game, a story, a show | cinematic |
| get work done: app, dashboard, settings, checkout | calm |
| be read: docs, articles | calm |

One product can have both: a cinematic front page and a calm app behind
it. Same tokens, so it still reads as one product.

## Cinematic

- One idea carries the page, taken from the product itself: its real
  screen, its material, its sound. A page with one great moment beats a
  page where everything moves.
- Plan it like a film: what is seen first, what it turns into, where it
  rests. One idea per screen.
- Smooth, not slow: 400 to 900 ms for the big moments, a long soft
  landing (`cubic-bezier(0.22, 1, 0.36, 1)`), and nothing waits for it.
- Use what the browser has first:
  - `animation-timeline: view()` ties motion to scrolling. New in every
    main browser since October 2026, so wrap it in `@supports`;
  - view transitions carry an element from one page or state to the
    next. Between states since October 2025; between pages since
    December 2026.
- GSAP (free, its own license), Lenis (MIT) and Motion (MIT) do more.
  Ask before adding one, and load it only on the page that uses it.
- Scrolling stays the reader's: never trap it, slow it or skip a
  section. Keys, find-in-page and links to a section must still work.
- No loading screen in front of the page. The main text and picture are
  there at once; motion joins after. Aim for LCP under 2.5 s and nothing
  jumping.
- Give the phone its own version of the big moment.

Awwwards itself scores design 40%, usability 30%, creativity 20% and
content 10% (awwwards.com/about-evaluation). A beautiful site that is
slow or hard to use loses.

## Calm

- Everything answers at once. Motion only shows where a thing came from
  or went: 120 to 250 ms, small moves.
- What people do a hundred times a day does not animate at all.
- Known patterns in known places. The new idea goes into the work, not
  into the menu.
- Few things on the screen, big targets, strong contrast. One quiet
  color for what is picked or next.
- Quality shows in the details: lines that meet, numbers that line up,
  a press that feels like a press.

## Both

Under `prefers-reduced-motion`, cinematic pages become still pages that
show everything. Test that version too: nothing may stay hidden waiting
for a scroll.
