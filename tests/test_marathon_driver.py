"""Tests for the marathon driver Stop hook, run as Claude Code runs it."""

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

HOOK = Path(__file__).parent.parent / "template" / ".claude" / "hooks" / "marathon_driver.py"


def ledger_text(*, status="active", until="", steps=("[x] one", "[ ] two")):
    lines = "\n".join(f"{n}. {step}" for n, step in enumerate(steps, start=1))
    return (
        f"---\nrun: demo\nstatus: {status}\nstarted: 2026-01-01 00:00\n"
        f"until: {until}\nended:\nresume_after:\n---\n# Demo\n\n## Steps\n{lines}\n\n"
        "## Blocked\n- something: no checkbox here\n\n## Next\nStep 2\n"
    )


def in_hours(hours):
    return (datetime.now() + timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M")


@pytest.fixture
def project(tmp_path):
    (tmp_path / ".claude" / "runs").mkdir(parents=True)
    return tmp_path


def write_ledger(project, **kwargs):
    path = project / ".claude" / "runs" / "demo.md"
    path.write_text(ledger_text(**kwargs), encoding="utf-8")
    return path


def write_usage(project, five_hour=5.0, seven_day=6.0, resets_in=3600.0):
    record = {
        "written_at": int(time.time()),
        "rate_limits": {
            "five_hour": {"used_percentage": five_hour, "resets_at": time.time() + resets_in},
            "seven_day": {"used_percentage": seven_day, "resets_at": time.time() + resets_in},
        },
    }
    (project / ".claude" / "usage.json").write_text(json.dumps(record), encoding="utf-8")


def stop(project, session_id="s1", **env):
    result = subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps({"session_id": session_id, "cwd": str(project)}),
        capture_output=True,
        text=True,
        check=True,
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(project), **env},
    )
    return json.loads(result.stdout) if result.stdout else {}


def blocks(output):
    return output.get("decision") == "block"


# Without a deadline: the behaviour before time boxes existed.


def test_no_ledger_lets_the_turn_end(project):
    assert stop(project) == {}


def test_pending_step_is_named(project):
    write_ledger(project)
    output = stop(project)
    assert blocks(output)
    assert "step 2: two" in output["reason"]
    assert "1 of 2 steps done" in output["reason"]


def test_all_steps_checked_without_deadline_ends(project):
    write_ledger(project, steps=("[x] one", "[x] two"))
    write_usage(project)
    assert stop(project) == {}


@pytest.mark.parametrize("status", ["paused", "done"])
def test_inactive_ledger_is_ignored(project, status):
    write_ledger(project, status=status, until=in_hours(5))
    write_usage(project)
    assert stop(project) == {}


# Deadline not passed.


def test_all_steps_checked_before_deadline_asks_for_a_batch(project):
    write_ledger(project, until=in_hours(5), steps=("[x] one", "[x] two"))
    write_usage(project)
    output = stop(project)
    assert blocks(output)
    assert "Next batch" in output["reason"]
    assert "exhausted" in output["reason"]


def test_pending_step_before_deadline_reports_time_left(project):
    write_ledger(project, until=in_hours(5))
    write_usage(project)
    output = stop(project)
    assert blocks(output)
    assert "step 2: two" in output["reason"]
    assert "4h5" in output["reason"]


def test_too_little_time_for_a_batch_asks_to_finish(project):
    write_ledger(project, until=in_hours(0.2), steps=("[x] one", "[x] two"))
    write_usage(project)
    output = stop(project)
    assert blocks(output)
    assert "Finishing" in output["reason"]
    assert "Next batch" not in output["reason"]


def test_iso_separator_in_deadline_is_accepted(project):
    write_ledger(project, until=in_hours(5).replace(" ", "T"), steps=("[x] one",))
    write_usage(project)
    assert "Next batch" in stop(project)["reason"]


def test_unreadable_deadline_is_reported_not_ignored(project):
    write_ledger(project, until="tomorrow morning", steps=("[x] one", "[x] two"))
    write_usage(project)
    output = stop(project)
    assert blocks(output)
    assert "YYYY-MM-DD HH:MM" in output["reason"]


# Deadline passed.


@pytest.mark.parametrize("steps", [("[x] one", "[ ] two"), ("[x] one", "[x] two")])
def test_deadline_passed_asks_to_finish_once(project, steps):
    write_ledger(project, until=in_hours(-1), steps=steps)
    write_usage(project)
    output = stop(project)
    assert blocks(output)
    assert "deadline has passed" in output["reason"]
    assert "Start no new step" in output["reason"]
    assert not blocks(stop(project))


