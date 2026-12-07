#!/usr/bin/env python3
"""Check the contrast of a design's color tokens, in light and dark.

    contrast.py tokens.json [--pair fg:bg:ratio ...] [--only light|dark]
    contrast.py src/tokens.css

The file is either:

- JSON: a list of {"name", "light", "dark"} colors, or an object with
  that list under "colors", or a peep document with it under
  "tokens.colors";
- CSS: custom properties. Blocks whose selector mentions "dark" give
  the dark values, all others the light ones. `--color-text` and
  `--text` both become the color "text".

It checks the usual pairs when both colors exist (text and muted on bg
and surface, on-accent on accent, accent and danger on bg), plus every
--pair. Colors with alpha are laid over the pair's background first.

The ratio is WCAG 2's: 4.5 for body text, 3 for large text and UI parts.

Exit codes: 0 every pair passes, 1 a pair fails, 2 nothing could be
checked (no file, no colors, or no pair found).
"""

import argparse
import json
import re
import sys
from pathlib import Path

DEFAULT_PAIRS = [
    ("text", "bg", 4.5),
    ("muted", "bg", 4.5),
    ("text", "surface", 4.5),
    ("muted", "surface", 4.5),
    ("on-accent", "accent", 4.5),
    ("accent", "bg", 3.0),
    ("danger", "bg", 4.5),
]

HEX = re.compile(r"^#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$", re.IGNORECASE)
RGB = re.compile(r"^rgba?\(\s*([^)]*)\)$", re.IGNORECASE)
CSS_PROPERTY = re.compile(r"--([\w-]+)\s*:\s*([^;]+);?")


def parse_color(text):
    """(r, g, b, a) with r, g, b in 0..255 and a in 0..1, or None."""
    value = text.strip().lower()
    match = HEX.match(value)
    if match:
        digits = match.group(1)
        if len(digits) in (3, 4):
            digits = "".join(c * 2 for c in digits)
        alpha = int(digits[6:8], 16) / 255 if len(digits) == 8 else 1.0
        return (int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16), alpha)
    match = RGB.match(value)
    if match:
        parts = [p for p in re.split(r"[\s,/]+", match.group(1)) if p]
        if len(parts) not in (3, 4):
            return None
        try:
            channels = [
                float(p[:-1]) * 2.55 if p.endswith("%") else float(p) for p in parts[:3]
            ]
            alpha = 1.0
            if len(parts) == 4:
                alpha = float(parts[3][:-1]) / 100 if parts[3].endswith("%") else float(parts[3])
        except ValueError:
            return None
        return (*[max(0.0, min(255.0, c)) for c in channels], max(0.0, min(1.0, alpha)))
    if value == "white":
        return (255, 255, 255, 1.0)
    if value == "black":
        return (0, 0, 0, 1.0)
    return None


def over(top, bottom):
    """Lay a color with alpha over an opaque one."""
    alpha = top[3]
    return tuple(top[i] * alpha + bottom[i] * (1 - alpha) for i in range(3)) + (1.0,)


def luminance(color):
    def channel(c):
        c = c / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in color[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(foreground, background):
    """The WCAG 2 contrast ratio of two parsed colors."""
    if background[3] < 1:
        background = over(background, (255, 255, 255, 1.0))
    if foreground[3] < 1:
        foreground = over(foreground, background)
    lighter, darker = sorted((luminance(foreground), luminance(background)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def colors_from_json(data):
    """{name: {"light": text, "dark": text}} from the supported JSON shapes."""
    if isinstance(data, dict):
        if isinstance(data.get("tokens"), dict):
            data = data["tokens"]
        data = data.get("colors", [])
    out = {}
    for item in data if isinstance(data, list) else []:
        if isinstance(item, dict) and "name" in item:
            out[str(item["name"])] = {
                "light": str(item.get("light", "")),
                "dark": str(item.get("dark", item.get("light", ""))),
            }
    return out


def css_blocks(text):
    """(context, body) for each block of declarations in CSS.

    The context is the block's selector with the preludes of the blocks
    around it (an @media query), so a dark query reaches its rules.
    """
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    stack, out, start = [], [], 0
    for index, char in enumerate(text):
        if char == "{":
            stack.append(text[start:index].strip().split(";")[-1].strip())
            start = index + 1
        elif char == "}":
            body = text[start:index]
            if stack:
                if "--" in body:
                    out.append((" ".join(stack), body))
                stack.pop()
            start = index + 1
    return out


def is_dark(context):
    """A context selects dark unless "dark" appears only inside :not()."""
    return "dark" in re.sub(r":not\([^)]*\)", "", context.lower())


def colors_from_css(text):
    """{name: {"light", "dark"}} from custom properties in CSS."""
    light, dark = {}, {}
    for context, body in css_blocks(text):
        target = dark if is_dark(context) else light
        for name, value in CSS_PROPERTY.findall(body):
            if parse_color(value) is None:
                continue
            if name.startswith("color-"):
                name = name[len("color-"):]
            target.setdefault(name, value.strip())
    out = {}
    for name in sorted(set(light) | set(dark)):
        out[name] = {"light": light.get(name, dark.get(name)), "dark": dark.get(name, light.get(name))}
    return out


def load(path):
    text = Path(path).read_text(encoding="utf-8")
    if path.lower().endswith(".css"):
        return colors_from_css(text)
    return colors_from_json(json.loads(text))


def parse_pair(text):
    parts = text.split(":")
    if len(parts) != 3:
        raise argparse.ArgumentTypeError("a pair is fg:bg:ratio, like text:bg:4.5")
    try:
        need = float(parts[2])
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a ratio: {parts[2]}") from None
    return (parts[0], parts[1], need)


def check(colors, pairs, modes):
    """Rows of (mode, fg, bg, ratio or None, need, note)."""
    rows = []
    for fg, bg, need in pairs:
        if fg not in colors or bg not in colors:
            continue
        for mode in modes:
            top = parse_color(colors[fg][mode] or "")
            bottom = parse_color(colors[bg][mode] or "")
            if top is None or bottom is None:
                rows.append((mode, fg, bg, None, need, "not a color this script reads"))
                continue
            rows.append((mode, fg, bg, ratio(top, bottom), need, ""))
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", help="tokens JSON or a CSS file")
    parser.add_argument("--pair", action="append", type=parse_pair, default=[], help="fg:bg:ratio")
    parser.add_argument("--only", choices=["light", "dark"], help="check one theme")
    parser.add_argument("--no-defaults", action="store_true", help="check only --pair")
    args = parser.parse_args(argv)

    try:
        colors = load(args.file)
    except (OSError, ValueError) as error:
        print(f"could not read {args.file}: {error}")
        return 2
    if not colors:
        print(f"no colors found in {args.file}")
        return 2

    pairs = ([] if args.no_defaults else DEFAULT_PAIRS) + args.pair
    modes = [args.only] if args.only else ["light", "dark"]
    rows = check(colors, pairs, modes)
    if not rows:
        print("no pair found: name the colors text, bg, accent ... or add --pair fg:bg:ratio")
        print("colors seen: " + ", ".join(sorted(colors)))
        return 2

    failed = 0
    for mode, fg, bg, value, need, note in rows:
        if value is None:
            print(f"?     {mode:5}  {fg} on {bg}: {note}")
            continue
        ok = value >= need
        failed += 0 if ok else 1
        mark = "ok  " if ok else "FAIL"
        print(f"{mark}  {mode:5}  {fg} on {bg}: {value:.2f} (needs {need:g})")
    print(f"{len(rows)} checked, {failed} failing")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
