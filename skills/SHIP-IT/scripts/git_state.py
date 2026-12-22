#!/usr/bin/env python3
"""Check a branch is ready to ship: branch, base, commits, stray files, secrets.

Prints one line per check, starting with "ok", "note" or "FAIL".
Exit 0: nothing failed. Exit 1: something failed. Exit 2: cannot run.

Use --check-message to test one commit message before committing it.
"""

import argparse
import re
import sys
from pathlib import Path, PurePosixPath

import git_base

COMMIT_TYPES = ("feat", "fix", "chore", "docs", "refactor", "test", "perf")
SUBJECT_PATTERN = re.compile(r"^(" + "|".join(COMMIT_TYPES) + r"): \S")
STYLE_MARKER = "<type>: <message>"
RULE_FILES = ("AGENTS.md", "CLAUDE.md")
EM_DASH = "—"
ATTRIBUTION_PATTERN = re.compile(
    r"(?i)co-authored-by:.*\b(claude|anthropic|copilot|openai|chatgpt|gpt|gemini|cursor|codex)\b"
    r"|generated (with|by) .*\b(claude|ai|copilot|chatgpt|codex|cursor)\b"
    r"|\U0001F916"
)

SHOWN_CHARS = 4
# In pieces, so this file does not find itself.
DEBUG_MARKER = "DEBUG-" + "TEMP"
BIG_FILE_BYTES = 5_000_000
SAFE_ENV_NAMES = {".env.example", ".env.sample", ".env.template", ".env.dist"}
KEY_FILE_ENDINGS = (".pem", ".key", ".p12", ".pfx")
JUNK_NAMES = {".DS_Store", "Thumbs.db", "npm-debug.log", "yarn-error.log"}
JUNK_ENDINGS = (".log", ".pyc", ".swp", ".tmp", ".orig", ".rej")
JUNK_FOLDERS = {"node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", "coverage"}
PLACEHOLDER_WORDS = (
    "example", "changeme", "change_me", "your", "xxxx", "placeholder", "dummy",
    "redacted", "<", "${", "{{", "process.env", "os.environ", "getenv",
)
# "{name}" in a template or an f-string: the value comes from elsewhere.
FILLED_IN_LATER = re.compile(r"^\{\w+\}$")

# (kind, pattern). The whole match is the secret.
KEY_RULES = [
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}|\bgithub_pat_[A-Za-z0-9_]{20,}")),
    ("sk- API key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("Stripe secret key", re.compile(r"\b[sr]k_live_[A-Za-z0-9]{16,}")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
]
KEYWORD_PATTERN = re.compile(
    r"(?i)\b([a-z0-9_]*(?:api[_-]?key|secret|passw(?:or)?d|token|private[_-]?key)[a-z0-9_]*)"
    r"[\"']?\s*[:=]\s*[\"']([^\"'\s]{8,})[\"']"
)


class Report:
    def __init__(self):
        self.lines = []
        self.failed = False

    def ok(self, text):
        self.lines.append("ok    " + text)

    def note(self, text):
        self.lines.append("note  " + text)

    def fail(self, text):
        self.lines.append("FAIL  " + text)
        self.failed = True


# Commit messages


def project_uses_commit_style(repo):
    """True when AGENTS.md or CLAUDE.md asks for `<type>: <message>` commits."""
    for name in RULE_FILES:
        path = Path(repo) / name
        text = git_base.read_small_text(path)
        if text and STYLE_MARKER in text:
            return True
    return False


def message_problems(message):
    """What breaks the one-line `<type>: <message>` rule in this message."""
    problems = []
    text = message.strip()
    lines = text.splitlines()
    if not lines:
        return ["empty message"]
    if len(lines) > 1:
        problems.append("more than one line")
    if not SUBJECT_PATTERN.match(lines[0]):
        problems.append("does not start with one of " + ", ".join(COMMIT_TYPES) + " then ': '")
    if EM_DASH in text:
        problems.append("has an em dash")
    if ATTRIBUTION_PATTERN.search(text):
        problems.append("has an AI attribution line")
    return problems


def first_line(message):
    lines = message.strip().splitlines()
    if not lines:
        return ""
    return lines[0]


