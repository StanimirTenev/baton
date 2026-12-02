"""ZA-OPRAVYANE row 174 (16.11): Stop read no Gemini transcript, so under Gemini every file saved
since the session began counted as this session's -- another process's included. Gemini's chat
file is now read for its tool calls, as Codex's rollout is (`_baton.gemini_calls`). The shape is
the one the live runs of 17.11 left (Gemini CLI 0.68.0): `{"type": "gemini", "timestamp",
"toolCalls": [{"id", "name", "args", "status", "timestamp"}]}`, with `$set` lines between.

Run as Gemini runs it: Stop as a subprocess fed an AfterAgent payload.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STOP = ROOT / "hooks" / "baton_stop.py"
spec = importlib.util.spec_from_file_location("_baton_g", ROOT / "hooks" / "_baton.py")
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)


def _iso(ago: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(seconds=ago)).isoformat().replace("+00:00", "Z")


def _chat(path: Path, written: Path, shell_dir: Path | None = None) -> Path:
    calls = [{"id": "update_topic__call_1", "name": "update_topic",
              "args": {"title": "notes", "summary": "writing the notes"}, "status": "success",
              "timestamp": _iso(700)},
             {"id": "write_file__call_2", "name": "write_file",
              "args": {"file_path": str(written), "content": "x\n"}, "status": "success",
              "timestamp": _iso(650)}]
    if shell_dir is not None:
        calls.append({"id": "run_shell_command__call_3", "name": "run_shell_command",
                      "args": {"command": "make", "dir_path": str(shell_dir)}, "status": "success",
                      "timestamp": _iso(640)})
    lines = [{"sessionId": "g1", "projectHash": "h", "startTime": _iso(3600),
              "lastUpdated": _iso(10), "kind": "main"},
             {"id": "u1", "timestamp": _iso(3500), "type": "user", "content": [{"text": "go"}]},
             {"$set": {"lastUpdated": _iso(3400)}},
             {"id": "m1", "timestamp": _iso(701), "type": "gemini", "content": "",
              "model": "gemini-3-flash-preview", "toolCalls": calls}]
    path.write_text("".join(json.dumps(x) + "\n" for x in lines), "utf-8")
    return path


def _task(root: Path, name: str) -> Path:
    folder = root / name
    folder.mkdir(parents=True)
    book = folder / "LOGBOOK.md"
    book.write_text("---\nstate: active\ndone_when: x\n---\n\n## 2026-01-01 10:00 — a\n\nb\n", "utf-8")
    old = time.time() - 7200
    os.utime(book, (old, old))
    work = folder / "notes.md"
    work.write_text("x", "utf-8")
    os.utime(work, (time.time() - 600, time.time() - 600))
    return folder


def test_the_reader_finds_the_calls(tmp_path):
    written = tmp_path / "a" / "notes.md"
    calls = core.gemini_calls(str(_chat(tmp_path / "c.jsonl", written, tmp_path / "b")))
    assert os.path.normcase(str(written)) in calls["files"]
    assert os.path.normcase(str(tmp_path / "b")) in calls["cwds"]
    assert len(calls["windows"]) == 1
    assert any("writing the notes" in t for t in calls["texts"])


def test_an_unreadable_or_empty_chat_is_none(tmp_path):
    assert core.gemini_calls(str(tmp_path / "missing.jsonl")) is None
    (tmp_path / "e.jsonl").write_text('{"$set": {"lastUpdated": "x"}}\n', "utf-8")
    assert core.gemini_calls(str(tmp_path / "e.jsonl")) is None


def test_stop_under_gemini_hands_back_only_this_sessions_folder(tmp_path):
    root = tmp_path / "tasks"
    mine = _task(root, "mine")
    _task(root, "theirs")                     # a file saved in the hour, by someone else
    chat = _chat(tmp_path / "session-g1.jsonl", mine / "notes.md")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE_PLUGIN", "BATON_HOME"))}
    env.update(BATON_HOME=str(root), BATON_LOGBOOK="LOGBOOK.md", HOME=str(tmp_path / "home"),
               BATON_STATE_DIR=str(tmp_path / "state"))
    payload = {"session_id": "g1", "transcript_path": str(chat), "cwd": str(root),
               "hook_event_name": "AfterAgent", "timestamp": _iso(0), "prompt": "go",
               "prompt_response": "done", "stop_hook_active": False}
    out = subprocess.run([sys.executable, str(STOP)], input=json.dumps(payload),
                         capture_output=True, text=True, env=env)
    assert out.returncode == 0, out.stderr
    reason = json.loads(out.stdout)["reason"]
    assert "  - mine" in reason and "theirs" not in reason, reason
