#!/usr/bin/env python3
"""Baton in a few seconds, without a key, a model or a session.

    python3 tools/baton_demo.py           # runs, prints, deletes its folder
    python3 tools/baton_demo.py --keep    # leaves the folder, and says where

ZA-OPRAVYANE row 232 (02.12). It makes a throwaway folder with one made-up task and runs the
real hooks on it the way Claude Code runs them -- a subprocess fed the hook's JSON on stdin --
in three steps, printing what each hook said:

  1. SessionStart: the board the agent gets at the start of a session.
  2. Stop, after a file was saved in the task folder and the logbook was not written: the turn
     is handed back.
  3. Stop, after the agent answered with an entry whose hour it typed by hand, two hours off
     the clock: lesson L1.

What is scripted is the agent: the transcript the hooks read and the files are written by this
script, not by a model. The hooks are the ones in this folder's hooks/, unchanged. Everything
they keep -- the board's state, the lessons, the ledger -- goes into the throwaway folder (its
own HOME, every BATON_* state variable and CLAUDE_PLUGIN_DATA point there), so the counts and
the ledger of a real install are not touched. Nothing is sent anywhere.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

HOOKS = Path(__file__).resolve().parent.parent / "hooks"
TASK = "invoice-export"


def _utf8_console() -> None:
    """GitHub issue #3: UTF-8 both ways on a cp1252 console; what it cannot show is replaced."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def _env(base: Path) -> dict:
    """Only the throwaway folder: a fresh HOME and every state file of the hooks inside it."""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("BATON_", "CLAUDE_PLUGIN", "CLAUDE_CONFIG_DIR", "CLAUDE_PROJECT_DIR"))}
    state = base / "state"
    env.update(
        HOME=str(base / "home"), USERPROFILE=str(base / "home"),
        BATON_HOME=str(base / "tasks"), BATON_LOGBOOK="LOGBOOK.md",
        CLAUDE_PLUGIN_DATA=str(state), BATON_STATE_DIR=str(state / "sessions"),
        BATON_BODY_STATE=str(state / "bodies.json"), BATON_SESSION_STATE=str(state / "session.json"),
        BATON_LESSONS_STATE=str(state / "lessons.json"), BATON_MEMLINT_STATE=str(state / "memlint.json"),
        BATON_LEDGER=str(state / "ledger"), BATON_IDENTITY=str(state / "identity"),
        BATON_RECORD_DIR=str(state / "record"), BATON_MANAGED_DIR=str(state / "managed"),
        BATON_PAGE="off", BATON_BOX="off")
    return env


def _hook(name: str, payload: dict, env: dict) -> dict:
    out = subprocess.run([sys.executable, str(HOOKS / name)], input=json.dumps(payload).encode(),
                         capture_output=True, env=env, timeout=60)
    text = out.stdout.decode("utf-8", "replace").strip()
    try:
        return json.loads(text) if text else {}
    except ValueError:
        return {"raw": text}


def _iso(ago: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(seconds=ago)).isoformat()


def _aged(path: Path, ago: float) -> None:
    then = time.time() - ago
    os.utime(path, (then, then))


def _show(title: str, text: str) -> None:
    print(f"\n=== {title} ===\n")
    print(text.strip() or "(nothing)")


def run(base: Path) -> int:
    env = _env(base)
    (base / "home" / ".claude").mkdir(parents=True)
    folder = base / "tasks" / TASK
    folder.mkdir(parents=True)
    book = folder / "LOGBOOK.md"
    earlier = datetime.now() - timedelta(hours=3)
    book.write_text(
        "---\nstate: active\nturn: us\npriority: high\n"
        'next: "add the VAT column to the CSV export"\n'
        'done_when: "the export opens in a spreadsheet with a VAT column that sums to the total"\n'
        f"---\n\n## {earlier:%Y-%m-%d %H:%M} — the export without VAT\n\n"
        "### What was asked\nAn invoice export to CSV.\n\n### Done\nexport.py writes one row per "
        "invoice.\n\n### Result\nIt opens in a spreadsheet; no VAT column yet.\n\n### Open\nThe VAT "
        "column.\n", "utf-8")
    _aged(book, 3 * 3600)
    transcript = base / "session.jsonl"
    started = {"type": "user", "timestamp": _iso(3600),
               "message": {"role": "user", "content": f"Continue with {TASK}."}}
    transcript.write_text(json.dumps(started) + "\n", "utf-8")
    session = {"session_id": "demo", "transcript_path": str(transcript), "cwd": str(folder)}

    said = _hook("baton_session_start.py", dict(session, source="startup",
                                                hook_event_name="SessionStart"), env)
    ctx = (said.get("hookSpecificOutput") or {}).get("additionalContext", said.get("raw", ""))
    _show("1. SessionStart -- the board the agent starts from", ctx)
    if said.get("systemMessage"):
        print(f"\n(the one line the human sees: {said['systemMessage']})")

    # The agent works: export.py is saved in the task folder, and the logbook is not written.
    work = folder / "export.py"
    work.write_text("import csv\n# VAT column\n", "utf-8")
    _aged(work, 300)
    with transcript.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"type": "assistant", "timestamp": _iso(310), "message": {
            "role": "assistant", "content": [{"type": "tool_use", "id": "t1", "name": "Write",
                                              "input": {"file_path": str(work), "content": "..."}}]}})
                 + "\n")
    said = _hook("baton_stop.py", dict(session, hook_event_name="Stop", stop_hook_active=False), env)
    _show("2. Stop -- export.py was saved, the logbook was not: the turn is handed back",
          said.get("reason", "") or json.dumps(said))

    # The agent answers with an entry, the hour typed by hand two hours behind the clock.
    typed = datetime.now() - timedelta(hours=2)
    text = book.read_text("utf-8")
    head, rest = text.split("\n\n", 1)
    book.write_text(
        f"{head}\n\n## {typed:%Y-%m-%d %H:%M} — the VAT column\n\n### What was asked\nA VAT column "
        "in the export, as the header's next move said.\n\n### Done\nexport.py adds VAT per row, "
        "at the rate on each invoice.\n\n### Result\nThe column is there; the sum is not checked "
        "against the total yet.\n\n### Open\nCheck the sum against the total on last month's "
        "invoices.\n\n"
        + rest, "utf-8")
    with transcript.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"type": "assistant", "timestamp": _iso(5), "message": {
            "role": "assistant", "content": [{"type": "tool_use", "id": "t2", "name": "Edit",
                                              "input": {"file_path": str(book)}}]}}) + "\n")
    said = _hook("baton_stop.py", dict(session, session_id="demo-2", hook_event_name="Stop",
                                       stop_hook_active=False), env)
    _show(f"3. Stop -- the entry is headed {typed:%H:%M}, typed by hand: lesson L1",
          said.get("reason", "") or json.dumps(said))
    print("\nThat is Baton: the board at the start, the hand-back at the end, and a lesson that "
          "remembers a mistake. Install: see the README.")
    return 0


def main(argv: list[str]) -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description="Run Baton's real hooks on a made-up task, in a "
                                             "throwaway folder: no key, no model, nothing sent.")
    ap.add_argument("--keep", action="store_true", help="leave the folder and print where it is")
    args = ap.parse_args(argv)
    base = Path(tempfile.mkdtemp(prefix="baton-demo-"))
    try:
        return run(base)
    finally:
        if args.keep:
            print(f"\nThe folder is kept: {base}")
        else:
            shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
