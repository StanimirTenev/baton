"""ZA-OPRAVYANE row 159 (16.11): a logbook that is not valid UTF-8 crashed the Stop hook --
`future_dated` read it strictly and UnicodeDecodeError is not an OSError. The turn went through
unchecked, and only the crash marker said so. Reproduced on v3.49.0 (02.12): one byte 0xE9 (a
cp1252 `é`) in an entry, and Stop leaves `baton.beat.baton_stop.crashed`.

The board already read logbooks with errors replaced (`read_head`); every hook now does the same.
Run the way the harness runs them: a subprocess fed JSON on stdin, then no crash marker.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ("baton_stop", "baton_session_start", "baton_prompt", "baton_stop_failure")


def _tasks(tmp_path) -> Path:
    root = tmp_path / "tasks"
    folder = root / "alpha"
    folder.mkdir(parents=True)
    book = folder / "LOGBOOK.md"
    book.write_bytes("---\nstate: active\nturn: us\n---\n\n## 2026-01-01 00:00 — x\n\n".encode()
                     + b"caf\xe9 au lait\n")
    (folder / ".batonignore").write_bytes(b"cache/ # caf\xe9\n")
    now = time.time()
    os.utime(book, (now - 3600, now - 3600))
    work = folder / "draft.md"
    work.write_text("x", "utf-8")
    os.utime(work, (now - 600, now - 600))
    return root


def _env(tmp_path, root, data):
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("BATON_", "CLAUDE_PLUGIN", "CLAUDE_CONFIG_DIR"))}
    env["BATON_MANAGED_DIR"] = os.environ["BATON_MANAGED_DIR"]
    env.update(HOME=str(home), BATON_HOME=str(root), BATON_LOGBOOK="LOGBOOK.md",
               CLAUDE_PLUGIN_DATA=str(data), BATON_STATE_DIR=str(tmp_path / "state"),
               BATON_LESSONS_STATE=str(data / "baton.lessons.json"),
               BATON_BODY_STATE=str(data / "bodies.json"),
               BATON_SESSION_STATE=os.environ["BATON_SESSION_STATE"],
               BATON_LEDGER=str(data / "ledger"), BATON_IDENTITY=str(data / "identity"),
               BATON_PAGE="off", BATON_BOX="off")
    return env


def test_no_hook_crashes_on_a_logbook_that_is_not_utf8(tmp_path):
    root = _tasks(tmp_path)
    for hook in HOOKS:
        data = tmp_path / f"data-{hook}"
        data.mkdir()
        payload = {"session_id": "s1", "prompt": "continue with alpha", "cwd": str(root / "alpha"),
                   "hook_event_name": "x", "transcript_path": ""}
        out = subprocess.run([sys.executable, str(ROOT / "hooks" / f"{hook}.py")],
                             input=json.dumps(payload).encode(), capture_output=True,
                             env=_env(tmp_path, root, data))
        assert out.returncode == 0, (hook, out.stderr)
        crashed = data / f"baton.beat.{hook}.crashed"
        assert not crashed.exists(), (hook, crashed.read_text("utf-8"))


def test_stop_still_hands_the_work_back(tmp_path):
    """Not only no crash: the check runs, and the folder's unrecorded work is named."""
    root = _tasks(tmp_path)
    data = tmp_path / "data"
    data.mkdir()
    out = subprocess.run([sys.executable, str(ROOT / "hooks" / "baton_stop.py")], input=b"{}",
                         capture_output=True, env=_env(tmp_path, root, data))
    assert out.returncode == 0, out.stderr
    said = json.loads(out.stdout)
    assert said.get("decision") == "block" and "alpha" in said["reason"]
