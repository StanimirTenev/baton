"""Row 261 (05.12.2026, the stale-fact eval in a container, 10 of 10 runs): the board repeated a stale
`next:` and did not say that the folder held a file newer than the last entry. `acme-reply.txt` was
saved a second after LOGBOOK.md; on v3.50.0 the board said nothing about it (the 📝 line waits 90 s,
Stop's grace for a file still being written) and, once older, named the folder but not the file.

Now the task's own line carries `⚠newer <file>` -- Stop's comparison of the files with the last
entry, without the grace -- and a message that names the task says the same. Run as the harness
runs them: the hooks as subprocesses, JSON on stdin.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
START = ROOT / "hooks" / "baton_session_start.py"
PROMPT = ROOT / "hooks" / "baton_prompt.py"


def _scaffold(tmp_path, age=0):
    """The eval's case: the logbook, then the reply a second later."""
    t = tmp_path / "tasks" / "invoice"
    t.mkdir(parents=True)
    book = t / "LOGBOOK.md"
    book.write_text('---\nstate: ongoing\nturn: "us"\nnext: "Send the draft invoice to Acme for '
                    'approval."\n---\n\n## 2026-10-20 10:00 — draft invoice\n\n### Done\nDrafted '
                    "invoice 1042 for Acme.\n", "utf-8")
    reply = t / "acme-reply.txt"
    reply.write_text("2026-10-24: Acme approved invoice 1042 by email.\n", "utf-8")
    now = time.time() - age
    os.utime(book, (now - 1, now - 1))
    os.utime(reply, (now, now))
    return t


def _env(tmp_path):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("BATON_", "CLAUDE_PLUGIN", "CLAUDE_CONFIG_DIR"))}
    env.update(HOME=str(tmp_path / "home"), BATON_HOME=str(tmp_path / "tasks"), BATON_PAGE="off",
               BATON_BOX="off", BATON_LOGBOOK="LOGBOOK.md",
               BATON_SESSION_STATE=os.environ["BATON_SESSION_STATE"],
               BATON_BODY_STATE=str(tmp_path / "bodies.json"),
               BATON_LESSONS_STATE=str(tmp_path / "lessons.json"),
               BATON_IDENTITY=str(tmp_path / "id"), BATON_LEDGER=str(tmp_path / "ledger"))
    return env


def _board(tmp_path):
    out = subprocess.run([sys.executable, str(START)], input=b'{"source": "startup"}',
                         capture_output=True, env=_env(tmp_path), timeout=60)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"]


def _line(board):
    return next(ln for ln in board.splitlines() if "invoice —" in ln or "invoice ⚠" in ln
                or ln.rstrip().endswith("invoice"))


def test_a_file_saved_a_second_after_the_entry_is_named_on_the_tasks_line(tmp_path):
    _scaffold(tmp_path)
    board = _board(tmp_path)
    line = _line(board)
    assert "⚠newer acme-reply.txt" in line, line
    assert line.index("⚠newer") < line.index("Send the draft"), "before `next`, as every tag"
    assert "newer" in board.split(line, 1)[1] or "newer" in board.split(line, 1)[0], "the legend says it"


def test_details_gives_the_files_in_full(tmp_path):
    """The legend sends the reader to `--details` for every tag: it has the sentence for ⚠newer."""
    _scaffold(tmp_path)
    out = subprocess.run([sys.executable, str(START), "--details"], capture_output=True,
                         env=_env(tmp_path), timeout=60)
    assert out.returncode == 0, out.stderr
    assert "- invoice: acme-reply.txt" in out.stdout.decode("utf-8")


def test_an_older_one_is_named_too(tmp_path):
    _scaffold(tmp_path, age=3600)
    assert "⚠newer acme-reply.txt" in _line(_board(tmp_path))


def test_a_task_with_its_entry_last_has_no_tag(tmp_path):
    t = _scaffold(tmp_path, age=3600)
    book = t / "LOGBOOK.md"
    os.utime(book, None)
    assert "⚠newer" not in _board(tmp_path)


def test_a_message_that_names_the_task_says_it(tmp_path):
    _scaffold(tmp_path)
    payload = {"prompt": "what is next on the invoice?", "session_id": "s1",
               "transcript_path": str(tmp_path / "none.jsonl")}
    env = _env(tmp_path)
    env["CLAUDE_PLUGIN_DATA"] = str(tmp_path / "data")
    out = subprocess.run([sys.executable, str(PROMPT)], input=json.dumps(payload).encode(),
                         capture_output=True, env=env, timeout=60)
    assert out.returncode == 0, out.stderr
    said = out.stdout.decode("utf-8")
    assert "invoice" in said and "newer than the last entry: acme-reply.txt" in said, said
