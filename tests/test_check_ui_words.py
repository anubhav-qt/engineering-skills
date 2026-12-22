"""Tests for skills/ui-design/scripts/check_ui_words.py.

Run from the repo root: python3 -m unittest discover tests
"""

import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "ui-design" / "scripts" / "check_ui_words.py"
spec = importlib.util.spec_from_file_location("check_ui_words", SCRIPT)
check_ui_words = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_ui_words)


def messages(text):
    return [message for _, message in check_ui_words.scan_text(text)]


class HelperTextTest(unittest.TestCase):
    def test_a_sentence_on_the_screen(self):
        found = messages("<p>Add your first book to get started</p>")
        self.assertEqual(found, ['helper text: "Add your first book to get started"'])

    def test_short_labels_are_fine(self):
        self.assertEqual(messages("<label>Full name</label><p>Three small words</p>"), [])

    def test_six_words_is_the_edge(self):
        self.assertEqual(messages("<p>one two three four five</p>"), [])
        self.assertEqual(len(messages("<p>one two three four five six</p>")), 1)

    def test_a_helper_class_needs_only_three_words(self):
        self.assertEqual(len(messages('<p class="field-hint">Use eight letters</p>')), 1)
        self.assertEqual(len(messages('<p className="subtitle">All your books</p>')), 1)
        self.assertEqual(messages('<p class="hint">8 letters</p>'), [])

    def test_helper_props(self):
        self.assertEqual(len(messages('<Field helperText="We never share it" />')), 1)
        self.assertEqual(len(messages('<Empty description="Nothing here yet" />')), 1)
        self.assertEqual(len(messages('<input placeholder="Search by name, author, year or tag">')), 1)
        self.assertEqual(messages('<input placeholder="Search">'), [])

    def test_a_sentence_split_by_inline_tags(self):
        found = messages("<p>Press <b>the big</b> button to start now</p>")
        self.assertEqual(len(found), 1)
        self.assertIn("the big", found[0])

    def test_a_tag_right_after_a_word_in_a_sentence(self):
        self.assertEqual(messages('<label>Batch<input type="number" min="1" class="one two three" /></label>'), [])

    def test_text_inside_a_jsx_condition(self):
        code = "{empty && (<p>You have not added any books yet</p>)}"
        self.assertEqual(len(messages(f"<div>{code}</div>")), 1)

    def test_a_string_in_braces_is_text(self):
        self.assertEqual(len(messages('<p>{"Add your first book to get started"}</p>')), 1)

    def test_the_two_sides_of_an_else_are_not_one_text(self):
        self.assertEqual(messages("<p>{#if on}Show me less now{:else}Show me more now{/if}</p>"), [])


class LeftAloneTest(unittest.TestCase):
    def test_errors_and_warnings(self):
        self.assertEqual(messages('<p role="alert">This card was declined by your bank</p>'), [])
        self.assertEqual(messages('<p class="text-danger">This card was declined by your bank</p>'), [])
        self.assertEqual(messages('<div class="error"><p>This card was declined by your bank</p></div>'), [])

    def test_reading_content(self):
        self.assertEqual(messages("<article><p>It was a dark and stormy night</p></article>"), [])
        self.assertEqual(messages("<h1>A reader for every book you own</h1>"), [])

    def test_code_is_not_text(self):
        code = "<ul>{items.map((item) => { const a = one two three four five six; return (<li>{a}</li>); })}</ul>"
        self.assertEqual(messages(code), [])
        self.assertEqual(messages("const [a, b] = useState<string>('one two three four five six seven')"), [])

    def test_script_style_and_comments(self):
        self.assertEqual(messages("<script>const a = 'one two three four five six'</script>"), [])
        self.assertEqual(messages("<div><!-- one two three four five six --></div>"), [])
        self.assertEqual(messages("<div>{/* don't show <p> one two three four */}</div>"), [])

    def test_the_keep_mark(self):
        kept = "<!-- ui-words: ok, the law asks for it -->\n<p>You agree to pay every month until cancelled</p>"
        self.assertEqual(messages(kept), [])
        too_far = "<!-- ui-words: ok -->\n<br>\n<p>You agree to pay every month until cancelled</p>"
        self.assertEqual(len(messages(too_far)), 1)


class LabelTest(unittest.TestCase):
    def test_length_edge(self):
        self.assertEqual(messages(f'<i title="{"a" * 32}"></i>'), [])
        self.assertEqual(len(messages(f'<i data-tip="{"a" * 33}"></i>')), 1)

    def test_a_label_from_code_is_not_measured(self):
        self.assertEqual(messages('<i title="{count} doubts that are on the other boards"></i>'), [])


class ButtonTest(unittest.TestCase):
    def test_nameless(self):
        self.assertEqual(messages("<button><svg></svg></button>"), ["nameless button: add an aria-label"])
        self.assertEqual(messages("<button onClick={() => go(a > b)}><Icon /></button>"), ["nameless button: add an aria-label"])
        self.assertEqual(messages('<a href="/"><Logo /></a>'), ["nameless a: add an aria-label"])

    def test_every_way_to_have_a_name(self):
        for button in (
            '<button aria-label="Close"><Icon /></button>',
            "<button aria-label={label}><Icon /></button>",
            '<button :aria-label="label"><Icon /></button>',
            "<button {...props}><Icon /></button>",
            "<button>Close</button>",
            "<button><Icon /> <span>Close</span></button>",
            "<button><Icon />{label}</button>",
            "<button><span>{label}</span></button>",
            '<button><img src="x.png" alt="Close"></button>',
            '<button aria-hidden="true"><Icon /></button>',
        ):
            self.assertEqual(messages(button), [], button)

    def test_a_picture_with_no_alt_gives_no_name(self):
        self.assertEqual(len(messages('<button><img src="x.png" alt=""></button>')), 1)

    def test_an_icon_picked_by_code_gives_no_name(self):
        self.assertEqual(len(messages("<button>{on ? <Pause /> : <Play />}</button>")), 1)

    def test_retry(self):
        self.assertEqual(len(messages("<button>Try again</button>")), 1)
        self.assertEqual(len(messages("<button><Icon /><span>Retry</span></button>")), 1)
        self.assertEqual(messages("<button>Try again later</button>"), [])


class RunTest(unittest.TestCase):
    def run_on(self, files, *flags):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        for name, text in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = check_ui_words.main([str(root), *flags])
        return code, output.getvalue()

    def test_line_numbers_survive_comments(self):
        text = "<!--\nnote\n-->\n<div>\n  <p>Add your first book to get started</p>\n</div>\n"
        code, output = self.run_on({"a.svelte": text})
        self.assertEqual(code, 1)
        self.assertIn("a.svelte:5: helper text", output)

    def test_skips_other_files_and_folders(self):
        text = "<p>Add your first book to get started</p>"
        files = {"node_modules/a.tsx": text, "notes.md": text, "ok.vue": "<p>Hi</p>"}
        code, output = self.run_on(files)
        self.assertEqual(code, 0)
        self.assertIn("nothing found in 1 files", output)

    def test_word_limit_flag_and_no_files(self):
        self.assertEqual(self.run_on({"a.vue": "<p>Hello there you</p>"}, "--words", "3")[0], 1)
        self.assertEqual(self.run_on({"a.md": "x"})[0], 2)

    def test_broken_markup_does_not_crash(self):
        for text in ("<p", "<p title='", "<div>{", "</p></p>", "<script>", "<p>{'}</p>", "<<<>>>"):
            check_ui_words.scan_text(text)


if __name__ == "__main__":
    unittest.main()
