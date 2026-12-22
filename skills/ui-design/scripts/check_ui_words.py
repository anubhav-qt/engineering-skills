#!/usr/bin/env python3
"""List words a UI should not need, and icon buttons with no name.

    check_ui_words.py <files or folders> [--words 6]

Reads .svelte, .vue, .jsx, .tsx, .astro and .html files and lists:

- helper text: a sentence of 6 words or more shown on the screen, any
  text in an element classed hint, helper, description, subtitle or
  caption, and props like description="..." or helperText="...";
- long labels: a title, data-tip or tooltip over 32 letters;
- retry buttons: the app should try again by itself;
- nameless icon buttons: a button or link with no text and no
  aria-label, which a screen reader cannot say.

Errors and warnings (role="alert", or a class saying error, danger or
warning) are left alone. So are articles, code and headings: this is for
app screens, not for reading pages. Put `ui-words: ok` in a comment on
the same line or the line above to keep a line, and say why.

A line is a lead: look at the screen before you change it. Text built in
code, like {saving ? "..." : "..."}, is not read: look for it yourself.
Exit codes: 0 nothing found, 1 something found, 2 no file to read.
"""

import argparse
import re
import sys
from pathlib import Path

EXTENSIONS = {".svelte", ".vue", ".jsx", ".tsx", ".astro", ".html"}
SKIPPED_FOLDERS = {"node_modules", ".git", "dist", "build", ".svelte-kit", ".next", "target", "vendor"}
KEEP_MARK = "ui-words: ok"
LONGEST_LABEL = 32

VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
RAW_TAGS = {"script", "style"}
READING_TAGS = {"article", "blockquote", "code", "pre", "title", "textarea", "h1", "h2", "h3", "h4", "h5", "h6"}
INLINE_TAGS = {"a", "b", "strong", "em", "i", "u", "kbd", "mark", "code", "span"}

TAG_START = re.compile(
    r"""
    < (?:
        (?P<closing>/)
        # After a word, <x is a TypeScript type, like useState<string> ...
      | (?<! [\w)\]] < )
        # ... unless x is a tag that often sits inside a sentence.
      | (?= (?: a|b|br|em|i|img|input|kbd|span|strong ) [\s/>] )
    )
    (?P<name> [A-Za-z][\w.:-]* )
    """,
    re.VERBOSE,
)
COMMENTS = (
    re.compile(r"<!--.*?-->", re.DOTALL),
    re.compile(r"(?<![\w\"'])/\*.*?\*/", re.DOTALL),
    re.compile(r"(?:(?<=\s)|^)//\s.*$", re.MULTILINE),
)
HELPER_CLASS = re.compile(r"\b(?:hint|helper|help-?text|description|subtitle|sub-?text|caption)s?\b", re.IGNORECASE)
WARNING_CLASS = re.compile(r"\b(?:is-)?(?:error|danger|warning|warn|alert)\b", re.IGNORECASE)
HELPER_PROP = re.compile(
    r"(?<![\w-])(description|hint|helperText|helper|helpText|subtitle|subtext|caption|emptyText)=[\"']([^\"']+)[\"']"
)
PLACEHOLDER_PROP = re.compile(r"(?<![\w-])placeholder=\"([^\"]+)\"")
LABEL_PROP = re.compile(r"(?<![\w-])(title|data-tip|data-tooltip|tooltip)=\"([^\"]+)\"")
CLASS_VALUE = re.compile(r"(?<![\w-])class(?:Name)?=(?:\"([^\"]*)\"|'([^']*)'|\{([^}]*)\})")
NAME_PROP = re.compile(r"(?<![\w-]):?(?:aria-label|aria-labelledby|title)=")
PICTURE_NAME = re.compile(r"(?<![\w-])alt=(?:\"([^\"]+)\"|\{)")
RETRY = re.compile(r"^(?:try again|retry|reload)[.!]?$", re.IGNORECASE)
ONLY_A_STRING = re.compile(r"^\s*[\"'`]([^\"'`]*)[\"'`]\s*$")
# Stands between texts that are never on the screen together, like {:else}.
BREAK = "\x1f"


