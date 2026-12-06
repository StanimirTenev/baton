"""Row 240 (02.12.2026, the first shared task linux <-> Windows): `write TASK -` piped from
Windows PowerShell 5.1 stored the Cyrillic as "?". PowerShell encodes what it pipes to a native
program in $OutputEncoding, US-ASCII by default, so the bytes that arrive are 0x3F already
(seen on the Windows machine, 06.12: "Здравей свят" came in as 3f3f3f3f3f3f3f203f3f3f3f0d0a).
No reading on this side can bring the letters back; a signed entry cannot be corrected later.
So stdin is read as bytes, as UTF-8, and text that is mostly "?" or not UTF-8 at all is refused
before anything is signed, with what to do about it. Run as the agent runs it: the CLI.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "baton_shared.py"
HOOK = ROOT / "hooks" / "baton_session_start.py"

pytestmark = pytest.mark.skipif(not shutil.which("ssh-keygen"), reason="ssh-keygen is not here")


def _install(tmp_path, name):
    d = tmp_path / name
    (d / "tasks").mkdir(parents=True)
    (d / "home").mkdir()
    env = {"PATH": os.environ.get("PATH", ""), "HOME": str(d / "home"), "USERPROFILE": str(d / "home"),
           "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""), "PROGRAMDATA": os.environ.get("PROGRAMDATA", ""),
           "BATON_IDENTITY": str(d / "identity"), "BATON_HOME": str(d / "tasks"), "BATON_BOX": "off",
           "BATON_SESSION_STATE": str(d / "state.json")}
    subprocess.run([sys.executable, "-c", "import importlib.util as u, sys; s = u.spec_from_file_location"
                    "('h', sys.argv[1]); m = u.module_from_spec(s); s.loader.exec_module(m); print(m.own_id())",
                    str(HOOK)], env=env, check=True, timeout=60, capture_output=True)
    pub = " ".join((d / "identity" / "baton_ed25519.pub").read_text().split()[:2])
    return d, env, pub


@pytest.fixture
def task(tmp_path):
    """A shared task started here with a friend both sides accepted; (env, task number, store)."""
    a, env, _ = _install(tmp_path, "a")
    _, _, pub_b = _install(tmp_path, "b")
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import baton_page
        friend = baton_page.id_of(pub_b)
    finally:
        sys.path.pop(0)
    (a / "identity" / "friends.json").write_text(json.dumps(
        {"invites": {}, "incoming": {}, "friends": {friend: {"pub": pub_b, "status": "mutual",
                                                              "since": "2026-12-06T00:00:00+00:00",
                                                              "note": "", "nick": "Bob", "box": ""}}}))
    out = subprocess.run([sys.executable, str(TOOL), "create", "Plan", "--with", "Bob"], env=env,
                         capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    number = re.search(r"shared task ([0-9a-f]{6})", out.stdout).group(1)
    return env, number, next((a / "identity").parent.glob("shared/*.jsonl"))


def _write(env, number, data: bytes):
    return subprocess.run([sys.executable, str(TOOL), "write", number, "-"], input=data, env=env,
                          capture_output=True, timeout=60)


def _texts(store: Path) -> list:
    return [json.loads(json.loads(line)["m"])["text"] for line in store.read_text("utf-8").splitlines()
            if line.strip()]


def test_what_powershell_51_pipes_is_refused_and_nothing_is_signed(task):
    env, number, store = task
    out = _write(env, number, "Здравей свят, това е запис\r\n".encode("ascii", "replace"))
    assert out.returncode == 1, out.stdout
    err = out.stderr.decode("utf-8")
    assert "?" in err and "OutputEncoding" in err and "UTF-8" in err
    assert _texts(store) == []


def test_bytes_that_are_not_utf8_are_refused(task):
    env, number, store = task
    out = _write(env, number, "Здравей свят".encode("cp1251"))
    assert out.returncode == 1
    assert "UTF-8" in out.stderr.decode("utf-8")
    assert _texts(store) == []


def test_utf8_cyrillic_and_ordinary_question_marks_go_through(task):
    env, number, store = task
    for text in ("Здравей свят", "What?? Why?", "?", "ok?"):
        out = _write(env, number, text.encode("utf-8"))
        assert out.returncode == 0, (text, out.stderr)
    assert _texts(store) == ["Здравей свят", "What?? Why?", "?", "ok?"]
