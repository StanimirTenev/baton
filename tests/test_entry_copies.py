"""Row 252 (04.12.2026; brainintelli/BioSignal-Guided-LLM-Reinforcement-Learning, README "Audit
trail": "99 earlier copies were available for comparison"): when an older logbook entry was edited,
Stop said only that it changed. Its memory held a hash of each entry, never the text, so what the
entry had said was gone unless the folder was in git.

Now Stop keeps a copy of each entry's text the first time it sees it -- the newest TEXTS_KEPT
entries of a logbook, each up to TEXT_MAX characters -- compressed, in a 0600 file beside its memory, and the
notice shows what the edit changed. Run as the harness runs it: Stop as a subprocess, JSON on stdin.
"""
from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import time
from datetime import datetime, timedelta

from test_handback import STOP, _call, _setup


def _stop(env, transcript, session="s1"):
    out = subprocess.run([sys.executable, str(STOP)], input=json.dumps(
        {"session_id": session, "transcript_path": transcript, "stop_hook_active": False}).encode(),
        capture_output=True, env=env, timeout=60)
    assert out.returncode == 0, out.stderr
    return out.stdout.decode("utf-8")


def _two_entries(tmp_path):
    env, folder, book, transcript = _setup(tmp_path)
    env["BATON_BODY_STATE"] = str(tmp_path / "bodies.json")
    text = book.read_text("utf-8")
    head, rest = text.split("\n\n", 1)
    then = datetime.now() - timedelta(minutes=90)
    book.write_text(f"{head}\n\n## {then:%Y-%m-%d %H:%M} — second\n\nall 40 tests pass on staging\n\n"
                    + rest, "utf-8")
    old = time.time() - 5400
    os.utime(book, (old, old))
    _stop(env, transcript)                      # Stop sees both entries: remembered, and copied
    return env, folder, book, transcript


def test_an_older_entry_edited_is_said_with_what_it_said_before(tmp_path):
    env, folder, book, transcript = _two_entries(tmp_path)
    book.write_text(book.read_text("utf-8").replace("\nbody\n", "\nbody, and it all shipped fine\n"),
                    "utf-8")
    with open(transcript, "a", encoding="utf-8") as fh:
        fh.write(_call(folder, 5, 9))
    said = _stop(env, transcript)
    assert "an older entry changed" in said
    assert "-body" in said and "+body, and it all shipped fine" in said, said
    copies = tmp_path / "bodies.texts.z"
    assert copies.is_file()
    if os.name != "nt":
        assert stat.S_IMODE(copies.stat().st_mode) == 0o600


def test_the_copies_are_bounded(tmp_path):
    env, folder, book, transcript = _setup(tmp_path)
    env["BATON_BODY_STATE"] = str(tmp_path / "bodies.json")
    head, rest = book.read_text("utf-8").split("\n\n", 1)
    many = "".join(f"## 2026-0{1 + i // 28}-{1 + i % 28:02d} 10:00 — e{i}\n\n" + "x" * 9000 + "\n\n"
                   for i in range(80))
    book.write_text(f"{head}\n\n{many}{rest}", "utf-8")
    _stop(env, transcript)
    import zlib
    raw = zlib.decompress((tmp_path / "bodies.texts.z").read_bytes())
    kept = json.loads(raw.decode("utf-8"))[str(folder)]
    assert len(kept) <= 30
    assert len(raw) < 31 * 4000                     # 30 entries of 4,000 characters
