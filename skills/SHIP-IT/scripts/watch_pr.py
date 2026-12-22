#!/usr/bin/env python3
"""Watch a GitHub pull request until something needs work, print it, and stop.

It only reads, through the gh command. Run it in the background and start
it again after each round. What it already told you is kept in the
repo's .git folder, so nothing is told twice.

Comments count when GitHub lists their writer as an owner, member or
collaborator, or when it is you. Others are named as `skipped`, never quoted. Replies the agent posts go out under
your name, so it passes their links with --wrote to not hear them back.

Exit 0: ready, merged or closed. Exit 1: something to work on.
Exit 2: cannot run. Exit 3: the time is up.
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

TRUSTED = ("OWNER", "MEMBER", "COLLABORATOR")
BAD_RESULTS = ("FAILURE", "ERROR", "TIMED_OUT", "STARTUP_FAILURE", "ACTION_REQUIRED")
FIELDS = "number,state,url,mergeable,mergeStateStatus,reviewDecision,headRefOid,isDraft,statusCheckRollup,comments,reviews"
SHOWN_CHARS = 600
MOST_FAILED_LOOKS = 5


class WatchError(Exception):
    """gh or git could not answer; the message says why."""


# Reading


def run(args, repo):
    try:
        done = subprocess.run(args, cwd=repo, capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    except FileNotFoundError as error:
        raise WatchError(f"{args[0]} is not installed") from error
    except subprocess.TimeoutExpired as error:
        raise WatchError(f"{args[0]} did not answer in 60 seconds") from error
    if done.returncode != 0:
        raise WatchError(done.stderr.strip() or f"{' '.join(args[:3])} failed")
    return done.stdout


def read_inline_comments(repo, link):
    """Comments on lines. The link names the repo, which may not be this folder's."""
    parts = urlsplit(link)
    path = parts.path.strip("/").replace("/pull/", "/pulls/")
    pages = run(["gh", "api", "--hostname", parts.netloc, f"repos/{path}/comments", "--paginate", "--slurp"], repo)
    found = []
    for page in json.loads(pages):
        found.extend(page)
    return found


def look(repo, pull_request):
    """Everything the watch needs to know, as one dict."""
    command = ["gh", "pr", "view"]
    if pull_request:
        command.append(pull_request)
    seen = json.loads(run(command + ["--json", FIELDS], repo))
    seen["inline"] = read_inline_comments(repo, seen["url"])
    return seen


# Understanding


def check_results(pull_request):
    """(names still running, failed checks as (name, link, when))."""
    waiting = []
    failed = []
    for check in pull_request["statusCheckRollup"] or []:
        name = check.get("name") or check.get("context")
        link = check.get("detailsUrl") or check.get("targetUrl") or ""
        result = check.get("conclusion") or check.get("state") or ""
        if result in BAD_RESULTS:
            when = check.get("completedAt") or check.get("startedAt") or ""
            failed.append((name, link, when))
        elif check.get("status", "COMPLETED") != "COMPLETED" or result in ("PENDING", "EXPECTED"):
            waiting.append(name)
    return waiting, failed


def all_comments(pull_request):
    """Comments, reviews and comments on lines, in one shape."""
    found = []
    for comment in pull_request["comments"]:
        found.append(("comment", comment["url"], comment["author"], comment["authorAssociation"], comment["body"], ""))
    for review in pull_request["reviews"]:
        body = review["body"]
        if review["state"] == "CHANGES_REQUESTED":
            body = "asks for changes. " + body
        if body.strip():
            found.append(("review", review["id"], review["author"], review["authorAssociation"], body, ""))
    for comment in pull_request["inline"]:
        place = f"{comment['path']}:{comment.get('line') or comment.get('original_line') or '?'}"
        found.append(("comment", comment["html_url"], comment["user"], comment["author_association"], comment["body"], place))
    return found


def shorten(text):
    text = " ".join(text.split())
    if len(text) > SHOWN_CHARS:
        return text[:SHOWN_CHARS] + "..."
    return text


def plain_name(login):
    """GitHub writes a bot's name with or without [bot]; make both the same."""
    return login.lower().replace("[bot]", "")


def comment_news(pull_request, me, trusted_names, told):
    """(lines to work on, lines only to pass on)."""
    work = []
    notes = []
    for kind, key, author, role, body, place in all_comments(pull_request):
        login = plain_name((author or {}).get("login") or "someone")
        if key in told:
            continue
        told.add(key)
        if role not in TRUSTED and login != me and login not in trusted_names:
            notes.append(f"skipped   a {kind} by {login}, not listed as part of this repo")
            continue
        where = ""
        if place:
            where = f" on {place}"
        work.append(f"{kind:<9} by {login}{where} ({key}): {shorten(body)}")
    return work, notes


