"""ZA-OPRAVYANE row 229 (Mauricio Voto, X, 01.12: "does Baton show that mismatch in the logbook
entry or in a separate view?"). A pinned test run that disagreed with an entry's "tests pass" was
said once, at the next Stop or SessionStart, and kept only in `baton.tests.<folder>.json`; the
board did not show it. Now the task's line carries `⚠tests` while that entry is still the top one
-- a new entry is the acknowledgement -- and `--details` gives the sentence.

Run as the harness runs SessionStart: a subprocess fed JSON on stdin.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "hooks" / "baton_session_start.py"
TOP = "## 2026-11-30 10:00 — fix the login test"


def _setup(tmp_path, verdict="failed", entry=TOP):
    root = tmp_path / "tasks"
    (root / "login").mkdir(parents=True)
    (root / "login" / "LOGBOOK.md").write_text(
        f'---\nstate: active\nturn: us\nnext: "ship it"\n---\n\n{TOP}\n\nAll tests pass.\n',
        "utf-8")
    data = tmp_path / "data"
    data.mkdir()
    (data / "baton.tests.login.json").write_text(json.dumps({
        "name": "login", "entry": entry, "state": "done", "verdict": verdict, "exit": 1,
        "finished": "2026-11-30T10:05:00", "command": "pytest -q", "cwd": str(root),
        "reported": True}), "utf-8")
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("CLAUDE_PLUGIN", "CLAUDE_CONFIG_DIR", "BATON_HOME", "BATON_LOGBOOK"))}
    env.update(HOME=str(home), BATON_HOME=str(root), BATON_LOGBOOK="LOGBOOK.md",
               CLAUDE_PLUGIN_DATA=str(data))
    return env


def _board(env, *args):
    out = subprocess.run([sys.executable, str(HOOK), *args], capture_output=True, env=env,
                         input=json.dumps({"source": "startup", "session_id": "s"}).encode())
    assert out.returncode == 0, out.stderr
    text = out.stdout.decode("utf-8")
    return json.loads(text)["hookSpecificOutput"]["additionalContext"] if not args else text


def _line(board):
    return next(ln for ln in board.splitlines() if "login" in ln and ln.lstrip().startswith("-"))


def test_a_run_that_disagreed_is_on_the_task_line(tmp_path):
    board = _board(_setup(tmp_path))
    assert "⚠tests" in _line(board), board


def test_details_says_what_the_run_said(tmp_path):
    out = _board(_setup(tmp_path), "--details")
    assert "failed (exit 1)" in out and "pytest -q" in out, out


def test_a_new_entry_acknowledges_it(tmp_path):
    board = _board(_setup(tmp_path, entry="## 2026-11-29 09:00 — an older entry"))
    assert "⚠tests" not in board


def test_a_run_that_passed_is_not_shown(tmp_path):
    board = _board(_setup(tmp_path, verdict="passed"))
    assert "⚠tests" not in board
