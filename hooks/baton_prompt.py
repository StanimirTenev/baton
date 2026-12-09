#!/usr/bin/env python3
"""Baton UserPromptSubmit hook.

When a message names a known task -- its folder, or one of the `aliases` in its logbook
header -- the agent is told so before it acts: which task, the date of its last entry, and
its next step, with the instruction to read the logbook first.

Why it exists (2026-09-28): asked about the scanner, the agent proposed reviewing 42
candidates that had been reviewed two days earlier. It had read one entry of the logbook.
The folder is `qrp-kachestvo`; the message said "скенера". A reminder that fires on the
folder name alone would have been silent, so tasks carry aliases in any alphabet, and a
word meets its ending halfway: the first five letters of a word of five or more, the whole
word if shorter.

It is mechanical on purpose -- string matching, no judgement, no network. Deciding whether
a conversation has become a task is the job of the `baton-task` skill; this only makes
sure the record is on the table when a task is named. Once per task per session, and
silent when nothing is named: a reminder that fires on every message is not read.

It also suggests a restart when the session's context grows past `restart_at` tokens
(2026-10-01): every message re-sends all of it, which is what eats the usage limit.

It must never block or break a prompt: it always exits 0, and any failure is silence.
"""
from __future__ import annotations   # `str | None`, `list[str]`: Python 3.8 and 3.9 too
import importlib.util
import json
import os
import re
import sys
from pathlib import Path


# Loaded before the patterns below, which are built from the language files at import (stage 4).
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
_LANG = Path(__file__).with_name("lang")


def _words(slot: str) -> str:
    """The alternatives for `slot` from every language file in hooks/lang: _baton.words."""
    return _baton.alternation(_baton.words(_LANG, slot)) if _baton else "(?!)"


MAX_TASKS = 3
RESTART_AT = 200_000      # tokens of context at which a restart is first suggested
RESTART_STEP = 100_000    # and again every this many more
TAIL_BYTES = 4 * 1024 * 1024
_WORD = re.compile(r"\w+", re.UNICODE)
_VOWELS = set("аеиоуъюяѝaeiouy")


def _local_file(name: str) -> Path:
    """Where a settings or state file lives. Installed as a plugin, the hooks run from a
    folder replaced on every update, so these go to ${CLAUDE_PLUGIN_DATA}, which survives
    updates. Installed by install.sh, next to the hooks, as always."""
    data = os.environ.get("CLAUDE_PLUGIN_DATA")
    if not data:
        return Path(__file__).with_name(name)
    try:
        Path(data).mkdir(parents=True, exist_ok=True)   # "created on first reference" is
    except OSError:                                     # not a promise to these hooks
        pass
    return Path(data) / name


def config() -> tuple[Path, str]:
    """Task root and logbook name: one resolution for every hook, `config` in hooks/_baton.py."""
    return _baton.config(_local_file)


def header(text: str) -> dict:
    """The few header fields this hook reads. Not YAML: `key: value`, `[a, b]` lists."""
    if not text.startswith("---"):
        return {}
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}
    out = {}
    for line in parts[1].splitlines():
        key, sep, value = line.partition(":")
        if not sep:
            continue
        value = value.split(" #", 1)[0].strip()
        if value.startswith("[") and value.endswith("]"):
            out[key.strip()] = [v.strip().strip("\"'") for v in value[1:-1].split(",") if v.strip()]
        else:
            out[key.strip()] = value.strip("\"'")
    return out


_PARSE = None


def _parse(text: str) -> dict:
    """SessionStart's parser when it is next to this file (repository and install alike), so
    `next`/`sledvashto` and every other synonym mean one thing in every hook; the small local
    reader otherwise. Never a reason to fail the prompt."""
    global _PARSE
    try:
        if _PARSE is None:       # once per message, not once per task folder
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "baton_session_start", Path(__file__).with_name("baton_session_start.py"))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _PARSE = mod.parse_frontmatter
        return _PARSE(text)
    except Exception:
        return header(text)


