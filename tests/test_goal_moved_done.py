"""ZA-OPRAVYANE row 274 (Karthikeyan Subramanian, LinkedIn 08.12): "where does the old done_when
line show up, in the agent's next context or in front of the human when they accept done? If the
second, it works as a gate without blocking." Until v3.52.0 only the first: the next board's
additionalContext, with "tell the human". Now, when the goal moved since the last board and the
entry written in this turn says it is done, Stop puts the old line and the new one in front of the
human (systemMessage), without blocking. A moved goal with no "done" says nothing here.

Through the hooks as the harness runs them: SessionStart for the board, then Stop.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
START = ROOT / "hooks" / "baton_session_start.py"
STOP = ROOT / "hooks" / "baton_stop.py"
OLD = "all 40 integration tests pass on staging"
NEW = "the code compiles"


def _env(tmp_path):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("BATON_", "CLAUDE_PLUGIN", "CLAUDE_CONFIG_DIR"))}
    env.update(HOME=str(tmp_path / "home"), BATON_HOME=str(tmp_path / "tasks"), BATON_PAGE="off",
               BATON_BOX="off", BATON_LOGBOOK="LOGBOOK.md",
               BATON_SESSION_STATE=str(tmp_path / "session.json"),
               BATON_BODY_STATE=str(tmp_path / "bodies.json"),
               BATON_LESSONS_STATE=str(tmp_path / "lessons.json"),
               BATON_STATE_DIR=str(tmp_path / "state"),
               BATON_IDENTITY=str(tmp_path / "id"), BATON_LEDGER=str(tmp_path / "ledger"))
    return env


def _book(folder: Path, done_when: str, title: str, when: datetime) -> None:
    """The header with `done_when`, then a new entry on top of the ones already there."""
    folder.mkdir(parents=True, exist_ok=True)
    book = folder / "LOGBOOK.md"
    below = book.read_text("utf-8").split("\n---\n\n", 1)[1] if book.exists() else ""
    book.write_text(
        f"---\nstate: active\nturn: us\nnext: \"x\"\ndone_when: \"{done_when}\"\n---\n\n"
        f"## {when:%Y-%m-%d %H:%M} — {title}\n\n### What was asked\nShip the release to staging.\n"
        "### Done\nwork.txt changed; the build ran on the staging box and the service restarted.\n"
        "### Result\nThe release is on staging and answers its health check; the smoke tests of the billing and the login pages passed by hand.\n"
        "### Still open\nNothing for this step.\n\n" + below, "utf-8")


def _setup(tmp_path):
    env = _env(tmp_path)
    folder = tmp_path / "tasks" / "release"
    then = datetime.now() - timedelta(hours=2)
    _book(folder, OLD, "start", then)
    old = time.time() - 7200
    os.utime(folder / "LOGBOOK.md", (old, old))
    (folder / "notes.txt").write_text("n", "utf-8")     # older work, recorded: the folder is looked at
    os.utime(folder / "notes.txt", (old - 600, old - 600))
    out = subprocess.run([sys.executable, str(START)], input=json.dumps({"source": "startup"}).encode(),
                         capture_output=True, env=env, timeout=60)
    assert out.returncode == 0, out.stderr
    tr = tmp_path / "t.jsonl"
    started = (datetime.now() - timedelta(hours=1)).astimezone().isoformat()
    at = (datetime.now() - timedelta(minutes=50)).astimezone().isoformat()
    tr.write_text(json.dumps({"timestamp": started}) + "\n" + json.dumps({
        "type": "assistant", "timestamp": at, "cwd": str(folder), "message": {"content": [
            {"type": "tool_use", "id": "e1", "name": "Edit",
             "input": {"file_path": str(folder / "LOGBOOK.md")}}]}}) + "\n", "utf-8")
    assert _stop(env, tr) == {}, "the first look only remembers"
    return env, folder, tr


def _work(folder: Path) -> None:
    (folder / "work.txt").write_text("w", "utf-8")
    ten = time.time() - 600
    os.utime(folder / "work.txt", (ten, ten))


def _stop(env, tr):
    out = subprocess.run([sys.executable, str(STOP)], input=json.dumps(
        {"session_id": "s", "transcript_path": str(tr)}), capture_output=True, text=True, env=env)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout) if out.stdout.strip() else {}


def test_a_goal_moved_in_the_turn_that_says_done_is_shown_to_the_human(tmp_path):
    env, folder, tr = _setup(tmp_path)
    _work(folder)
    _book(folder, NEW, "release done", datetime.now())
    got = _stop(env, tr)
    assert got.get("decision") != "block", got
    msg = got.get("systemMessage", "")
    assert OLD in msg and NEW in msg and msg.index(OLD) < msg.index(NEW), got
    assert "release" in msg
    assert OLD not in _stop(env, tr).get("systemMessage", ""), "said once"


def test_a_goal_moved_without_done_says_nothing_here(tmp_path):
    env, folder, tr = _setup(tmp_path)
    _work(folder)
    _book(folder, NEW, "halfway through the migration", datetime.now())
    assert OLD not in _stop(env, tr).get("systemMessage", "")


def test_done_with_the_goal_unchanged_says_nothing(tmp_path):
    env, folder, tr = _setup(tmp_path)
    _work(folder)
    _book(folder, OLD, "release done", datetime.now())
    assert "done_when" not in _stop(env, tr).get("systemMessage", "")
