"""ZA-OPRAVYANE row 231 (Muhammad Mustafa, LinkedIn, 02.12): with a CLAUDE.md in the working
directory or above it, Claude Code reads the CLAUDE files and not AGENTS.md
(code.claude.com/docs/en/memory). On a machine with a CLAUDE.md in the home folder, the
repository's AGENTS.md -- the rules for changing Baton -- did not reach Claude Code. Checked live
on 02.12 with `claude -p` from the repository: "NOT LOADED" without this file, the first bullet
of AGENTS.md quoted with it. A one-line CLAUDE.md that imports it, as the documentation advises.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_claude_md_imports_agents_md():
    assert (ROOT / "CLAUDE.md").read_text("utf-8").strip() == "@AGENTS.md"
    assert (ROOT / "AGENTS.md").is_file()