def names_of(folder: Path, head: dict) -> list[str]:
    aliases = head.get("aliases") or []
    if isinstance(aliases, str):
        aliases = [aliases]
    return [folder.name] + [a for a in aliases if a]


# Endings an alias is often written with: the article (страницата, паметта) and -ане, whose
# verb takes another ending (финансиране -> финансираме).
_ENDINGS = ("ането", "ане", "ене", "ата", "ята", "ото", "ето", "ите", "ете",
            "та", "то", "те", "ът", "ят")


# What a short Cyrillic word may add: a noun's ending, not any three letters. 2026-10-20, a replay
# of the human prompts here: `пост` matched `построй`, `построи` and `пострим`.
_SHORT_ENDINGS = ("", "а", "я", "и", "е", "у", "ът", "ят", "та", "то", "те", "ове", "еве",
                  "ата", "ята", "ите", "овете")


def _stem(word: str) -> str:
    for ending in _ENDINGS:
        if word.endswith(ending) and len(word) - len(ending) >= 5:
            word = word[:-len(ending)]
            break
    return word[:-1] if word[-1] in _VOWELS and len(word) > 5 else word


def _word_matches(alias_word: str, prompt_words: list) -> bool:
    """Meet the ending halfway. A short word: a prompt word that starts with it and adds a
    noun's ending (`_SHORT_ENDINGS`: шина -> шината, not пост -> построй), so `jev` still does not fire on `jewelry` and `rsa` not
    on `rsasomething`. A long word: all of it but its ending (`_stem`: страницата -> страниц),
    then an ending of up to five letters (-овете). 2026-10-12: the first five letters alone let
    the alias `рестак` fire on `рестартирам` -- 41 of its 43 matches in a replay of real prompts.
    A Latin word is English and takes only -s, -es, -y -> -ies; the prefix let `sec` fire on
    `second` and `bot` on `both` (every English false match in that replay, read one by one)."""
    if alias_word.isascii():
        forms = {alias_word, alias_word + "s", alias_word + "es"}
        if alias_word.endswith("y"):
            forms.add(alias_word[:-1] + "ies")
        return any(w in forms for w in prompt_words)
    if len(alias_word) >= 5:
        stem = _stem(alias_word)
        return any(w.startswith(stem) and len(w) - len(stem) <= 5 for w in prompt_words)
    return any(w.startswith(alias_word) and w[len(alias_word):] in _SHORT_ENDINGS for w in prompt_words)


def matches(name: str, prompt_text: str, prompt_words: list) -> bool:
    """A folder name matches as a whole token; an alias matches when all its words do."""
    if "-" in name and name.lower() in prompt_text.lower():
        return True
    words = [w for w in _WORD.findall(name.replace("-", " ").lower()) if len(w) >= 3]
    return bool(words) and all(_word_matches(w, prompt_words) for w in words)


def last_entry(text: str) -> str:
    for line in text.splitlines():
        if line.startswith("## "):
            return line[3:].strip()
    return ""


# A task named by its number from the board ("12 приключи", "към 12", "#12"). Conservative: a
# version, a date, a time, a hash or a count must not name a task. `#12`, `№12`, `задача 12` and
# `task 12` anywhere; a bare number only as the first word of the message, or the last of one of
# at most five words (`преди 11 дни` is three words and names nothing). Never a number touching
# a letter or digit, after `.:/,-`, or before `.:/,-)` -- `0.37.0`, `10:30`, `2026-10-28`, `1.`.
_MARKED_ID = re.compile(r"(?:#|№\s?|\b(?:" + _words("task_word") + r")\s+)([1-9]\d*)(?![\w.:/,\-)])",
                        re.IGNORECASE)
_BARE_ID = re.compile(r"(?<![\w.:/,\-#№])([1-9]\d*)(?![\w.:/,\-)])")
SHORT_WORDS = 5


def numbers_in(prompt: str) -> set[int]:
    """The task numbers a message names, by the rules above; known or not."""
    out = {int(m.group(1)) for m in _MARKED_ID.finditer(prompt)}
    short = len(_WORD.findall(prompt)) <= SHORT_WORDS
    for m in _BARE_ID.finditer(prompt):
        first = not _WORD.search(prompt[:m.start()])
        last = short and not _WORD.search(prompt[m.end():])
        if first or last:
            out.add(int(m.group(1)))
    return out


