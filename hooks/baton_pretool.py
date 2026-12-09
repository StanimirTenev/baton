#!/usr/bin/env python3
"""Baton -- PreToolUse hook: lesson L1, before the write, not only after it.

L1 (the hour in a logbook heading is read from the clock, never typed) is caught at Stop, once
the entry is already on disk. This surfaces it one step earlier: when a Write, Edit or Bash call (or Codex's apply_patch) is about
to put a `## YYYY-MM-DD HH:MM --` heading into a logbook by hand, it says -- before the write --
to use tools/baton_entry.py, which stamps the time itself. It is the first lesson keyed to the
action that is about to happen, not to one already made.

It never blocks and never auto-approves: it only adds context. A PreToolUse hook that returns
`permissionDecision` would decide whether the tool runs; this one must not -- it would be
auto-approving every write. Only `additionalContext` reaches the model (plain stdout from a
PreToolUse hook goes to debug logs), so that is all it emits. A hook that cannot be sure says
nothing and costs the session nothing.

Since v3.32.0 it also counts calls of Baton's own skills (the Skill tool; row 134) for
/baton-doctor, and says nothing about them.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

# A dated heading with a typed hour -- the thing baton_entry.py would have stamped from the clock.
_TYPED_HOUR = re.compile(
    r"^## (?:\d{4}-\d{2}-\d{2}|\d{1,2}\.\d{1,2}\.\d{4})[ T]\d{1,2}:\d{2}\b", re.MULTILINE)

WRITERS = {"Write", "Edit", "MultiEdit"}

# Row 139 (10.11): every heading L1 caught that the transcripts here could trace was written by a
# Bash call -- `python3 - <<'EOF'` or `sed -i` -- and none by Write or Edit, so the note never ran
# on the path the mistake takes. A Bash call that names the logbook, writes (a heredoc, a redirect,
# tee, sed -i, a .write) and holds a heading with a typed hour gets the same note. A heading built
# from a variable (`## $t`, `## {now}`) read the clock: silent.
_TYPED_ANYWHERE = re.compile(
    r"## (?:\d{4}-\d{2}-\d{2}|\d{1,2}\.\d{1,2}\.\d{4})[ T]\d{1,2}:\d{2}\b")
_CLOCK_HEADING = re.compile(r"## [$({]")
_WRITES = re.compile(r"<<|\btee\b|\bsed\s+(?:-\w+\s+)*-i|\.write(?:_text)?\(")

# Row 161 (v3.36.0; phase-1 handoff test, 16.11): the note came three times for edits that carried
# an existing heading through unchanged -- to add a claims section under it. A heading's typed hour
# that the logbook on disk already holds was stamped before; only a date and hour the logbook does
# not hold yet is new (a new heading, or an hour changed). The stamp is compared, not the whole
# line: inside a command a heading ends in `\n'` or a quote. A logbook that cannot be found or
# read is compared with nothing, so the note comes as before.
_STAMP = re.compile(r"## ((?:\d{4}-\d{2}-\d{2}|\d{1,2}\.\d{1,2}\.\d{4})[ T]\d{1,2}:\d{2})\b")


def _stamps(text: str) -> set:
    return set(_STAMP.findall(text or ""))


def _on_disk(paths, cwd: str) -> set:
    """The typed-hour stamps the logbooks at `paths` already hold."""
    out = set()
    for raw in paths:
        path = os.path.expanduser(str(raw))
        if not os.path.isabs(path):
            if not cwd:
                continue
            path = os.path.normpath(os.path.join(cwd, path))
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                out |= _stamps(fh.read())
        except OSError:
            continue
    return out


def _load_baton():
    try:
        spec = importlib.util.spec_from_file_location(
            "_baton", Path(__file__).with_name("_baton.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None          # bookkeeping must never stop the hook doing its work


_baton = _load_baton()
_HEARTBEAT = _baton.Heartbeat(__file__) if _baton else None


def _start() -> None:
    if _HEARTBEAT is not None:
        _HEARTBEAT.start()


def _beat(crash: BaseException | None = None) -> None:
    if _HEARTBEAT is not None:
        _HEARTBEAT.beat(crash)


def _empty() -> None:
    if _HEARTBEAT is not None:
        _HEARTBEAT.empty()


def _ss():
    spec = importlib.util.spec_from_file_location(
        "baton_session_start", Path(__file__).with_name("baton_session_start.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _written_text(tool: str, ti: dict) -> str:
    """The text this call would put into the file."""
    if tool == "Write":
        return ti.get("content") or ""
    if tool == "Edit":
        return ti.get("new_string") or ""
    if tool == "MultiEdit":
        return "\n".join(e.get("new_string") or "" for e in ti.get("edits", []) if isinstance(e, dict))
    return ""


# Row 134 (Ivan Petrakov, 09.11): a skill that does not load fails silently, and Baton counted none
# of its own. Each call of the Skill tool for one of Baton's skills is counted with its time in the
# lessons register; /baton-doctor shows them. Another skill is not counted. When one should have
# fired and did not is a different measure, made outside the hooks (row 136).
def count_skill(name: object) -> None:
    short = str(name or "").rsplit(":", 1)[-1]
    if not re.fullmatch(r"baton-[a-z]+", short):
        return
    try:
        ss = _ss()
        state = ss.lessons_load()
        rec = state.setdefault("skills", {}).setdefault(short, {})
        rec["used"] = rec.get("used", 0) + 1
        rec["last"] = datetime.now().isoformat(timespec="minutes")
        ss.lessons_save(state)
    except Exception:
        pass                          # counting is a courtesy; never a reason to fail the call


# Row 279 (Abdullah Abo-Sido, 04.12: "deny edits ... to the hook itself"): an edit of the running
# hooks was seen only at the next session start (install_drift / plugin_drift). Said before the
# write now, as L1 is: a Write, Edit or MultiEdit of a file in the folder these hooks run from, or a
# Bash call that writes there (a redirect into it, sed -i, tee, rm, truncate, a Python write, or a
# copy or move whose target is in it). A note, never a block: the human may have asked for it.
_SHELL_WRITES = re.compile(r"\bsed\s+(?:-\w+\s+)*-i|\btee\b|\brm\b|\btruncate\b|\.write(?:_text|_bytes)?\(")


def _hook_code(name: str) -> bool:
    """A file of the hooks' code, not Baton's settings or state kept beside them by install.sh
    (baton.local.json, baton.state.json, sessions/...): `*.py`, hooks.json, run.sh, lang/."""
    return name.endswith(".py") or name in ("hooks.json", "run.sh", "lang")


def own_hooks_note(tool: str, ti: dict) -> str | None:
    here = Path(__file__).resolve().parent
    name = None
    if tool in WRITERS:
        path = ti.get("file_path")
        if isinstance(path, str) and path:
            target = Path(os.path.expanduser(path))
            try:
                target = target.resolve()
            except OSError:
                pass
            if target.parent == here and _hook_code(target.name):
                name = target.name
            elif target.parent == here / "lang":
                name = "lang/" + target.name
    elif tool == "Bash" and isinstance(ti.get("command"), str):
        cmd, at = ti["command"], re.escape(str(here))
        if str(here) in cmd and (re.search(r">>?\s*['\"]?" + at, cmd) or _SHELL_WRITES.search(cmd)
                                 or re.search(r"\b(?:cp|mv|install|ln)\b[^;&|]*\s['\"]?" + at
                                              + r"[^\s;&|]*['\"]?\s*(?:$|[;&|])", cmd)):
            found = re.search(at + r"[/\\]([\w.-]+)", cmd)
            name = found.group(1) if found and _hook_code(found.group(1)) else None
    if name is None:
        return None
    return (f"Baton: this call changes Baton's own hooks -- {name} in {here}, the copy that runs. "
            "A change there works at once, shows as a difference from the source at the next "
            "session start, and is gone at the next update. Make it only if the human asked for "
            "it, and tell the human before it is made.")


# Row 280 (Alex Kostyniuk, 08.12: nested AGENTS.md load only on a Read, and are missed for new files
# and edits made without one). Baton pointed at a task's logbook only when the human's message named
# the task. At the first Write, Edit or MultiEdit into a task folder in a session, when the session's
# transcript shows no read of that task's logbook, the logbook is named. Once per folder and
# session, kept with the session's state; not for the logbook itself; not for Bash.
def _local_file(name: str) -> Path:
    data = os.environ.get("CLAUDE_PLUGIN_DATA")
    return Path(data) / name if data else Path(__file__).with_name(name)


def logbook_pointer(event: dict, ti: dict) -> str | None:
    path, session = ti.get("file_path"), re.sub(r"[^\w-]", "", str(event.get("session_id") or ""))[:80]
    transcript = event.get("transcript_path")
    if not (isinstance(path, str) and path and session and isinstance(transcript, str)):
        return None
    root, name = _baton.config(_local_file)
    try:
        rel = Path(os.path.expanduser(path)).resolve().relative_to(root.resolve())
    except (OSError, ValueError):
        return None
    if len(rel.parts) < 2 or rel.parts[0].startswith(".") or rel.parts[1:] == (name,):
        return None
    folder = root / rel.parts[0]
    book = folder / name
    if not book.is_file():
        return None
    state = Path(os.environ.get("BATON_STATE_DIR") or _local_file("sessions")) / f"baton-pointed-{session}.json"
    try:
        done = set(json.loads(state.read_text("utf-8")))
    except Exception:
        done = set()
    if folder.name in done:
        return None
    try:
        state.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(state), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)   # task names: 0600
        with os.fdopen(fd, "w", encoding="utf-8") as fh:                           # (row 53)
            fh.write(json.dumps(sorted(done | {folder.name})))
        os.chmod(state, 0o600)
    except OSError:
        return None               # cannot remember it: better silent than at every write
    try:
        with open(transcript, encoding="utf-8", errors="replace") as fh:
            said = fh.read()
    except OSError:
        return None
    if json.dumps(str(book))[1:-1] in said or json.dumps(str(book.resolve()))[1:-1] in said:
        return None               # the session has its path in it already: read, or named
    return (f"Baton: this writes into the task {folder.name}, and this session has not read its "
            f"logbook ({book}). Read the top entry first: what was decided and what is open "
            "may change this write. (Said once per task and session.)")


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except Exception:
        _empty()                          # row 275: a run that saw no event is said as such
        return 0
    if not isinstance(event, dict):
        _empty()
        return 0
    tool = event.get("tool_name") or ""
    if tool == "Skill":
        count_skill((event.get("tool_input") or {}).get("skill"))
        return 0
    ti = event.get("tool_input") or {}
    own = own_hooks_note(tool, ti) if isinstance(ti, dict) else None
    if not own and tool in WRITERS and isinstance(ti, dict):
        try:
            own = logbook_pointer(event, ti)
        except Exception:
            own = None        # a pointer that cannot be worked out must not cost the call
    if own:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                 "additionalContext": own}}))
        return 0
    # Codex edits files with apply_patch: no file_path, the patch text in `command` (live probe,
    # 14.11, Codex CLI 0.169.0 -- L1 said nothing there). Its paths and `+` lines are read per
    # file. Only when host() says Codex: any other host keeps what it had.
    patch = ti.get("command") if tool == "apply_patch" and _baton.host(event, os.environ) == "codex" else None
    if patch is not None:
        if not isinstance(patch, str) or not _TYPED_ANYWHERE.search(patch):
            return 0
    elif tool not in WRITERS and tool != "Bash":
        return 0
    path = ti.get("file_path") or ""
    command = ti.get("command") if tool == "Bash" else None
    if not path and not isinstance(command, str) and patch is None:
        return 0
    if command is not None and not _TYPED_ANYWHERE.search(command):
        return 0                      # every Bash call comes here: the cheap test first

    try:
        ss = _ss()
        _, logbook = ss.config()
    except Exception:
        return 0
    cwd = str(event.get("cwd") or "")
    if patch is not None:
        hits = [f for f, added in _baton.patch_files(patch, cwd)
                if os.path.basename(f) == logbook and _TYPED_HOUR.search(added)
                and _stamps("\n".join(m.group(0) for m in _TYPED_HOUR.finditer(added)))
                - _on_disk([f], cwd)]
        if not hits:
            return 0                  # no logbook gets a new typed hour from this patch
        path = hits[0]
    elif command is not None:
        into = re.search(r">>?\s*[\"']?\S*" + re.escape(logbook), command)
        if (logbook not in command or not (into or _WRITES.search(command))
                or not _TYPED_ANYWHERE.search(command) or _CLOCK_HEADING.search(command)):
            return 0                  # not a write of a typed hour into a logbook
        named = re.findall(r"[^\s'\"=()<>|;&]*" + re.escape(logbook), command)
        if not _stamps(command) - _on_disk(named, cwd):
            return 0                  # every typed hour in it is one the logbook already holds
        path = logbook
    elif os.path.basename(path) != logbook:
        return 0                      # only a logbook heading is read from the clock
    elif not _TYPED_HOUR.search(_written_text(tool, ti)):
        return 0                      # no typed hour: nothing baton_entry.py would change
    else:
        old = ti.get("old_string") or "" if tool == "Edit" else "\n".join(
            e.get("old_string") or "" for e in ti.get("edits", []) if isinstance(e, dict))
        written = "\n".join(m.group(0) for m in _TYPED_HOUR.finditer(_written_text(tool, ti)))
        if not _stamps(written) - _stamps(old) - _on_disk([path], cwd):
            return 0                  # the heading is carried through, not typed anew

    try:
        state = ss.lessons_load()
        ss.lesson_event(state, "L1", "surfaced_before", datetime.now())
        ss.lessons_save(state)
    except Exception:
        pass                          # a lesson that cannot count must not cost the session

    # Row 164 (v3.36.0): the tool by its path on this machine, not its name -- Codex, told only
    # "tools/baton_entry.py", searched the temp tree for one and wrote what it found into the logbook.
    try:
        tool = ss.entry_tool()
    except Exception:
        tool = None
    use = (f"python3 \"{tool}\" <logbook> <entry-file> --title \"<title>\" (the entry file holds "
           f"the body only)" if tool else "tools/baton_entry.py --title")
    note = (f"Baton, lesson L1 -- {ss.LESSONS['L1']} This write puts a heading with a typed hour "
            f"into {os.path.basename(path)}; add the entry with {use} "
            f"instead, so the hour comes from the clock.")
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "additionalContext": note,
    }}))
    return 0


if __name__ == "__main__":
    if _baton is None:
        # config() lives in _baton.py, so without it there is nothing this hook can do. Said
        # on stderr with exit 1: a non-blocking error the host shows, never a block (that is 2).
        print(f"Baton: {Path(__file__).name} could not load _baton.py beside it; "
              "the hook did not run.", file=sys.stderr)
        sys.exit(1)
    _start()
    try:
        code = main()
    except BaseException as exc:      # noqa: BLE001 -- a hook must not crash the tool call
        _beat(exc)
        sys.exit(0)
    _beat()
    sys.exit(code)
