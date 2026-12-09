"""ZA-OPRAVYANE row 280 (Alex Kostyniuk, LinkedIn 08.12: nested AGENTS.md files load only on a
Read; under Bash, grep-then-Edit and new files they are missed -- 36% for new files, his count).
Baton pointed at a task's logbook only when the human's message named the task. An agent that
writes into a task folder without having read its logbook got nothing until Stop.

Now PreToolUse, at the first Write, Edit or MultiEdit into a task folder in a session, points at the
task's logbook when the session's transcript shows no read of it. Once per folder and session; not
for the logbook itself; not for Bash (its paths are guessed).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "hooks" / "baton_pretool.py"


def _setup(tmp_path, read_it=False):
    folder = tmp_path / "tasks" / "invoice"
    folder.mkdir(parents=True)
    (folder / "LOGBOOK.md").write_text("---\nstate: active\n---\n\n## 2026-12-08 10:00 — x\n\ny\n", "utf-8")
    tr = tmp_path / "t.jsonl"
    rows = [{"type": "user", "message": {"role": "user", "content": "fix the totals"}}]
    if read_it:
        rows.append({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": "r1", "name": "Read",
             "input": {"file_path": str(folder / "LOGBOOK.md")}}]}})
    tr.write_text("".join(json.dumps(r) + "\n" for r in rows), "utf-8")
    return folder, tr


def _context(tmp_path, tr, tool, path, session="s1") -> str:
    env = {"PATH": "/usr/bin:/bin", "CLAUDE_PLUGIN_DATA": str(tmp_path / "data"),
           "BATON_LOGBOOK": "LOGBOOK.md", "BATON_HOME": str(tmp_path / "tasks"),
           "BATON_STATE_DIR": str(tmp_path / "state"), "HOME": str(tmp_path / "home")}
    ti = {"file_path": str(path), "content": "x"} if tool == "Write" else {
        "file_path": str(path), "old_string": "a", "new_string": "b"}
    event = {"session_id": session, "transcript_path": str(tr), "tool_name": tool, "tool_input": ti}
    out = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(event).encode("utf-8"),
                         capture_output=True, env=env)
    assert out.returncode == 0, out.stderr.decode("utf-8")
    text = out.stdout.decode("utf-8").strip()
    return ((json.loads(text) if text else {}).get("hookSpecificOutput") or {}).get("additionalContext", "")


def test_a_first_write_into_a_task_whose_logbook_was_not_read_points_at_it(tmp_path):
    folder, tr = _setup(tmp_path)
    said = _context(tmp_path, tr, "Write", folder / "totals.py")
    assert str(folder / "LOGBOOK.md") in said and "invoice" in said, said
    assert _context(tmp_path, tr, "Edit", folder / "totals.py") == "", "once per folder and session"
    import os
    import stat
    kept = tmp_path / "state" / "baton-pointed-s1.json"
    assert os.name == "nt" or stat.S_IMODE(kept.stat().st_mode) == 0o600, oct(kept.stat().st_mode)
    assert "invoice" in _context(tmp_path, tr, "Edit", folder / "totals.py", session="s2")


def test_a_session_that_read_the_logbook_gets_nothing(tmp_path):
    folder, tr = _setup(tmp_path, read_it=True)
    assert _context(tmp_path, tr, "Write", folder / "totals.py") == ""


def test_the_logbook_itself_and_files_outside_the_tasks_get_nothing(tmp_path):
    folder, tr = _setup(tmp_path)
    assert _context(tmp_path, tr, "Edit", folder / "LOGBOOK.md") == ""
    assert _context(tmp_path, tr, "Write", tmp_path / "elsewhere" / "a.py") == ""
    assert _context(tmp_path, tr, "Write", tmp_path / "tasks" / "loose.txt") == ""
