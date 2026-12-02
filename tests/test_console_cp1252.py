"""GitHub issue #3 (Bradley237, 28.11.2026; ZA-OPRAVYANE row 226): on Windows 10 with the console
in cp1252, `tools/baton_entry.py --help` crashed with UnicodeEncodeError, and an entry piped on
stdin (`entry` = `-`) was decoded as cp1252 -- `café —` reached LOGBOOK.md as `cafÃ© â€”`, in
silence. Measured here: the character --help cannot write is the `⚠️` in the docstring; `—`
exists in cp1252.

Every tool that prints or reads the console gets the same treatment, as an operation, not one
line: stdin, stdout and stderr in UTF-8 (errors replaced) before anything is parsed. The cp1252
console is simulated with PYTHONIOENCODING=cp1252, which gives Python's streams that encoding,
strict, as a cp1252 pipe on Windows does.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import child_env

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
# Every command-line tool in tools/ (the old names run these files, so they are covered by them).
CLIS = ["baton_board", "baton_corpus", "baton_demo", "baton_doctor", "baton_entry", "baton_key", "baton_ledger", "baton_lint",
        "baton_memory_lint", "baton_move", "baton_page", "baton_record", "baton_review",
        "baton_rootcause", "baton_shared", "baton_sift", "baton_survey", "baton_update", "baton_where"]
# Arguments that reach main() and end at once, with nothing written: an unknown flag for argparse.
ARGS = {"baton_doctor": [], "baton_update": [], "baton_memory_lint": ["no-such-index.md"]}

PROBE = r"""
import atexit, json, os, runpy, sys
def report():
    with open(os.environ["PROBE_OUT"], "w") as f:
        json.dump([s.encoding.lower() for s in (sys.stdin, sys.stdout, sys.stderr)], f)
atexit.register(report)
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def _cp1252(tmp_path, **extra) -> dict:
    return child_env(PYTHONIOENCODING="cp1252", HOME=str(tmp_path), USERPROFILE=str(tmp_path),
                     CLAUDE_CONFIG_DIR=str(tmp_path / ".claude"), BATON_HOME=str(tmp_path / "tasks"),
                     BATON_RECORD_DIR=str(tmp_path / "rec"), **extra)


def test_every_cli_tool_is_listed():
    mains = {p.stem for p in TOOLS.glob("baton_*.py") if '__name__ == "__main__"' in p.read_text("utf-8")}
    assert mains == set(CLIS)


@pytest.mark.parametrize("tool", CLIS)
def test_a_cp1252_console_is_switched_to_utf8(tool, tmp_path):
    out = tmp_path / "probe.json"
    args = ARGS.get(tool, ["--no-such-flag"])
    subprocess.run([sys.executable, "-c", PROBE, str(TOOLS / f"{tool}.py"), *args],
                   env=_cp1252(tmp_path, PROBE_OUT=str(out)), stdin=subprocess.DEVNULL,
                   capture_output=True, timeout=60)
    assert json.loads(out.read_text()) == ["utf-8"] * 3, tool


def test_entry_help_does_not_crash_on_cp1252(tmp_path):
    got = subprocess.run([sys.executable, str(TOOLS / "baton_entry.py"), "--help"],
                         env=_cp1252(tmp_path), capture_output=True, timeout=60)
    assert got.returncode == 0, got.stderr.decode("utf-8", "replace")
    assert "⚠️".encode("utf-8") in got.stdout


def test_a_piped_entry_is_written_intact_as_the_first_entry_of_a_new_logbook(tmp_path):
    """The issue's own case, with the second note in it: the first entry of a new logbook. That one
    was fixed in v3.22.0 (row 65); the issue's copy was older -- this keeps it so on this path."""
    book = tmp_path / "LOGBOOK.md"
    book.write_text("---\nstate: active\n---\n\n# demo\n", "utf-8")
    body = "café — ⚠ тук\n"
    got = subprocess.run([sys.executable, str(TOOLS / "baton_entry.py"), str(book), "-",
                          "--title", "first — entry"], input=body.encode("utf-8"),
                         env=_cp1252(tmp_path), capture_output=True, timeout=60)
    assert got.returncode == 0, got.stderr.decode("utf-8", "replace")
    text = book.read_text("utf-8")
    assert text.startswith("---\nstate: active\n---\n\n# demo\n\n## ")
    assert " — first — entry\n\ncafé — ⚠ тук\n" in text