def known_ids(root: Path) -> dict:
    """number -> folder, from SessionStart's registry (`ids_load`); {} when there is none."""
    try:
        spec = importlib.util.spec_from_file_location(
            "baton_session_start", Path(__file__).with_name("baton_session_start.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return {n: name for name, n in (mod.ids_load(root) or {}).items()}
    except Exception:
        return {}


def touched(root: Path, logbook: str, prompt: str) -> list[tuple[str, str, str]]:
    """(task, last entry heading, next step) for every task the message names."""
    found = []
    ps = _WORD.findall(prompt.lower())
    asked = numbers_in(prompt)
    by_number = {name for n, name in known_ids(root).items() if n in asked} if asked else set()
    for folder in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")):
        book = folder / logbook
        if not book.is_file():
            continue
        try:
            text = book.read_text("utf-8-sig", errors="replace")
        except OSError:
            continue
        head = _parse(text)
        if folder.name in by_number or any(matches(n, prompt, ps) for n in names_of(folder, head)):
            found.append((folder.name, last_entry(text), str(head.get("next", "") or head.get("sledvashto", ""))))
    return found


def newer_than_entry(folder: Path, logbook: str) -> list:
    """Row 261: the work files of a named task newer than its last entry -- Stop's own comparison
    (its memory of the logbook bodies, read and never written), for this one folder only."""
    try:
        spec = importlib.util.spec_from_file_location(
            "baton_stop_for_prompt", Path(__file__).with_name("baton_stop.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        try:
            bodies = json.loads(mod._bodies_path().read_text("utf-8"))
        except Exception:
            bodies = {}
        book = folder / logbook
        if not book.is_file():
            return []
        return mod.newer_files(folder, logbook, mod.recorded_time(folder, book, bodies))
    except Exception:
        return []


def _state_dir() -> Path:
    """Per-session state (ZA-OPRAVYANE row 53): `sessions/` beside Baton's other state --
    ${CLAUDE_PLUGIN_DATA} for the plugin, next to the hooks for install.sh. It was the shared temp
    folder, written 0644, holding task names and entry headings any local user could read."""
    base = os.environ.get("BATON_STATE_DIR")
    return Path(base) if base else _local_file("sessions")


def _write_private(path: Path, text: str) -> None:
    """Write a state file only its owner can read (0600), a file an older version left too."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with os.fdopen(os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w",
                   encoding="utf-8") as f:
        f.write(text)
    os.chmod(path, 0o600)


def _state(session: str) -> Path:
    base = _state_dir()
    safe = "".join(ch for ch in session if ch.isalnum() or ch in "-_")[:80] or "nosession"
    return base / f"baton-prompt-{safe}.json"


def context_tokens(transcript: str) -> int:
    """How much context the last main-thread answer was sent with: input + cache read +
    cache write of its `usage`. Every message re-sends all of it, which is why a long
    session eats the limit (2026-10-01: two sessions had reached ~600k tokens). Only the
    tail is read -- these files reach 70 MB. 0 when nothing can be read."""
    try:
        path = Path(transcript)
        size = path.stat().st_size
        with path.open("rb") as f:
            f.seek(max(0, size - TAIL_BYTES))
            tail = f.read().decode("utf-8", "replace")
    except (OSError, ValueError):
        return 0
    for line in reversed(tail.splitlines()):
        if '"usage"' not in line:
            continue
        try:
            entry = json.loads(line)
            if entry.get("isSidechain") or entry.get("type") != "assistant":
                continue
            u = entry["message"]["usage"]
            return int(u.get("input_tokens", 0)) + int(u.get("cache_read_input_tokens", 0)) \
                + int(u.get("cache_creation_input_tokens", 0))
        except Exception:
            continue
    return 0


def restart_limits() -> tuple[int, int]:
    """`restart_at` / `restart_step` from the environment or baton.local.json; 0 turns it off."""
    cfg = {}
    try:
        cfg = json.loads((_local_file("baton.local.json")).read_text("utf-8-sig"))
    except Exception:
        cfg = {}
    def pick(env: str, key: str, default: int) -> int:
        try:
            return int(os.environ.get(env) or cfg.get(key, default))
        except (TypeError, ValueError):
            return default
    return pick("BATON_RESTART_AT", "restart_at", RESTART_AT), \
        max(1, pick("BATON_RESTART_STEP", "restart_step", RESTART_STEP))


def restart_due(session: str, tokens: int) -> bool:
    """Once per step: at 200k, again at 300k, ... After /compact the number drops, and the
    next climb past a step speaks again."""
    at, step = restart_limits()
    if at <= 0 or tokens < at:
        level = -1
    else:
        level = (tokens - at) // step
    path = _state(session).with_name(_state(session).stem + "-restart.json")
    try:
        said = int(json.loads(path.read_text("utf-8")))
    except Exception:
        said = -1
    try:
        if level != said:
            _write_private(path, json.dumps(level))
    except Exception:
        pass
    return level > said


def chat_count(transcript: str, root: Path, logbook: str) -> str:
    """For the ask before /clear: how many messages the human typed since the last entry headed
    in this session's time, and the first of them -- SessionStart's count, on this session's
    transcript. Empty when it cannot count: the question is asked without a number."""
    try:
        spec = importlib.util.spec_from_file_location(
            "baton_session_start", Path(__file__).with_name("baton_session_start.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        folders = [p for p in root.iterdir() if p.is_dir()] if root.is_dir() else []
        found = mod.chat_since_entry(transcript, folders, logbook)
        if not found or not found[0]:
            return ""
        return (f" -- Baton counted {len(found[0])} messages typed by the human since the last "
                "entry headed in this session's time, beginning: "
                + mod.quote([t for _, t in found[0]]))
    except Exception:
        return ""


def _stands_down() -> bool:
    """Installed twice (see installed_twice in SessionStart): this plugin copy stays quiet."""
    try:
        spec = importlib.util.spec_from_file_location(
            "baton_session_start", Path(__file__).with_name("baton_session_start.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return bool(mod.installed_twice())
    except Exception:
        return False


def main() -> int:
    if _stands_down():
        return 0
    # Bytes, decoded as UTF-8 -- not `sys.stdin.read()`. On Windows a redirected stdin is
    # decoded in the locale code page (cp1251), so "за скенера" arrived as mojibake and
    # matched nothing: 0 bytes out on the Windows machine, 2026-09-28.
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", "replace")
        payload = json.loads(raw or "{}")
    except Exception:
        _empty()
        return 0
    if not isinstance(payload, dict) or not raw.strip():   # `[]`, `null`: not a crash (row 67)
        _empty()                          # row 275: a run that saw no event is said as such
    if not isinstance(payload, dict):
        return 0
    # Row 185: the Claude Code process, so SessionStart can tell a turn cut off from one still
    # running in another window. The doctor reads only the time and the event of this line.
    pid = _baton.claude_pid() if _baton is not None else None
    _turn("UserPromptSubmit", payload.get("session_id"), f"pid={pid}" if pid else "")
    prompt = str(payload.get("prompt") or "")
    session = str(payload.get("session_id") or "")
    if not prompt.strip():
        return 0
    transcript = str(payload.get("transcript_path") or "")
    host = _baton.host(payload, os.environ)
    tokens = (_baton.codex_context_tokens(transcript, TAIL_BYTES)
              if host == "codex" else context_tokens(transcript))
    restart = restart_due(session, tokens) if tokens else False
    root, logbook = config()
    new = []
    if root.is_dir():
        try:
            seen = set(json.loads(_state(session).read_text("utf-8")))
        except Exception:
            seen = set()
        new = [t for t in touched(root, logbook, prompt) if t[0] not in seen][:MAX_TASKS]
    if not new and not restart:
        return 0
    lines = []
    if new:
        lines = ["Baton: this message touches a task with a record. Read its logbook -- the "
                 "entries on this topic, not only the top one -- before proposing or acting:"]
        for name, entry, nxt in new:
            ahead = newer_than_entry(root / name, logbook)
            lines.append(f"  - {name}: " + (f"last entry \"{entry}\"" if entry else "no entry yet")
                         + (f"; next: {nxt}" if nxt else "")
                         + (f"; a file in the folder is newer than the last entry: {', '.join(ahead[:3])}"
                            + (f" (+{len(ahead) - 3})" if len(ahead) > 3 else "")
                            + " -- read it before trusting `next`" if ahead else ""))
        # What SessionStart reads as finished (FINISHED and _plan_problem there), said here
        # because "12 приключи" is the message that names a task to close it.
        lines.append(f"  If the human says it is finished: set `state: done` in the header of its "
                     f"{logbook} (that is what puts it under ✅ Finished on the board) and add an "
                     "entry saying so; and close every PLAN.md / PLAN-*.md in its folder with "
                     "`state: done` OR `abandoned`, AND `result:` -- what came of it -- or the "
                     "board keeps it under ⛔ UNCLOSED PLANS.")
    if restart:
        # Plain stdout reaches only the agent; the human sees `systemMessage`.
        k = round(tokens / 1000)
        # /clear, not a restart (2026-10-09): quitting and relaunching every hour was too
        # much. No hook can run /clear itself (claude-code #35150, #16659: not planned), so
        # the logbooks are written first and the human types one command in the same window;
        # SessionStart with `source: "clear"` then hands the fresh context the board.
        # The ask comes before /clear (the owner, 24.10): a decision made only in chat goes with
        # the context, and SessionStart's question about it came after -- too late.
        lines.append(f"Baton: this session is at ~{k}k tokens of context, and every message "
                     "re-sends all of it -- that is what eats the usage limit. Finish this turn, "
                     "then, before your reply ends, write the logbook entry of every task "
                     "touched in this session that its logbook does not yet record -- decisions "
                     "and conversations count, not only files -- so nothing lives only in this "
                     "context. Then ask the human in their language whether anything decided or "
                     "agreed only in this conversation, in no file, should be recorded, and in "
                     "which task" + chat_count(str(payload.get("transcript_path") or ""), root,
                                               logbook) + ". Do not suggest /clear in this "
                     "reply. Only after they answer -- and what they name is recorded -- tell "
                     "them in one line: the logbooks are written; type /clear to continue in this "
                     "window with a fresh context, Baton brings the tasks back. No need to quit "
                     "or start a new session.")
        out = json.dumps({"systemMessage": f"Baton: ~{k}k tokens in this session -- every message "
                                           "re-sends them. The agent writes the logbooks and asks "
                                           "whether anything said only in chat should be "
                                           "recorded; after that, type /clear -- Baton brings "
                                           "the tasks back.",
                          "hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                                 "additionalContext": "\n".join(lines)}},
                         ensure_ascii=False)
    elif host == "gemini":
        # Gemini shows plain stdout to the human (interactive only) and never to the model; only
        # `additionalContext` is added to the request (Gemini CLI 0.68.0, faza2 fixture case 02).
        out = json.dumps({"hookSpecificOutput": {"hookEventName": "BeforeAgent",
                                                 "additionalContext": "\n".join(lines)}},
                         ensure_ascii=False)
    else:
        out = "\n".join(lines)
    sys.stdout.buffer.write((out + "\n").encode("utf-8"))   # same reason, outbound
    sys.stdout.flush()
    if new:
        try:
            _write_private(_state(session), json.dumps(sorted(seen | {t[0] for t in new})))
        except Exception:
            pass
    return 0


def _turn(event: str, session: object, extra: str = "") -> None:
    """One line in `baton.turns/<session>`: `turn` in hooks/_baton.py. Never raises."""
    if _baton is not None:
        _baton.turn(__file__, event, session, extra)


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
    except Exception as exc:
        # A hook must never break the session it is trying to help -- and exit 2 would
        # block the user's message outright. The crash is left for /baton-doctor (row 36).
        _beat(exc)
        sys.exit(0)
    _beat()
    sys.exit(code)