class Element:
    def __init__(self, name, attributes, line):
        self.name = name
        self.attributes = attributes
        self.line = line
        self.text = ""
        self.shows_a_value = False
        # What is open in this element's own content: braces and a quote.
        self.depth = 0
        self.quote = ""
        self.code = ""

    def classes(self):
        match = CLASS_VALUE.search(self.attributes)
        if match is None:
            return ""
        return match.group(1) or match.group(2) or match.group(3) or ""

    def add_content(self, raw):
        """Keep the text people see; drop {code}, even when tags split it."""
        opened_here = False
        for letter in raw:
            if self.depth == 0:
                if letter == "{":
                    self.depth = 1
                    self.code = ""
                    opened_here = True
                else:
                    self.text += letter
                continue
            self.code += letter
            if self.quote:
                if letter == self.quote:
                    self.quote = ""
            elif letter in "\"'`":
                self.quote = letter
            elif letter == "{":
                self.depth += 1
            elif letter == "}":
                self.depth -= 1
                if self.depth == 0 and opened_here:
                    self.end_of_code(self.code[:-1])

    def end_of_code(self, code):
        if code[:1] in ("#", ":", "/"):
            self.text += BREAK
            return
        literal = ONLY_A_STRING.match(code)
        if literal:
            self.text += literal.group(1)
            return
        self.shows_a_value = True
        self.text += " "

    def texts(self):
        """Each text that can be on the screen, tidied."""
        found = []
        for part in self.text.split(BREAK):
            tidy = " ".join(part.split())
            if tidy:
                found.append(tidy)
        return found


def skip_braces(text, start):
    """The place just past the } that closes the { at start."""
    depth = 0
    quote = ""
    for place in range(start, len(text)):
        letter = text[place]
        if quote:
            if letter == quote:
                quote = ""
        elif letter in "\"'`":
            quote = letter
        elif letter == "{":
            depth += 1
        elif letter == "}":
            depth -= 1
            if depth == 0:
                return place + 1
    return len(text)


def tag_end(text, start):
    """The place of the > that ends a tag, past any > in quotes or braces."""
    place = start
    while place < len(text):
        letter = text[place]
        if letter == ">":
            return place
        if letter == "{":
            place = skip_braces(text, place)
            continue
        if letter in "\"'":
            closing = text.find(letter, place + 1)
            if closing == -1:
                return len(text)
            place = closing
        place += 1
    return len(text)


def count_words(text):
    return len(re.findall(r"[^\W\d_][\w'\u2019-]*", text))


def without_comments(text):
    """Drop comments but keep their line breaks, so line numbers stay right."""

    def blank(match):
        return "\n" * match.group(0).count("\n")

    for pattern in COMMENTS:
        text = pattern.sub(blank, text)
    return text


