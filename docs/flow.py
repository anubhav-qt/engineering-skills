# /// script
# requires-python = ">=3.9"
# dependencies = ["fonttools", "brotli"]
# ///
"""Draw the README picture: docs/flow-dark.svg and docs/flow-light.svg.

    uv run docs/flow.py

A change goes from kickoff to SHIP-IT. On the way it fails once, is fixed,
and passes. To add a skill: a place in NODES, its wires in WIRES and its
moments in NODE_STORY and WIRE_STORY.
"""

import io
import math
import urllib.request
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

FONT_URL = "https://cdn.jsdelivr.net/npm/@fontsource-variable/figtree@5.3.0/files/figtree-latin-wght-normal.woff2"
FONT_WEIGHT = 550
FONT_SIZE = 25

WIDTH = 1700
HEIGHT = 700
NODE_HEIGHT = 84
GRID = 26
LOOP_SECONDS = 15

TOP, MIDDLE, BOTTOM = 140, 350, 560

THEMES = {
    "dark": {
        "canvas": "#0a0a0b", "grid": "#26272a", "node": "#1a1b1e", "line": "#2a2b2f", "wire": "#55575d",
        "ink": "#f4f8fc", "bead": "#ffffff", "plan": "#b388ff", "build": "#8fa2f2",
        "ok": "#81c995", "danger": "#f28b82",
    },
    "light": {
        "canvas": "#f1f3f7", "grid": "#cdd5e2", "node": "#ffffff", "line": "#d4dae4", "wire": "#95a0b2",
        "ink": "#111520", "bead": "#ffffff", "plan": "#7c3aed", "build": "#445ce0",
        "ok": "#1b7f46", "danger": "#c62828",
    },
}

# name: (middle x, middle y, width)
NODES = {
    "kickoff": (167, MIDDLE, 150),
    "ui-design": (387, TOP, 170),
    "logger": (625, TOP, 150),
    "evals": (860, TOP, 150),
    "your code": (506, MIDDLE, 170),
    "feature-test": (860, MIDDLE, 200),
    "debug": (683, BOTTOM, 150),
    "full-test": (1195, TOP, 270),
    "security": (1195, MIDDLE, 270),
    "visibility-handling": (1195, BOTTOM, 270),
    "SHIP-IT": (1538, MIDDLE, 150),
}


def side(name, where):
    """The middle of one side of a node."""
    x, y, width = NODES[name]
    offsets = {
        "left": (-width / 2, 0),
        "right": (width / 2, 0),
        "top": (0, -NODE_HEIGHT / 2),
        "bottom": (0, NODE_HEIGHT / 2),
    }
    return (x + offsets[where][0], y + offsets[where][1])


def corners(*points):
    return [tuple(point) for point in points]


def make_wires():
    """name: the corners a wire passes, from its start to its arrow."""
    code_x = NODES["your code"][0]
    merge_y = (TOP + MIDDLE) / 2 - 6
    test_x = NODES["feature-test"][0]
    fan_out = 1010
    fan_in = 1394
    wires = {
        "plan": corners(side("kickoff", "right"), side("your code", "left")),
        "design": corners(side("ui-design", "bottom"), (NODES["ui-design"][0], merge_y), (code_x, merge_y), side("your code", "top")),
        "log": corners(side("logger", "bottom"), (NODES["logger"][0], merge_y), (code_x, merge_y), side("your code", "top")),
        "test": corners(side("your code", "right"), side("feature-test", "left")),
        "golden": corners(side("evals", "bottom"), side("feature-test", "top")),
        "fail": corners(side("feature-test", "bottom"), (test_x, BOTTOM), side("debug", "right")),
        "fix": corners(side("debug", "left"), (code_x, BOTTOM), side("your code", "bottom")),
    }
    for name in ("full-test", "security", "visibility-handling"):
        row = NODES[name][1]
        start = side("feature-test", "right")
        end = side("SHIP-IT", "left")
        if row == MIDDLE:
            wires["to " + name] = corners(start, side(name, "left"))
            wires["from " + name] = corners(side(name, "right"), end)
            continue
        wires["to " + name] = corners(start, (fan_out, MIDDLE), (fan_out, row), side(name, "left"))
        wires["from " + name] = corners(side(name, "right"), (fan_in, row), (fan_in, MIDDLE), end)
    return wires


WIRES = make_wires()

CHECKS = ("full-test", "security", "visibility-handling")

