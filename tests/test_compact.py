"""After compaction, the agent is told to write the logbook -- not shown the board again.

Promised publicly on 2026-10-03: Baton did nothing at compaction. The documented way in is
SessionStart with `source: "compact"`. A PreCompact hook can block compaction, and one that exits
0 without blocking has its stdout used as instructions for the compaction summary,
and its `systemMessage` is discarded (code.claude.com/docs/en/hooks#precompact). Since v3.51.0
Baton ships one, which tells the summary what to keep (tests/test_precompact.py); this file is about
what comes after. Before v3.12.0 SessionStart did fire on compaction, but
it re-sent the whole board with the instruction to open the next reply with it -- mid-session.

Run the way the harness runs it: a subprocess with the hook's JSON on stdin.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "hooks" / "baton_session_start.py"


def _setup(tmp_path, *, work_in_session=True):
    root = tmp_path / "tasks"
    t = root / "billing"
    t.mkdir(parents=True)
    log = t / "LOGBOOK.md"
    log.write_text('---\nstate: active\nturn: us\nnext: "изпрати фактурата"\n---\n\n'
                   '## 2026-09-01 10:00 — a\n\nx\n', encoding="utf-8")
    now = time.time()
    os.utime(log, (now - 7200, now - 7200))
    transcript = tmp_path / "session.jsonl"
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - 3600))
    transcript.write_text(json.dumps({"type": "user", "timestamp": started}) + "\n", "utf-8")
    if work_in_session:
        work = t / "invoice.md"
        work.write_text("draft", "utf-8")
        os.utime(work, (now - 600, now - 600))      # in this session, past the grace period
    return root, transcript


def _run(tmp_path, root, payload, plugin=False):
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("BATON_", "CLAUDE_PLUGIN", "CLAUDE_CONFIG_DIR"))}
    env.update(BATON_PAGE="off", HOME=str(home), BATON_HOME=str(root), BATON_LOGBOOK="LOGBOOK.md",
               BATON_SESSION_STATE=str(tmp_path / "s.json"),
               BATON_BODY_STATE=str(tmp_path / "bodies.json"),
               BATON_LESSONS_STATE=str(tmp_path / "lessons.json"))
    if plugin:
        env.update(CLAUDE_PLUGIN_ROOT=str(ROOT), CLAUDE_PLUGIN_DATA=str(tmp_path / "data"))
    out = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload).encode("utf-8"),
                         capture_output=True, env=env)
    assert out.returncode == 0, out.stderr
    return out.stdout


def test_after_compaction_the_agent_writes_the_logbook_and_does_not_reshow_the_board(tmp_path):
    root, transcript = _setup(tmp_path)
    raw = _run(tmp_path, root, {"source": "compact", "session_id": "s1",
                                "transcript_path": str(transcript)})
    out = json.loads(raw)
    ctx = out["hookSpecificOutput"]["additionalContext"]
    assert "compacted" in ctx
    assert "billing" in ctx                       # the folder with this session's work
    assert "WHOLE board" not in ctx               # not told to open the reply with the board
    assert "compacted" in out["systemMessage"]


def test_after_compaction_only_this_sessions_work_is_named(tmp_path):
    """An old unrecorded file in another task is the board's business, not this session's."""
    root, transcript = _setup(tmp_path)
    old = root / "archive"
    old.mkdir()
    (old / "LOGBOOK.md").write_text("## 2026-01-01 10:00 — a\n", "utf-8")
    stale = old / "notes.md"
    stale.write_text("x", "utf-8")
    then = time.time() - 30 * 86400
    os.utime(old / "LOGBOOK.md", (then - 60, then - 60))
    os.utime(stale, (then, then))
    ctx = json.loads(_run(tmp_path, root, {"source": "compact", "session_id": "s1",
                                           "transcript_path": str(transcript)})
                     )["hookSpecificOutput"]["additionalContext"]
    assert "billing" in ctx and "archive" not in ctx


def test_after_compaction_with_no_files_the_reminder_still_comes(tmp_path):
    """Work that left no file (a decision, a conversation) is not seen by the file check;
    the instruction still reaches the agent."""
    root, transcript = _setup(tmp_path, work_in_session=False)
    out = json.loads(_run(tmp_path, root, {"source": "compact", "session_id": "s1",
                                           "transcript_path": str(transcript)}))
    ctx = out["hookSpecificOutput"]["additionalContext"]
    assert "compacted" in ctx and "WHOLE board" not in ctx


def test_after_compaction_in_plugin_mode_the_rules_come_back_too(tmp_path):
    """CLAUDE.md is re-read after compaction; a plugin's rules arrive only from this hook."""
    root, transcript = _setup(tmp_path)
    out = json.loads(_run(tmp_path, root, {"source": "compact", "session_id": "s1",
                                           "transcript_path": str(transcript)}, plugin=True))
    assert "Baton's working rules" in out["hookSpecificOutput"]["additionalContext"]


def test_a_new_session_still_gets_the_board(tmp_path):
    root, transcript = _setup(tmp_path)
    out = json.loads(_run(tmp_path, root, {"source": "startup", "session_id": "s1",
                                           "transcript_path": str(transcript)}))
    ctx = out["hookSpecificOutput"]["additionalContext"]
    assert "WHOLE board" in ctx and "compacted" not in ctx


