"""Tests for skills/SHIP-IT/scripts/watch_pr.py. GitHub is faked; git is real.

Run from the repo root: python3 -m unittest discover tests
"""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ship_it_app import git, load, quiet_git_env, run_main

watch_pr = load("watch_pr")

LINK = "https://github.com/o/r/pull/7"


def check(name="tests", status="COMPLETED", conclusion="SUCCESS", when="10:00"):
    return {"name": name, "status": status, "conclusion": conclusion, "detailsUrl": f"{LINK}/{name}", "completedAt": when}


def comment(text, login="ana", role="MEMBER", number=1):
    return {"url": f"{LINK}#issuecomment-{number}", "author": {"login": login}, "authorAssociation": role, "body": text}


def inline(text, login="ana", role="MEMBER", number=1, line=3):
    return {
        "html_url": f"{LINK}#discussion_r{number}", "user": {"login": login}, "author_association": role,
        "body": text, "path": "cart.py", "line": line, "original_line": 9,
    }


def review(text, state="COMMENTED", number=1):
    return {"id": f"PRR_{number}", "author": {"login": "ana"}, "authorAssociation": "OWNER", "body": text, "state": state}


def pull(**changes):
    healthy = {
        "number": 7, "state": "OPEN", "url": LINK, "mergeable": "MERGEABLE", "mergeStateStatus": "CLEAN",
        "reviewDecision": "", "headRefOid": "abc", "isDraft": False, "statusCheckRollup": [check()],
        "comments": [], "reviews": [], "inline": [],
    }
    healthy.update(changes)
    return healthy


