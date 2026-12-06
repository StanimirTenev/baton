---
name: baton-doctor
description: Check that Baton's hooks actually run on this machine, not only that Baton is installed - shows when each hook last finished, or that it crashed. Use when the human asks whether Baton is working, when the session-start board did not appear, or after installing or updating Baton.
---

# Baton doctor — installed is not running

A plugin can be installed and enabled and still never run: no Python 3.8+, or on Windows no
Git for Windows (the hooks start through Git Bash). Nothing on the screen says so. Since
v3.12.0 every hook leaves a heartbeat (since v3.20.0 when it finishes, and a crash marker when
it raises; since v3.21.0 a start mark, so a run killed from outside shows); this reads them. It reads only and sends
nothing.

Output in the human's language. Commands and hook names stay as they are.

## Run it

Installed as a plugin (Claude Code fills in both paths):

```
CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" BATON_SESSION="${CLAUDE_SESSION_ID}" python3 "${CLAUDE_PLUGIN_ROOT}/tools/baton_doctor.py"
```

If the line above still shows the literal text `${CLAUDE_PLUGIN_ROOT}`, this is a script
install: run `BATON_SESSION="${CLAUDE_SESSION_ID}" python3 <repo>/tools/baton_doctor.py`, where `<repo>` is `repo` in
`~/.claude/baton/hooks/baton.local.json`. On Windows use `python` for `python3`.
If Python answers "can't open file", the source Baton was installed from is gone from that
path: tell the human the clone was moved or removed (the hooks still run; the tools do not), and
that cloning it back to that path, or installing again from a new clone, brings the tools back.
`BATON_SESSION` is this session, whose turn is not over yet: the doctor leaves it out of the turn
check below.

## Read it to the human

- **🔴 ALL HOOKS ARE SWITCHED OFF** (since v3.23.0) — `"disableAllHooks": true` is in force in a
  settings file the doctor names; no Baton hook runs, whatever the heartbeats say. Name the file
  and ask the human whether it was meant; never remove the line without their yes.
- **🔴 Installed but not running** — no hook left a heartbeat. Check `python3 --version` (3.8 or
  later) and, on Windows, `where bash`. A hook older than v3.12.0 leaves none either: a new
  session first, then ask again.
- **❌ CRASHED / 🔴 Crashed on its last run** — the hook raised; it exited 0, as a hook must, so
  its check did not happen and nothing else said so. Give the time and the exception class as
  shown, and the command the doctor prints to see the traceback.
- **❌ DID NOT FINISH / 🔴 Did not finish its last run** (since v3.21.0) — the hook started and was
  stopped from outside: killed, or at Claude Code's time limit. Give the start time as shown; it is
  a question ("killed or timed out?"), not a diagnosis. If it repeats, the doctor prints how to
  time the hook by hand.
- **🔴 SessionStart has never run** — the board and the rules are not reaching the agent.
- **✅ Running** — say when SessionStart last ran. A hook marked ⏳ not yet is one whose moment
  has not come yet (Stop needs a finished turn, PostToolBatch a tool call) -- not a failure, so
  do not report it as one. If it is still ⏳ after a turn with tool calls, it is failing.
  StopFailure runs only when a turn ends on an API error, and PreCompact (since v3.51.0) only when
  the context is compacted, so ⏳ there is the usual state.
- **⚠️ A turn with no end seen** (since v3.24.0) — in a recent session the last message or tool
  call has no Stop or StopFailure after it. Say it as the question it is: Stop does not run when
  the human interrupts a turn or closes the session mid-turn. Only if it shows after turns that
  ended normally is Stop not running. **✅ Turns ended** says each one was followed by one, and
  names an API error (StopFailure) where one ended the turn. Since v3.40.0 the next session start
  names the most recent cut-off turn with its task, and a turn ended on an API error leaves a
  `turn ended on <error>` stub in its task's logbook -- both only when the turn ties to one task.

- **Logbook entries … written unasked / handed back / recorded after a hand-back / passed** —
  read the four numbers as they are, counted by folder, not by turn. Unasked against handed back
  says how often the agent wrote the entry without Stop asking; "passed" is a folder still without
  an entry after Stop handed the turn back, at most twice. No verdict: the human decides what the numbers mean.
- **Lesson L2 … fired / shown / followed by a read: N of M** — say it is a proxy: "a read" is any
  read among the agent's next tool calls after a shown note, not necessarily of what came back
  empty, and it may have been planned anyway.
- **Baton's skills … calls counted** (since v3.32.0) — how often and when each was last called;
  "never" is a skill nobody called, not one that failed to load. Say that it counts calls only.
- **Followed? … fixed after the lesson: N of M** (since v3.21.0, per lesson) — read the numbers as
  they are and say it is a proxy: a new entry written on top of the flagged one counts as fixed.

Do not change anything to fix it without the human's yes.
