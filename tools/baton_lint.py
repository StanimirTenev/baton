#!/usr/bin/env python3
"""Every check on the task folders, in one command, for a person to read.

    python3 tools/baton_lint.py              # the tasks in your settings; exit 1 when it found something
    python3 tools/baton_lint.py --days 14    # "on your move" counts from this many days (default 14)

ZA-OPRAVYANE rows 235 and 236 (02.12). The board shows a check as a short tag and
`baton_session_start.py --details` gives each its sentence; the memory lint checks the index.
This puts them side by side, per task folder, with two things neither says:

  - a task folder with no line in the memory index (`review_index` in the settings), when one
    is set: a folder the index does not name is invisible to a session that reads the index first;
  - a task on the human's move whose last entry is older than --days: how long it has waited,
    as far as the logbook shows. Baton keeps no history of `turn`, so this is the age of the
    last entry, not the time since the turn changed -- a task can have been on the human's move
    for less.

The checks are the board's own (`scan` in hooks/baton_session_start.py): no second reader of the
header. It reads and never writes -- no task numbers, no memory of the logbooks.
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _utf8_console() -> None:
    """GitHub issue #3: UTF-8 both ways on a cp1252 console; what it cannot show is replaced."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def not_indexed(folders: list, index: Path | None) -> list[str]:
    """Task folders whose name does not appear in the memory index at all."""
    if index is None:
        return []
    try:
        text = index.read_text("utf-8", errors="replace")
    except OSError:
        return []
    return [f.name for f in folders if f.name not in text]


def waiting(recs: list, groups: tuple, days: int, today: date) -> list[tuple[str, int]]:
    """(task, days since its last entry) for tasks on the human's move, past `days`."""
    out = []
    for r in recs:
        if r["group"] in groups and r.get("last") is not None:
            age = (today - r["last"]).days
            if age > days:
                out.append((r["name"], age))
    return sorted(out, key=lambda x: -x[1])


def main(argv: list[str]) -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description="Every check on the task folders, in one command.")
    ap.add_argument("--days", type=int, default=14,
                    help="a task on your move with no entry for longer is listed (default 14)")
    args = ap.parse_args(argv)
    corpus = _load("baton_corpus", HERE / "baton_corpus.py")
    ss = _load("baton_session_start", HERE.parent / "hooks" / "baton_session_start.py")
    cfg = corpus.config()
    root, name = Path(cfg["home"]), cfg["logbook"]
    if not root.is_dir():
        print(f"No task folder at {root}: set BATON_HOME, or `home` in baton.local.json.")
        return 2
    today = date.today()
    folders = ss.task_folders(root)
    recs = ss.scan(folders, name, today)
    raw = cfg.get("raw") or {}
    value = raw.get("review_index") or raw.get("pregled_indeks")
    index = Path(value).expanduser() if value else None
    found = 0
    print(f"Baton lint -- {len(folders)} task folders in {root}\n")
    checks = sorted(s for r in recs for s in r["stale"])
    plans = sorted(r["unfinished"] for r in recs if r["unfinished"])
    print(f"The board's checks, in full ({len(checks) + len(plans)}):")
    print("\n".join(plans + checks) or "  (none)")
    found += len(checks) + len(plans)
    if index is not None:
        missing = not_indexed(folders, index)
        print(f"\nTask folders with no line in the index {index} ({len(missing)}):")
        print("\n".join(f"- {m}" for m in missing) or "  (none)")
        found += len(missing)
    else:
        print("\nNo memory index set (`review_index` in baton.local.json): not checked.")
    late = waiting(recs, ss.HUMAN_MOVE, args.days, today)
    print(f"\nOn your move, last entry more than {args.days} days ago ({len(late)}) -- the age of "
          "the last entry; Baton keeps no history of `turn`:")
    print("\n".join(f"- {n} -- {d} days" for n, d in late) or "  (none)")
    found += len(late)
    print("\nNothing was changed. The memory index itself: tools/baton_memory_lint.py.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
