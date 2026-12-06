"""Rows 246 and 267 (02.12 and 05.12.2026), documentation only, held here so a later edit that drops
them fails a test.

246: Antigravity CLI was in neither column of "Where it works" -- listed now as untested, with
what was said about it marked as not checked by us.
267: does the rules section Baton writes silence a project's AGENTS.md? Claude Code's memory docs
(code.claude.com/docs/en/memory, read 06.12.2026): a project's AGENTS.md is read when there is no
CLAUDE.md in the working directory or above it, and `~/.claude/CLAUDE.md` is among the files that
"Don't count, and keep loading alongside `AGENTS.md`". The installers write only that file.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text("utf-8")


def _where_it_works() -> str:
    return README.split("## Where it works", 1)[1].split("\n## ", 1)[0]


def test_antigravity_is_listed_as_untested_and_nothing_more():
    row = next(ln for ln in _where_it_works().splitlines() if "Antigravity" in ln)
    cells = [c.strip() for c in row.strip("|").split("|")]
    assert cells[1] == "untested" and "not run" in cells[2] and "not checked by us" in cells[2]


def test_the_readme_says_a_projects_agents_md_still_loads_and_why():
    part = _where_it_works()
    assert "Your project's AGENTS.md still loads." in part
    assert "Don't count, and\nkeep loading alongside `AGENTS.md`" in part
    assert "code.claude.com/docs/en/memory" in part


def test_the_installers_write_only_the_user_claude_md():
    """What the sentence rests on: both installers point the rules at the Claude config folder."""
    sh = (ROOT / "install.sh").read_text("utf-8")
    ps = (ROOT / "install.ps1").read_text("utf-8")
    assert '"$CLAUDE_DIR/CLAUDE.md"' in sh and 'CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"' in sh
    assert '(Join-Path $ClaudeDir "CLAUDE.md")' in ps
