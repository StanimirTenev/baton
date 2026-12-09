"""ZA-OPRAVYANE row 275 (a post by Emmanuel R., 16.10: "that read threw EAGAIN, the hook saw an
empty event, and it allowed"). The probe on 3.51.1 (`proba/emmanuel/`): an empty stdin to
PreToolUse, Stop, SessionStart and PreCompact -- each exited 0, wrote its heartbeat as on a real
run, and the doctor said ✅. A hook that never saw its event did not do its check, and nothing told
that apart from a check that passed. The run still exits 0 and blocks nothing (a hook that cannot
read must not break the session); its heartbeat now says `empty`, and the doctor shows ⚠️.

Run the way the harness runs them: subprocesses, the event on stdin.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ["baton_pretool", "baton_stop", "baton_session_start", "baton_precompact", "baton_prompt",
         "baton_batch", "baton_stop_failure"]


def _env(tmp_path):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("BATON_", "CLAUDE_PLUGIN", "CLAUDE_CONFIG_DIR"))}
    (tmp_path / "home" / ".claude").mkdir(parents=True, exist_ok=True)
    env.update(HOME=str(tmp_path / "home"), BATON_HOME=str(tmp_path / "tasks"), BATON_PAGE="off",
               CLAUDE_PLUGIN_ROOT=str(ROOT), CLAUDE_PLUGIN_DATA=str(tmp_path / "data"),
               BATON_SESSION_STATE=str(tmp_path / "s.json"), BATON_BODY_STATE=str(tmp_path / "b.json"),
               BATON_LESSONS_STATE=str(tmp_path / "l.json"), BATON_STATE_DIR=str(tmp_path / "state"),
               BATON_MANAGED_DIR=str(tmp_path / ".managed"))
    return env


def _run(tmp_path, hook, stdin: bytes):
    return subprocess.run([sys.executable, str(ROOT / "hooks" / f"{hook}.py")], input=stdin,
                          capture_output=True, env=_env(tmp_path), timeout=60)


@pytest.mark.parametrize("hook", HOOKS)
@pytest.mark.parametrize("stdin", [b"", b"  \n", b"{not json", b"[]"], ids=["empty", "blank", "broken", "list"])
def test_an_event_the_hook_could_not_read_is_marked(tmp_path, hook, stdin):
    out = _run(tmp_path, hook, stdin)
    assert out.returncode == 0, out.stderr
    beat = (tmp_path / "data" / f"baton.beat.{hook}").read_text("utf-8").split()
    assert beat[1:] == ["empty"], beat


@pytest.mark.parametrize("hook", ["baton_pretool", "baton_stop", "baton_prompt", "baton_precompact"])
def test_a_real_event_is_not(tmp_path, hook):
    out = _run(tmp_path, hook, b'{"session_id": "s1", "tool_name": "Read", "tool_input": {}}')
    assert out.returncode == 0, out.stderr
    beat = (tmp_path / "data" / f"baton.beat.{hook}").read_text("utf-8").split()
    assert len(beat) == 1, beat


def test_the_doctor_shows_an_empty_run_apart_from_a_good_one(tmp_path):
    for hook in ("baton_session_start", "baton_prompt", "baton_batch"):
        _run(tmp_path, hook, b'{"session_id": "s1"}')
    _run(tmp_path, "baton_stop", b"")
    out = subprocess.run([sys.executable, str(ROOT / "tools" / "baton_doctor.py")],
                         capture_output=True, text=True, env=_env(tmp_path))
    stop = next(ln for ln in out.stdout.splitlines() if " Stop " in ln and "last" in ln)
    assert "⚠️" in stop and "EMPTY event" in stop and "✅" not in stop, out.stdout
    prompt = next(ln for ln in out.stdout.splitlines() if "UserPromptSubmit" in ln)
    assert "✅" in prompt, out.stdout


def test_a_hook_run_by_hand_with_dev_null_is_not_an_empty_event(tmp_path):
    """The baton-inventory skill runs SessionStart with `</dev/null`: a person, not the harness."""
    with open(os.devnull, "rb") as null:
        out = subprocess.run([sys.executable, str(ROOT / "hooks" / "baton_session_start.py")],
                             stdin=null, capture_output=True, env=_env(tmp_path), timeout=60)
    assert out.returncode == 0, out.stderr
    beat = (tmp_path / "data" / "baton.beat.baton_session_start").read_text("utf-8").split()
    assert len(beat) == 1, beat
