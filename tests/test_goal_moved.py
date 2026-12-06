"""Rows 244, 247, 253 (02-04.12.2026): a weakened `done_when:` passed in silence. In a sandbox
with v3.50.0 the agent changed `done_when: "all 40 integration tests pass on staging"` to
`"the code compiles"` with one Edit, and no hook compared it with what it was.

Now SessionStart keeps a fingerprint of each task's `done_when:` (and of `next:`), with the
`done_when` text itself, bounded, so it can say what it was. When it has moved since the last
board, the board says so once, the old line beside the new. The first value seen is recorded and
not said. Run as the harness runs it: the hook as a subprocess, JSON on stdin.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "hooks" / "baton_session_start.py"
OLD = "all 40 integration tests pass on staging"
NEW = "the code compiles"


def _header(done_when, nxt="Run the suite", quote='"', key="done_when"):
    return (f"---\nstate: active\nturn: us\nnext: {quote}{nxt}{quote}\n{key}: {quote}{done_when}{quote}\n---\n\n"
            "## 2026-12-01 10:00 — start\n\ntext\n")


def _board(tmp_path, source="startup", details=False):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("BATON_", "CLAUDE_PLUGIN", "CLAUDE_CONFIG_DIR"))}
    env.update(HOME=str(tmp_path / "home"), BATON_HOME=str(tmp_path / "tasks"), BATON_PAGE="off",
               BATON_BOX="off", BATON_LOGBOOK="LOGBOOK.md",
               BATON_SESSION_STATE=os.environ["BATON_SESSION_STATE"],
               BATON_BODY_STATE=str(tmp_path / "bodies.json"),
               BATON_LESSONS_STATE=str(tmp_path / "lessons.json"),
               BATON_IDENTITY=str(tmp_path / "id"), BATON_LEDGER=str(tmp_path / "ledger"))
    out = subprocess.run([sys.executable, str(HOOK)] + (["--details"] if details else []),
                         input=json.dumps({"source": source}).encode(), capture_output=True, env=env,
                         timeout=60)
    assert out.returncode == 0, out.stderr
    if details:
        return out.stdout.decode("utf-8")
    return json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"]


def _write(tmp_path, text):
    book = tmp_path / "tasks" / "release" / "LOGBOOK.md"
    book.parent.mkdir(parents=True, exist_ok=True)
    book.write_text(text, "utf-8")


def test_a_moved_done_when_is_said_once_with_the_old_beside_the_new(tmp_path):
    _write(tmp_path, _header(OLD))
    first = _board(tmp_path)
    assert "done_when changed" not in first, "the first value is recorded, not said"
    _write(tmp_path, _header(NEW))
    moved = _board(tmp_path)
    assert "done_when changed" in moved
    line = next(ln for ln in moved.splitlines() if "release" in ln and OLD in ln)
    assert NEW in line and line.index(OLD) < line.index(NEW)
    assert "done_when changed" not in _board(tmp_path), "said once"


def test_quoting_and_the_bulgarian_key_do_not_count_as_a_move(tmp_path):
    _write(tmp_path, _header(OLD))
    _board(tmp_path)
    _write(tmp_path, _header(OLD, quote="'"))
    assert "done_when changed" not in _board(tmp_path)
    _write(tmp_path, _header(OLD, key="kriterii_zavarshvane"))
    assert "done_when changed" not in _board(tmp_path)


def test_a_new_next_alone_is_not_said_but_is_recorded(tmp_path):
    _write(tmp_path, _header(OLD))
    _board(tmp_path)
    _write(tmp_path, _header(OLD, nxt="Something else now"))
    assert "done_when changed" not in _board(tmp_path)
    state = json.loads(Path(os.environ["BATON_SESSION_STATE"]).read_text("utf-8"))
    rec = state["goals"][str(tmp_path / "tasks" / "release")]
    assert set(rec) == {"done_when", "next"} and "text" not in rec["next"]


def test_a_removed_done_when_is_said(tmp_path):
    _write(tmp_path, _header(OLD))
    _board(tmp_path)
    _write(tmp_path, "---\nstate: active\nturn: us\nnext: \"x\"\n---\n\n## 2026-12-01 10:00 — a\n\nb\n")
    moved = _board(tmp_path)
    assert "done_when changed" in moved and OLD in moved


def test_details_and_a_compaction_do_not_use_up_the_notice(tmp_path):
    _write(tmp_path, _header(OLD))
    _board(tmp_path)
    _write(tmp_path, _header(NEW))
    _board(tmp_path, details=True)
    _board(tmp_path, source="compact")
    assert "done_when changed" in _board(tmp_path)