def commits_ahead(repo, ref):
    """(short sha, full message) for each commit on HEAD that ref lacks, oldest first."""
    output = git_base.run_git(repo, ["log", "--reverse", "--format=%h%x00%B%x1e", ref + "..HEAD"])
    commits = []
    for record in output.split("\x1e"):
        record = record.strip("\n")
        if not record:
            continue
        sha, _, message = record.partition("\0")
        commits.append((sha, message))
    return commits


# Stray files and secrets


def file_reason(path):
    """Why this path should not be committed, or None."""
    pure = PurePosixPath(path)
    name = pure.name
    if name == ".env":
        return "env file"
    if name.startswith(".env.") and name not in SAFE_ENV_NAMES:
        return "env file"
    if name.endswith(KEY_FILE_ENDINGS) or name.startswith(("id_rsa", "id_ed25519")):
        return "key file"
    if name in JUNK_NAMES or name.endswith(JUNK_ENDINGS):
        return "junk file"
    for part in pure.parts[:-1]:
        if part in JUNK_FOLDERS:
            return f"inside {part}/"
    return None


def is_placeholder(value):
    if FILLED_IN_LATER.match(value):
        return True
    lowered = value.lower()
    for word in PLACEHOLDER_WORDS:
        if word in lowered:
            return True
    return False


def shown(secret):
    return secret[:SHOWN_CHARS] + "..."


def line_secrets(text):
    """(kind, shown start) for each secret-looking value in one line."""
    found = []
    for kind, pattern in KEY_RULES:
        for match in pattern.finditer(text):
            found.append((kind, shown(match.group(0))))
    for match in KEYWORD_PATTERN.finditer(text):
        value = match.group(2)
        if not is_placeholder(value):
            found.append((f"value for {match.group(1)}", shown(value)))
    return found


def uncommitted_paths(repo):
    """Paths with uncommitted changes, untracked ones included."""
    output = git_base.run_git(repo, ["status", "--porcelain=v1", "-z", "--untracked-files=all"])
    paths = []
    entries = output.split("\0")
    index = 0
    while index < len(entries):
        entry = entries[index]
        index += 1
        if len(entry) < 4:
            continue
        status = entry[:2]
        paths.append(entry[3:])
        if "R" in status or "C" in status:
            # A rename is followed by its old name, which is not a change of its own.
            index += 1
    return paths


# The checks


def check_branch(repo, base, report):
    branch = git_base.current_branch(repo)
    if branch is None:
        report.fail("HEAD is detached: check out a branch first")
        return None
    if branch == base:
        report.fail(f"on the base branch {base}: make a branch for this work first")
        return branch
    report.ok(f"branch {branch}, base {base}")
    return branch


def check_remote(repo, base, fetch, report):
    remotes = git_base.run_git(repo, ["remote"]).split()
    if "origin" not in remotes:
        report.fail("no remote named origin: nothing to push to")
        return
    if not fetch:
        report.note(f"did not fetch origin/{base} (--no-fetch)")
        return
    fetched = git_base.run_git(repo, ["fetch", "--quiet", "origin", base], allow_fail=True)
    if fetched is None:
        report.fail(f"could not fetch {base} from origin")


def check_behind(repo, ref, report):
    behind = int(git_base.run_git(repo, ["rev-list", "--count", "HEAD.." + ref]).strip())
    if behind:
        report.fail(f"{behind} commit(s) on {ref} are missing here: merge them, then test again")
    else:
        report.ok(f"up to date with {ref}")


def check_commits(repo, ref, report):
    commits = commits_ahead(repo, ref)
    if not commits:
        report.note(f"no commits ahead of {ref} yet")
        return
    report.ok(f"{len(commits)} commit(s) ahead of {ref}")
    if not project_uses_commit_style(repo):
        report.note("no `<type>: <message>` rule in AGENTS.md or CLAUDE.md: messages not checked")
        return
    for sha, message in commits:
        problems = message_problems(message)
        if problems:
            subject = first_line(message)
            report.fail(f"commit {sha} '{subject}': " + "; ".join(problems))


