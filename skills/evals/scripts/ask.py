"""Runs a project's command with JSON in and reads its answer."""

import json
import subprocess
import time
from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class Reply:
    output: Any = None
    cost_usd: Optional[float] = None
    seconds: float = 0.0
    error: Optional[str] = None


def last_line(text):
    lines = text.strip().splitlines()
    if not lines:
        return "no message"
    return lines[-1][:300]


def read_reply(text):
    """The command prints {"output": ..., "cost_usd": ...}, or just the answer."""
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        return Reply(output=text.strip())
    if isinstance(value, dict) and "output" in value:
        return Reply(output=value["output"], cost_usd=value.get("cost_usd"))
    return Reply(output=value)


def ask(command, question, root, timeout):
    """Send question as JSON on stdin. Problems land in Reply.error, never raised."""
    start = time.monotonic()
    try:
        done = subprocess.run(
            command,
            shell=True,
            cwd=root,
            input=json.dumps(question, ensure_ascii=False),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return Reply(error=f"no answer in {timeout} seconds", seconds=timeout)
    seconds = round(time.monotonic() - start, 3)
    if done.returncode != 0:
        return Reply(error=f"exit {done.returncode}: {last_line(done.stderr)}", seconds=seconds)
    reply = read_reply(done.stdout)
    reply.seconds = seconds
    return reply


def judge_question(grader, case, output):
    return {
        "question": grader["question"],
        "input": case["input"],
        "expected": case.get("expected"),
        "output": output,
    }


def read_verdict(reply):
    """(yes, no or unknown, reason) from a judge's reply."""
    answer = reply.output
    reason = ""
    if isinstance(answer, dict):
        reason = str(answer.get("reason", ""))
        answer = answer.get("answer")
    word = str(answer).strip().lower().rstrip(".")
    if word not in ("yes", "no"):
        word = "unknown"
    return word, reason
