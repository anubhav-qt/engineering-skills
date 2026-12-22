"""Tests for skill files: SHIP-IT and evals, plus the files two skills share.

Run from the repo root: python3 -m unittest discover tests
"""

import json
import re
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "skills"
UPDATED = re.compile(r"^Updated: \d{4}-\d{2}-\d{2}", re.MULTILINE)
MENTIONED_FILE = re.compile(r"(?:`|\$\{CLAUDE_SKILL_DIR\}/)((?:scripts|assets|references)/[\w.-]+\.\w+)")
SHARED_FILES = (
    ("feature-test/references/review.md", "full-test/references/review.md"),
)


def read(path):
    return path.read_text(encoding="utf-8")


class SkillFilesTest(unittest.TestCase):
    def test_front_matter_and_length(self):
        for path in SKILLS.glob("*/SKILL.md"):
            text = read(path)
            self.assertTrue(text.startswith(f"---\nname: {path.parent.name}\ndescription: "), path)
            self.assertLess(len(text.splitlines()), 500, path)

    def test_the_description_is_not_too_long(self):
        for path in SKILLS.glob("*/SKILL.md"):
            description = read(path).splitlines()[2][len("description: "):]
            self.assertLessEqual(len(description), 1024, path)

    def test_every_file_a_skill_names_exists(self):
        for skill in SKILLS.iterdir():
            for document in [skill / "SKILL.md", *skill.glob("references/*.md")]:
                for name in MENTIONED_FILE.findall(read(document)):
                    self.assertTrue((skill / name).exists(), f"{document}: {name}")

    def test_references_have_a_date(self):
        for name in ("SHIP-IT", "evals"):
            for reference in (SKILLS / name / "references").glob("*.md"):
                self.assertRegex(read(reference), UPDATED, reference)

    def test_shared_files_are_the_same(self):
        for first, second in SHARED_FILES:
            self.assertEqual(read(SKILLS / first), read(SKILLS / second), second)

    def test_kickoff_names_no_other_skill(self):
        for document in (SKILLS / "kickoff").rglob("*.md"):
            for skill in SKILLS.iterdir():
                if skill.name in ("kickoff", "evals", "debug", "logger", "security"):
                    continue  # The last four are also plain words.
                self.assertNotIn(skill.name, read(document), document)

    def test_no_em_dashes(self):
        for document in SKILLS.rglob("*.md"):
            self.assertNotIn("\u2014", read(document), document)

    def test_templates_are_valid_json(self):
        for name in ("evals.json", "cases.json"):
            json.loads(read(SKILLS / "evals" / "assets" / name))


class ShipItRulesTest(unittest.TestCase):
    def test_no_command_merges_forces_or_deletes_a_branch(self):
        for document in (SKILLS / "SHIP-IT").rglob("*.md"):
            for line in read(document).splitlines():
                if line.strip().startswith(("gh ", "git ")):
                    for banned in ("pr merge", "--force", "--no-verify", "--delete-branch", "--auto"):
                        self.assertNotIn(banned, line, document)


if __name__ == "__main__":
    unittest.main()