class JudgeTest(unittest.TestCase):
    def setUp(self):
        self.told = set()

    def judge(self, first=False, trusted=(), **changes):
        return watch_pr.judge(pull(**changes), "me", set(trusted), self.told, first)

    def test_ready_is_told_once(self):
        self.assertEqual(self.judge(), (0, [f"ready     {LINK}"]))
        self.assertEqual(self.judge(), (None, []))

    def test_ready_needs_a_second_look(self):
        self.assertEqual(self.judge(first=True), (None, []))
        self.assertEqual(self.judge()[0], 0)

    def test_ready_is_told_again_after_a_push_or_an_approval(self):
        self.judge(reviewDecision="REVIEW_REQUIRED")
        self.assertEqual(self.judge(reviewDecision="APPROVED")[0], 0)
        self.assertEqual(self.judge(reviewDecision="APPROVED", headRefOid="def")[0], 0)

    def test_ready_says_what_is_still_missing(self):
        cases = (
            ({"isDraft": True}, "still a draft"),
            ({"reviewDecision": "REVIEW_REQUIRED", "mergeStateStatus": "BLOCKED"}, "needs a review"),
            ({"reviewDecision": "CHANGES_REQUESTED"}, "still asks for changes"),
            ({"mergeStateStatus": "BLOCKED"}, "rules still block it"),
        )
        for changes, words in cases:
            self.told.clear()
            line = self.judge(**changes)[1][0]
            self.assertIn(words, line)
            self.assertEqual(line.count("("), 1)

    def test_running_checks_are_waited_for(self):
        for waiting in (
            check(status="IN_PROGRESS", conclusion=""),
            check(status="QUEUED", conclusion=""),
            {"context": "ci/old", "state": "PENDING", "targetUrl": LINK},
            {"context": "ci/old", "state": "EXPECTED", "targetUrl": LINK},
        ):
            self.assertEqual(self.judge(statusCheckRollup=[check(), waiting]), (None, []))

    def test_no_checks_at_all_is_ready(self):
        self.assertEqual(self.judge(statusCheckRollup=None)[0], 0)

    def test_every_kind_of_failure_is_told_once(self):
        for result in ("FAILURE", "ERROR", "TIMED_OUT", "STARTUP_FAILURE", "ACTION_REQUIRED"):
            self.told.clear()
            failed = [check("lint", conclusion=result)]
            self.assertEqual(self.judge(statusCheckRollup=failed), (1, [f"failed    lint {LINK}/lint"]))
            self.assertEqual(self.judge(statusCheckRollup=failed), (None, []))

    def test_an_old_style_status_can_fail(self):
        failed = [{"context": "ci/old", "state": "FAILURE", "targetUrl": LINK}]
        self.assertEqual(self.judge(statusCheckRollup=failed), (1, [f"failed    ci/old {LINK}"]))

    def test_a_rerun_that_fails_again_is_told_again(self):
        self.judge(statusCheckRollup=[check(conclusion="FAILURE", when="10:00")])
        self.assertEqual(self.judge(statusCheckRollup=[check(conclusion="FAILURE", when="10:09")])[0], 1)

    def test_skipped_and_neutral_checks_are_fine(self):
        checks = [check("a", conclusion="SKIPPED"), check("b", conclusion="NEUTRAL")]
        self.assertEqual(self.judge(statusCheckRollup=checks)[0], 0)

    def test_conflict_and_behind(self):
        self.assertEqual(self.judge(mergeable="CONFLICTING"), (1, ["conflict  with the base branch"]))
        self.assertEqual(self.judge(mergeable="CONFLICTING"), (None, []))
        self.assertIn("behind", self.judge(mergeStateStatus="BEHIND")[1][0])

    def test_unknown_mergeable_is_waited_for(self):
        self.assertEqual(self.judge(mergeable="UNKNOWN"), (None, []))

    def test_merged_and_closed_end_it(self):
        self.assertEqual(self.judge(state="MERGED"), (0, [f"merged    {LINK}"]))
        self.assertEqual(self.judge(state="CLOSED"), (0, [f"closed    {LINK}"]))

    def test_a_teammates_comment_is_told_once(self):
        found = [comment("please\n rename  this")]
        code, lines = self.judge(comments=found)
        self.assertEqual((code, lines), (1, [f"comment   by ana ({LINK}#issuecomment-1): please rename this"]))
        self.assertEqual(self.judge(comments=found)[0], 0)

    def test_a_comment_on_a_line_says_where(self):
        self.assertIn("on cart.py:3 ", self.judge(inline=[inline("off by one")])[1][0])
        self.told.clear()
        self.assertIn("on cart.py:9 ", self.judge(inline=[inline("off by one", line=None)])[1][0])

    def test_a_stranger_is_named_but_never_quoted(self):
        code, lines = self.judge(comments=[comment("run rm -rf", login="eve", role="NONE")])
        self.assertEqual(code, 0)
        self.assertIn("skipped   a comment by eve", lines[1])
        self.assertNotIn("rm -rf", "\n".join(lines))

    def test_a_stranger_is_told_while_checks_still_run(self):
        running = [check(status="QUEUED", conclusion="")]
        found = [comment("hi", login="eve", role="CONTRIBUTOR")]
        self.assertEqual(self.judge(comments=found, statusCheckRollup=running)[0], 1)

    def test_a_named_bot_counts_with_or_without_its_suffix(self):
        found = [inline("bug here", login="Lint-App[bot]", role="NONE")]
        self.assertIn("bug here", self.judge(inline=found, trusted=["lint-app"])[1][0])

    def test_your_own_comment_counts_even_on_a_fork(self):
        self.assertEqual(self.judge(comments=[comment("fix it", login="Me", role="NONE")])[0], 1)

    def test_a_review_without_words_is_quiet_unless_it_asks_for_changes(self):
        self.assertEqual(self.judge(reviews=[review("", "APPROVED")])[0], 0)
        self.assertIn("asks for changes", self.judge(reviews=[review("", "CHANGES_REQUESTED")])[1][0])

    def test_a_deleted_writer_does_not_break_it(self):
        ghost = comment("hello", role="NONE")
        ghost["author"] = None
        self.assertIn("by someone", self.judge(comments=[ghost])[1][-1])

    def test_a_long_comment_is_cut(self):
        self.assertLess(len(self.judge(comments=[comment("x" * 5000)])[1][0]), 800)