class Scanner:
    """Walks the tags of one file and collects findings as (line, message)."""

    def __init__(self, text, most_words):
        self.text = without_comments(text)
        self.most_words = most_words
        self.stack = []
        self.findings = []

    def line_at(self, place):
        return self.text.count("\n", 0, place) + 1

    def add(self, element, message):
        self.findings.append((element.line, message))

    def is_left_alone(self, element):
        for part in self.stack + [element]:
            if part.name in READING_TAGS:
                return True
            if 'role="alert"' in part.attributes or WARNING_CLASS.search(part.classes()):
                return True
        return False

    def check_props(self, element):
        for name, value in HELPER_PROP.findall(element.attributes):
            if count_words(value) > 2:
                self.add(element, f'helper text: {name}="{value}"')
        for value in PLACEHOLDER_PROP.findall(element.attributes):
            if count_words(value) >= self.most_words:
                self.add(element, f'helper text: placeholder="{value}"')
        for name, value in LABEL_PROP.findall(element.attributes):
            if "{" not in value and len(value) > LONGEST_LABEL:
                self.add(element, f'long label: {name}="{value}" ({len(value)} letters)')

    def check_button(self, element):
        if element.name not in ("button", "a"):
            return
        texts = element.texts()
        for text in texts:
            if RETRY.match(text):
                self.add(element, f'retry button: "{text}"; try again by itself instead')
        attributes = element.attributes
        has_name = NAME_PROP.search(attributes) or "{..." in attributes or "aria-hidden" in attributes
        if not texts and not element.shows_a_value and not has_name:
            self.add(element, f"nameless {element.name}: add an aria-label")

    def check_text(self, element):
        if self.is_left_alone(element):
            return
        is_helper = bool(HELPER_CLASS.search(element.classes()))
        for text in element.texts():
            count = count_words(text)
            if count >= self.most_words or (is_helper and count > 2):
                self.add(element, f'helper text: "{text}"')

    def finish(self, element):
        """Check an element whose closing tag was reached."""
        self.check_button(element)
        parent = None
        if self.stack:
            parent = self.stack[-1]
        if parent and element.name in INLINE_TAGS and parent.depth == 0 and parent.text.strip():
            # Part of the sentence around it, which is checked as a whole.
            parent.text += " " + element.text
            return
        self.check_text(element)
        for around in self.stack:
            if around.name in ("button", "a"):
                around.text += BREAK + element.text
                around.shows_a_value = around.shows_a_value or element.shows_a_value
                break

    def close(self, name):
        if name not in [element.name for element in self.stack]:
            return
        while self.stack:
            element = self.stack.pop()
            self.finish(element)
            if element.name == name:
                return

    def note_picture(self, attributes):
        """A picture with alt text names the button it is in."""
        if self.stack and PICTURE_NAME.search(attributes):
            for element in self.stack:
                element.shows_a_value = True

    def scan(self):
        place = 0
        while True:
            match = TAG_START.search(self.text, place)
            if match is None:
                break
            if self.stack:
                self.stack[-1].add_content(self.text[place : match.start()])
            end = tag_end(self.text, match.end())
            place = end + 1
            if match.group("closing"):
                self.close(match.group("name"))
                continue
            name = match.group("name")
            attributes = self.text[match.end() : end]
            element = Element(name, attributes, self.line_at(match.start()))
            self.check_props(element)
            if name in RAW_TAGS:
                closing = re.compile(rf"</{name}\s*>").search(self.text, place)
                if closing is None:
                    break
                place = closing.end()
                continue
            if name in VOID_TAGS or attributes.rstrip().endswith("/"):
                self.note_picture(attributes)
                continue
            self.stack.append(element)
        while self.stack:
            self.close(self.stack[-1].name)
        return sorted(set(self.findings))


def is_kept(lines, number):
    """True when the finding's line, or the one above, carries the keep mark."""
    for line in lines[max(0, number - 2) : number]:
        if KEEP_MARK in line:
            return True
    return False


def scan_text(text, most_words=6):
    lines = text.splitlines()
    found = []
    for number, message in Scanner(text, most_words).scan():
        if not is_kept(lines, number):
            found.append((number, message))
    return found


def files_in(paths):
    found = []
    for path in paths:
        if path.is_file():
            found.append(path)
            continue
        for child in sorted(path.rglob("*")):
            if SKIPPED_FOLDERS & set(child.parts):
                continue
            if child.is_file() and child.suffix in EXTENSIONS:
                found.append(child)
    return found


def parse_args(argv):
    parser = argparse.ArgumentParser(description="List words a UI should not need, and nameless icon buttons.")
    parser.add_argument("paths", nargs="+", type=Path, help="files or folders to read")
    parser.add_argument("--words", type=int, default=6, help="a text this long is a sentence (default 6)")
    return parser.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    files = files_in(args.paths)
    if not files:
        print("error: no UI files to read")
        return 2
    count = 0
    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        for number, message in scan_text(text, args.words):
            print(f"{path}:{number}: {message}")
            count += 1
    if count:
        print(f"{count} found in {len(files)} files")
        return 1
    print(f"nothing found in {len(files)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
