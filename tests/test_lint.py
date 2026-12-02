"""ZA-OPRAVYANE rows 235 and 236 (02.12): `baton_lint.py` -- the board's checks in full, task
folders with no line in the memory index, and tasks on the human's move whose last entry is old.
Run as a person runs it: a subprocess."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "tools" / "baton_lint.py"


def _task(root: Path, name: str, turn: str, days_ago: int, nxt: str = "x"):
    folder = root / name
    folder.mkdir(parents=True)
    day = date.today() - timedelta(days=days_ago)
    (folder / "LOGBOOK.md").write_text(
        f'---\nstate: active\nturn: {turn}\nnext: "{nxt}"\n---\n\n## {day} 10:00 — a\n\nb\n', "utf-8")


def _run(tmp_path, index=None, *args):
    data = tmp_path / "data"
    data.mkdir(exist_ok=True)
    if index:
        (data / "baton.local.json").write_text(json.dumps({"review_index": str(index)}), "utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BATON_HOME", "BATON_LOGBOOK"))}
    env.update(HOME=str(tmp_path / "home"), CLAUDE_PLUGIN_DATA=str(data),
               BATON_HOME=str(tmp_path / "tasks"), BATON_LOGBOOK="LOGBOOK.md")
    return subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, text=True,
                          env=env, encoding="utf-8")


def test_the_three_kinds_are_named(tmp_path):
    root = tmp_path / "tasks"
    _task(root, "old-wait", "us", 30)
    _task(root, "fresh", "us", 1, nxt="y" * 300)          # `next` over 240: the board's check
    _task(root, "theirs", "them", 60)                     # not on the human's move
    index = tmp_path / "MEMORY.md"
    index.write_text("- fresh -- the fresh one\n- theirs\n", "utf-8")
    out = _run(tmp_path, index)
    assert out.returncode == 1, out.stdout + out.stderr
    assert "fresh — `next` is 300 characters" in out.stdout, out.stdout
    assert "no line in the index" in out.stdout and "- old-wait\n" in out.stdout
    assert "- old-wait -- 30 days" in out.stdout
    assert "theirs --" not in out.stdout


def test_clean_tasks_pass(tmp_path):
    _task(tmp_path / "tasks", "fresh", "us", 1)
    out = _run(tmp_path)
    assert out.returncode == 0, out.stdout
    assert "No memory index set" in out.stdout


def test_it_writes_nothing(tmp_path):
    root = tmp_path / "tasks"
    _task(root, "fresh", "us", 1)
    before = sorted(p.name for p in root.rglob("*"))
    _run(tmp_path)
    assert sorted(p.name for p in root.rglob("*")) == before