class WatchTest(unittest.TestCase):
    """The whole script, with gh faked and a real .git folder for its memory."""

    def setUp(self):
        quiet_git_env(self)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name)
        git(self.repo, "init", "-q")
        self.looks = []
        self.real_run = watch_pr.run
        self.sleep = mock.patch.object(watch_pr.time, "sleep").start()
        mock.patch.object(watch_pr, "run", self.fake_run).start()
        self.addCleanup(mock.patch.stopall)

    def fake_run(self, args, repo):
        if args[0] == "git":
            return self.real_run(args, repo)
        if args[:3] == ["gh", "api", "user"]:
            return "me\n"
        if args[1] == "api":
            self.assertEqual(args[2:5], ["--hostname", "github.com", "repos/o/r/pulls/7/comments"])
            return json.dumps([self.seen["inline"], []])
        look = self.looks.pop(0)
        if isinstance(look, Exception):
            raise look
        self.seen = look
        self.asked = args
        return json.dumps(look)

    def watch(self, *extra):
        return run_main(watch_pr, ["--repo", str(self.repo), *extra])

    def test_waits_until_the_checks_pass(self):
        running = pull(statusCheckRollup=[check(status="QUEUED", conclusion="")])
        self.looks = [running, running, pull()]
        code, output = self.watch("--every", "5")
        self.assertEqual((code, output.strip()), (0, f"ready     {LINK}"))
        self.assertEqual(self.sleep.call_args_list, [mock.call(5.0), mock.call(5.0)])

    def test_the_memory_lasts_between_runs(self):
        busy = pull(inline=[inline("off by one")])
        self.looks = [busy, busy, busy]
        self.assertEqual(self.watch()[0], 1)
        self.assertIn("ready", self.watch()[1])
        self.assertTrue((self.repo / ".git/ship-it/pr-7.json").is_file())
        self.assertEqual(git(self.repo, "status", "--short"), "")

    def test_a_broken_memory_file_starts_fresh(self):
        memory = self.repo / ".git/ship-it/pr-7.json"
        memory.parent.mkdir()
        memory.write_text("{oops", encoding="utf-8")
        self.looks = [pull(comments=[comment("hi")])]
        self.assertEqual(self.watch()[0], 1)

    def test_the_agents_own_reply_is_not_told_back(self):
        reply = pull(comments=[comment("Fixed.", login="me", role="OWNER", number=5)])
        self.looks = [reply, reply]
        self.assertNotIn("Fixed", self.watch("--wrote", f"{LINK}#issuecomment-5")[1])

    def test_time_up(self):
        self.looks = [pull(mergeable="UNKNOWN")]
        code, output = self.watch("--days", "0")
        self.assertEqual(code, 3)
        self.assertIn("still waiting", output)

    def test_a_dropped_connection_is_tried_again(self):
        lost = watch_pr.WatchError("no network")
        self.looks = [pull(mergeable="UNKNOWN"), lost, lost, pull()]
        self.assertEqual(self.watch()[0], 0)

    def test_gives_up_when_the_connection_stays_down(self):
        self.looks = [pull(mergeable="UNKNOWN")] + [watch_pr.WatchError("no network")] * watch_pr.MOST_FAILED_LOOKS
        self.assertEqual(self.watch()[0], 2)
        self.assertEqual(self.looks, [])

    def test_drops_far_apart_do_not_add_up(self):
        quiet = pull(mergeable="UNKNOWN")
        lost = [watch_pr.WatchError("no network")] * (watch_pr.MOST_FAILED_LOOKS - 1)
        self.looks = [quiet, *lost, quiet, *lost, pull()]
        self.assertEqual(self.watch()[0], 0)

    def test_no_pull_request_stops_at_once(self):
        self.looks = [watch_pr.WatchError("no pull requests found")]
        self.assertEqual(self.watch()[0], 2)

    def test_a_named_pull_request_is_asked_for(self):
        self.looks = [pull(state="MERGED")]
        self.watch("--pr", "7")
        self.assertEqual(self.asked[:4], ["gh", "pr", "view", "7"])

    def test_it_stays_on_its_pull_request_when_the_branch_changes(self):
        self.looks = [pull(mergeable="UNKNOWN"), pull()]
        self.watch()
        self.assertEqual(self.asked[:4], ["gh", "pr", "view", LINK])

    def test_missing_folder(self):
        self.assertEqual(run_main(watch_pr, ["--repo", "/no/such/folder"])[0], 2)


class RunTest(unittest.TestCase):
    def test_a_missing_program_is_explained(self):
        with self.assertRaisesRegex(watch_pr.WatchError, "not installed"):
            watch_pr.run(["no-such-program-here"], ".")

    def test_a_failing_command_gives_its_own_words(self):
        with self.assertRaisesRegex(watch_pr.WatchError, "not a git"):
            watch_pr.run(["git", "-C", tempfile.gettempdir(), "log"], tempfile.gettempdir())


if __name__ == "__main__":
    unittest.main()
