"""Tests for the ui-design skill: its scripts and its own files.

Run from the repo root: python3 -m unittest discover tests
"""

import contextlib
import importlib.util
import io
import json
import re
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL = REPO_ROOT / "skills" / "ui-design"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SKILL / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


contrast = load("contrast")
type_scale = load("type_scale")
check_drift = load("check_drift")


def run(module, argv):
    """(exit code, printed text) of a script's main()."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = module.main(argv)
    return code, out.getvalue()


class ParseColorTest(unittest.TestCase):
    def test_hex_forms(self):
        self.assertEqual(contrast.parse_color("#fff"), (255, 255, 255, 1.0))
        self.assertEqual(contrast.parse_color("#000000"), (0, 0, 0, 1.0))
        self.assertEqual(contrast.parse_color("#FF000080")[:3], (255, 0, 0))
        self.assertAlmostEqual(contrast.parse_color("#ff000080")[3], 128 / 255)

    def test_rgb_forms(self):
        self.assertEqual(contrast.parse_color("rgb(10, 20, 30)"), (10, 20, 30, 1.0))
        self.assertEqual(contrast.parse_color("rgb(10 20 30 / 50%)"), (10, 20, 30, 0.5))
        self.assertEqual(contrast.parse_color("rgba(0,0,0,0.25)"), (0, 0, 0, 0.25))

    def test_not_a_color(self):
        self.assertIsNone(contrast.parse_color("var(--x)"))
        self.assertIsNone(contrast.parse_color("16px"))
        self.assertIsNone(contrast.parse_color("#12"))


class RatioTest(unittest.TestCase):
    def ratio(self, a, b):
        return contrast.ratio(contrast.parse_color(a), contrast.parse_color(b))

    def test_known_values(self):
        self.assertAlmostEqual(self.ratio("#000", "#fff"), 21.0, places=2)
        self.assertAlmostEqual(self.ratio("#fff", "#fff"), 1.0, places=2)
        # #767676 on white is the classic 4.5:1 edge.
        self.assertAlmostEqual(self.ratio("#767676", "#ffffff"), 4.54, places=2)

    def test_order_does_not_matter(self):
        self.assertAlmostEqual(self.ratio("#2563eb", "#fff"), self.ratio("#fff", "#2563eb"))

    def test_alpha_text_is_laid_over_its_background(self):
        half = self.ratio("rgba(0,0,0,0.5)", "#fff")
        self.assertLess(half, 21)
        self.assertAlmostEqual(half, self.ratio("#808080", "#fff"), delta=0.1)


class ContrastFileTest(unittest.TestCase):
    def write(self, name, text):
        folder = tempfile.mkdtemp()
        path = Path(folder) / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_peep_document_shape(self):
        doc = {
            "tokens": {
                "colors": [
                    {"name": "bg", "light": "#ffffff", "dark": "#121316"},
                    {"name": "text", "light": "#16181d", "dark": "#eceef2"},
                    {"name": "muted", "light": "#c0c0c0", "dark": "#a2a9b4"},
                ]
            }
        }
        code, out = run(contrast, [self.write("doc.json", json.dumps(doc))])
        self.assertEqual(code, 1)
        self.assertIn("FAIL  light  muted on bg", out)
        self.assertIn("ok    dark   muted on bg", out)
        self.assertIn("ok    light  text on bg", out)

    def test_list_shape_passes(self):
        colors = [{"name": "bg", "light": "#fff", "dark": "#000"}, {"name": "text", "light": "#000", "dark": "#fff"}]
        code, out = run(contrast, [self.write("t.json", json.dumps(colors))])
        self.assertEqual(code, 0)
        self.assertIn("2 checked, 0 failing", out)

    def test_css_with_a_dark_media_query(self):
        css = """
        :root { --color-bg: #fcfcfa; --color-text: #16181d; --space-4: 16px; }
        :root[data-theme="dark"] { --color-bg: #121316; --color-text: #eceef2; }
        @media (prefers-color-scheme: dark) {
          :root:not([data-theme="light"]) { --color-bg: #121316; --color-text: #303030; }
        }
        """
        colors = contrast.colors_from_css(css)
        self.assertEqual(colors["bg"], {"light": "#fcfcfa", "dark": "#121316"})
        self.assertEqual(colors["text"]["light"], "#16181d")
        self.assertNotIn("space-4", colors)

    def test_dark_inside_not_is_light(self):
        css = ':root:not([data-theme="dark"]) { --bg: #fafafa; } [data-theme="dark"] { --bg: #101010; }'
        self.assertEqual(contrast.colors_from_css(css)["bg"], {"light": "#fafafa", "dark": "#101010"})

    def test_media_query_alone_gives_dark(self):
        css = ":root{--bg:#fff;--text:#111}@media (prefers-color-scheme: dark){:root{--bg:#111;--text:#222}}"
        colors = contrast.colors_from_css(css)
        self.assertEqual(colors["text"], {"light": "#111", "dark": "#222"})
        code, out = run(contrast, [self.write("t.css", css)])
        self.assertEqual(code, 1)
        self.assertIn("FAIL  dark   text on bg", out)

    def test_extra_pair_and_only(self):
        colors = [{"name": "a", "light": "#777", "dark": "#777"}, {"name": "b", "light": "#fff", "dark": "#000"}]
        path = self.write("t.json", json.dumps(colors))
        code, out = run(contrast, [path, "--no-defaults", "--pair", "a:b:3", "--only", "light"])
        self.assertEqual(code, 0)
        self.assertEqual(out.count("a on b"), 1)

    def test_nothing_to_check(self):
        path = self.write("t.json", json.dumps([{"name": "brand", "light": "#123", "dark": "#456"}]))
        code, out = run(contrast, [path])
        self.assertEqual(code, 2)
        self.assertIn("colors seen: brand", out)
        code, _ = run(contrast, [self.write("empty.json", "[]")])
        self.assertEqual(code, 2)
        code, _ = run(contrast, ["no/such/file.json"])
        self.assertEqual(code, 2)


class TypeScaleTest(unittest.TestCase):
    def test_sizes_grow_by_the_ratio(self):
        rows = type_scale.scale(16, 1.25, -2, 4)
        sizes = [size for _, size, _, _ in rows]
        self.assertEqual(sizes, [10, 13, 16, 20, 25, 31, 39])

    def test_line_heights(self):
        for _, size, height, _ in type_scale.scale(16, 1.333, -2, 8):
            self.assertGreaterEqual(height, size)
            self.assertEqual(height % 4, 0)
        self.assertEqual(type_scale.line_height(16), 24)

    def test_tracking_tightens(self):
        self.assertEqual(type_scale.tracking(16), 0)
        self.assertLess(type_scale.tracking(64), type_scale.tracking(32))

    def test_named_ratio_and_css(self):
        code, out = run(type_scale, ["--ratio", "minor-third", "--steps", "0", "2", "--css"])
        self.assertEqual(code, 0)
        self.assertIn("--font-step0: 16px;", out)
        self.assertIn("--font-step2: 23px;", out)

    def test_bad_ratio(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            type_scale.main(["--ratio", "huge"])
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            type_scale.main(["--ratio", "0.9"])


class DriftTest(unittest.TestCase):
    def kinds(self, line, allowed=()):
        return check_drift.scan_line(line, set(allowed) | check_drift.DEFAULT_ALLOWED)

    def test_colors(self):
        self.assertEqual(self.kinds("color: #333;"), [("color", "#333")])
        self.assertEqual(self.kinds("background: rgb(0 0 0 / 10%);"), [("color", "rgb(0 0 0 / 10%)")])
        self.assertEqual(self.kinds("color: var(--color-text, #333);"), [])

    def test_sizes(self):
        self.assertEqual(self.kinds("padding: 13px 1rem;"), [("padding", "13px"), ("padding", "1rem")])
        self.assertEqual(self.kinds("margin-top: 7px"), [("margin-top", "7px")])
        self.assertEqual(self.kinds("border-radius: var(--radius-md);"), [])
        self.assertEqual(self.kinds("border: 1px solid var(--color-border);"), [])
        self.assertEqual(self.kinds("width: 100%; height: 0;"), [])
        self.assertEqual(self.kinds("gap: 6px;", allowed={"6px"}), [])

    def test_not_sizes(self):
        # Property names that only contain a size word, and media queries.
        self.assertEqual(self.kinds("@media (max-width: 720px) {"), [("max-width", "720px")])
        self.assertEqual(self.kinds("transition: transform 120ms ease;"), [])
        self.assertEqual(self.kinds("z-index: 5;"), [])

    def test_fonts_and_tailwind(self):
        self.assertEqual(self.kinds("font-family: Inter, sans-serif;"), [("font-family", "Inter, sans-serif")])
        self.assertEqual(self.kinds("font-family: var(--font-body);"), [])
        self.assertEqual(
            self.kinds('<div class="p-[13px] bg-[#123456] text-[var(--x)]">'),
            [("color", "#123456"), ("tailwind", "p-[13px]"), ("tailwind", "bg-[#123456]")],
        )

    def test_skipped_lines(self):
        self.assertEqual(self.kinds("  --color-bg: #fff;"), [])
        self.assertEqual(self.kinds("color: #333; /* drift: ok */"), [])

    def test_scan_suggests_tokens_and_skips_folders(self):
        folder = Path(tempfile.mkdtemp())
        (folder / "tokens.css").write_text(":root { --color-text: #16181d; --space-4: 16px; }\n")
        (folder / "Card.svelte").write_text("<style>\n.card { color: #16181D; padding: 16px; margin: 3px; }\n</style>\n")
        (folder / "node_modules").mkdir()
        (folder / "node_modules" / "x.css").write_text("a { color: #f00; }\n")
        (folder / "notes.txt").write_text("color: #f00;\n")
        rows = check_drift.scan([str(folder)], str(folder / "tokens.css"))
        found = [(Path(f).name, n, kind, value, hint) for f, n, kind, value, hint in rows]
        self.assertEqual(
            found,
            [
                ("Card.svelte", 2, "color", "#16181D", "var(--color-text)"),
                ("Card.svelte", 2, "padding", "16px", "var(--space-4)"),
                ("Card.svelte", 2, "margin", "3px", ""),
            ],
        )
        code, out = run(check_drift, [str(folder), "--tokens", str(folder / "tokens.css")])
        self.assertEqual(code, 1)
        self.assertIn("3 hard-coded values", out)

    def test_clean_and_empty(self):
        folder = Path(tempfile.mkdtemp())
        (folder / "a.css").write_text(".a { color: var(--color-text); padding: var(--space-2); }\n")
        code, _ = run(check_drift, [str(folder)])
        self.assertEqual(code, 0)
        code, _ = run(check_drift, [str(Path(tempfile.mkdtemp()))])
        self.assertEqual(code, 2)


UPDATED = re.compile(r"^Updated: \d{4}-\d{2}-\d{2}", re.MULTILINE)
MENTIONED_FILE = re.compile(
    r"`((?:scripts|assets|references)/[\w.-]+)`|(?:\$\{CLAUDE_SKILL_DIR\}|<skill dir>)/((?:scripts|assets)/[\w.-]+)"
)


class SkillFilesTest(unittest.TestCase):
    def test_front_matter(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: ui-design\ndescription: "))
        self.assertLess(len(text.splitlines()), 500)

    def test_every_reference_has_an_updated_date(self):
        references = sorted((SKILL / "references").glob("*.md"))
        self.assertGreater(len(references), 5)
        for reference in references:
            self.assertRegex(reference.read_text(encoding="utf-8"), UPDATED, reference.name)

    def test_every_file_the_skill_names_exists(self):
        names = set()
        for document in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")]:
            for match in MENTIONED_FILE.finditer(document.read_text(encoding="utf-8")):
                names.add(match.group(1) or match.group(2))
        self.assertGreater(len(names), 8)
        for name in sorted(names):
            self.assertTrue((SKILL / name).exists(), name)

    def test_every_reference_is_named_by_the_skill(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for reference in sorted((SKILL / "references").glob("*.md")):
            self.assertIn(f"references/{reference.name}", skill, reference.name)

    def test_references_name_the_skill_folder_the_way_skill_md_defines(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("This skill's folder is `${CLAUDE_SKILL_DIR}`", skill)
        self.assertNotIn("<skill dir>/", skill)
        for reference in sorted((SKILL / "references").glob("*.md")):
            self.assertNotIn("CLAUDE_SKILL_DIR", reference.read_text(encoding="utf-8"), reference.name)


if __name__ == "__main__":
    unittest.main()
