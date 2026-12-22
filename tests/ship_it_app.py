"""Shared helpers for the SHIP-IT skill's tests: script loading and git repos."""

import importlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from security_app import run_main  # noqa: E402,F401

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL = REPO_ROOT / "skills" / "SHIP-IT"
SCRIPTS = SKILL / "scripts"

# The scripts import each other (git_base) by name, as they
# do when run from their own folder.
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

KICKOFF_RULE = "- One line only: `<type>: <message>`, where type is feat, fix.\n"


def load(name):
    return importlib.import_module(name)


def git(repo, *args):
    result = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True)
    if result.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {result.stderr}")
    return result.stdout


def quiet_git_env(test):
    """Make git ignore the machine's own config, so tests behave the same anywhere."""
    folder = tempfile.mkdtemp()
    values = {
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
        "HOME": folder,
    }
    patcher = mock.patch.dict(os.environ, values)
    patcher.start()
    test.addCleanup(patcher.stop)


def write(repo, path, text):
    full = Path(repo) / path
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(text, encoding="utf-8")


def commit(repo, path, text, message):
    write(repo, path, text)
    git(repo, "add", path)
    git(repo, "commit", "-q", "-m", message)


def make_repo(test, rules=KICKOFF_RULE):
    """A clone of a bare origin with one pushed commit on main.

    Returns (work folder, origin folder). rules goes into AGENTS.md;
    None leaves AGENTS.md out.
    """
    quiet_git_env(test)
    temp = tempfile.TemporaryDirectory()
    test.addCleanup(temp.cleanup)
    root = Path(temp.name)
    origin = root / "origin.git"
    work = root / "work"
    git(root, "init", "-q", "--bare", "-b", "main", str(origin))
    git(root, "clone", "-q", str(origin), str(work))
    git(work, "switch", "-q", "-c", "main")
    if rules is None:
        commit(work, "README.md", "# Shop\n", "chore: start")
    else:
        commit(work, "AGENTS.md", "# Shop\n\n" + rules, "chore: start")
    git(work, "push", "-q", "-u", "origin", "main")
    git(work, "remote", "set-head", "origin", "main")
    return work, origin


def make_branch(repo, name="feat/cart"):
    git(repo, "switch", "-q", "-c", name)
