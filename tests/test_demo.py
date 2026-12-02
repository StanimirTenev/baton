"""ZA-OPRAVYANE row 232 (02.12): `baton_demo.py` -- Baton in a few seconds, without a key or a
model: the real hooks run on a made-up task in a throwaway folder. Run as a person runs it."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "tools" / "baton_demo.py"


def _run(*args):
    return subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, text=True,
                          timeout=120, encoding="utf-8")


def test_the_three_steps_are_shown():
    out = _run()
    assert out.returncode == 0, out.stderr
    text = out.stdout
    assert "Baton — the tasks in" in text and "invoice-export" in text       # the board
    assert "hold work newer than their LOGBOOK.md" in text                   # the hand-back
    assert "lesson L1" in text and "behind the clock" in text                # the hour check


def test_nothing_of_a_real_install_is_touched_and_the_folder_goes():
    before = set(Path(tempfile.gettempdir()).glob("baton-demo-*"))
    out = _run()
    assert out.returncode == 0, out.stderr
    assert set(Path(tempfile.gettempdir()).glob("baton-demo-*")) == before
    for name in ("BATON_LESSONS_STATE", "BATON_LEDGER", "BATON_SESSION_STATE"):
        path = Path(os.environ[name])
        if name == "BATON_SESSION_STATE":
            continue                          # conftest writes this one itself
        assert not path.exists(), f"{name}: the demo wrote into this install's {path}"


def test_keep_leaves_the_folder(tmp_path):
    out = _run("--keep")
    kept = Path(out.stdout.rsplit("The folder is kept: ", 1)[1].strip())
    try:
        assert (kept / "tasks" / "invoice-export" / "LOGBOOK.md").is_file()
    finally:
        import shutil
        shutil.rmtree(kept, ignore_errors=True)
