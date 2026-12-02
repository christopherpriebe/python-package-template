"""Tests for the usage guard PreToolUse hook, run as Claude Code runs it."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

HOOK = Path(__file__).parent.parent / "template" / ".claude" / "hooks" / "usage_guard.py"


@pytest.fixture
def project(tmp_path):
    (tmp_path / ".claude" / "runs").mkdir(parents=True)
    return tmp_path


def write_usage(project, used, resets_in=3600.0):
    record = {
        "rate_limits": {
            "five_hour": {"used_percentage": used, "resets_at": time.time() + resets_in},
            "seven_day": {"used_percentage": 1.0, "resets_at": time.time() + resets_in},
        }
    }
    (project / ".claude" / "usage.json").write_text(json.dumps(record), encoding="utf-8")


def call(project, tool_name, tool_input, **extra):
    payload = {"cwd": str(project), "tool_name": tool_name, "tool_input": tool_input, **extra}
    result = subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(project)},
    )
    return json.loads(result.stdout)["hookSpecificOutput"] if result.stdout else {}


def denied(output):
    return output.get("permissionDecision") == "deny"


def test_no_usage_record_passes_through(project):
    assert call(project, "Bash", {"command": "uv run nox"}) == {}


def test_below_warn_threshold_is_silent(project):
    write_usage(project, 79.0)
    assert call(project, "Bash", {"command": "uv run nox"}) == {}


def test_warn_threshold_warns_once_per_interval(project):
    write_usage(project, 85.0)
    first = call(project, "Bash", {"command": "uv run nox"})
    assert not denied(first)
    assert "Do not start another step" in first["additionalContext"]
    assert call(project, "Bash", {"command": "uv run nox"}) == {}


def test_stop_threshold_denies_new_work(project):
    write_usage(project, 92.0)
    assert denied(call(project, "Bash", {"command": "uv run nox"}))
    assert denied(call(project, "Edit", {"file_path": str(project / "src" / "a.py")}))
    assert denied(call(project, "Agent", {"prompt": "implement step 3"}))


@pytest.mark.parametrize(
    ("tool_name", "tool_input"),
    [
        ("Read", {"file_path": "README.md"}),
        ("Bash", {"command": "git add -A && git commit -m checkpoint"}),
        ("CronCreate", {"cron": "7 15 * * *", "prompt": "Resume marathon demo"}),
    ],
)
def test_stop_threshold_allows_checkpoint_actions(project, tool_name, tool_input):
    write_usage(project, 95.0)
    assert not denied(call(project, tool_name, tool_input))


def test_stop_threshold_allows_ledger_edits(project):
    write_usage(project, 95.0)
    ledger = project / ".claude" / "runs" / "demo.md"
    assert not denied(call(project, "Edit", {"file_path": str(ledger)}))


def test_checkpoint_commands_cannot_smuggle_other_work(project):
    write_usage(project, 95.0)
    assert denied(call(project, "Bash", {"command": "git commit -m x && uv run nox"}))
    assert denied(call(project, "Bash", {"command": "git log | sh"}))


def test_subagent_is_told_to_stop_and_report(project):
    write_usage(project, 95.0)
    output = call(project, "Bash", {"command": "cargo build"}, agent_id="a1")
    assert denied(output)
    assert "subagent" in output["permissionDecisionReason"]
    assert "CronCreate" not in output["permissionDecisionReason"]


def test_a_window_that_has_reset_no_longer_counts(project):
    write_usage(project, 99.0, resets_in=-60.0)
    assert call(project, "Bash", {"command": "uv run nox"}) == {}
