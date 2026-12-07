#!/usr/bin/env python3
"""Print a type scale from a base size and a ratio.

    type_scale.py --base 16 --ratio 1.25 --steps -2 6 [--css]

--ratio takes a number or a name: minor-second 1.067, major-second
1.125, minor-third 1.2, major-third 1.25, perfect-fourth 1.333,
augmented-fourth 1.414, perfect-fifth 1.5, golden 1.618.

Each size is rounded to a whole pixel, with a line height that tightens
as the size grows (rounded to a 4 px grid) and a tracking hint for
large sizes. --css prints custom properties instead of a table.
"""

import argparse
import sys

RATIOS = {
    "minor-second": 1.067,
    "major-second": 1.125,
    "minor-third": 1.2,
    "major-third": 1.25,
    "perfect-fourth": 1.333,
    "augmented-fourth": 1.414,
    "perfect-fifth": 1.5,
    "golden": 1.618,
}


def parse_ratio(text):
    if text in RATIOS:
        return RATIOS[text]
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"not a ratio: {text} (a number, or one of {', '.join(RATIOS)})"
        ) from None
    if value <= 1:
        raise argparse.ArgumentTypeError("the ratio must be above 1")
    return value


def line_height(size):
    """A line height in px: loose for body, tight for display."""
    if size <= 18:
        factor = 1.5
    elif size <= 24:
        factor = 1.35
    elif size <= 36:
        factor = 1.2
    elif size <= 56:
        factor = 1.1
    else:
        factor = 1.0
    height = max(4, round(size * factor / 4) * 4)
    while height < size:
        height += 4
    return height


def tracking(size):
    """Letter spacing in em: tighter as type grows."""
    if size >= 48:
        return -0.025
    if size >= 32:
        return -0.015
    if size >= 24:
        return -0.01
    return 0.0


def scale(base, ratio, low, high):
    """Rows of (step, size, line height, tracking), sizes deduplicated."""
    rows = []
    seen = set()
    for step in range(low, high + 1):
        size = round(base * ratio**step)
        if size in seen or size <= 0:
            continue
        seen.add(size)
        rows.append((step, size, line_height(size), tracking(size)))
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", type=float, default=16, help="body size in px (default 16)")
    parser.add_argument("--ratio", type=parse_ratio, default=1.25, help="number or name")
    parser.add_argument("--steps", type=int, nargs=2, default=[-2, 6], metavar=("LOW", "HIGH"))
    parser.add_argument("--css", action="store_true", help="print custom properties")
    args = parser.parse_args(argv)

    low, high = sorted(args.steps)
    rows = scale(args.base, args.ratio, low, high)
    if args.css:
        for step, size, lh, track in rows:
            name = f"step-{step}" if step < 0 else f"step{step}"
            print(f"--font-{name}: {size}px; --line-{name}: {lh}px;" + (f" --tracking-{name}: {track}em;" if track else ""))
        return 0
    print(f"base {args.base:g}px, ratio {args.ratio:g}")
    print("step  size  line  tracking")
    for step, size, lh, track in rows:
        print(f"{step:>4}  {size:>4}  {lh:>4}  {track:g}em")
    return 0


if __name__ == "__main__":
    sys.exit(main())
