"""Tests for skills/SHIP-IT/scripts/git_state.py.

Run from the repo root: python3 -m unittest discover tests
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ship_it_app import commit, git, load, make_branch, make_repo, run_main, write

git_state = load("git_state")

# Made up, and in pieces, so secret scanners do not take them for real.
FAKE_WORD = "hunter2" * 2
FAKE_GITHUB_TOKEN = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"


def fail_lines(output):
    lines = []
    for line in output.splitlines():
        if line.startswith("FAIL"):
            lines.append(line)
    return lines


class MessageRuleTest(unittest.TestCase):
    def test_good_message_passes(self):
        self.assertEqual(git_state.message_problems("feat: add cart page"), [])
        self.assertEqual(git_state.message_problems("perf: cache prices\n"), [])

    def test_every_type_is_allowed(self):
        for kind in git_state.COMMIT_TYPES:
            self.assertEqual(git_state.message_problems(f"{kind}: something"), [], kind)

    def test_unknown_type_fails(self):
        self.assertTrue(git_state.message_problems("feature: add cart"))
        self.assertTrue(git_state.message_problems("Feat: add cart"))
        self.assertTrue(git_state.message_problems("add cart"))

    def test_type_needs_colon_space_and_text(self):
        self.assertTrue(git_state.message_problems("feat:add cart"))
        self.assertTrue(git_state.message_problems("feat: "))
        self.assertTrue(git_state.message_problems("feat(cart): add"))

    def test_body_fails(self):
        problems = git_state.message_problems("feat: add cart\n\nMore words here.")
        self.assertIn("more than one line", problems)

    def test_em_dash_fails(self):
        problems = git_state.message_problems("feat: add cart — and totals")
        self.assertIn("has an em dash", problems)

    def test_plain_hyphen_passes(self):
        self.assertEqual(git_state.message_problems("feat: add cart - and totals"), [])

    def test_ai_attribution_fails(self):
        lines = [
            "feat: add cart\n\nCo-Authored-By: Claude Opus <noreply@anthropic.com>",
            "feat: add cart\n\nGenerated with Claude Code",
            "feat: add cart \U0001F916",
        ]
        for message in lines:
            self.assertIn("has an AI attribution line", git_state.message_problems(message), message)

    def test_human_co_author_is_not_ai(self):
        problems = git_state.message_problems("feat: add cart\n\nCo-Authored-By: Sam <sam@example.com>")
        self.assertNotIn("has an AI attribution line", problems)

    def test_empty_message_fails(self):
        self.assertEqual(git_state.message_problems("   \n"), ["empty message"])


class FileReasonTest(unittest.TestCase):
    def test_env_and_key_files(self):
        self.assertEqual(git_state.file_reason(".env"), "env file")
        self.assertEqual(git_state.file_reason("app/.env.production"), "env file")
        self.assertEqual(git_state.file_reason("deploy/server.pem"), "key file")
        self.assertEqual(git_state.file_reason("id_rsa"), "key file")

    def test_example_env_is_fine(self):
        self.assertIsNone(git_state.file_reason(".env.example"))

    def test_junk(self):
        self.assertEqual(git_state.file_reason(".DS_Store"), "junk file")
        self.assertEqual(git_state.file_reason("logs/server.log"), "junk file")
        self.assertEqual(git_state.file_reason("node_modules/x/index.js"), "inside node_modules/")
        self.assertEqual(git_state.file_reason("dist/app.js"), "inside dist/")

    def test_normal_files(self):
        self.assertIsNone(git_state.file_reason("src/cart.py"))
        self.assertIsNone(git_state.file_reason("docs/build-notes.md"))


class SecretLineTest(unittest.TestCase):
    def test_token_is_found_and_only_its_start_shown(self):
        found = git_state.line_secrets(f'TOKEN = "{FAKE_GITHUB_TOKEN}"')
        kinds = [kind for kind, _ in found]
        self.assertIn("GitHub token", kinds)
        for _, shown in found:
            self.assertNotIn(FAKE_GITHUB_TOKEN, shown)
            self.assertTrue(shown.endswith("..."))

    def test_placeholder_is_not_a_secret(self):
        self.assertEqual(git_state.line_secrets('api_key = "your-key-here"'), [])
        self.assertEqual(git_state.line_secrets('password = "${DB_PASSWORD}"'), [])
        self.assertEqual(git_state.line_secrets('password = "{db_password}"'), [])

    def test_braces_inside_a_value_do_not_hide_it(self):
        self.assertEqual(len(git_state.line_secrets(f'password = "{FAKE_WORD}{{x}}"')), 1)

    def test_keyword_value_is_found(self):
        found = git_state.line_secrets(f'db_password = "{FAKE_WORD}"')
        self.assertEqual(found, [("value for db_password", FAKE_WORD[:4] + "...")])


class BranchCheckTest(unittest.TestCase):
    def setUp(self):
        self.repo, self.origin = make_repo(self)

    def run_script(self, *extra):
        return run_main(git_state, ["--repo", str(self.repo), *extra])

    def test_clean_branch_with_good_commit_passes(self):
        make_branch(self.repo)
        commit(self.repo, "cart.py", "TOTAL = 0\n", "feat: add cart")
        code, output = self.run_script()
        self.assertEqual(code, 0, output)
        self.assertIn("ok    branch feat/cart, base main", output)
        self.assertIn("1 commit(s) ahead of origin/main", output)
        self.assertIn("branch has no upstream yet", output)

    def test_on_base_branch_fails(self):
        code, output = self.run_script()
        self.assertEqual(code, 1)
        self.assertIn("on the base branch main", output)

    def test_detached_head_fails(self):
        git(self.repo, "switch", "-q", "--detach")
        code, output = self.run_script()
        self.assertEqual(code, 1)
        self.assertIn("HEAD is detached", output)

    def test_behind_base_fails(self):
        make_branch(self.repo)
        git(self.repo, "switch", "-q", "main")
        commit(self.repo, "other.py", "x = 1\n", "fix: other")
        git(self.repo, "push", "-q", "origin", "main")
        git(self.repo, "switch", "-q", "feat/cart")
        code, output = self.run_script()
        self.assertEqual(code, 1)
        self.assertIn("1 commit(s) on origin/main are missing here", output)

    def test_fetch_sees_new_base_commits(self):
        make_branch(self.repo)
        # Someone else pushes to main from another clone.
        other = self.repo.parent / "other"
        git(self.repo.parent, "clone", "-q", str(self.origin), str(other))
        commit(other, "theirs.py", "y = 2\n", "fix: theirs")
        git(other, "push", "-q", "origin", "main")
        code, output = self.run_script("--no-fetch")
        self.assertEqual(code, 0, output)
        code, output = self.run_script()
        self.assertEqual(code, 1)
        self.assertIn("missing here", output)

    def test_bad_commit_message_fails(self):
        make_branch(self.repo)
        commit(self.repo, "cart.py", "x = 1\n", "Added the cart")
        code, output = self.run_script()
        self.assertEqual(code, 1)
        self.assertIn("'Added the cart'", output)

    def test_messages_not_checked_without_the_rule(self):
        repo, _ = make_repo(self, rules=None)
        make_branch(repo)
        commit(repo, "cart.py", "x = 1\n", "Added the cart")
        code, output = run_main(git_state, ["--repo", str(repo)])
        self.assertEqual(code, 0, output)
        self.assertIn("messages not checked", output)

    def test_unpushed_and_pushed(self):
        make_branch(self.repo)
        commit(self.repo, "cart.py", "x = 1\n", "feat: add cart")
        git(self.repo, "push", "-q", "-u", "origin", "feat/cart")
        code, output = self.run_script()
        self.assertIn("everything is pushed to origin/feat/cart", output)
        commit(self.repo, "cart.py", "x = 2\n", "fix: cart total")
        code, output = self.run_script()
        self.assertIn("1 commit(s) not pushed yet", output)

    def test_uncommitted_files_are_listed_and_junk_fails(self):
        make_branch(self.repo)
        write(self.repo, "src/cart.py", "x = 1\n")
        write(self.repo, ".env", "SECRET_KEY=abc\n")
        write(self.repo, "debug.log", "trace\n")
        code, output = self.run_script()
        self.assertEqual(code, 1)
        self.assertIn("note    src/cart.py", output)
        self.assertIn("FAIL  .env: env file, keep it out of the commit", output)
        self.assertIn("FAIL  debug.log: junk file", output)
        self.assertEqual(output.count(".env:"), 1, "the .env file is reported once")

    def test_renamed_file_is_listed_once(self):
        make_branch(self.repo)
        commit(self.repo, "old.py", "x = 1\n", "feat: old")
        git(self.repo, "mv", "old.py", "new.py")
        code, output = self.run_script()
        self.assertIn("1 uncommitted path(s)", output)
        self.assertIn("note    new.py", output)

    def test_secret_in_committed_line_fails(self):
        make_branch(self.repo)
        commit(self.repo, "config.py", f'TOKEN = "{FAKE_GITHUB_TOKEN}"\n', "feat: config")
        code, output = self.run_script()
        self.assertEqual(code, 1)
        self.assertIn("config.py:1: looks like a GitHub token (ghp_...)", output)
        self.assertNotIn(FAKE_GITHUB_TOKEN, output)

    def test_secret_in_untracked_file_fails(self):
        make_branch(self.repo)
        write(self.repo, "settings.py", f'TOKEN = "{FAKE_GITHUB_TOKEN}"\n')
        code, output = self.run_script()
        self.assertEqual(code, 1)
        self.assertIn("settings.py:1: looks like a GitHub token", output)

    def test_debug_marker_fails(self):
        make_branch(self.repo)
        commit(self.repo, "cart.py", f"print(total)  # {git_state.DEBUG_MARKER}\n", "feat: add cart")
        code, output = self.run_script()
        self.assertEqual(code, 1)
        self.assertIn(f"cart.py:1: {git_state.DEBUG_MARKER} print left in", output)

    def test_committed_env_file_fails(self):
        make_branch(self.repo)
        commit(self.repo, ".env.production", "MODE=prod\n", "chore: env")
        code, output = self.run_script()
        self.assertEqual(code, 1)
        self.assertIn(".env.production: env file is part of this work", output)

    def test_removed_secret_is_not_flagged(self):
        commit(self.repo, "config.py", f'TOKEN = "{FAKE_GITHUB_TOKEN}"\n', "chore: old token")
        git(self.repo, "push", "-q", "origin", "main")
        make_branch(self.repo)
        commit(self.repo, "config.py", 'TOKEN = os.environ["TOKEN"]\n', "fix: read token from env")
        code, output = self.run_script()
        self.assertEqual(code, 0, output)

    def test_no_origin_fails(self):
        make_branch(self.repo)
        git(self.repo, "remote", "rename", "origin", "upstream")
        code, output = self.run_script("--base", "main")
        self.assertEqual(code, 1)
        self.assertIn("no remote named origin", output)

    def test_base_can_be_given(self):
        git(self.repo, "switch", "-q", "-c", "develop")
        git(self.repo, "push", "-q", "origin", "develop")
        make_branch(self.repo)
        commit(self.repo, "cart.py", "x = 1\n", "feat: add cart")
        code, output = self.run_script("--base", "develop")
        self.assertEqual(code, 0, output)
        self.assertIn("base develop", output)

    def test_unknown_base_is_reported(self):
        make_branch(self.repo)
        code, output = self.run_script("--base", "nope", "--no-fetch")
        self.assertEqual(code, 1)
        self.assertIn("base branch nope not found", output)


class CheckMessageTest(unittest.TestCase):
    def setUp(self):
        self.repo, _ = make_repo(self)

    def test_good_and_bad_message(self):
        code, output = run_main(git_state, ["--repo", str(self.repo), "--check-message", "fix: cart total"])
        self.assertEqual(code, 0)
        self.assertIn("ok", output)
        code, output = run_main(git_state, ["--repo", str(self.repo), "--check-message", "fixed it"])
        self.assertEqual(code, 1)
        self.assertIn("FAIL", output)

    def test_no_rule_means_not_checked(self):
        repo, _ = make_repo(self, rules=None)
        code, output = run_main(git_state, ["--repo", str(repo), "--check-message", "fixed it"])
        self.assertEqual(code, 0)
        self.assertIn("not checked", output)


class UsageTest(unittest.TestCase):
    def test_missing_folder(self):
        code, _ = run_main(git_state, ["--repo", "/no/such/folder"])
        self.assertEqual(code, 2)

    def test_not_a_git_repo(self):
        import tempfile

        with tempfile.TemporaryDirectory() as folder:
            code, _ = run_main(git_state, ["--repo", folder])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
