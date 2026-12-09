#!/usr/bin/env python3
"""Baton -- PreCompact hook: what the compaction summary must keep.

ZA-OPRAVYANE row 155 (16.11.2026): Baton's premise was that a PreCompact hook can only block. The
hooks reference says otherwise, re-read 06.12.2026 (code.claude.com/docs/en/hooks.md, "PreCompact
output"): "When a PreCompact hook exits 0 and doesn't block, Claude Code uses its stdout as
instructions for the compaction summary. Keep that stdout under 10,000 characters per hook. Claude
Code cuts longer output at the cap and appends a marker." Its `systemMessage` and `continue` are
discarded.

So this hook prints, as plain text, what the summary is to keep: the plan, the decisions and who
made them, what is still open, and the task folders holding this session's work that their logbook
does not record yet -- Stop's own reading of this session's calls, with its memory read and never
written. It never blocks, always exits 0, and prints at most OUT_MAX characters. After the
compaction SessionStart (`source: "compact"`) still asks for the entries.
"""
from __future__ import annotations   # Python 3.8 and 3.9 too

import importlib.util
import json
import sys
from pathlib import Path

OUT_MAX = 9000          # under the documented 10,000, with room for the cut marker
FOLDERS_MAX = 12


def _turn(event: str, session: object, extra: str = "") -> None:
    if _baton is not None:
        _baton.turn(__file__, event, session, extra)


def unrecorded(payload: dict) -> tuple:
    """(this session's task folders whose work is newer than their logbook, the logbook's name)."""
    spec = importlib.util.spec_from_file_location("baton_stop_for_precompact",
                                                  Path(__file__).with_name("baton_stop.py"))
    stop = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(stop)
    stop._save_bodies = lambda *a, **k: None          # a look: Stop's memory is not written
    # No grace: a compaction comes in the middle of the work, and the folder being worked on is the
    # one with files saved seconds ago (row 261 was the same grace hiding the newest file).
    stop.GRACE_SECONDS = 0
    root, name = stop.config()
    if not root.is_dir():
        return [], name
    transcript = str(payload.get("transcript_path") or "")
    if not transcript:
        return [], name                                 # no session to read: no folder is named
    stop.HOST = _baton.host(payload) if _baton is not None else stop.HOST
    since = stop.session_started(transcript)
    if since is None:
        return [], name                                 # no start known: older debt is not this session's
    return stop.unrecorded(root, name, since, transcript), name


def instructions(folders: list, logbook: str) -> str:
    text = ("Baton (a task logbook) asks the summary to keep, in their own words where they matter:\n"
            "- the plan being followed, its steps, and which are done;\n"
            "- every decision, and who made it -- above all what the human decided or asked for, "
            "with their reasons;\n"
            "- what is still open: unanswered questions, unfinished steps, promises made, and what "
            "was about to be done next;\n"
            "- the files and task folders worked on, and anything checked or measured, with how it "
            "was checked.\n")
    if folders:
        shown = folders[:FOLDERS_MAX]
        text += (f"These task folders hold this session's work that their {logbook} does not record "
                 "yet; name each in the summary, with what was done there, so its entry can be "
                 "written after the compaction:\n" + "\n".join(f"- {f}" for f in shown)
                 + (f"\n- and {len(folders) - len(shown)} more" if len(folders) > len(shown) else "")
                 + "\n")
    return text[:OUT_MAX]


def main() -> int:
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", "replace")
        payload = json.loads(raw or "{}")
    except Exception:
        raw, payload = "", {}
    if not isinstance(payload, dict) or not raw.strip():   # `[]`, `null`: not a crash (row 67)
        _empty()                          # row 275: a run that saw no event is said as such
    if not isinstance(payload, dict):
        payload = {}
    _turn("PreCompact", payload.get("session_id"), str(payload.get("trigger") or "")[:10])
    try:
        folders, name = unrecorded(payload)
    except Exception:
        folders, name = [], "logbook"    # the instructions go out without the list
    sys.stdout.buffer.write(instructions(folders, name).encode("utf-8"))
    sys.stdout.flush()
    return 0


def _load_baton():
    try:
        spec = importlib.util.spec_from_file_location(
            "_baton", Path(__file__).with_name("_baton.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None          # bookkeeping must never stop the hook doing its work


_baton = _load_baton()
_HEARTBEAT = _baton.Heartbeat(__file__) if _baton else None


def _start() -> None:
    if _HEARTBEAT is not None:
        _HEARTBEAT.start()


def _beat(crash: BaseException | None = None) -> None:
    if _HEARTBEAT is not None:
        _HEARTBEAT.beat(crash)


def _empty() -> None:
    if _HEARTBEAT is not None:
        _HEARTBEAT.empty()


if __name__ == "__main__":
    if _baton is None:
        print(f"Baton: {Path(__file__).name} could not load _baton.py beside it; "
              "the hook did not run.", file=sys.stderr)
        sys.exit(1)            # shown, never a block: only exit 2 blocks the compaction
    _start()
    try:
        code = main()
    except Exception as exc:
        _beat(exc)
        sys.exit(0)
    _beat()
    sys.exit(code)
