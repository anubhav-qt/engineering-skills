#!/usr/bin/env python3
"""List hard-coded design values that should be tokens.

    check_drift.py <files or folders> [--tokens tokens.css] [--allow 1px ...]

Reads .css, .scss, .less, .svelte, .vue, .jsx, .tsx and .html files and
lists, with file and line:

- colors: hex, rgb(), hsl(), oklch() written as values;
- sizes: px and rem values in spacing, size, radius and font-size
  properties (padding, margin, gap, inset, width, height, border-radius,
  font-size, line-height, letter-spacing ...);
- font stacks: font-family written out;
- Tailwind arbitrary values: p-[13px], bg-[#123456], text-[15px].

Lines that define custom properties (--name: value) are token
definitions and are skipped, as is the --tokens file itself. With
--tokens, a value equal to a token's value is shown with the var() to
use instead.

0, 1px and 100% are allowed (hairlines and full sizes); --allow adds
more. A comment `drift: ok` on a line skips that line.

Exit codes: 0 nothing found, 1 values found, 2 no file to read.
"""

import argparse
import re
import sys
from pathlib import Path

EXTENSIONS = {".css", ".scss", ".less", ".svelte", ".vue", ".jsx", ".tsx", ".html"}
SKIPPED_FOLDERS = {"node_modules", ".git", "dist", "build", ".svelte-kit", ".next", "target", "vendor"}

COLOR = re.compile(
    r"#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3,4}\b|\b(?:rgba?|hsla?|oklch|oklab|lab|lch)\([^)]*\)"
)
SIZE_PROPERTIES = (
    "padding|margin|gap|row-gap|column-gap|inset|top|right|bottom|left|width|height|"
    "min-width|min-height|max-width|max-height|border-radius|font-size|line-height|"
    "letter-spacing|outline-offset"
)
SIZE_DECLARATION = re.compile(
    r"(?<![\w-])((?:" + SIZE_PROPERTIES + r")(?:-(?:top|right|bottom|left|inline|block)(?:-(?:start|end))?)?)\s*:\s*([^;}{\"'`]+)"
)
SIZE_VALUE = re.compile(r"(?<![\w.-])-?\d*\.?\d+(?:px|rem)\b")
FONT_FAMILY = re.compile(r"(?<![\w-])font-family\s*:\s*([^;}{]+)")
TAILWIND = re.compile(r"(?<![\w-])[a-z]+(?:-[a-z]+)*-\[([^\]\s]+)\]")
TOKEN_DEFINITION = re.compile(r"^\s*--[\w-]+\s*:")
CUSTOM_PROPERTY = re.compile(r"--([\w-]+)\s*:\s*([^;]+);?")
DEFAULT_ALLOWED = {"0", "0px", "1px", "100%"}


def normal(value):
    """A value in a form two spellings can be compared in."""
    value = value.strip().lower().replace(" ", "")
    match = re.fullmatch(r"#([0-9a-f]{3})", value)
    if match:
        value = "#" + "".join(c * 2 for c in match.group(1))
    return value


def token_values(path):
    """{normal value: "--name"} from a CSS file's custom properties."""
    text = Path(path).read_text(encoding="utf-8")
    out = {}
    for name, value in CUSTOM_PROPERTY.findall(text):
        out.setdefault(normal(value), f"--{name}")
    return out


def files_under(paths):
    for path in paths:
        path = Path(path)
        if path.is_file():
            yield path
        elif path.is_dir():
            for child in sorted(path.rglob("*")):
                if child.suffix in EXTENSIONS and child.is_file() and not (set(child.parts) & SKIPPED_FOLDERS):
                    yield child


def scan_line(line, allowed):
    """(kind, value) pairs for the drift in one line."""
    if "drift: ok" in line or TOKEN_DEFINITION.match(line):
        return []
    hits = []
    stripped = re.sub(r"var\([^)]*\)", "", line)
    for match in COLOR.finditer(stripped):
        hits.append(("color", match.group(0)))
    for match in SIZE_DECLARATION.finditer(stripped):
        for value in SIZE_VALUE.findall(match.group(2)):
            if normal(value).lstrip("-") not in allowed:
                hits.append((match.group(1), value))
    for match in FONT_FAMILY.finditer(stripped):
        value = match.group(1).strip()
        if value and not value.startswith(("inherit", "var(")):
            hits.append(("font-family", value))
    for match in TAILWIND.finditer(line):
        value = match.group(1)
        if not value.startswith("var(") and normal(value) not in allowed:
            hits.append(("tailwind", match.group(0)))
    seen = set()
    unique = []
    for hit in hits:
        if hit not in seen:
            seen.add(hit)
            unique.append(hit)
    return unique


def scan(paths, tokens_path=None, allowed=None):
    """Rows of (file, line number, kind, value, suggestion)."""
    allowed = {normal(a) for a in (allowed or set())} | DEFAULT_ALLOWED
    tokens = token_values(tokens_path) if tokens_path else {}
    skip = Path(tokens_path).resolve() if tokens_path else None
    rows = []
    for path in files_under(paths):
        if skip and path.resolve() == skip:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            for kind, value in scan_line(line, allowed):
                bare = value.split("[", 1)[-1].rstrip("]") if kind == "tailwind" else value
                name = tokens.get(normal(bare))
                rows.append((str(path), number, kind, value, f"var({name})" if name else ""))
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", help="files or folders to read")
    parser.add_argument("--tokens", help="the CSS file that defines the tokens")
    parser.add_argument("--allow", nargs="*", default=[], help="values that are fine as they are")
    args = parser.parse_args(argv)

    files = list(files_under(args.paths))
    if not files:
        print("no file to read: give a folder or files with a UI extension")
        return 2
    try:
        rows = scan(args.paths, args.tokens, set(args.allow))
    except OSError as error:
        print(f"could not read the tokens: {error}")
        return 2
    for path, number, kind, value, suggestion in rows:
        hint = f"  use {suggestion}" if suggestion else ""
        print(f"{path}:{number}: {kind} {value}{hint}")
    print(f"{len(files)} files read, {len(rows)} hard-coded values")
    return 1 if rows else 0


if __name__ == "__main__":
    sys.exit(main())
