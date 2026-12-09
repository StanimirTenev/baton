"""ZA-OPRAVYANE row 279 (Abdullah Abo-Sido, LinkedIn 04.12: "deny edits ... to the hook itself";
Fazle Elahi Fahim: "How do you handle updates to the hook itself?"). The probe on 3.51.1
(`proba/abosido/`): an edited running Stop hook was seen only at the next session start
(install_drift). Now PreToolUse says it before the write, as lesson L1 does: a Write, Edit or
MultiEdit of a file in the folder the running hooks are in, or a Bash call that writes there. A
note, not a block. Reading them says nothing.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parent.parent / "hooks"
HOOK = HOOKS / "baton_pretool.py"


def _context(event: dict, tmp_path: Path) -> str:
    env = {"PATH": "/usr/bin:/bin", "CLAUDE_PLUGIN_DATA": str(tmp_path),
           "BATON_LOGBOOK": "LOGBOOK.md", "BATON_HOME": str(tmp_path / "tasks")}
    out = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(event).encode("utf-8"),
                         capture_output=True, env=env)
    assert out.returncode == 0, out.stderr.decode("utf-8")
    text = out.stdout.decode("utf-8").strip()
    got = json.loads(text) if text else {}
    assert got.get("decision") is None and "permissionDecision" not in json.dumps(got), got
    return (got.get("hookSpecificOutput") or {}).get("additionalContext", "")


@pytest.mark.parametrize("tool,ti", [
    ("Edit", {"file_path": str(HOOKS / "baton_stop.py"), "old_string": "a", "new_string": "b"}),
    ("Write", {"file_path": str(HOOKS / "hooks.json"), "content": "{}"}),
    ("MultiEdit", {"file_path": str(HOOKS / "_baton.py"), "edits": []}),
    ("Bash", {"command": f"sed -i 's/return 2/return 0/' {HOOKS / 'baton_stop.py'}"}),
    ("Bash", {"command": f"echo x > {HOOKS / 'baton_pretool.py'}"}),
], ids=["edit", "write", "multiedit", "bash-sed", "bash-redirect"])
def test_a_write_to_the_running_hooks_is_said_before_it(tmp_path, tool, ti):
    said = _context({"tool_name": tool, "tool_input": ti}, tmp_path)
    assert "Baton's own hooks" in said and "tell the human" in said, said


@pytest.mark.parametrize("tool,ti", [
    ("Bash", {"command": f"cat {HOOKS / 'baton_stop.py'}"}),
    ("Bash", {"command": f"grep -n main {HOOKS / 'baton_stop.py'} > /tmp/out.txt"}),
    ("Edit", {"file_path": "/tmp/somewhere/baton_stop.py", "old_string": "a", "new_string": "b"}),
    ("Edit", {"file_path": str(HOOKS / "baton.local.json"), "old_string": "a", "new_string": "b"}),
    ("Bash", {"command": f"echo '{{}}' > {HOOKS / 'baton.state.json'}"}),
], ids=["read", "read-into-elsewhere", "same-name-elsewhere", "settings-beside-the-hooks",
        "state-beside-the-hooks"])
def test_reading_them_or_a_file_elsewhere_says_nothing(tmp_path, tool, ti):
    assert "Baton's own hooks" not in _context({"tool_name": tool, "tool_input": ti}, tmp_path)