def test_after_clear_the_board_comes_back_with_a_word_on_why(tmp_path):
    """/clear replaces the restart Baton used to suggest (2026-10-09): the fresh context gets
    the whole board, told the logbooks were just written -- not asked what was going on."""
    root, transcript = _setup(tmp_path)
    out = json.loads(_run(tmp_path, root, {"source": "clear", "session_id": "s2",
                                           "transcript_path": str(transcript)}))
    ctx = out["hookSpecificOutput"]["additionalContext"]
    assert "/clear" in ctx and "WHOLE board" in ctx and "billing" in ctx
    startup = json.loads(_run(tmp_path, root, {"source": "startup", "session_id": "s3",
                                               "transcript_path": str(transcript)}))
    assert "/clear" not in startup["hookSpecificOutput"]["additionalContext"]


def test_sessionstart_fires_on_compaction_in_both_installs():
    """No matcher on SessionStart, in the plugin's hooks.json and in what the installer
    writes: a matcher such as "startup" would silently drop the compact case."""
    plugin = json.loads((ROOT / "hooks" / "hooks.json").read_text("utf-8"))
    for group in plugin["hooks"]["SessionStart"]:
        assert group.get("matcher", "") in ("", "*")
    # The installer may give other events a matcher (PreToolUse is scoped to the writing tools),
    # but never SessionStart -- a matcher there would silently drop the compact case.
    src = (ROOT / "hooks" / "_install_hooks.py").read_text("utf-8")
    matchers = re.search(r"matchers\s*=\s*\{([^}]*)\}", src)
    assert matchers is not None, "the installer should declare its matchers dict"
    assert "SessionStart" not in matchers.group(1)


def test_output_is_utf8_not_escaped(tmp_path):
    """#3: Cyrillic went out as \\uXXXX -- 13,068 characters of raw JSON for 5,667 of text.
    The documented 10,000-character cap is measured on each parsed field, so this never cut
    the board; the output is written as UTF-8 anyway, at less than half the size."""
    root, transcript = _setup(tmp_path)
    raw = _run(tmp_path, root, {"source": "startup", "session_id": "s1",
                                "transcript_path": str(transcript)})
    assert "изпрати фактурата".encode("utf-8") in raw
    assert b"\\u04" not in raw


def test_after_compaction_the_messages_after_the_summary_count_too(tmp_path):
    """ZA-OPRAVYANE row 184 (18.11): Claude Code can prepare the compaction early and apply it
    later, so the newest messages come after the summary verbatim, unseen by it. The text said
    what came before "now exists only in the summary", and the entry was written from the older
    part; the freshest decision could be left out."""
    root, transcript = _setup(tmp_path)
    ctx = json.loads(_run(tmp_path, root, {"source": "compact", "session_id": "s1",
                                           "transcript_path": str(transcript)})
                     )["hookSpecificOutput"]["additionalContext"]
    assert "What happened before this point now exists only" not in ctx
    assert "after the summary" in ctx and "newer than" in ctx, ctx


def test_after_compaction_a_parallel_sessions_work_is_not_named(tmp_path):
    """ZA-OPRAVYANE row 150 (Martin Yarnold, 14.11; confirmed 02.12): `compacted()` took the folders
    by file time since the session began and never read the session's calls, so a file another
    session saved in that hour was named as this one's. Stop already read the calls; now the
    reminder after compaction reads them the same way."""
    root, transcript = _setup(tmp_path)
    mine = root / "billing" / "invoice.md"
    other = root / "parallel"
    other.mkdir()
    (other / "LOGBOOK.md").write_text("## 2026-01-01 10:00 — a\n", "utf-8")
    then = time.time() - 7200
    os.utime(other / "LOGBOOK.md", (then, then))
    theirs = other / "notes.md"
    theirs.write_text("x", "utf-8")
    os.utime(theirs, (time.time() - 600, time.time() - 600))   # in this session's hour
    at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 700))
    with transcript.open("a", encoding="utf-8") as fh:            # this session wrote billing only
        fh.write(json.dumps({"type": "assistant", "timestamp": at, "message": {"content": [
            {"type": "tool_use", "id": "t1", "name": "Write",
             "input": {"file_path": str(mine), "content": "draft"}}]}}) + "\n")
    ctx = json.loads(_run(tmp_path, root, {"source": "compact", "session_id": "s1",
                                           "transcript_path": str(transcript)})
                     )["hookSpecificOutput"]["additionalContext"]
    assert "billing" in ctx
    assert "parallel" not in ctx, ctx


def test_after_compaction_the_transcript_is_named_as_the_source(tmp_path):
    """ZA-OPRAVYANE row 154 (Jake Koeneman, 16.11): the reminder said to write the entry from the
    summary. The hook is given `transcript_path`, and the lines before the compaction stay in that
    file (checked 02.12 on a compacted session: 970 lines before the `compact_boundary`). It is
    named as where the older part can still be read."""
    root, transcript = _setup(tmp_path)
    ctx = json.loads(_run(tmp_path, root, {"source": "compact", "session_id": "s1",
                                           "transcript_path": str(transcript)})
                     )["hookSpecificOutput"]["additionalContext"]
    assert str(transcript) in ctx
    assert "exists only in the summary" not in ctx


def test_under_another_host_the_transcript_is_not_promised(tmp_path):
    """The older lines were seen to stay in Claude Code's transcripts only; under Codex (a payload
    with `turn_id`) the file is not named as holding them."""
    root, transcript = _setup(tmp_path)
    ctx = json.loads(_run(tmp_path, root, {"source": "compact", "session_id": "s1", "turn_id": "t1",
                                           "transcript_path": str(transcript)})
                     )["hookSpecificOutput"]["additionalContext"]
    assert "compacted" in ctx and str(transcript) not in ctx