def test_deadline_passed_asks_to_finish_even_at_high_usage(project):
    write_ledger(project, until=in_hours(-1))
    write_usage(project, five_hour=95.0)
    assert "deadline has passed" in stop(project)["reason"]


# Usage.


@pytest.mark.parametrize("steps", [("[x] one", "[ ] two"), ("[x] one", "[x] two")])
def test_usage_at_warn_threshold_stops_the_run(project, steps):
    write_ledger(project, until=in_hours(5), steps=steps)
    write_usage(project, five_hour=80.0)
    output = stop(project)
    assert not blocks(output)
    assert "80%" in output["systemMessage"]


def test_weekly_window_counts_too(project):
    write_ledger(project)
    write_usage(project, five_hour=1.0, seven_day=90.0)
    assert not blocks(stop(project))


def test_warn_threshold_comes_from_the_environment(project):
    write_ledger(project)
    write_usage(project, five_hour=50.0)
    assert not blocks(stop(project, CLAUDE_USAGE_WARN_PERCENT="40"))


def test_a_window_that_has_reset_no_longer_counts(project):
    write_ledger(project)
    write_usage(project, five_hour=99.0, seven_day=99.0, resets_in=-60.0)
    assert blocks(stop(project))


def test_no_new_batch_without_a_usage_record(project):
    write_ledger(project, until=in_hours(5), steps=("[x] one", "[x] two"))
    output = stop(project)
    assert not blocks(output)
    assert "usage record" in output["systemMessage"]


def test_unmonitored_batches_can_be_allowed(project):
    write_ledger(project, until=in_hours(5), steps=("[x] one", "[x] two"))
    assert blocks(stop(project, CLAUDE_MARATHON_UNMONITORED="1"))


def test_pending_steps_continue_without_a_usage_record(project):
    write_ledger(project)
    assert blocks(stop(project))


# A run that has not progressed.


def test_stuck_step_ends_the_turn_and_says_so_once(project):
    write_ledger(project)
    assert blocks(stop(project))
    second = stop(project)
    assert not blocks(second)
    assert "no progress" in second["systemMessage"]
    assert stop(project) == {}


def test_checking_a_step_counts_as_progress(project):
    write_ledger(project, steps=("[ ] one", "[ ] two"))
    assert blocks(stop(project))
    write_ledger(project, steps=("[x] one", "[ ] two"))
    assert "step 2: two" in stop(project)["reason"]


def test_batch_request_is_not_repeated_when_nothing_was_added(project):
    write_ledger(project, until=in_hours(5), steps=("[x] one", "[x] two"))
    write_usage(project)
    assert blocks(stop(project))
    assert not blocks(stop(project))


def test_appending_a_batch_counts_as_progress(project):
    write_ledger(project, until=in_hours(5), steps=("[x] one", "[x] two"))
    write_usage(project)
    assert blocks(stop(project))
    write_ledger(project, until=in_hours(5), steps=("[x] one", "[x] two", "[ ] three"))
    assert "step 3: three" in stop(project)["reason"]


def test_a_second_batch_is_requested_after_the_first_is_done(project):
    write_usage(project)
    write_ledger(project, until=in_hours(5), steps=("[x] one",))
    assert "Next batch" in stop(project)["reason"]
    write_ledger(project, until=in_hours(5), steps=("[x] one", "[x] two"))
    assert "Next batch" in stop(project)["reason"]


# One session owns a run.


def test_another_session_is_not_sent_into_the_run(project):
    write_ledger(project)
    assert blocks(stop(project, session_id="owner"))
    assert stop(project, session_id="visitor") == {}


def test_pausing_releases_the_run_to_the_session_that_resumes_it(project):
    write_ledger(project, steps=("[ ] one", "[ ] two"))
    assert blocks(stop(project, session_id="owner"))
    write_ledger(project, status="paused", steps=("[x] one", "[ ] two"))
    assert stop(project, session_id="owner") == {}
    write_ledger(project, steps=("[x] one", "[ ] two"))
    assert blocks(stop(project, session_id="newcomer"))


def test_emptying_the_session_file_hands_the_run_over(project):
    ledger = write_ledger(project, steps=("[ ] one", "[ ] two"))
    assert blocks(stop(project, session_id="dead"))
    ledger.with_suffix(".session").write_text("", encoding="utf-8")
    write_ledger(project, steps=("[x] one", "[ ] two"))
    assert blocks(stop(project, session_id="newcomer"))