def check_pushed(repo, branch, report):
    if branch is None:
        return
    upstream = git_base.run_git(repo, ["rev-parse", "--abbrev-ref", branch + "@{upstream}"], allow_fail=True)
    if upstream is None:
        report.note("branch has no upstream yet: push it with -u")
        return
    upstream = upstream.strip()
    if not git_base.has_ref(repo, upstream):
        report.note(f"upstream {upstream} is gone: push it with -u")
        return
    waiting = int(git_base.run_git(repo, ["rev-list", "--count", upstream + "..HEAD"]).strip())
    if waiting:
        report.note(f"{waiting} commit(s) not pushed yet")
    else:
        report.ok(f"everything is pushed to {upstream}")


def check_uncommitted(repo, report):
    """Lists uncommitted paths and returns the ones flagged as stray."""
    flagged = set()
    paths = uncommitted_paths(repo)
    if not paths:
        report.ok("no uncommitted changes")
        return flagged
    report.note(f"{len(paths)} uncommitted path(s): commit them by name, never with add -A")
    for path in paths:
        reason = file_reason(path)
        full = Path(repo) / path
        if reason is None and full.is_file() and full.stat().st_size > BIG_FILE_BYTES:
            reason = "file over 5 MB"
        if reason:
            report.fail(f"{path}: {reason}, keep it out of the commit")
            flagged.add(path)
        else:
            report.note(f"  {path}")
    return flagged


def check_added_lines(repo, ref, flagged, report):
    """Secrets, key files and debug prints in what this work adds.

    Paths already flagged by check_uncommitted are not reported twice.
    """
    clean = True
    for path, number, text in git_base.added_lines(repo, ref):
        if DEBUG_MARKER in text:
            report.fail(f"{path}:{number}: {DEBUG_MARKER} print left in")
            clean = False
        for kind, start in line_secrets(text):
            report.fail(f"{path}:{number}: looks like a {kind} ({start})")
            clean = False
    for path in git_base.changed_files(repo, ref):
        if path in flagged:
            continue
        reason = file_reason(path)
        if reason in ("env file", "key file"):
            report.fail(f"{path}: {reason} is part of this work")
            clean = False
    if clean:
        report.ok(f"no secrets, key files or {DEBUG_MARKER} prints in the added lines")


def run_checks(repo, given_base, fetch):
    report = Report()
    base = git_base.find_base(repo, given_base)
    if base is None:
        report.fail("could not find the base branch: pass --base")
        return report
    branch = check_branch(repo, base, report)
    check_remote(repo, base, fetch, report)
    ref = git_base.base_ref(repo, base)
    if ref is None:
        report.fail(f"base branch {base} not found here or on origin")
        return report
    check_behind(repo, ref, report)
    check_commits(repo, ref, report)
    check_pushed(repo, branch, report)
    flagged = check_uncommitted(repo, report)
    check_added_lines(repo, ref, flagged, report)
    return report


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Check a branch is ready to ship.")
    parser.add_argument("--repo", default=".", help="the project folder")
    parser.add_argument("--base", help="the branch this work merges into (found from origin if left out)")
    parser.add_argument("--no-fetch", action="store_true", help="do not fetch the base branch first")
    parser.add_argument("--check-message", help="check one commit message and stop")
    return parser.parse_args(argv)


def check_one_message(repo, message):
    if not project_uses_commit_style(repo):
        print("note  no `<type>: <message>` rule in AGENTS.md or CLAUDE.md: message not checked")
        return 0
    problems = message_problems(message)
    if problems:
        print("FAIL  " + "; ".join(problems))
        return 1
    print("ok    message follows the project's commit rule")
    return 0


def main(argv):
    args = parse_args(argv)
    repo = Path(args.repo)
    if not repo.is_dir():
        print(f"error: {repo} is not a folder", file=sys.stderr)
        return 2
    if args.check_message is not None:
        return check_one_message(repo, args.check_message)
    try:
        git_base.run_git(repo, ["rev-parse", "--is-inside-work-tree"])
        report = run_checks(repo, args.base, not args.no_fetch)
    except git_base.GitError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print("\n".join(report.lines))
    if report.failed:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