# What happens when, in seconds: (start, end, color).
NODE_STORY = {
    "kickoff": [(0.2, 1.2, "plan")],
    "ui-design": [(1.6, 2.6, "build")],
    "logger": [(1.6, 2.6, "build")],
    "your code": [(1.8, 3.6, "build"), (6.4, 7.2, "build")],
    "evals": [(6.8, 7.8, "build")],
    "feature-test": [(4.3, 5.2, "danger"), (7.9, 9.0, "ok")],
    "debug": [(5.3, 6.1, "build")],
    "full-test": [(9.4, 11.0, "ok")],
    "security": [(9.4, 11.0, "ok")],
    "visibility-handling": [(9.4, 11.0, "ok")],
    "SHIP-IT": [(11.5, 14.4, "ok")],
}
WIRE_STORY = {
    "plan": [(0.9, 1.9, "plan")],
    "design": [(2.2, 3.1, "build")],
    "log": [(2.2, 3.1, "build")],
    "test": [(3.4, 4.4, "build"), (7.0, 8.0, "build")],
    "golden": [(7.4, 8.0, "build")],
    "fail": [(4.9, 5.5, "danger")],
    "fix": [(5.9, 6.6, "build")],
}
for check in CHECKS:
    WIRE_STORY["to " + check] = [(8.6, 9.6, "ok")]
    WIRE_STORY["from " + check] = [(10.6, 11.7, "ok")]


# Shapes


