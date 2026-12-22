"""Small git helpers for git_state.py."""

import re
import subprocess
from pathlib import Path

HUNK_HEADER = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
MAX_FILE_BYTES = 1_000_000


class GitError(Exception):
    """A git command failed; the message says which and why."""


def run_git(repo, args, allow_fail=False):
    """Run git in repo and return its output. Raises GitError on failure."""
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0 and not allow_fail:
        message = result.stderr.strip() or result.stdout.strip()
        raise GitError(f"git {' '.join(args)}: {message}")
    if result.returncode != 0:
        return None
    return result.stdout


def has_ref(repo, ref):
    output = run_git(repo, ["rev-parse", "--verify", "--quiet", ref + "^{commit}"], allow_fail=True)
    return output is not None


def current_branch(repo):
    """The branch name, or None when HEAD is detached."""
    output = run_git(repo, ["symbolic-ref", "--short", "-q", "HEAD"], allow_fail=True)
    if output is None:
        return None
    return output.strip()


def find_base(repo, given=None):
    """The branch this work merges into: given, else origin's default, else main or master."""
    if given:
        return given
    output = run_git(repo, ["symbolic-ref", "--short", "-q", "refs/remotes/origin/HEAD"], allow_fail=True)
    if output and output.strip().startswith("origin/"):
        return output.strip()[len("origin/"):]
    for name in ("main", "master"):
        if has_ref(repo, "origin/" + name):
            return name
    for name in ("main", "master"):
        if has_ref(repo, name):
            return name
    return None


def base_ref(repo, base):
    """origin/<base> when it exists, else the local <base>, else None."""
    if has_ref(repo, "origin/" + base):
        return "origin/" + base
    if has_ref(repo, base):
        return base
    return None


def untracked_files(repo):
    output = run_git(repo, ["ls-files", "--others", "--exclude-standard", "-z"])
    names = []
    for name in output.split("\0"):
        if name:
            names.append(name)
    return names


def read_small_text(path):
    """The file's text, or None when it is too big or not text."""
    try:
        if path.stat().st_size > MAX_FILE_BYTES:
            return None
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def parse_added_lines(diff_text):
    """Yield (path, line number, text) for each added line of a -U0 diff."""
    path = None
    line_number = 0
    for line in diff_text.splitlines():
        if line.startswith("+++ "):
            target = line[4:]
            if target == "/dev/null":
                path = None
            else:
                path = target[2:] if target.startswith("b/") else target
            continue
        if line.startswith("--- "):
            continue
        header = HUNK_HEADER.match(line)
        if header:
            line_number = int(header.group(1))
            continue
        if path is None:
            continue
        if line.startswith("+"):
            yield path, line_number, line[1:]
            line_number += 1


def added_lines(repo, ref):
    """Every line this work adds against ref: tracked changes, then untracked files."""
    diff_text = run_git(repo, ["diff", "-U0", "--no-color", "--no-ext-diff", ref, "--"])
    for item in parse_added_lines(diff_text):
        yield item
    for name in untracked_files(repo):
        text = read_small_text(Path(repo) / name)
        if text is None:
            continue
        for index, line in enumerate(text.splitlines(), start=1):
            yield name, index, line


def changed_files(repo, ref):
    """Paths changed against ref (tracked, not deleted), plus untracked files."""
    output = run_git(repo, ["diff", "--name-only", "--diff-filter=d", "-z", ref, "--"])
    names = []
    for name in output.split("\0"):
        if name:
            names.append(name)
    for name in untracked_files(repo):
        if name not in names:
            names.append(name)
    return names
