"""ZA-OPRAVYANE row 217 (@theomlondhe, X, 28.11): a crash of the Stop hook was said only at the next
session start -- the turn it should have checked went through in silence. The crash marker stays
(row 36); now the same turn also gets a `systemMessage` for the human: the hook crashed, this
turn was not checked. Never a block: a hook must not break the session it is trying to help.

Run the way the harness runs it: a copy of the hooks with a fault injected into Stop's main().
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_a_stop_crash_is_said_in_the_same_turn(tmp_path):
    copy = tmp_path / "hooks"
    shutil.copytree(ROOT / "hooks", copy)
    stop = copy / "baton_stop.py"
    text = stop.read_text("utf-8")
    assert text.count("def main() -> int:\n") == 1
    stop.write_text(text.replace("def main() -> int:\n",
                                 "def main() -> int:\n    raise RuntimeError('injected /secret/path')\n"),
                    "utf-8")
    data = tmp_path / "data"
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("BATON_", "CLAUDE_PLUGIN", "CLAUDE_CONFIG_DIR"))}
    env.update(HOME=str(home), BATON_HOME=str(tmp_path / "tasks"), CLAUDE_PLUGIN_DATA=str(data),
               BATON_STATE_DIR=str(tmp_path / "state"), BATON_LEDGER=str(data / "ledger"),
               BATON_LESSONS_STATE=str(data / "baton.lessons.json"),
               BATON_MANAGED_DIR=os.environ["BATON_MANAGED_DIR"])
    out = subprocess.run([sys.executable, str(stop)], input=b"{}", capture_output=True, env=env)
    assert out.returncode == 0, out.stderr
    said = json.loads(out.stdout)
    assert "decision" not in said                       # never a block
    msg = said["systemMessage"]
    assert "crashed" in msg and "RuntimeError" in msg and "not checked" in msg
    assert "/secret/path" not in msg                    # the class, never the message's text
    assert (data / "baton.beat.baton_stop.crashed").exists()   # the marker stays (row 36)