def number(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def squircle(x, y, width, height, corner):
    """A box whose corners are quarters of a superellipse."""
    centers = (
        (x + width - corner, y + height - corner, 0),
        (x + corner, y + height - corner, 90),
        (x + corner, y + corner, 180),
        (x + width - corner, y + corner, 270),
    )
    points = []
    for center_x, center_y, start in centers:
        for step in range(0, 91, 9):
            angle = math.radians(start + step)
            reach_x = math.copysign(abs(math.cos(angle)) ** 0.5, math.cos(angle))
            reach_y = math.copysign(abs(math.sin(angle)) ** 0.5, math.sin(angle))
            points.append(f"{number(center_x + corner * reach_x)} {number(center_y + corner * reach_y)}")
    return "M" + "L".join(points) + "Z"


def towards(start, end, distance):
    share = distance / math.dist(start, end)
    return (start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share)


def place(point):
    return f"{number(point[0])} {number(point[1])}"


def wire_path(points, radius=18):
    path = "M" + place(points[0])
    for before, corner, after in zip(points, points[1:], points[2:]):
        path += f"L{place(towards(corner, before, radius))}Q{place(corner)} {place(towards(corner, after, radius))}"
    return path + "L" + place(points[-1])


def arrow_path(points, size=11):
    """A filled arrow head whose tip is the wire's end."""
    tip = points[-1]
    back = towards(tip, points[-2], size)
    side_x = (tip[1] - back[1]) * 0.55
    side_y = (back[0] - tip[0]) * 0.55
    left = (back[0] + side_x, back[1] + side_y)
    right = (back[0] - side_x, back[1] - side_y)
    return f"M{place(tip)}L{place(left)}L{place(right)}Z"


# Words


def load_font():
    with urllib.request.urlopen(FONT_URL, timeout=30) as response:
        font = TTFont(io.BytesIO(response.read()))
    return instantiateVariableFont(font, {"wght": FONT_WEIGHT})


def word_path(font, word, middle_x, middle_y):
    """The word as an outline around a middle point, so the picture needs no font."""
    glyphs = font.getGlyphSet()
    names = font.getBestCmap()
    scale = FONT_SIZE / font["head"].unitsPerEm
    baseline = middle_y + font["OS/2"].sxHeight * scale / 2 + 1
    letters = [glyphs[names[ord(letter)]] for letter in word]
    x = middle_x - sum(glyph.width for glyph in letters) * scale / 2
    path = SVGPathPen(glyphs, ntos=number)
    for glyph in letters:
        glyph.draw(TransformPen(path, (scale, 0, 0, -scale, x, baseline)))
        x += glyph.width * scale
    return path.getCommands()


# Motion


def share_of_loop(seconds):
    return number(seconds / LOOP_SECONDS * 100) + "%"


def show_rule(name, start, end):
    """Fade in at start and out by end."""
    return (
        f"@keyframes {name}{{0%,{share_of_loop(start)}{{opacity:0}}{share_of_loop(start + 0.25)}{{opacity:1}}"
        f"{share_of_loop(end)}{{opacity:1}}{share_of_loop(end + 0.35)},100%{{opacity:0}}}}"
    )


def travel_rule(name, start, end):
    """Run along the wire from start to end, seen only on the way."""
    return (
        f"@keyframes {name}{{0%,{share_of_loop(start)}{{offset-distance:0%;opacity:0;animation-timing-function:cubic-bezier(.36,0,.2,1)}}"
        f"{share_of_loop(start + 0.01)}{{opacity:1}}"
        f"{share_of_loop(end)}{{offset-distance:100%;opacity:1}}{share_of_loop(end + 0.1)},100%{{offset-distance:100%;opacity:0}}}}"
    )


# Drawing


def draw_wire(name, colors):
    points = WIRES[name]
    line = points[:-1] + [towards(points[-1], points[-2], 9)]
    return (
        f'<path d="{wire_path(line)}" fill="none" stroke="{colors["wire"]}" stroke-width="2"/>'
        f'<path d="{arrow_path(points)}" fill="{colors["wire"]}"/>'
    )


def draw_beads(name, colors, rules):
    parts = []
    for index, (start, end, color) in enumerate(WIRE_STORY[name]):
        motion = f"b{list(WIRE_STORY).index(name)}{'ab'[index]}"
        rules.append(travel_rule(motion, start, end))
        style = f"offset-path:path('{wire_path(WIRES[name])}');animation-name:{motion}"
        parts.append(
            f'<g class="move" style="{style}"><circle r="9" fill="{colors[color]}" filter="url(#glow)"/>'
            f'<circle r="4.5" fill="{colors[color]}"/><circle r="2.6" fill="{colors["bead"]}"/></g>'
        )
    return "".join(parts)


def draw_node(name, font, colors, rules):
    x, y, width = NODES[name]
    left = x - width / 2
    top = y - NODE_HEIGHT / 2
    box = squircle(left, top, width, NODE_HEIGHT, 30)
    is_skill = name != "your code"
    border = f'stroke="{colors["line"]}"'
    fill = colors["node"]
    if not is_skill:
        border = f'stroke="{colors["wire"]}" stroke-dasharray="7 6"'
        fill = colors["canvas"]
    parts = [f'<path d="{box}" fill="{fill}" {border} stroke-width="2"/>']
    for index, (start, end, color) in enumerate(NODE_STORY[name]):
        motion = f"n{list(NODES).index(name)}{'ab'[index]}"
        rules.append(show_rule(motion, start, end))
        parts.append(
            f'<g class="move" style="animation-name:{motion}"><path d="{squircle(left - 5, top - 5, width + 10, NODE_HEIGHT + 10, 35)}" '
            f'fill="none" stroke="{colors[color]}" stroke-opacity=".24" stroke-width="8"/>'
            f'<path d="{box}" fill="none" stroke="{colors[color]}" stroke-width="3"/></g>'
        )
    parts.append(f'<path d="{word_path(font, name, x, y)}" fill="{colors["ink"]}"/>')
    return "".join(parts)


def draw(theme, font):
    colors = THEMES[theme]
    rules = [
        f".move{{opacity:0;animation:{LOOP_SECONDS}s linear infinite}}",
        "@media(prefers-reduced-motion:reduce){.move{display:none}}",
    ]
    wires = "".join(draw_wire(name, colors) for name in WIRES)
    beads = "".join(draw_beads(name, colors, rules) for name in WIRE_STORY)
    nodes = "\n".join(draw_node(name, font, colors, rules) for name in NODES)
    board = squircle(1, 1, WIDTH - 2, HEIGHT - 2, 70)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="A change goes from kickoff through your code to feature-test. A failure goes to debug and back. Then full-test, security and visibility-handling check it, and SHIP-IT gets it ready to merge.">
<style>{"".join(rules)}</style>
<defs>
<pattern id="grid" width="{GRID}" height="{GRID}" patternUnits="userSpaceOnUse"><circle cx="{GRID / 2}" cy="{GRID / 2}" r="1.3" fill="{colors["grid"]}"/></pattern>
<filter id="glow" x="-150%" y="-150%" width="400%" height="400%"><feGaussianBlur stdDeviation="5"/></filter>
</defs>
<path d="{board}" fill="{colors["canvas"]}"/>
<path d="{board}" fill="url(#grid)" stroke="{colors["line"]}" stroke-width="2"/>
{wires}
{beads}
{nodes}
</svg>
"""


def main():
    font = load_font()
    folder = Path(__file__).resolve().parent
    for theme in THEMES:
        target = folder / f"flow-{theme}.svg"
        target.write_text(draw(theme, font), encoding="utf-8")
        print(f"wrote {target.name}")


if __name__ == "__main__":
    main()