def code_news(pull_request, told):
    """Failed checks and conflicts for the newest commit, once each."""
    commit = pull_request["headRefOid"]
    news = []
    waiting, failed = check_results(pull_request)
    for name, link, when in failed:
        # A rerun that fails again has a new time, so it is told again.
        news.append((f"failed:{commit}:{name}:{when}", f"failed    {name} {link}".rstrip()))
    if pull_request["mergeable"] == "CONFLICTING":
        news.append((f"conflict:{commit}", "conflict  with the base branch"))
    elif pull_request["mergeStateStatus"] == "BEHIND":
        news.append((f"behind:{commit}", "behind    the base branch, and it must be up to date"))
    lines = []
    for key, line in news:
        if key not in told:
            told.add(key)
            lines.append(line)
    is_healthy = not waiting and not news and pull_request["mergeable"] == "MERGEABLE"
    return lines, is_healthy


def waits_for_review(pull_request):
    return pull_request["reviewDecision"] in ("REVIEW_REQUIRED", "CHANGES_REQUESTED")


def ready_line(pull_request):
    line = f"ready     {pull_request['url']}"
    if pull_request["isDraft"]:
        line += " (still a draft)"
    if pull_request["reviewDecision"] == "REVIEW_REQUIRED":
        line += " (needs a review)"
    if pull_request["reviewDecision"] == "CHANGES_REQUESTED":
        line += " (a reviewer still asks for changes)"
    if pull_request["mergeStateStatus"] == "BLOCKED" and not waits_for_review(pull_request):
        line += " (the repo's rules still block it)"
    return line


def judge(pull_request, me, trusted_names, told, is_first_look):
    """(exit code or None to keep waiting, lines to print). Adds what it tells to told."""
    if pull_request["state"] in ("MERGED", "CLOSED"):
        return 0, [f"{pull_request['state'].lower():<9} {pull_request['url']}"]
    work, notes = comment_news(pull_request, me, trusted_names, told)
    code_lines, is_healthy = code_news(pull_request, told)
    work = code_lines + work
    if work:
        return 1, work + notes
    # Right after a push some checks may not be listed yet, so look twice.
    ready_key = f"ready:{pull_request['headRefOid']}:{pull_request['reviewDecision']}:{pull_request['isDraft']}"
    if is_healthy and ready_key not in told and not is_first_look:
        told.add(ready_key)
        return 0, [ready_line(pull_request)] + notes
    if notes:
        return 1, notes
    return None, []


# Memory


def memory_file(repo, number):
    folder = run(["git", "rev-parse", "--absolute-git-dir"], repo).strip()
    return Path(folder) / "ship-it" / f"pr-{number}.json"


def load_told(path):
    try:
        return set(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return set()


def save_told(path, told):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(told)), encoding="utf-8")


# Running


def watch(args):
    repo = Path(args.repo)
    me = plain_name(run(["gh", "api", "user", "--jq", ".login"], repo).strip())
    trusted_names = {plain_name(name) for name in args.trust}
    end = time.monotonic() + args.days * 24 * 3600
    wanted = args.pr
    is_first_look = True
    failed_looks = 0
    while True:
        try:
            pull_request = look(repo, wanted)
            failed_looks = 0
        except WatchError:
            # The network drops now and then; give up only when it stays down.
            failed_looks += 1
            if is_first_look or failed_looks >= MOST_FAILED_LOOKS:
                raise
            time.sleep(args.every)
            continue
        # Stay on this one, even when the human switches branches meanwhile.
        wanted = pull_request["url"]
        path = memory_file(repo, pull_request["number"])
        told = load_told(path) | set(args.wrote)
        code, lines = judge(pull_request, me, trusted_names, told, is_first_look)
        save_told(path, told)
        if code is not None:
            print("\n".join(lines))
            return code
        if time.monotonic() >= end:
            print(f"still waiting on {pull_request['url']} after {args.days:g} days")
            return 3
        is_first_look = False
        time.sleep(args.every)


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Watch a pull request until something needs work.")
    parser.add_argument("--repo", default=".", help="the project folder")
    parser.add_argument("--pr", help="number or link (default: the current branch's pull request)")
    parser.add_argument("--trust", action="append", default=[], metavar="NAME", help="also read this person's or bot's comments")
    parser.add_argument("--wrote", action="append", default=[], metavar="LINK", help="a reply the agent posted; not told back")
    parser.add_argument("--every", type=float, default=60, help="seconds between looks (default 60)")
    parser.add_argument("--days", type=float, default=7, help="stop after this many days (default 7)")
    return parser.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    if not Path(args.repo).is_dir():
        print(f"error: {args.repo} is not a folder", file=sys.stderr)
        return 2
    try:
        return watch(args)
    except WatchError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
