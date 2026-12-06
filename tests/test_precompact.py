"""Row 155 (16.11.2026): Baton's premise was that a PreCompact hook can only block. The hooks
reference, re-read 06.12.2026 (code.claude.com/docs/en/hooks.md, "PreCompact output"): "When a
PreCompact hook exits 0 and doesn't block, Claude Code uses its stdout as instructions for the
compaction summary. Keep that stdout under 10,000 characters per hook."

So Baton registers one: its stdout tells the summary to keep the plan, the decisions, what is open,
and names the task folders holding this session's unrecorded work. It never blocks, and it does
not write Stop's memory. Run as the harness runs it: `sh run.sh <hook>`, JSON on stdin.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "hooks" / "baton_precompact.py"
RUN = ROOT / "hooks" / "run.sh"


def _setup(tmp_path):
    root = tmp_path / "tasks"
    t = root / "billing"
    t.mkdir(parents=True)
    log = t / "LOGBOOK.md"
    log.write_text('---\nstate: active\nturn: us\nnext: "send it"\n---\n\n## 2026-09-01 10:00 — a\n\nx\n',
                   encoding="utf-8")
    now = time.time()
    os.utime(log, (now - 7200, now - 7200))
    work = t / "invoice.md"
    work.write_text("draft", "utf-8")
    os.utime(work, (now - 600, now - 600))
    transcript = tmp_path / "session.jsonl"
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - 3600))
    call = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - 700))
    transcript.write_text(json.dumps({"type": "user", "timestamp": started}) + "\n" + json.dumps(
        {"type": "assistant", "timestamp": call, "message": {"content": [
            {"type": "tool_use", "id": "w1", "name": "Write", "input": {"file_path": str(work)}}]}})
        + "\n", "utf-8")
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("BATON_", "CLAUDE_PLUGIN", "CLAUDE_CONFIG_DIR"))}
    env.update(HOME=str(tmp_path / "home"), BATON_HOME=str(root), BATON_LOGBOOK="LOGBOOK.md",
               BATON_BODY_STATE=str(tmp_path / "bodies.json"), CLAUDE_PLUGIN_ROOT=str(ROOT),
               CLAUDE_PLUGIN_DATA=str(tmp_path / "data"))
    return env, transcript


def _run(env, payload: bytes):
    if os.name == "nt":
        cmd = [sys.executable, str(HOOK)]
    else:
        cmd = ["sh", str(RUN), str(HOOK)]
    return subprocess.run(cmd, input=payload, capture_output=True, env=env, timeout=60)


def test_the_plugin_registers_precompact():
    hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text("utf-8"))["hooks"]
    commands = [h["command"] for g in hooks["PreCompact"] for h in g["hooks"]]
    assert any("baton_precompact.py" in c and "run.sh" in c for c in commands), commands


def test_its_stdout_tells_the_summary_what_to_keep_and_names_the_unrecorded_folder(tmp_path):
    env, transcript = _setup(tmp_path)
    payload = {"session_id": "s1", "transcript_path": str(transcript), "cwd": str(tmp_path),
               "hook_event_name": "PreCompact", "trigger": "auto", "custom_instructions": None}
    out = _run(env, json.dumps(payload).encode())
    assert out.returncode == 0, out.stderr
    said = out.stdout.decode("utf-8")
    assert not said.lstrip().startswith("{"), "plain text: JSON would be read as a decision"
    for word in ("plan", "decision", "human decided", "open"):
        assert word in said, word
    assert "billing (newest: invoice.md)" in said
    assert len(said) <= 10_000
    assert not (tmp_path / "bodies.json").exists(), "Stop's memory was written by a look"
    assert (tmp_path / "data" / "baton.beat.baton_precompact").is_file()


def test_a_file_saved_seconds_ago_is_named_too(tmp_path):
    """An auto-compaction comes mid-work: the folder just written in must not wait Stop's grace."""
    env, transcript = _setup(tmp_path)
    work = tmp_path / "tasks" / "billing" / "invoice.md"
    os.utime(work, None)
    payload = {"session_id": "s1", "transcript_path": str(transcript), "trigger": "auto"}
    said = _run(env, json.dumps(payload).encode()).stdout.decode("utf-8")
    assert "billing (newest: invoice.md)" in said, said


def test_its_line_in_the_turns_file_is_not_read_as_a_turn_cut_off(tmp_path):
    """The hook adds `PreCompact <trigger>` to baton.turns/<session>; the doctor's turn check (which
    SessionStart's cut-off notice uses) reads only the events that open and end a turn."""
    import importlib.util
    from datetime import datetime, timedelta
    spec = importlib.util.spec_from_file_location("doctor_pc", ROOT / "tools" / "baton_doctor.py")
    doctor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(doctor)
    turns = tmp_path / "baton.turns"
    turns.mkdir()
    t = datetime.now() - timedelta(hours=2)
    stamp = lambda m: (t + timedelta(minutes=m)).isoformat()      # noqa: E731  -- as _baton.turn writes it
    (turns / "s1").write_text(f"{stamp(0)} UserPromptSubmit\n{stamp(1)} Stop\n{stamp(2)} PreCompact manual\n",
                              "utf-8")
    cut, *_ = doctor.turns(tmp_path, datetime.now())
    assert cut == [], cut
    (turns / "s1").write_text(f"{stamp(0)} UserPromptSubmit\n{stamp(2)} PreCompact manual\n", "utf-8")
    cut, *_ = doctor.turns(tmp_path, datetime.now())
    assert [c[0] for c in cut] == ["s1"], "the control: a turn with no Stop is still seen"


def test_it_never_blocks_whatever_it_is_given(tmp_path):
    env, _ = _setup(tmp_path)
    for payload in (b"", b"not json", b"[]", b"null", json.dumps({"trigger": "manual"}).encode()):
        out = _run(env, payload)
        assert out.returncode == 0, (payload, out.stderr)
        assert '"decision"' not in out.stdout.decode("utf-8")
        assert "billing" not in out.stdout.decode("utf-8"), "no transcript: no session to name work of"
        assert "plan" in out.stdout.decode("utf-8")


def test_the_installer_registers_precompact_once_and_both_scripts_copy_it(tmp_path):
    hookdir, settings = tmp_path / "hooks", tmp_path / "settings.json"
    hookdir.mkdir()
    for _ in range(2):
        out = subprocess.run([sys.executable, str(ROOT / "hooks" / "_install_hooks.py"),
                              str(settings), str(hookdir), sys.executable, "0",
                              str(tmp_path / "tasks"), "LOGBOOK.md"], capture_output=True, text=True)
        assert out.returncode == 0, out.stderr
    data = json.loads(settings.read_text("utf-8"))
    args = [h.get("args") for g in data["hooks"]["PreCompact"] for h in g["hooks"]]
    assert args == [[str(hookdir / "baton_precompact.py")]], args
    for script in ("install.sh", "install.ps1"):
        assert "baton_precompact.py" in (ROOT / script).read_text("utf-8"), script


def test_the_doctor_knows_it():
    src = (ROOT / "tools" / "baton_doctor.py").read_text("utf-8")
    assert '("baton_precompact", "PreCompact"' in src
