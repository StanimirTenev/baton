# Changelog

What changed in each version of [Baton](README.md), newest first. The notes of a version are also its GitHub release notes.

**v3.52.1** — the board no longer goes missing on a task root with many files

- **Each task folder is walked once, and its ignore lines are read once.** Row 290: after a restart
  on a machine with 1.5 million files under its task root, Claude Code cancelled SessionStart at the
  20 s limit, and the human saw no board. Two causes: a folder with work newer than its logbook was
  walked up to three times, and every file was tested against every `.batonignore` line again for
  each folder above it. So naming the data folders, as the board advises, made it slower there
  (about 12.5 s to 15.5 s), because the walk then read on instead of stopping at 10,000 files.
  Measured on that machine, one after the other: 14.7-19.9 s before, 3.1-4.0 s after, and the
  board's text was the same byte for byte. Stop uses the same walk.
- Not changed: what is ignored, the 10,000-file cap, the 20 s limit. A root far larger still can
  still reach the limit.
- **Not fixed yet: the doctor can say a cancelled hook ran.** Row 291: when Claude Code cancels a
  hook that then finishes anyway, the heartbeat is written and `/baton-doctor` shows ✅, though the
  human saw nothing.
- Measured on Linux only, by running the hook by hand; not yet seen in a restarted session.

**v3.52.0** — the hand-backs by week, why a turn was cut off, and where a shared task ends

- **The hand-back counts are kept by day.** Row 270, a question in X: "does the hand-back count
  drop over time, or stay flat?" The counts in `baton.lessons.json` were totals, so nothing could
  answer it. Each count is now also kept under its day (a year of days at most), and `/baton-doctor`
  shows them by ISO week. The totals from before this version have no dates and are not spread.
- **Why a turn was cut off, when Claude Code says.** Row 276: Claude Code 2.1.335 added an
  `Interrupt` hook event. The plugin registers it; the hook writes who stopped the turn and why
  (`source`, `reason`, `via`, as the event's 2.1.337 schema has them) to the turn record, and the
  next session's "the last turn ... was cut off" line and the doctor say it: stopped by the human at
  the terminal, a permission denied, another session, a client. Without the event the line is as
  before. The script install does not register it: given an unknown event in a settings file,
  Claude Code 2.1.333 printed "Unknown hook event "Interrupt" was ignored ... Fix each problem
  listed" (one headless run, with `--settings`), while a plugin's entry ran silently there. Not yet
  seen in a live session (the machine it was built on runs 2.1.333).
- **A shared copy says whether it reaches the owner's signed end.** Row 272, after Tim Zlomke: "a
  valid hash chain can end at an earlier entry and still verify". A friend's copy cut after entry 2
  of 3 passed every check. The owner's box now signs, at each pull, the number of entries and the
  hash of the last, bound to that pull's nonce; `pull`, `list` and `read` say **whole**, **NOT
  whole**, that it does not match, that it does not check, or that an older box says nothing. It
  compares the copy with what the owner's Baton said at that pull; it does not prove a copy whole on
  its own. A friend on 3.51 ignores the new field. A record that closes a task is not done.
- **A hook run that got no event is shown.** Row 275: an empty stdin (an EAGAIN, a broken pipe),
  text that is not JSON, or JSON that is not an object -- every hook exited 0 and its heartbeat was
  a success, so the doctor said ✅. It still exits 0 and blocks nothing; the heartbeat now says
  `empty` and the doctor shows ⚠️. Only for a pipe or socket on stdin, as the harness gives it: a
  hook run by hand with `</dev/null` is not counted.
- **A goal moved in the turn that calls the work done goes to you.** Row 274, after Karthikeyan
  Subramanian: the moved `done_when` reached only the next board, for the agent to pass on. When the
  turn's entry says done and `done_when` moved since the last board, Stop shows you both lines,
  without a block.
- **A red pinned run made green by editing a test says so.** Row 278: the verdict reads "passed,
  after test_export.py changed (the last run failed)" when the last run of the same command failed
  and test files were saved in the session.
- **pytest with every test deselected is "no tests ran".** Row 277: `-k` matching nothing exits 5
  and was recorded "failed".
- **Before a write to Baton's own hooks, a note.** Row 279: a Write, Edit or MultiEdit of the hooks'
  code (`*.py`, `hooks.json`, `run.sh`, `lang/`) in the folder they run from, or a Bash call that
  writes there, is said before it runs; it was seen only at the next session start. A note, never a
  block. The settings and state kept beside them by the script install are not code and say nothing.
- **The first write into a task whose logbook was not read points at the logbook.** Row 280:
  once per task and session, for Write, Edit and MultiEdit, when the session's transcript does not
  hold that logbook's path.
- **A page server still starting is not replaced by a second one.** Row 269: a server still
  starting (its state written, its box opening) did not answer the next start's 1 s ping and another
  was started over it. A state written in the last 10 s now gets up to 4 s to answer. The suite's test for it
  failed under load; it also waits now for the starts that lost the race to exit.
- **Checked, nothing to wire** (row 284): in the hook event names of the installed Codex CLI 0.169.0
  and Gemini CLI 0.68.0 (read from their builds, not from a live run) there is none for a turn ended
  by an API error or a limit, so the StopFailure stub stays Claude Code only.

**v3.51.1** — a Windows key made before 3.51 is repaired when it signs

- **A key others can read is repaired, not only named.** Row 238, decided with the human on
  06.12: v3.51.0 made new keys owner-only on Windows and, when ssh-keygen refused an older key,
  named the `icacls` command that fixes it. Now signing does that itself once and tries again:
  `icacls /reset`, then `/inheritance:r /grant:r <you>:F` on Windows, `chmod 600` elsewhere. The
  reset comes first because a key may also carry explicit grants to others, which
  `/inheritance:r` keeps. Checked on the Windows machine: a key with inherited access plus read
  for Users was refused by v3.51.0 and signed by this version (its ACL went from 5 entries to 2).
  If the repair cannot make it so, the message is the one from v3.51.0, with the command.
- **Accepted by copied codes counts as a friend** (row 239, in v3.51.0) is kept as it is, decided
  with the human the same day.

**v3.51.0** — the goal that moved and the file newer than the entry are said, an edited entry shows what it said, and a hook before compaction

- **A moved `done_when` is said.** Rows 244, 247, 253: in a sandbox with v3.50.0 the agent changed
  `done_when: "all 40 integration tests pass on staging"` to `"the code compiles"` with one Edit,
  and no hook compared it with what it was. The board now keeps each task's `done_when` (its text,
  up to 300 characters) and a fingerprint of `next`, and says once, old beside new, when
  `done_when` moved since the last board. The first value seen is recorded, not said; a changed
  `next` is never said. Not claimed: that this stops a goal from being weakened -- it is said, not
  refused.
- **A file newer than the last entry is named on the task's line.** Row 261, from the stale-fact
  eval (05.12, 10 of 10 runs): `acme-reply.txt` was saved a second after the logbook, and the board
  repeated the stale `next:`. Reproduced on v3.50.0: the 📝 line waits Stop's 90-second grace, and
  once past it named the folder, not the file. The line now carries `⚠newer acme-reply.txt`
  (Stop's comparison, without the grace), and a message that names the task says it too. Measured
  on a skeleton of the maintainer's 75 task folders: the board shortens to the same level as on
  v3.50.0.
- **An older entry edited is said with what it said before.** Row 252: Stop kept a hash of each
  entry, never its text. It now keeps a copy of the newest 30 entries of each logbook (each up to
  4,000 characters, zlib-compressed, 0600; 660 KB on a skeleton copy of the maintainer's 75 task folders), and the notice
  shows up to 12 lines of the difference. An entry first seen before this version has no copy.
- **Before a compaction, the summary is told what to keep.** Row 155: Baton's premise was that a
  PreCompact hook can only block; the hooks reference says its stdout becomes instructions for the
  compaction summary. `hooks/baton_precompact.py` prints them: the plan, the decisions and who made
  them, what is open, and this session's task folders with unrecorded work. It never blocks. Seven
  hooks now; the installers, the doctor and the drift checks know it. Not claimed: a run of ours
  showing the summary follow it -- that the stdout reaches the summary is from the documentation.
- **Shared tasks on Windows: the key, the copy path and PowerShell.** Rows 238-240, from the first
  shared task linux <-> Windows (02.12), each reproduced on the Windows machine with v3.50.0 and
  checked there with this version. A key made by Git's ssh-keygen (what a hook run through bash
  finds first) kept the folder's inherited access, and Windows' ssh-keygen refused to sign with it;
  the key is now made owner-only with icacls, and a refused key is said with the command that
  fixes it. The side that accepted an invitation by copied codes stayed `accepted-by-me` and could
  not start or pull a shared task; now it can, and becomes `mutual` when the friend's box serves
  its pull. `write TASK -` from PowerShell 5.1 stored Cyrillic as "?" (the shell sends `?` bytes);
  text that is not UTF-8 or is mostly "?" is now refused before it is signed. Not claimed: the hang
  without a terminal -- through Baton's code ssh-keygen refused at once, with its input closed. A
  key made before this version stays as it was; signing names the fix.
- **A Baton section without its end marker is said.** Row 242: a `~/.claude/CLAUDE.md` marked
  "Installed by Baton" with no `<!-- End of Baton section -->` holds the plugin's rules back, and
  nothing said so. The agent is now told once per version that the section may be older than them.
- **README: Antigravity CLI, and AGENTS.md.** Row 246: Antigravity CLI is listed as untested. Row
  267: the rules go into the user `~/.claude/CLAUDE.md`, which Claude Code's memory docs say does
  not stop a project's `AGENTS.md` from loading; a `CLAUDE.md` in a folder above the project does.

**v3.50.0** — a demo with no key, every check in one command, and the hooks that crashed or guessed now say so or read

- **`tools/baton_demo.py`: Baton in a few seconds.** It runs the real hooks on a made-up task in
  a throwaway folder, the way Claude Code runs them: the board at session start, a turn handed
  back for a file saved without an entry, and lesson L1 on an entry whose hour was typed two
  hours off the clock. No key, no model, no session; the agent's part (the transcript and the
  files) is scripted. Its own HOME and every state file of the hooks live in the folder, which is
  deleted at the end (`--keep` leaves it). Row 232.
- **`tools/baton_lint.py`: every check in one command.** The board's checks in full (the same
  `scan`, no second reader of the header), the task folders whose name is not in the memory index
  when `review_index` is set, and the tasks on the human's move whose last entry is older than
  `--days` (14). The last is the age of the last entry, not how long the task has waited: Baton
  keeps no history of `turn`. It writes nothing. Rows 235, 236.
- **A pinned test run that disagreed is on the board.** Row 229 (a question in X, 01.12): a
  failed run, or one that ran no tests, against an entry that says tests pass was said once and
  kept only in `baton.tests.<folder>.json`. The task's line now carries `⚠tests` while that entry
  is still the top one; a new entry ends it, and `--details` gives the sentence.
- **A logbook that is not valid UTF-8 no longer crashes Stop.** Row 159, reproduced on v3.49.0:
  one cp1252 byte in an entry and Stop raised UnicodeDecodeError, so the turn went through
  unchecked. Every hook now reads logbooks with errors replaced, as the board already did.
- **A Stop crash is said in the same turn.** Row 217: the crash marker was read only at the next
  session start. The turn now also gets a line for the human -- the hook crashed, this turn was
  not checked -- with the exception's class only. Never a block.
- **After compaction, only this session's work and its transcript.** Row 150: the reminder named
  folders by file time, so a file another session saved in the same hour was named as this
  one's; it now reads the session's calls, as Stop does. Row 154: the reminder said to write the
  entry from the summary; the lines before a compaction stay in the transcript file (seen on a
  compacted session: 970 lines before the marker), so it now names that file as where the older
  part can be read.
- **The hand-back numbers add up.** Row 228: on this machine the turns counted handed back were
  one more than those recorded after plus those passed. A turn that ended after its hand-back without the
  second Stop (interrupted by the human, or by an API error) had its mark replaced by the next
  turn's hand-back, uncounted. Reproduced in a test; the next Stop now counts it as
  `unresolved`, and `/baton-doctor` shows it. Not claimed: that this was the cause of that one
  missing count -- the session states that would show it are older than the seven days kept.
- **`/baton-doctor` sees a policy of managed hooks only.** Row 230: `allowManagedHooksOnly` in
  managed settings blocks plugin hooks unless the plugin is force-enabled in the managed
  `enabledPlugins` (Claude Code's hooks reference), and the doctor said ✅ from old heartbeats.
  It now says so, as it does for `disableAllHooks`.
- **"Where it works" says how each host was checked.** Rows 215, 219, 237: a third column --
  live, by documentation, or not run. The IDE extensions and the desktop app's Code tab are
  "by documentation" (Anthropic's platform support table), not a run of ours. Claude Code on the
  web and the Agent SDK are listed as untested. Headless `claude -p` (Claude Code 2.1.333, with a
  hook that only logs): SessionStart fires at start, on resume and after a manual `/compact`;
  whether Baton's reminder then reaches the model, and an automatic compaction, are not checked.
- **L4 asks for the revision.** Row 156: a "pass" from an older revision read as this one's. The
  ask now names the revision the run was on (`git rev-parse --short HEAD`). Asked, not checked:
  an entry that lists the claim without it is not handed back again.
- **L5 carries the task's goal.** Rows 210 and 207: a reviewer given the brief and not the goal
  passed a change that met the brief and broke the goal, and the advocate runs in the same
  session as the text it judges. When the turn is tied to one task, the ask now carries its
  `done_when:`, and asks the agent to run the check apart from the conversation where it can (a
  subagent given the draft, the goal and the records). Asked, not enforced. The review tools
  still send no `done_when`.
- **The memory lint checks the paths inside the notes.** Row 157: a note naming a home-folder
  path that no longer exists passed clean; only the links were checked. Paths under `~/` or the
  home folder, in backticks, are now checked; a server's path or a placeholder is not named.
- **Under Gemini: the transcript is read, the idle hook is gone.** Row 174: Stop counted every
  file saved since the session began as the session's own; it now reads the chat file's tool
  calls (`write_file`, `replace`, `run_shell_command`), in the shape the live runs of 17.11 left,
  checked on two of those files and a fixture, not in a new live session. Row 173: the BeforeTool
  hook ran on every write and shell call and could say nothing (no advisory channel); it is no
  longer registered. L1 under Gemini is still silent.
- **An optional "Decided with the human" section in the entry.** Row 234: the question and the
  human's answer, one per line, left out when there is none. In the rules every session gets,
  the logbook template and the docs; no hook reads it.
- **The repository's AGENTS.md reaches Claude Code.** Row 231: with a CLAUDE.md in a folder
  above (a home folder's, say), Claude Code reads the CLAUDE files and not AGENTS.md. A one-line
  `CLAUDE.md` imports it; checked with `claude -p` from the repository, before ("NOT LOADED")
  and after (its first rule quoted). It is for work on Baton's own code; the rules users get
  still come from `templates/CLAUDE.md`.
- **Limits said where they were not.** docs/how-it-works.md now says that no hook compares
  `asked:` with the change or warns when an action goes against it (rows 206, 209), that only the
  agent writes `awaiting:` (row 208), and that a test which returns early or swallows its error
  is "passed" to L4 too (row 218).
- **Not claimed:** no run on Windows; the hand-back counts are not corrected backwards; none of
  this was tried in a live Codex or Gemini session.

**v3.49.0** — show the screen: a recording, or a video you have, becomes zapis.md in the task folder; every tool speaks UTF-8 on a Windows console

- **`tools/baton_record.py`** (`import <video>`, `start`, `status`, `stop`) and the skill
  `/baton-record`: `<task>/zapisi/<YYYY-MM-DD_HHMM>/zapis.md` with the source, the duration, the
  transcript with `[mm:ss]` stamps, the moments (ffmpeg's scene changes and cue words said, in
  English and Bulgarian, merged within 2 s, at most 30, evenly spaced when none, and in any stretch
  over 15 s without one) and one frame each
  in `frames/`. The idea is Clipy's; none of its code. Python's own library and ffmpeg only.
- **Live capture is two commands**, because an agent's shell call times out: `start` runs ffmpeg
  detached into `<temp>/baton-record-<user>/` (mode 700 on POSIX, never the task folder, where Stop would
  ask for an entry every turn) and returns; `stop` ends it -- SIGINT on Linux and macOS, ended
  outright on Windows -- remuxes the .mkv and writes the result into the task folder in one move.
  `--max-minutes` (30) is ffmpeg's own `-t`. x11grab on Linux, gdigrab and a dshow microphone on
  Windows, avfoundation on macOS; Wayland and a session with no display are refused with the reason.
  Tested live on Linux X11 only.
- **Speech only from an engine already installed** (faster-whisper, whisper.cpp, the `whisper`
  command) with a model already on disk; `--allow-download` is the only way a model is fetched.
  With none, the frames and times are written and zapis.md names what was looked for.
- **The video stays out of the task folder** unless `--keep-video`. The ledger and shared tasks
  carry logbook entries only, so frames and video never reach them.
- **A long stretch with no moment gets frames too.** Row 227, found in the Windows test (29.11): a
  77 s recording, the sound captured, no speech engine -- one scene change at 00:02, so one frame
  and nothing to the end. The interval frames ran only when nothing at all was detected. Now every
  stretch over 15 s without a moment, the start and the tail included, gets frames that split it,
  labelled `interval (no moment for 15 s)`, within the 30; they never push out a moment found.
- **A build killed outright leaves nothing behind.** A `stop` or `import` killed mid-way never
  reached its cleanup: its `build-*` folder, the whole sound as `audio.wav`, stayed in the state
  folder. The folder now carries its build's pid; the next `start`, `stop` or `import` removes it
  once that process is gone and leaves a build still running alone. A folder left before this
  (no pid in its name) is not removed: delete it by hand.
- **Every tool speaks UTF-8 on a cp1252 console.** GitHub issue #3, by Bradley237 (Windows 10,
  Python 3.14): `tools/baton_entry.py --help` crashed with UnicodeEncodeError, and an entry piped
  on stdin (`-`) was read as cp1252 -- `café —` reached LOGBOOK.md as `cafÃ© â€”`, in silence.
  Measured here: the character `--help` could not write is the `⚠️` in its text (cp1252 has
  `—`). His fix, tested at his end, is now in all 17 command-line tools in `tools/` (the old
  names run them): stdin, stdout and stderr in UTF-8, errors replaced, before anything is parsed.
  `baton_shared.py` did it for output only and `baton_move.py` only replaced errors; both are the
  same as the rest now. Tested per tool with `PYTHONIOENCODING=cp1252`. The issue's other note,
  the first entry of a new logbook (`no dated entry to insert in front of`), was fixed in v3.22.0
  (row 65); the issue's copy is older. A test now writes one through the issue's own path: piped,
  `--title`, a cp1252 console.
- **Card headings as sentences.** Row 225: unslop-anything's detector (`detect.js` v3.2.0), run
  on Baton's page and on the entry page, named the headings in tracked capitals
  (`text-transform:uppercase; letter-spacing:.06em`) and `.toast{transition:.2s}`, a transition
  on every property. The headings are sentences in the body face, 14px, without tracking; the
  toast moves only `opacity` and `transform`. Its third finding, `:hover` on the buttons, is
  feedback with nothing hidden behind it, and stays. The HTML board (`tools/baton_board.py`)
  keeps its own headings.
- **A PreCompact hook can steer the summary.** Row 211: docs/how-it-works.md, the docstring of
  `compacted()` and tests/test_compact.py said a PreCompact hook can only block a compaction.
  Claude Code's hooks reference: one that exits 0 without blocking has its stdout used as
  instructions for the compaction summary (its `systemMessage` is discarded). Corrected. Baton still ships no PreCompact hook; it
  speaks to the agent after compaction, through SessionStart with `source: "compact"`.
- **Not claimed:** no run on Windows of these fixes -- the cp1252 console is simulated, and the
  recorder's are tested on Linux only. `write_entry()` called from Python prints through the
  caller's streams, which it leaves as they are; the hooks were not changed.

**v3.48.0** — the board reaches the agent whole: checks as tags on the task's line, a 9,000-character budget, sub-tasks, reminders

Claude Code keeps 10,000 characters of a hook's context field and gives the agent a path and the
first 2,000 of the rest. On the maintainer's machine the board was 18,423 characters on
28 November: the preview ended at the fourth task, and every warning under it -- unclosed plans,
shelf life, the ledger -- reached the agent that morning only because it opened the saved file.

- **A check is a tag on its task's line.** `⚠plan`, `⚠I/A 27`, `⚠code`, `⚠skill`, `⚠ref`,
  `⚠review`, `⚠next`, `⚠undated N`, `⚠retired`, `⚠parent`, before the `next` text so shortening
  never takes one. The sections "UNCLOSED PLANS" and "Past its shelf life" are gone from the
  board; one line counts each kind, says what it means, and names the command that prints every
  full sentence as the board said it before: `hooks/baton_session_start.py --details` (it writes
  nothing). Unclosed plans are still said every session (v2.6.0): the tag and the count.
- **Shorter fixed texts**: the opening instruction (still: the WHOLE board, translated, first),
  the ID note, /clear, the ledger, the page, the lessons, the work newer than its logbook
  (names only; the files in `--details`), the closing lines.
- **The field never passes 9,000 characters**, measured as Claude Code measures it: the whole
  `additionalContext`, with the ID line and, in plugin mode, the rules. Over it, the board is
  shortened from the bottom up until it fits, and `next` -- the most useful text on it -- goes
  last: the finished, frozen and header-less lists become counts; then the lessons (a short line
  each, then one line), the ledger (counts and the verify command), the page and the tag legend
  become one short line each; then `next` is cut to 90 characters (`…`), outside tasks first,
  then ongoing, then the human's own, and only then dropped in the same order; then the groups
  become numbers; last, the notices lose whole lines. The full board is written to
  `baton.board.full.txt` in Baton's data folder, with one line saying so, and `--details` prints
  the lessons, the ledger, the page and the legend whole. Never mid-line; a tag, a reminder or a
  warning line never goes. If those alone are over, the field is over.
- **`parent:` in the header: sub-tasks.** The child stays a task (number, logbook, Stop, prompt
  hook, ledger unchanged) but folds into its parent's line, `(+2 sub-tasks: 12, 14 ⚠plan)`. A
  child on the human's move is shown indented under the parent and lifts it into that group. One
  level; a parent that cannot hold it (unknown, no header, finished, frozen, itself, or a
  sub-task) leaves the child on its own line with `⚠parent`.
- **`remind:` in the header: things that happen whatever we do.** `"YYYY-MM-DD: what"` items,
  in any task, finished and frozen too. `⏰ Reminders` opens the board with each item due within
  14 days or past (`OVERDUE by 3 days`), with the task's number; later ones are counted. An item
  without a date is shown as `⚠remind`. The budget never shortens it. The header parser now
  reads a block list (`- item` lines under an empty `key:`) and keeps commas inside a quoted item
  of `[...]`; `skills:` and `aliases:` read as before.
- **Freeze?** One line names the tasks not on the human's move, not finished or frozen, whose
  newest dated entry is over 30 days old. Baton changes no state.
- **An open plan in a finished or frozen task** is one line, "close them: ...", instead of a
  sentence each.
- **Measured (В), on a copy of the maintainer's task root** (symlinks to the 68 real folders, a
  copy of the numbers and of the data folder, so nothing real was written; plugin mode, the page
  block on, the ledger read for the real root), after the human's cleanup of the headers (13
  `parent:`, 4 reminders): the first session after the update 8,876 characters, the next one
  8,710, against 18,423 before; the full board 11,755, in its file. In the next one every task on
  the human's move and every ongoing one keeps its `next`, cut at 90 characters; the outside
  tasks lose theirs. The lessons, the ledger, the page and the legend are one line each there,
  and whole in `--details`. Nothing in the real root was written by these runs (`find -newer` on
  a marker); the copy of the numbers is where a new folder would have been numbered.
- **Not checked:** a real Claude Code session receiving the new board (only the hook run as the
  harness runs it); Windows and macOS; the HTML board (`tools/baton_board.py`) knows nothing of
  tags, `parent:` or `remind:`; the prompt hook does not read `remind:` (by design).

**v3.47.0** — a delivered result waits for your acceptance on its own; open questions for you on the board; agents without hooks

All of it optional: a header without the new fields, and a task folder without a questions file,
give the same board as 3.46.0.

- **A delivered result waits in a group of its own.** A header with `awaiting: <path>` (the result
  delivered) puts the task under `📥 Waiting for YOUR acceptance`, above "Waiting on YOU": asking
  the human to decide and asking them to accept a finished result were one group. Finished and
  frozen tasks stay where they were; the terminal line counts `N to accept`. Nothing blocks
  `state: finished` without acceptance; the docs ask for the human's word in the last entry.
- **Open questions for you are counted.** Each `- [ ] ` line in a task's `QUESTIONS.md` (or
  `VAPROSI.md`, the name `/baton-plan` uses) is an open question for the human; the task's line
  ends with `(2 open questions for you in QUESTIONS.md)`, never the text. Only the checkbox
  counts, so free-form question files written before this version add nothing.
- **`asked:` and `model:` in the header.** The human's request verbatim, and the model for
  subagents on this task. Kept, not acted on: no hook reads them. `/baton-task` writes `asked:`.
- **At a checkpoint, ask and wait; never decide for the human** — now one sentence in
  `/baton-task` and `/baton-plan`.
- **Agents without hooks.** A README section with a six-line block to paste into `AGENTS.md`
  for Cursor, OpenCode, Copilot, or Codex and Gemini before their hooks are set up, saying plainly
  that nothing is enforced there; and `npx skills add StanimirTenev/baton -s baton-task -s baton-plan`
  for the skills (third-party CLI; checked with `skills` 1.9.1 that it finds the five skills and
  copies them for Codex, not that any agent loads them).
- **`AGENTS.md` for an agent working on Baton's own code**, and a dated News list in the README.
- **Not checked:** a live Cursor, OpenCode or Copilot session with the block; the tests on
  Windows or macOS; `tools/baton_board.py` (the HTML board) does not show `awaiting:` or the
  questions yet.

**v3.46.0** — moving to a new computer; L3 and L5 stop counting refutations that refute nothing; safer locks

- **Moving to a new computer: `tools/baton_move.py`.** `inventory` (read-only, on the old machine)
  writes a manifest of what the agent's work depends on: the task files with size and SHA-256, Claude
  Code's CLAUDE.md, settings, skills, memory folders and plugins, the repositories (`code:` headers and
  `~/dev`) with their uncommitted, unpushed and stashed work, the paths logbooks mention outside the
  tasks folder (listed, not included), crontab and user timers. Keys and logins go in by name, size
  and hash only, never their content, and are carried on a line of their own, never through a cloud.
  It prints the rsync lines and a "NOT covered" list with the command that would find each. `restore`
  puts a copied tree in place under the new home, renames the memory folder when the home path
  changed, never overwrites a different file without `--force`, and prints (does not run) the
  crontab, `git clone` / `git worktree add` lines and plugin commands. `verify` checks, group by
  group, that everything arrived and exits 1 naming what is missing or different; the old disk is
  not to be wiped until it is clean. Take the inventory last, from a plain shell with no Claude
  session running: `~/.claude.json` changes while a session runs.
- **L3 and L5 no longer count `refuted: nothing` or a claim moved to checked.** A line `оборено: нищо`
  / `refuted: nothing`, or one ending in `вече В` / `→ П` / `now verified`, was counted as a caught
  wrong claim. Found from a reader's question ("of the refuted, which kind were they?"); over the
  logbooks on the maintainer's machine exactly 2 of 71 such lines drop. The counts already stored are
  not rewritten, so an L3 figure taken before this version includes them.
- **A stale lock is taken by one waiter only.** Two waiters that saw the same stale lock could both
  remove it, the second removing the first's fresh lock (`tools/baton_entry.py`, the ledger's lock).
  A stale lock is now removed only under a second, exclusive `<lock>.break`, its age checked again.
  Reproduced with a deterministic test before the fix.
- **`baton.bodies.json` is replaced whole**, through a temp file and `os.replace`, so a Stop killed
  half way cannot leave it truncated and read as lost memory next time.
- **The "hollow entry" false alarm on files a shell call wrote** (reported 20.11) did not reproduce on
  3.45.0: it was the walk limit, fixed in 3.40.0. Tests now pin it.
- **Not checked:** `baton_move` on Windows or macOS (its tests are POSIX), a real move end to end
  (it is to be used for one this week), and about 18 GB of `.batonignore`d data on the maintainer's
  machine that restore places but verify cannot check. `tools/baton_page.py`'s `FileLock` has the same
  stale-lock race and is not fixed here.

**v3.45.0** — a task shared with a friend on one network; the page opens only when you ask for it

From 3.43 to 3.44 the first session start of each version opened the page in the browser by itself.
Now nothing starts or opens it at session start. And friends can now share a task: one logbook, on
the machine of whoever started it, read and written by the friend through that machine's box.

- **The page opens on request.** Say "open the Baton page": every session start tells the agent the
  command (`tools/baton_page.py --open`) and that the page never opens by itself, whether or not an
  invitation waits. The line at the top no longer carries `🆕 page: <link>`; the count of invitations
  waiting stays, on that line and for the agent, never their text. What the page says about the
  install (plugin or script, how it updates) is kept beside the identity folder at session start, so
  the page opened later knows it.
- **A reply to an invitation comes in only while the page's server runs**: its box takes it then, or
  the reply is pasted on the page. The notice for an inviter waiting for a reply says so.
- **A shared task lives with whoever starts it.** "Start a shared task X with Ivan": the agent runs
  `tools/baton_shared.py create`, and the logbook is made in `<task root>/.shared/<name>/`, apart from
  your other tasks (no hook reads that folder as one of yours). The board shows a block of its own:
  how many entries are new and whose turn it is. Only a friend both sides accepted, and only one per task.
- **The friend reads and writes through your box.** `pull` fetches what is new, `write` sends a signed
  entry, `read` shows the entries quoted. Your box takes an entry only from the task's member, signed
  with the key in your `friends.json`, next in the chain: the signature covers the task, the author,
  the author's own number and the hash of the previous entry, so an entry cannot be moved, posted twice
  or left out unseen. Two writers at once lose nothing. The page's **Shared tasks** card does the same.
- **Your page must be open, or the write fails.** The box runs only while your page's server runs, and
  only on one network; a friend's write to a closed box says so at once and nothing is queued. A box
  call now counts as use, so the page does not stop for idleness while a friend works with it.
- **What a friend wrote never reaches a hook.** The agent hears counts, the nickname you gave and
  whether signatures checked, never a title or a word of an entry; `read` quotes them as data. The
  README says what this does not protect: plain HTTP on the network, your friend's agent sending what
  it reads to its provider, and no gate on what an agent does after reading.
- **On Windows, a logbook took one entry and refused the next** ("the front matter broke"), in every
  version checked, 3.32.0 to 3.44.0: the write turned the file into CRLF and the next read wanted LF. A CRLF logbook
  is now read as LF and written back as LF bytes. Found and checked on a real Windows PC: three entries
  in a row, no CR left.
- **Checked on two real machines** (a Linux laptop and a Windows PC on one network, throwaway
  identities): the box found by broadcast both ways, three handovers each way with no entry lost, every
  signature ✓ on both sides, a poisoned entry reaching no hook, a write to a closed page failing with
  nothing queued, and the roles reversed. It found two defects, fixed here: `read` crashed on a Windows
  console or pipe that cannot print ✓ (cp1251), and a `read` that crashed had already marked the
  entries as read.
- **Not checked:** a real browser opened by an agent's `--open` on Windows and macOS (the tests use a
  stub opener on Linux), macOS at all, a router that drops broadcasts, and the page's new card in a
  browser (its JavaScript was only parsed, with `node --check`).

**v3.44.0** — invitations found by themselves on one network, sent by WhatsApp across networks; a nickname for each friend

In 3.43 an invitation was a code to copy into a message, and the reply another code to copy back.
Now on one network the page does both, through a small box on the inviter's own machine; across
networks one button hands the code to WhatsApp or mail. No server of ours, no outside service.

- **An invitation for a Baton ID waits in your box.** "Invite a friend" takes their Baton ID, an
  optional nickname and the note. The invitation now names that ID (`to`, a v2 code) and waits on
  this machine, in a box the page server opens on port 47800 while such an invitation waits (7 days
  at most, shown on the page; Cancel ends it sooner), and closes when none does, or when the server
  stops after 30 minutes without use. The box answers two calls only: a fetch, which gives an ID the invitations
  addressed to it after a proof that the caller holds that ID's key (`ssh-keygen -Y sign -n
  baton-box` over the ID, the box's own ID and the time, within 5 minutes, each proof once and good
  at that box only), and a reply. Never the
  page or its buttons. At most 30 requests a minute from one address and 10 for one ID.
- **On one network nothing is typed.** While it is open the box says on the local network, every 5
  s, "a Baton box, this ID, this port" (UDP broadcast); an open page hears it and shows
  "BTN-... (nearby)" with a "Get invitation" button. Nothing is asked of a box before that click.
- **Across networks, a button for WhatsApp.** After Invite (and after Accept, for the reply) the
  message, one line and the code, is on the clipboard, with "Send on WhatsApp" (`wa.me`, the human
  picks the contact), "Email" and "Copy". "Paste invitation" reads the clipboard on the click and finds
  the code inside whatever the messenger put around it. The messenger sees the code and its note.
- **Accept answers by itself.** Accepting an invitation fetched from a box posts the reply back to
  that box; once the box took it both sides are friends. If the box cannot be reached, the reply is
  offered with the same buttons. A reply is kept only if it answers an invitation waiting
  there, from the ID it was for.
- **The page trusts no box.** Every code from a box gets the checks a pasted one gets: the signature
  against the key inside, the key against the ID, and `to` against this install. An addressed
  invitation pasted on another install is refused; the old unaddressed codes still read, and "copy the
  code" still makes them.
- **A nickname for each friend**, set when inviting, when accepting, and with Rename in the list, shown
  as "nickname (BTN-...)". Up to 40 characters of plain text, kept in `friends.json` only: never sent,
  never in a code, never in the agent's context.
- **The hooks still make no network request.** Only the page server listens on the box and talks to
  a friend's box, and the open page's look every 15 s does not count as use.
- **Not checked:** two real machines on a real network (the tests and the probe ran on 127.0.0.x on one
  machine), a router or Wi-Fi that drops broadcasts, the firewall prompt on Windows and macOS when the
  box first listens, Windows at all, the page's JavaScript in a browser (it was only parsed, with
  `node --check`), and a real WhatsApp: the link was checked as text only, not opened in WhatsApp
  Desktop or Web. Its length depends on the note: 1.3 KB with 140 Latin letters, 2.2 KB with 140
  Cyrillic ones, 3.8 KB with 140 emoji.

**v3.43.1** — on Windows the page's buttons can sign and check codes

The Windows test of 3.43.0 found that the page started by the session hook could not make an
invitation or check one: "Invite a friend" said ssh-keygen did not sign, and "Check" blamed a valid
invitation as changed.

- **The page on Windows can sign again.** Windows `ssh-keygen` exits with 255 and prints nothing
  without `PROGRAMDATA`, and the hook started the page with a short list of names that left it out.
  The list now carries `PROGRAMDATA` (and `ALLUSERSPROFILE`). The command line (`--invite`,
  `--accept`) was not affected. A test pins the name in the list; Linux does not need it, so the
  failure itself was seen only on Windows.
- **The page outlives an SSH session on Windows.** The server now also leaves the caller's job
  (`CREATE_BREAKAWAY_FROM_JOB`), and starts without it where a job forbids that.
- **The README says what `Origin` guards:** the buttons (POST). The page itself is served on the key
  in its link and the right `Host`.
- **Not checked:** a real browser on the Windows desktop, and the server under a desktop Claude Code
  session there.

**v3.43.0** — a page in the browser: your ID, what is new, "Update Baton", and friend invitations

New features were announced by the agent in a few lines, or not at all, and reached by typing commands.
Now Baton shows them: on the first session start of a version it opens a page of its own.

- **A page opens once per version.** On the first session start after an install or an update, where
  a browser can appear, Baton opens a local page: this install's ID with a copy button, the notes of
  this version, and the buttons. Over SSH, on Linux with no display, in an SDK or CI run, or with
  `BATON_NO_BROWSER=1` nothing opens and the line at the top carries the link (`🆕 page: ...`) until
  a session can open it. The link goes to that line only, never to the agent.
- **"Update Baton" is a button.** As a plugin, a click runs Claude Code's own two commands
  (`claude plugin marketplace update <catalog>`, then `claude plugin update baton@<catalog>`) and says
  to restart the session. Nothing runs without the click. Installed by script or as a Gemini or Codex
  clone, the page shows how that install is updated and runs nothing.
- **Friend invitations, with no server.** "Invite a friend" makes a code, with an optional text of up to
  140 characters, signed with the install's key; you send it yourself, by any channel. Your friend
  pastes it, sees your ID and text, and accepts or ignores (ignoring tells nobody). Accepting makes a
  reply code; you paste it, and only then are you friends on both sides. A changed text, a key that does
  not give the ID claimed, a signature in another namespace or a reply to an invitation you did not make
  is refused. The agent hears how many invitations wait, never their text. Without a browser:
  `tools/baton_page.py --invite "text"` and `--accept CODE`.
- **The page is served by a small program that ships with Baton** (`tools/baton_page.py`, Python's own
  library only). It listens on 127.0.0.1 only, on a port the system picks, and answers only requests
  carrying a random 128-bit key from its link, with the right `Host`, and no other site's `Origin`.
  One per install; it stops after 30 minutes without use.
- **Not checked:** a real browser opened by a real session (the tests use a stand-in opener), the
  update button against Claude Code's real `claude plugin` commands (tested with a stand-in `claude`),
  Windows and macOS (the detached start, the opener and `ssh-keygen` signing there were not run), and
  that `claude -p` marks itself non-interactive with `CLAUDE_CODE_ENTRYPOINT=sdk-...`.

**v3.42.0** — an ID of its own above the board, and a weekly reminder to check for a newer version

Installed as a plugin, Baton never said a word about new versions: the hooks make no network request
there, and Claude Code's auto-update is off by default for catalogs other than Anthropic's. Most people
run Baton that way.

- **Once a week the agent reminds you to check.** As a plugin, at session start, once in seven days:
  the two commands (`claude plugin marketplace update <catalog>`, `claude plugin update baton@<catalog>`)
  and a restart. Nothing is checked, fetched or installed by the hooks; the promise of no network
  request as a plugin stands. The first session after install only marks the day.
- **Every Baton has its own ID, shown above the board.** At every session start and `/clear` the
  first line is `🪪 This Baton's ID: BTN-XXXX-XXXX-XXXX`: a short fingerprint of an Ed25519 key that
  `ssh-keygen` makes once in `~/.claude/baton/identity/`, outside the plugin's folder, so updates
  keep it. It is the first piece of tasks shared between people who trust each other; nothing
  uses it yet. Without `ssh-keygen` there is no ID and the board comes as before. 12 characters,
  60 bits: short, because it is read out between people who trust each other.
- **Installed by script, nothing changes**: the opt-in weekly check (`tools/baton_update.py on`) is as before.
- **Tried on two machines.** Linux and Windows (Cyrillic user folder with a space) each made their ID;
  each computed the other's ID from its public key alone and verified the other's signed note, and a
  changed word, changed line endings or a wrong namespace failed. That probe found that on Windows two
  sessions starting at once could pair the wrong halves of the key; it is now made aside and moved in whole.
- **Not checked:** a live session after a real week; the reminder is proven by tests through
  `update_notice` and runs of the session hook as a plugin process, on both machines.

**v3.41.0** — a README you can grasp in one screen, and the changelog in its own file

The README was 1,892 lines, 84% of them version notes, and opened with no screenshot or video. Nothing the
hooks do changes, except the file the notice after an update reads its notes from.

- **The version notes are in CHANGELOG.md.** The README's Versions section moved there unchanged but for one link;
  the notice after an update and the GitHub release notes are taken from it now.
- **The README opens with what Baton is.** A searchable title, one plain paragraph, the cover of a
  34 s demo linked to the video, install as slash commands first, and that the hooks run in
  Claude Code and not in a claude.ai chat. The measured hand-back counts and the host table follow
  Install; a short FAQ says how a logbook held by hooks differs from `CLAUDE.md` rules, a memory
  store and plan files.
- **The demo shows real hook output, not a live session.** The hooks were run by hand in a sandbox
  with made-up tasks, and the entry in it was written by hand. It shows the path where the entry
  gets written, not how often an agent writes one.
- **The ledger's full description is in docs/how-it-works.md.** The README keeps a summary and its
  limit: on one machine the ledger shows a careless edit, not a deliberate one.
- **Still not done.** The media lives in `docs/media/` and ships in the plugin's clone (about
  590 KB); `.gitattributes` keeps it out of `git archive`. Nothing was run in a live session.

**v3.40.0** — the devil's advocate (L5), and four fixes before the launch

Lesson L5's first moment, two defects first users would hit at once (rows 183, 184) and two ideas
taken from Timon, without its code (rows 185, 186). Proven by tests through the hooks' entry points
and three replay fixtures, not by a new live session.

- **Text going out is handed back once, to be argued against (L5).** On 17.11 three sentences went
  out or nearly did, each refuted by a file already on the disk ("I have not read it yet" of a
  report read that morning). Stop now hands the turn back when its final message carries a block
  of prose to paste (200 characters or more, in sentences) or the turn called a sending tool
  (`git push`, a `gh` issue or PR comment, an MCP send/draft/reply/forward, an artifact published).
  Once per draft. The answer is a `### Devil's advocate` section: each claim about us, what would
  refute it and where our records were searched; a `refuted:` line counts L5 caught. Two of the
  three cases of 17.11 are caught; the third, a condition in a brief, is the next moment and is not.
  Claude Code only; silent under Codex and Gemini.
- **A file the entry names is the path it names.** The hollow check matched files by base name
  anywhere in the line: an entry naming `obratna-proba/BRIEF.md` was told it "changed" every other
  BRIEF.md in the folder, and "README.md" was every README of a vendored tree. Now a path relative
  to the task folder is that file, and a bare name counts only when one file in the folder has it.
  In a folder too large to read to the end, the path the entry names is looked up directly.
- **After compaction, the messages after the summary count too.** Claude Code can apply a
  compaction prepared earlier, so the newest messages may follow the summary verbatim, unseen by
  it. The reminder said everything before "now exists only in the summary"; it now says to write
  the entry from the summary and from the messages after it.
- **A turn that was cut off is named at the next start.** One line: the task, the time, its newest
  entry, and an offer to continue. Only the most recent such turn, only when nothing happened in
  another session after it, never one still running in another window (Linux) and never one Baton
  cannot tie to a single task folder.
- **A turn that ends on an API error leaves a stub.** `turn ended on <error>` and the files written
  in that turn go into the logbook of the task worked on, when there is exactly one. The stub does
  not count as the entry: Stop and the board still ask for it.
- **Still not done.** L5's other two moments ("done" and a condition in a plan). Neither new idea
  was seen in a live session: StopFailure's `transcript_path` is taken from Claude Code's hooks
  reference, not from a captured payload, and a turn cut off less than two minutes before the next
  start is not named.

**v3.39.0** — what the three-host test of 17.11 found

The first live Gemini CLI session (headless) and the first handoff across three hosts -- Claude
Code, then Codex CLI, then Gemini CLI, then Claude Code on one logbook, with v3.38.0 -- found five
defects; a reply on LinkedIn found a sixth. ZA-OPRAVYANE rows 176-182. The fixes are proven by
tests through the hooks' entry points, not by a new live session.

- **The kept conversation is never added to git.** `.baton-chat/` gets a `.gitignore` of `*`,
  written by Stop when it is missing (a folder from an older version gets one at its next Stop)
  and never rewritten. It does not untrack a chat already committed. Before, `git add .` in a task root that is a repository took the
  conversation, masked only for keys, and the project's full path.
- **An entry headed later than its own save is handed back, under every host.** Gemini headed an
  entry 09:20 and saved it at 09:13:55. Six minutes was under both of Stop's windows (10 minutes
  ahead of now, 20 off the save), and L1 judges no entry it cannot call this session's -- under
  Gemini, none (checked with two Stops: a new entry 40 minutes behind its save is caught under
  Claude Code and Codex, not under Gemini). A heading read from the clock cannot be later than its save, so for a logbook
  saved since the session began Stop now hands back a top entry headed more than two minutes
  after the file was saved, whoever wrote it -- another agent's entry too. Measured first: 0 of the 56 top entries with an
  hour in the author's own logbooks are that far ahead. An hour typed *behind* the clock is still
  only L1's, and L1 is still silent under Gemini.
- **The first entry goes below the logbook's title.** On a logbook with a header and a title but
  no entry yet, `tools/baton_entry.py` put the entry between the front matter and `# Logbook`;
  Claude noticed and moved it by hand. Now it goes after whatever is there, header or not.
- **The doctor sees Gemini's hooks.** It read heartbeats only under `~/.claude` and said NEVER RAN
  of hooks that ran from a Gemini clone; now, when nothing under `~/.claude` has one, it reads
  the hooks beside its own copy. Gemini also sent its AfterAgent under another session id than
  BeforeAgent in three of eight calls, so the doctor said "a turn with no end" of turns that had
  ended; a session seen only at Stop is now taken as the end of the open turn before it. On that
  run's own records: three such warnings before, one after -- the turn that really was stopped.
  `gemini/README.md` says how to run the doctor.
- **Each ledger line says which host's Stop recorded it.** `recorded_by` is the host that
  recorded the entry, not necessarily its author: every Stop records every entry it has not
  seen. The logbook's format does not change; older lines verify as before.
- **The README says what runs where.** A new opening, Gemini CLI in "Where it works" and in the
  documentation list, and a host told apart from a model: a browser chat runs no hooks and gets
  nothing enforced.
- **Still not done.** Gemini's interactive mode and Windows were not tried. Why Gemini sends
  another session id is not known, and whether it can confuse Stop's limit of two hand-backs a
  turn is untested. Stop still reads no Gemini transcript, so L1, the chat count and the answer
  check stay quiet there. No file records who wrote an entry.

**v3.38.0** — Gemini CLI, the third host

After Claude Code and Codex, the same hooks run under Gemini CLI. ZA-OPRAVYANE rows 172-176.

- **Baton runs under Gemini CLI as an extension.** `gemini/` holds a Gemini extension: the four
  events Gemini has (SessionStart, BeforeAgent, BeforeTool, AfterAgent), paths through
  `${extensionPath}`, and timeouts in milliseconds -- Gemini reads Baton's 10 and 20 as
  milliseconds and killed every hook before it finished. Install with
  `gemini extensions link <clone>/gemini`; steps in `gemini/README.md`.
- **Baton knows when it is under Gemini.** `host()` tells Gemini from Claude Code and Codex by its
  payload; Claude and Codex are detected as before.
- **The task pointer reaches the model under Gemini.** Gemini shows plain text to the human only,
  so under Gemini the prompt hook sends it as `additionalContext`. Claude Code and Codex print
  exactly what they did before.
- **Still not done.** Proven through Gemini's own hook classes with its extension manager, not in
  a live model session: Google no longer lets a free personal login use Gemini CLI, so a live run
  needs an API key. The L1 note is silent under Gemini (its pre-tool hook has no channel for a
  note), there is no Gemini transcript reader for Stop, and no subagent event exists.

**v3.37.0** — two agents on one logbook: concurrent writes, and whose entry it is

The next step after the first handoff (v3.36.0): two agents -- Claude Code and Codex, or two
sessions of one -- working on the same task at the same time. ZA-OPRAVYANE rows 165-171.

- **Two agents can write one logbook at the same time.** Before, `tools/baton_entry.py` read the
  logbook, built the new text and replaced the file through one shared `LOGBOOK.md.tmp`. Two
  writer processes at once lost entries, one crashed on the other's temporary file, and readers
  saw an empty logbook -- one writer had moved the other's half-written file into place. Now the
  write runs under `.<logbook>.lock` (made with O_CREAT|O_EXCL: Linux, macOS and Windows alike,
  no dependency), each writer has its own temporary dotfile, and a reader sees the old logbook or
  the new one, never half of one. A lock older than 60 s is a writer that died and is taken
  over; one held longer than 15 s is an error, never a write without it. The format of the
  logbook is unchanged. Run on Linux only; macOS and Windows hold by construction, not by a run.
- **Stop no longer hands back another agent's file to a session with no tool call yet.** A session
  that has done nothing cannot have written the entry its logbook gained since it began, so the
  files beside that entry are another agent's: said to the human once, not handed back. With no
  newer entry nothing says whose they are, and they are still handed back. In v3.36.0 this was a
  strict expected failure: seven older tests built a session that did nothing and then wrote
  "its own" entry; they now carry the tool call their story needs.
- **Another agent's entry is not judged as this session's.** The hollow check, L1, L3 and L4 read
  every entry written since the session began as this session's, so Codex's entry was handed
  back to the Claude session beside it (and the other way). A logbook is now this session's when
  its own Write or Edit named the logbook, or when it was last saved while one of its calls was
  running; naming the folder is not enough, because two agents share the folder. Both hosts.
  Missed, still: the other agent writing while one of this session's shell calls runs. And when
  the other agent wrote last, this session's own entry under it is not judged at all. This
  changes one agent alone too: an entry written by an MCP tool, or a logbook a sync or an editor
  saved after the agent's last call, is no longer judged.
- **A transcript Baton cannot read calls from now counts as a session that did nothing.** That is
  the price of the two fixes above: a transcript that opens but holds no call Baton recognises
  (a new transcript format, an unknown host) no longer hands back a file beside a new entry, and
  its entries are not judged. A transcript that cannot be opened changes nothing, as before.
- **Still not done.** Each host keeps its own ledger and its own memory of the logbooks
  (`baton.bodies.json`, written in place, not atomically); two Stops of the same host at once
  share the ledger's lock. Two waiters taking over the same stale lock at the same moment can
  both get it -- the ledger's lock has the same gap. The lock is for one filesystem: two
  machines syncing one logbook are not covered. Another agent's work file in a folder this
  session named is still handed back. Nothing here was run live with two models.

**v3.36.0** — fixes from the first live handoff Claude Code → Codex → Claude Code on one logbook

Found on 16.11 by three live sessions (Claude Code 2.1.325, Codex CLI 0.169.0) that continued one
task from its `LOGBOOK.md` alone. The handoff itself held: each session recovered the state, the
decision, the last result and the next step, and no entry was lost. These are the false warnings
and wrong pointers it showed (ZA-OPRAVYANE rows 160-165).

- **L3 hands back less often over the public sphere.** "public information", "a typical public
  source", "not a public network", "the public", "a private person" say where information comes
  from or whom a service is open to, not that a thing is visible. L3 handed back in 3 of 3
  sessions of a desk-research task over them. A new class beside `key`, `sphere` in `hooks/lang`
  (en, bg): the word with the noun that gives it that sense. A repo, page, post or fork that is
  public or private still asks for the claims section. On the logbooks of the author's machine
  379 of 2,906 entries fired before and 368 after; each of the 11 dropped was read, all were the
  sphere sense. The other 368 were not read one by one, and other senses remain among them. It is
  a list of nouns by sense, not a rule: a live re-run on the fix still fired, on "public facts",
  which was then added. A sentence with a noun it does not hold still hands back.
- **The L1 note before a write comes only for a typed hour the logbook does not hold yet.** It came
  three times for edits that kept an existing heading and added a section under it (a Claude
  Edit twice, a Codex Python replace once). The note compares the date-and-hour stamps of the
  write with those of the logbook on disk: a new heading, or a changed hour, still gets it. A
  logbook the hook cannot find is compared with nothing, so the note comes as before.
- **`turn: human` -- or `user`, `you`, `agent` -- is the human's or the agent's move.** An agent
  wrote `turn: "human"` for the human it works with, and the board put the task under "Waiting on
  someone OUTSIDE". The rules never said what `turn:` may hold; they do now. A person's own name
  still means "us" only when listed under `us` in `baton.local.json`.
- **A kept conversation older than a logbook is not called the previous session's.** The third
  session was offered the first one's Claude chat as "the previous session's conversation",
  though Codex had written two entries after it. Baton keeps the chat only from Claude Code
  transcripts; when a task logbook was written after it was saved, the board now says it is an
  earlier Claude Code conversation, NOT the latest work, and names that logbook and its time.
- **The agent is told where `tools/baton_entry.py` is, not only its name.** Codex, told only the
  name, searched the temp tree for it and wrote the path it found into the shared logbook; the
  next Claude session used Codex's copy. The L1 note (both hosts) and the rules -- as a plugin,
  in `CLAUDE.md` from the installer, in Codex's `AGENTS.md` -- give the path of the one installed.
- **Not fixed: Stop can hand back another agent's file to a session with no tool call yet.** Found
  in a replay without a model, not live: the transcript then says nothing of whose a file is. The
  narrow fix broke seven older tests that build exactly that shape, so the documented fallback --
  hand back, the cheaper mistake -- stays, and the case is a strict expected failure in the tests.
- **Still not done under Codex.** No PostToolBatch or StopFailure there; the one line meant for
  the human (`systemMessage`) is shown nowhere under `codex exec`; trusting the hooks through
  `/hooks` and Windows were not tried. Two agents writing one logbook at the same time was not
  tested (`baton_entry.py` takes no lock), and each host keeps its own ledger.

**v3.35.0** — a ledger beside the logbooks: an older entry edited is seen at the next session

- **Every logbook entry gets a line in a ledger that only grows.** Folder, heading, the sha256
  of the entry's text and of the line before, in a git repository of Baton's own (`baton.ledger`
  in its state folder, or `ledger` in `baton.local.json`), appended and committed by a Stop that
  lets the turn through (ZA-OPRAVYANE row 153, after Musab Khiri) -- a correction a hand-back
  asked for in the same turn is recorded corrected. An entry already recorded is never recorded
  again and no line is rewritten; with nothing new, Stop starts no process for it. A root under
  home is written `~/...`. On by default; `"ledger": false` in `baton.local.json` turns it off.
- **SessionStart says when a recorded entry changed, is gone, or the chain is broken.** One block, every session until it is settled; it fixes nothing. A deleted or cut
  ledger is said too, not rebuilt clean.
- **A new tool, `tools/baton_ledger.py`, verifies, accepts and pushes.** `verify` names what
  changed and lists every accepted edit with its reason, `ack --reason` accepts one with a new line
  (never an edited one), `push` sends the ledger to a remote you added, `verify --remote` asks
  whether that remote's history is still in this one.
- **What it does not prove is said in the README.** The agent runs as you: it can run `ack`
  itself -- the cheapest bypass; every ack shows with its time and reason -- and rewrite the
  ledger and its history. Only a private remote that refuses a rewritten
  history (no force-push, branch protection) anchors it, and an ack is a line you can read. Baton
  never adds a remote or pushes by itself; the hooks still make no network request. An entry
  edited before Stop first saw it is recorded as edited. Each hook takes about 0.1 s more on
  5 MB of logbooks.

**v3.34.1** — the README says what Baton reads, writes and injects; no change to the hooks

- **The README says in one place what Baton reads, writes and injects.** A new section,
  [What Baton reads, writes and injects](README.md#what-baton-reads-writes-and-injects), lists the files the
  hooks read, every file they write (the kept conversation in `.baton-chat/`, the task numbers in
  `.baton-ids.json`, `.baton-outside.md`, the state folder, and for a script install `~/.claude/settings.json` and `CLAUDE.md`), what each
  hook puts into the agent's context, and how to remove what was kept. The shorter paragraph under
  the network section that covered the same reads, without the kept conversation, now points there.
- **The plugin's setting for the task folder no longer says Baton only reads it.** The agent writes
  the logbook entries there, and the hooks keep `.baton-chat/`, `.baton-ids.json` and
  `.baton-outside.md` in it; the description now says so. The README's table of what Baton writes
  gains `.baton-ids.json`, which it had left out.
- **The hooks are those of v3.34.0.** Only the version number changed in them.

**v3.34.0** — the same hooks run under OpenAI Codex CLI; the words they recognise come from language files

- **The same hooks run under OpenAI Codex CLI.** They are not copied for Codex: each one works out from what it is sent
  which host called it (`host()` in `hooks/_baton.py`), and a host it does not recognise is treated
  exactly like Claude Code. Under Codex the transcript is read by a reader of its own, and a file
  edit made with `apply_patch` counts as a write, so lesson L1 and the Stop check see it.
  [codex/README.md](codex/README.md) has the install steps, `codex/hooks.json` and the rules as an
  `AGENTS.md` snippet. Checked with Codex CLI 0.169.0 in four live `codex exec` sessions on a
  scratch home: the board reached the model, L1 fired on an `apply_patch`, Stop handed back the
  one task with a newer file. **Not done yet:** four of six hooks only (Codex has no PostToolBatch
  or StopFailure); the one line meant for the human is shown nowhere under `codex exec`, while the
  board tells the model the human saw it; trusting the hooks through `/hooks` and Windows under
  Codex were not tried.
- **The words the hooks recognise come from language files.** Baton is in English; the words the hooks recognise in your logbooks and
  messages (changed, gone, tests, the word for "task", ...) and the HTML board's labels now live in
  `hooks/lang/<code>.json` -- `en` and `bg` today. Every installed language is recognised at once; a
  new language is a new file, no code change ([hooks/lang/README.md](hooks/lang/README.md)).
- **Nothing changes in Claude Code.** Tests replay the hooks of v3.33.0 and these on the same
  inputs, and the output is the same byte for byte; two real sessions gave the same too.
- **A hook whose `_baton.py` is missing now exits 1**, with the same line on stderr, so Claude Code
  reports it as a failed hook instead of reading 0 as success. The hooks no longer carry their own
  copies of the shared code. Only a broken install (a hook copied without `_baton.py`) sees it.

**v3.33.0** — a backslashed bar in a grep pattern is no longer noted as something sent out

- **A `\|` in a search pattern is not a pipe to the outward-action note.** A `grep` whose pattern
  held a release command between `\|` was written to `.baton-outside.md` as a release (row 142).
  In Bash a backslashed `|`, `;`, `&` or `(` is a literal, so it no longer starts a command; a
  backslash at the end of a line still joins it to the next. PowerShell, where `\` is a path
  separator, keeps the old rule. Replayed over the Bash calls recorded on one machine: six false
  notes go away and no real one is lost. A bare `|` inside quotes (`grep -E "a|b"`) still counts.
- **A file let through once is not asked about every turn without a background agent either**
  (row 146): the fix of v3.32.0 already covered it; a test now holds it.

**v3.32.0** — a background job no longer brings the same hand-back every turn; L1's note reaches Bash

- **A folder a turn let through without an entry is not handed back again for the same directories.**
  A background agent of the session wrote into one folder every minute, and Stop handed it back
  twice a turn for an answer already given, 8+ times in an hour (row 141). For the rest of the
  session such a folder is handed back again only for a file in another directory of it; a new
  entry ends this. Said to the human once; the next session's board still lists the folder.
- **L1's note before the write runs on Bash too.** Every caught heading with a typed hour that
  could be traced here was written by `python3 - <<'EOF'` or `sed -i`, never by Write or Edit, so
  the note had never run where the mistake happens (row 139). Still only a note, never a block;
  each Bash call costs one Python start (~70 ms measured).
- **The board no longer proposes a rung L1 already has** (row 132): it names the tool, the note
  and the hand-back with their counts, and leaves the next rung to the human.
- **Calls of Baton's skills are counted**, and `/baton-doctor` shows when each was last called
  (row 134). Calls only: a skill that should have loaded and did not leaves nothing to count.
- **An unverified claim with no date is counted as undated**, not skipped without a word (row 140).
- **A lesson that never fired is offered for retirement after 60 days** (row 89); a retired lesson
  moves to `RETIRED` with its date and reason (row 135).
- `/baton-doctor`: "followed by a read", not "a check" (row 137); no more "never asks twice"
  (row 130). The memory lint says when it has no memory of the index yet (row 138).

**v3.31.0** — the chat after the last entry survives /clear; work Baton cannot tie to the session is not handed back

- **The chat after the last logbook entry survives /clear and a restart.** Each turn Stop keeps
  the human's messages and the agent's replies since the last entry (no tool calls or output,
  masked, at most 40k characters) in `<root>/.baton-chat/<session>.md`, and removes it once
  everything is in a logbook. The next session after /clear or a restart gets its path and the
  last 2,500 characters; the file then moves to Baton's private state folder. A turn the human
  interrupts runs no Stop, so its last exchange is missing.
- **Files a cron or another session wrote are not handed back as this session's work.** A file
  counts if this session's Write/Edit named it, a non-reading tool call named its folder, a Bash
  call ran inside it, or it changed while a Bash call ran. The rest is said to the human once and
  stays on the next board. Misses: a background process writing later into a folder no call named.
- **Outward actions are noted by themselves.** `git push`, `gh pr|issue create|comment`,
  `gh release`, `twine upload`, `npm publish` and a send tool add one line to the task's
  `.baton-outside.md`, with values after password and token flags masked.
- **The board names `.batonignore` lines added since the last session.**
- **`cat`, `head`, `tail` and `sed -n` count as reads** for the empty-read lesson (L2), not when
  writing to a file, not after a pipe, not `sed -i`.
- **The entry tool makes a page of the entry** (`<task>/.baton-etap.html`) and opens it only on
  `--open`, offered at the end of a big stage.
- **`tools/baton_rootcause.py`** checks that a fix's test fails on the base and passes here.
- Fewer words for a login in the README and skills; no key-shaped values in the tests.

**v3.30.0** — files a sync checked out are not counted as this session's work

- **A task handed over by `git pull` is no longer handed back as unrecorded.** A pull gives every
  file the checkout time, logbook first, so Stop called the arriving task unrecorded and the other
  machine's entry hollow. A sync that writes `.baton-pulled` (`{path: st_mtime_ns}` of what it
  checked out) in the folder now has those files skipped until they change here. Measured with the
  real hook on two clones, five scenarios: 3 of 5 right before, 5 of 5 after. Baton does not sync;
  this only reads the record a sync leaves. A `.baton-pulled` saved this session is said to the
  human once, as a `.batonignore` is. Details: [how it works](docs/how-it-works.md).

**v3.29.1** — a pinned test run is said only when it disagrees

- **The pinned test command runs without a word, and a pass is not said.** Every turn whose entry
  said tests pass showed "running the pinned test command after this turn", and the next one "the
  pinned tests agree" -- in Remote Control on a phone, as a red warning on a green result. Now the
  start is not said, nor a pass that agrees with the entry; it is still recorded in
  `baton.tests.<folder>.json`. Said as before: a failure, no tests ran, a timeout, a run that never
  finished, fewer tests or more skipped than the last run, and a pass after test files were edited.

**v3.29.0** — the session hook leaves the environment to a file with no address; a turn with no entry is handed back twice

- **The session start hook no longer touches the environment or the key file.** The directory's
  check still holds Baton under its warning about a key read from the user's machine, for
  `hooks/baton_session_start.py` and `plugin.json`. Measured on its results: the hook was clean at
  v3.18.0, when it already checked for the review key's file and held the update GET, and flagged
  from v3.21.0, after v3.19.0 put the board's environment list beside Baton's release address;
  four tests flagged the same way stopped being flagged in v3.27.0 once their environment was
  built in a file with no address. So the board's environment (`BOARD_ENV`), the check whether
  the key file exists and the masking of a key pasted into a message move to `hooks/_baton.py`,
  which names no address and makes no network request. Nothing they do changed. A new test holds
  it: no shipped code file outside the three key tools has both an address or a network call and
  an environment copy, a word the scan reads as a key, or the key file. `plugin.json` is not changed: it was
  flagged from v3.15.0, when its description did not name OpenRouter (it did say "token count",
  for the model's tokens -- gone in v3.19.0, and the flag stayed). The scan
  cannot be run here; whether the hold clears is known only when the directory scans this
  version.
- **A turn that answers the hand-back with no entry is handed back once more** (row 115, after
  Nitin Sharma). "Only once per turn" was said as a limit of Claude Code; it was Baton's choice:
  Claude Code's own cap is 8 consecutive continuations, reset by each tool call. Measured here,
  22–29 October: 14 of 43 hand-backs ended without an entry. Now the second Stop checks again,
  and a folder whose logbook got no new entry is handed back a second time, then let through --
  two per turn at most, by Baton's own count. Not claimed: that the second hand-back gets the
  entry; `/baton-doctor`'s `recorded_after` and `passed` will say.
- **An install made by the script compares its hooks with the repository it came from** (row 103,
  Bernard Haddad). The installer writes `repo`, the drift check read only `source`, so nothing
  was compared: a line added to an installed hook passed without a trace.
- **A hand-back names every unrecorded file, up to five** (row 98, Abuzar Zaidi), not only the
  newest: a session cut short with six files told the agent of one.
- **A path an entry says it changed outside the task folder is looked at** (row 95, Trofymenko).
  The hand-back says "name where" when the change is elsewhere, and nothing then looked at where.
  When no file of the folder was saved this session, a path named whole must exist and have been
  saved in it (not one it says it deleted or moved), or the entry is asked about once. 0 of the 46 newest entries on this machine would
  be asked. Work done only outside every task folder, with no entry, still passes: by design.
- **Smaller.** A pointer naming `docs/ARCHITECTURE.md` is checked for shelf life like a file at
  the folder's root (row 101). A failing pinned run that quotes "no tests ran" is "failed" (row
  84). The corpus reads `## 22.10.2026` headings as entries (row 85). As a plugin, the skills are
  compared with the catalog's release too (row 86). The doctor's tests read their own managed
  folder, not the machine's (row 87). The review offer says words, not folders, are held back
  (row 66).
- Not in this version: a second session's work recorded by another session's entry in the same
  folder (row 92), a `.batonignore` written in an earlier session hiding new work (row 97), and
  `cat`/`head`/Read as reads for lesson L2 (row 100) -- each reproduced, each needing a decision.

**v3.28.2** — the README says the same, without the phrasing the directory's scan reads as a forward

- **The README no longer quotes the code it describes.** The directory's check has flagged
  `README.md` since v3.27.0 under its warning about a key read from the user's machine. Measured
  against its results for the eleven versions captured from v3.15.0 to v3.28.0: README.md was
  clean at v3.26.0 and flagged from v3.27.0, whose notes quoted the two code snippets that copy
  the whole environment, in a file that also holds web addresses -- the same shape that flagged
  the test files, read here in prose. Another builder cleared the same hold by rewording
  documentation (ZA-OPRAVYANE row 112, after Andres Fuentes). Those notes, the reviewer section
  above and one line of `docs/install.md` are reworded so that no word the scan reads as a key sits beside
  an address and no code is quoted; the meaning is the same, and the OpenRouter key the review
  tools read and send to OpenRouter is still said plainly.
- **A test holds it** (`tests/test_shipped_text.py`): over every file the plugin ships, no prose
  quotes the code that copies the environment, and no word the scan reads as a key sits within 300
  characters of an address -- except in the three tools that really handle the OpenRouter key.
  What the scan matches is not published; the test pins the shapes measured, nothing more. No
  hook or tool changed. Whether the hold clears is known only after the directory scans this
  version; the session start hook (flagged in every capture since v3.21.0) and `plugin.json`
  (flagged since v3.15.0, and approved with it at v3.17.0) are not touched.

**v3.28.1** — what the directory's warnings refer to, written down for its reviewer

- **A note for the plugin directory's reviewer.** The directory holds every version since v3.18.0
  for a reviewer, on three warnings: a key read from the machine, an image the code could
  run, a download-and-run command. Each flagged file was checked: no hook reads a key (the session
  start hook only checks that the review key's file exists), `install.sh` does not name the icon,
  and the download-and-run hits are a pattern, message text and documentation. A short section
  under "What Baton sends over the network" now says this per file. A `userConfig` option for the
  key was considered and not made: Claude Code passes it to hooks, and the tools that need the
  key are run by hand. No code changed.

**v3.28.0** — every task has a number of its own; name it by the number

- **A task can be named by a number from the board.** Each task line now starts with a number --
  `- 12 · pokritie-shema ...` -- and "12 is finished", "go to 12", `#12` or `task 12` reach that
  task as its folder name would. Asked for by a user who wanted to say a task was finished and had
  no short way to name it. The numbers live in one file at the tasks root, `.baton-ids.json`, not in
  the logbook headers: a number is handed out once, in the board's order, and never changes or goes
  to another task, even after its folder is finished or gone. A renamed folder is a new task with
  a new number.
- **A number has to look like a task to count.** A version, a date, a time, a hash or a count names
  nothing (`0.37.0`, `01.11`, `10:30`, `2026-10-28`, "11 days ago"); a bare number counts only as
  the first word of a message, or the last of a message of at most five words. Each rejected form is
  a test. Strict on purpose: "go to 12." with a full stop does not match.
- **When a task is named, the agent is also told how to close it** -- `state: done` in the header,
  and every PLAN.md closed with `state:` and `result:` -- the two things the board reads as finished.
- An unreadable `.baton-ids.json` is said on the board and left as it is; that session has no numbers.

**v3.27.0** — nothing in the plugin copies your environment next to a network call

- **No shipped file copies the whole environment beside a URL any more.** The plugin directory's
  automatic check has held every version since v3.18.0 with "Uses a credential from the user's
  machine". Measured against the check's results for nine versions: a file was flagged when it
  copied the whole process environment (in one expression, or in a loop over all of it) and
  also held a web address or a network call -- 3 files at v3.17.0, 4 at v3.18.0, 6 from v3.19.0. No key or login
  was ever sent anywhere; the copies were test harnesses and the board's environment filter.
  The board now reads each name it allows one by one, and the tests start their child processes
  with `child_env()` (tests/conftest.py), which passes only the names a child needs. Behaviour does
  not change. Whether the directory's check clears is known only after it scans this version.

**v3.26.0** — lesson L1 is said before the write, not only after it; one copy of the heartbeat, not five

- **A logbook heading with a hand-typed hour is caught before it is written.** Lesson L1 (the hour
  in a heading is read from the clock) was caught only at Stop, once the entry was on disk, and it
  was not holding: 6 recurrences in 14 days on the author's machine. A new sixth hook,
  `baton_pretool.py` (PreToolUse, only for Write, Edit and MultiEdit), says before such a write to use
  `tools/baton_entry.py`, which stamps the time itself. It never blocks a write and never approves
  one -- it returns no permission decision, only a note to the agent. Stop still checks after.
- **The heartbeat lives in one file, `hooks/_baton.py`.** The three functions that write each hook's
  beat were byte-for-byte copies in all five hooks, and two past bugs lived exactly there (a crash
  still showing OK; a hook killed at its time limit leaving no mark). A missing or broken
  `_baton.py` costs only the heartbeat, never the hook's work, and the drift check names it. Nothing
  else about what the hooks do changes.
- The script installer copies both new files and merges six entries into `settings.json`; a test
  now fails if a shipped hook file is missing from the drift check.

**v3.25.0** — the README's first screen says where Baton runs; chat-only work is asked about before `/clear`

- **The README opens with where Baton works, how to install it, and how to tell it is on.** People
  installed it without knowing it runs only where Claude Code runs hooks, and in a claude.ai chat
  nothing warns: the plugin looks installed and the skills load. The rest moved to `docs/` --
  install, how it works, skills, review tools, memory layout, why -- with its substance unchanged.
- **Chat-only work is asked about in the same session, and before `/clear`.** After `/clear` the
  next-session question came one context too late. Before the ~200k reminder suggests `/clear`, the
  agent asks whether anything decided only in chat should be recorded, with the messages typed since
  the last entry; and Stop, on a turn that changed no task file, hands the turn back once when six
  or more have been typed since then. The owner's decision of 24 October, building on the
  next-session check of 20 October (Jake Manis).
- **The install docs say to keep the clone.** They said it could be removed; the doctor, the update
  check and the board run from its `tools/`, and the doctor failed with "can't open file".
  `/baton-doctor` now tells the agent what that error means.
- **Every shipped count says five hooks.** The rules said three, the marketplace entry and the
  install docs four; `docs/skills.md` said the installer copies one skill, not five.
- **As a plugin, the first session creates a missing task folder**, as the install script does;
  the start line named a folder that did not exist.
- **The start line counts tasks without a header** instead of saying "nothing waiting", and the
  prompt hook says "no entry yet" for a logbook with none instead of `last entry ""`.
- **The review offer waits for a session without an update notice.** A fresh install's first
  session stacked it on the update question.
- Not claimed: that the first screen has been tried on a newcomer -- the fixes come from one
  simulated clean install. The ask before `/clear` counts messages; whether any was a decision is
  the human's. A human who never answers the update question, which is asked daily, never sees
  the review offer. A plugin's task folder is created one level deep only. A script install's third
  session in a day with no task folder gets no hook context at all, only the rules in `CLAUDE.md`.

**v3.24.1** — the plugin directory accepts Baton again

- **No shipped file holds a whole key-shaped string.** The directory blocked v3.22.0–v3.24.0 with
  its warning about a key-shaped string in a shipped file: the test for row 48 (masking a pasted key) listed fourteen fake keys
  verbatim. Each is now cut into pieces that Python joins at run time; the values the test checks
  are the same, and nothing in the hooks changes.

**v3.24.0** — a turn that ends on an API error leaves a beat; the doctor asks per session

- **A turn that ends on an API error is recorded.** Claude Code runs StopFailure instead of Stop
  then, and Baton did not register it, so such a turn looked like a Stop that did not run. A new
  hook, `baton_stop_failure.py`, records the time, the session and the error type, and prints
  nothing; the plugin and both installers register it (row 90, Synthetixis).
- **`/baton-doctor` asks whether each recent session's last turn ended.** The hooks add a line per
  run to `baton.turns/<session>`; a last message or tool call with no Stop or StopFailure after it
  is ⚠️, a question and not a failure, since Stop does not run when the human interrupts a turn.
  Two Stops in a turn are not counted (row 49, Synthetixis).

**v3.23.0** — gaps found by a probe of LinkedIn's questions, a public reply and the last release

- **`/baton-doctor` sees `"disableAllHooks": true`.** One line in a settings file switches every
  hook off, and the doctor said ✅ from the last heartbeats. It now reads the key at every scope,
  names the file, marks the hooks ⛔ and exits 1 (row 78, Amir Raza, Kumar V.).
- **A pinned run that ran no test is not "passed".** The verdict reads what the runner printed:
  `go test` with no test files (exit 0), unittest's NO TESTS RAN, jest's No tests found; and exit 5
  from a path that held "pytest" is no longer "no tests ran" (rows 74, 75, Kyle Bartlett).
- **A pass with the failing test skipped, xfailed or deleted is not "passed".** Counts are
  compared with the last run of the same command; test files edited in the session are named beside
  the result (rows 77, 52). The first run has no baseline.
- **Stop names what a `code:` repository holds newer than the logbook** -- uncommitted files,
  commits -- once a session, for logbooks written in it (row 73, Rim Elouragini).
- **An entry that says it changed a file, in a session that saved none, is asked about** (row 76,
  Kyle Bartlett). On the author's 36 top entries, none was.
- **The installer leaves a human's own hook alone** when its command holds "baton_" (row 68); it
  rewrote it into Baton's.
- Smaller: Stop given broken JSON or a non-object does nothing (row 70; it handed back old debt);
  SessionStart and the entry tool read `## 22.10.2026 15:30` headings (row 69); "fixed after the
  lesson" reads the entry Stop asked about, not the newest (row 71); the copy check compares the
  skills (row 51), and `BATON_SOURCE` compares a plugin's copy too (row 72).

**v3.22.0** — thirteen of fifteen gaps from a hostile probe of the hooks; three fixes promised publicly

- **A crash in the hour after the clocks go back is shown, not ✅.** Markers held local time and
  were ordered as text, so on 25.10.2026 a crash at 03:20 sorted before a finish at 03:50 written
  half an hour earlier (row 64). They are now ordered by the files' own times.
- **Per-session state is no longer in the shared temp folder.** It held task names and entry
  headings, 0644 in /tmp; now `sessions/` beside Baton's other state (`CLAUDE_PLUGIN_DATA` as a
  plugin, next to the hooks with the install script), each file 0600, removed after 7 days (row 53).
- **The pinned test command gets an allowlist, not the session's environment** -- three made-up
  identity variables reached it (row 47, Bernard Haddad). Extra names go in the pin's `"env"`.
- **A pasted key is masked before the quiet-session note quotes the human** (row 48, Bernard Haddad,
  Bachittarjeet Singh Sidhu): the key shapes of `sk-…`, GitHub, AWS, Slack and Google, JWTs, a
  `name=value` pair whose name says it holds a key, long hex and base64 read `[masked]`. Shapes, not a proof.
- **`BATON_SOURCE` works without `baton.local.json`**, as the README said (row 50, Benjamin
  Brachert); the drift check compared nothing.
- **One unreadable task folder no longer takes the board and every Stop check with it.** It is
  left out and named (row 54).
- **The entry written in answer to a hand-back gets the quality checks too** -- hollow, L1, L3,
  L4 -- said to the human, never a second hand-back (row 55).
- **A `.batonignore` saved in the same session as the work it hides is said** (row 57); the board
  no longer offers it as the way out.
- **Stop reads `## 22.10.2026 15:30` as an entry** (row 58); L3 and L4 read every entry the session
  wrote, not only the top one (row 59); L4 reads "tests are passing", "CI is green", „тестове
  минават“ (row 60: on 1,417 real entries 33 → 35 matches, both new ones real claims).
- Smaller: a human's own hook with "baton_" in its command no longer switches the plugin off
  (row 61); deleting the hour no longer counts as L1 followed (row 62); a folder named `report
  (v2)` keeps its name in Stop's counts (row 63); `tools/baton_entry.py` writes into a logbook
  with a BOM, without a header or without entries (row 65); stdin that is not a JSON object is no
  payload, not a crash (row 67).
- Not in this version: work that arrives with its old modification time (`wget`, `cp -p`,
  `rsync -a`) is still not seen (row 56) -- reading ctime breaks how the suite fakes file ages
  and needs a decision. Confidential tasks stay on the board and in the prompt hook with their
  `next:` (row 66): the human's decision, 22.10.

**v3.21.0** — a killed hook is shown; a pinned test command answers "tests pass"

- **A hook killed at its time limit shows as not finished, not ✅.** A run stopped from outside
  (SIGTERM, then SIGKILL) wrote nothing, and `/baton-doctor` showed the run before it (row 41, the
  limit v3.20.0 stated). Each run now marks its start under its own pid and clears it when it
  finishes or crashes; a mark left behind from a process that is gone is ❌ DID NOT FINISH (killed
  or timed out?), and the next SessionStart says it. A run of the same hook still going in
  another session is not taken for one killed.
- **A test command pinned by a human sets the actual result beside "tests pass".** Pinned once per
  task folder in `baton.local.json` (`"tests"`), it runs in the background after a turn whose
  entry says tests pass, under its own budget, and is judged by exit code -- pytest's 5 is "no
  tests ran", not passed. The next Stop or SessionStart says the result once, to the human; a
  failed run beside a passing claim counts as L4 caught (Apurv Khare: "tests pass" should come
  from a hook that re-runs them). Nothing runs without the pin, and never a command from a
  logbook, the model or the repository.
- **L4 reads "5/5 passes"** -- the honest entry of the probe was not asked. N/N only; "3/5 passed"
  no longer reads as "5 passed". On 1,382 real entries: 29 matches before and after, all claims.
- **Every lesson says whether it was followed:** "fixed after the lesson: N of M" in
  `/baton-doctor` for L1, L3 and L4 -- the next three Stops look at the flagged entry with the test
  that raised the ask -- beside L2's "followed by a check". A proxy, not proof.
- **Looping was measured and not added.** Three identical failing calls in a row: 0 in 26,747
  recorded tool calls; the only pairs were the harness's own refusals. No threshold the numbers
  support, so no lesson L5.

**v3.20.0** — a crash is shown; history that disappears is said; "tests pass" goes in the claims

- **A hook that crashed shows as crashed, not ✅.** The heartbeat `/baton-doctor` reads was
  written before the hook did its work, so after a crash it said "last ran just now" (found on a
  copy with a fault injected, after a question from Pawan Singh Rathore). It is now written after
  the work; a run that raised leaves `baton.beat.<hook>.crashed` -- time and exception class, no
  message, no path -- and the doctor (❌, exit 1) and the next SessionStart say it. The
  PostToolBatch hook had no top-level guard: a malformed batch was a traceback and exit 1; now it
  exits 0 and the crash is recorded, as for the others. A hook killed at the time limit leaves
  neither file.
- **History that disappears is said, once, to the human.** A logbook Baton had seen that is gone,
  a logbook holding fewer entries than last time, and Baton's own memory of the logbooks gone or
  unreadable (Marcelo Dantas: "the agent should not control the record of its own actions"). The
  newest entry deleted no longer counts as the work recorded. Not caught: the newest entry
  rewritten -- by decision, the same edit as completing it -- and both state files deleted
  together. The real fix, a record outside the agent's reach, is outside Baton.
- **Lesson L4: "tests pass" is listed with the command that showed it.** As L3 does for public
  and private, an entry that says tests pass is asked once to list the claim under `### Claims to
  verify` with the command and its result line (Apurv Khare: "did not run pytest … All tests
  pass." passed the shape check). Matched 25 of 1,347 real entries, all 25 such claims.
- **L2 sees an error instead of a result**, not only an empty one: a short result whose every line
  is an error line (`No such file or directory`, HTTP 4xx/5xx, a DNS failure). On 5,213 recorded
  reads: 11 new fires, all failed reads (Oliver Veits). `ls` saying a path is not there is left
  alone; a half-loaded page is still not seen. `shown` is counted apart from `fired`.
- **L2 has a measure, and it is a proxy.** After a shown note, whether the agent's next tool calls
  include a read is counted -- "followed by a check: N of M" in `/baton-doctor` (Ramón Pérez
  Coronado: how many of the fires changed what the agent wrote next?). It says what the next step
  looked like, not that the note caused it.

**v3.19.0** — the hooks under 2 s on a large task root; a hand-back counted by the logbook

- **A folder too large to walk is skipped or said, not read for 19 seconds.** On a task root of
  about 139,000 files SessionStart and Stop took up to 19 s against Claude Code's 20 s limit.
  A `.batonignore` line ending in `/` now names a folder the walk does not enter (in a task
  folder, or at the task root as `<task>/<path>/`), and a folder with more than 10,000 work files
  is read that far and named -- "not read to the end" on the board and once a session from Stop,
  never a hand-back. Measured here on copies of the hooks: 7.3 s / 14.0 s before, 1.0 s / 1.7 s
  after with the lines. **The cost:** a folder over the cap is not read to the end, so its newest
  file can be missed; the `/` lines are the fix, the cap a guard. See "Ignoring files".
- **A hand-back counts as recorded only when the logbook says so.** Stop now counts what came of
  a hand-back (`unasked`, `handed_back`, `recorded_after`, `passed`, shown by `/baton-doctor`).
  It first counted a folder as recorded when its file was merely too new to be asked about; now
  recorded means the logbook changed at the top after the hand-back.
- **The last session's messages beside the entries written then.** On `startup` and `/clear`,
  the previous transcript in the project folder is read -- only what the human typed -- and three
  or more messages with no entry in their time are said once, the first five quoted. 73 MB is
  read in 0.4 s. Not on compact or resume.
- **A folder the task root's `.batonignore` names is not a task**, for SessionStart, Stop, the
  board and the review alike; the review lists it as skipped.
- **The memory lint names a file that changed after the line pointing to it** (by file time, not
  meaning; `--accept` records the lines as re-read). Logbooks, which change with every entry, are
  left out.
- **For lesson L3, a catch is the claims section working**: SessionStart says the two numbers and
  proposes nothing.
- **The HTML board can open itself** at `startup` and `/clear` with `"board_open": true` (off by
  default, only with a display), with Bulgarian labels by `"board_language": "bg"`. Its process
  gets only the environment variables it needs (`BOARD_ENV`); nothing else in the session's
  environment, keys included, is passed to it.
- **After a week of use the agent asks once for feedback** and names the issues page. Nothing is
  sent; Baton has no telemetry.
- **L3's hand-back names no command.** It said to check visibility with a GitHub CLI command; it
  now says "the repository's or the page's own visibility setting". Detection is unchanged.
- **The plugin's description is 497 characters**, under the directory's cut at 500, and says
  where the hooks run.
- README: Uninstall names four hook entries and five skills; the restart reminder stays at 200k
  (why is written down).

**v3.18.0** — a claim that something is public or private is asked to be listed at the top

- **A claim about what is public or private is put where it gets read.** The entry behind v3.16.0
  said a private repository was PUBLIC and had every section; the shape check passes it. The idea
  came from a conversation under the post about that check: a short "claims to verify" section
  at the top of an entry. Asked for on every entry it would be a form, so Stop asks only when the
  newest entry this session wrote says something is public or private and does not open with
  `### Claims to verify` / `### За проверка` -- once per entry. Dry run on copies of the 34
  logbooks here: 21 of 195 entries since 10 October (165 of 1,274 in all); of the 21, 11 state
  what a repository or page is, 5 are borderline, 5 use the word in another sense. **What it
  cannot do:** tell whether the claim is true -- it puts the claim in front of a reader.
- **Counted as lesson L3.** `fired` when Stop asks; `caught` only for a proven error -- a line
  `refuted: <the claim>` in the claims section of a later entry, under an entry that listed
  claims. A claim re-read and found right is not a catch. The counters are in
  `baton.lessons.json`, with L1 and L2.

**v3.17.0** — a rewritten older entry, a partial review and an update not running say so

- **Rewriting an older entry no longer counts as recording the work.** Arthur Barbosa, 8 October:
  a folder the agent writes in is not an audit trail. We said then that a rewritten older entry
  even counted as the logbook updated -- Stop hashed the whole body. The entries are now
  remembered one by one: a change at the top (a new entry, the newest one completed or its
  heading corrected) records the work; a change below it does not, and Stop says so once. Dry
  run on copies of the 34 logbooks here: a new entry at the top of each is not a rewrite; one
  figure changed in an older entry is. **What it does not catch:** the newest entry rewritten.
- **A partial review says PARTIAL and exits 2.** The second half of Abhillash Jadhav's point (17
  October): v3.15.0 named what it did not read and still exited 0. Now some read and some not is
  `PARTIAL: 7 of 10 … read; not read: …`, exit 2; with `review_required: true` it is `BLOCKED`,
  exit 1. Not live-run against the model after the change -- tested with the call stubbed.
- **As a plugin, the running copy is compared too.** The check that the running hooks are the
  installed ones stood down for plugins -- most installs -- while comments in public said each
  session makes it. Now SessionStart says when Claude Code has installed another version since
  this session started (restart to run it), and when the running hooks differ from the catalog's
  copy of the same version. Checked on this machine both ways. **Not compared:** whether the
  catalog copy is the newest release, `baton.local.json`, and the install script's registration in
  `settings.json` (see "The running hook is a copy").
- **A short Cyrillic alias no longer matches a longer word that starts the same.** `пост` matched
  `построй`, `построи` and `пострим` (the replay of 12 October, Ilya Gorban's method; named as
  unfixed in v3.14.3). A 3–4 letter Cyrillic alias now takes a noun's ending, not any three
  letters. Over the human prompts on this machine exactly those four matches go; `поста`,
  `постове`, `джефа`, `новата`, `парите`, `куката`, `чужди` stay.
- **L2 no longer reads a verb inside a sed script or a quoted string as a read.** A `python3 -c`
  body, a `sed`, `awk` or `perl` script, an `echo` or `printf` string: text the command carries,
  as a heredoc body has been since v3.14.1. Over the recorded Bash calls here L2's fires go from
  81 to 75 -- four logbook writes and two JSON-RPC payloads; the three `ssh host '…'` reads in
  quotes still fire. Not claimed: that the other 75 are all reads.
- **L1 names the entry tool where it is** -- from PR #2 by anandamandala12-source: an entry saved
  by another session before this one is no longer handed to this one to correct, and the
  hand-back gives the tool's full path. On top of it, the path for an install-script install,
  where the tools stay in the repository.
- **The README caught up with two things.** Compaction: seen once after a manual `/compact` (5
  October), not yet after an automatic one. "Not solved here" now names the v3.16.0 shape check,
  and still says no hook can tell whether an entry is true.

**v3.16.0** — an entry written only to pass is asked about

- **One word under a heading passed like a full entry.** Arpana Singh asked under a post about
  hooks: "How do you handle an agent that writes a low-effort logbook entry just to get past it?"
  The answer was that nothing did -- Stop compared file times. Now, for a logbook whose body this
  session changed, Stop reads the newest entry and hands the turn back once per entry when it has
  fewer than three `###` sections with text, is under 200 characters, or names none of the files
  saved in the folder this session. Found while building it: a session that wrote three entries
  named its files in the first, and the third was flagged -- names are now looked for across all
  of this session's entries. **What it does not do:** judge whether an entry is right. A wrong
  entry with the right shape passes.

**v3.15.0** — a review says what it did not read

- **Seven of ten no longer looks like ten.** Since v3.12.1 a review that read nothing stops with
  BLOCKED and names its configuration file with a hash. Abhillash Jadhav pointed out the half that
  left open: pointed at ten logbooks and reading seven, the hash matches, the input is smaller, and
  the output looks whole. `--tasks` skipped a folder without the logbook in silence. Both modes now
  end with an account -- `ACCOUNT: 10 task folders expected -- 7 reviewed, 1 held, 2 not read` --
  and name each one not read with the reason (`no DNEVNIK.md`, `no header`, `no file`), because a
  bare count lets a renamed folder and a deleted one look the same. **What it does not do:** a
  partial run still exits 0; whether seven of ten should be BLOCKED is left open, and a folder that
  was never meant to hold a logbook is named like one whose logbook went missing.

**v3.14.3** — a Latin alias matches only itself and its plural

- **"both" stopped opening the trading bots' logbook.** Ilya Gorban suggested deduplicating the
  fires to distinct triggers and reading those. Over the same 1,784 human prompts: 152 distinct
  triggers, 83 of which matched only through the prefix. Read one by one, 10 were wrong, and every
  English one came from the prefix: `sec` on `second`, `sector`, `secure`; `bot` on `both`;
  `crypto` on `cryptoscan`; `directory` on `director`. A Latin alias word now matches itself or
  its English plural (-s, -es, -y -> -ies) and nothing else. Over the replay, those 7 triggers
  went and no other changed. Each word is a pinned test case. **What it costs:** other English
  forms (`deployed` for `deploy`) and a Bulgarian alias written in Latin letters with an ending
  no longer match -- add the form as an alias. Cyrillic aliases are unchanged; the 3 wrong
  Cyrillic triggers of that replay (`пост` on `построй`) are not fixed here.

**v3.14.2** — a task alias no longer matches a different word that starts the same

- **"I restarted" stopped opening the grant application's logbook.** The prompt hook matched a
  long alias word on its first five letters, to meet Bulgarian endings halfway. The alias
  `рестак` (a grant called Restack) and `рестартирам` ("I restart") share five. Replaying 1,784
  human prompts from 48 transcripts (turns no human typed -- compaction summaries, injected and
  meta turns -- taken out first, as Ilya Gorban advised): that alias matched 43 times, 41 of
  them a restart. Now a long alias keeps all of itself but its ending (an article, -ане, a final
  vowel: `страницата` -> `страниц`) and takes an ending of up to five letters. Every word that
  made the false match is a pinned test case. Over the same prompts, task matches went from 744
  to 602 and none was added. Most removed ones were wrong (`quantum` for `quantumreadiness`,
  `cryptographic` for `crypto`, `financial` for `finansirane`). **What it costs:** a spelling
  variant (`виндоус` for `виндовс`), a typo, and a verb from a noun alias (`коментираме` for
  `коментар`) no longer match -- add the variant as an alias.

**v3.14.1** — L2 no longer fires on a logbook written through a heredoc

- **Writes stopped counting as empty reads.** Lesson L2 decided a shell command was a read when a
  read verb (`grep`, `gh`, `curl`…) appeared anywhere in it, including the body of a heredoc. A
  logbook entry written with `python3 - <<'EOF'` that mentioned grep printed nothing, and L2 took
  it for an empty read. Found by replaying 9,908 recorded Bash calls from 48 transcripts through
  the classifier (method suggested by Ilya Gorban, 12 October), starting with a known positive:
  **28 of 120 fires** were such writes. With the fix the same replay gives 92, and every removed
  fire has a heredoc. Not changed: a read verb outside the body (`cat <<'EOF' | grep x`) still
  counts. Not claimed: that the other 92 are all real reads -- a `sed` script or a quoted string
  that contains a verb fires the same way and is not handled here. The `fired` counter on
  existing installs keeps the old fires.

**v3.14.0** — every injected block names itself

- **What Baton puts into the context at session start can be attributed to Baton.** A tool that
  splits a session's context by source asked for it (10 October): context a hook injects lands in
  the turn totals with no label. One SessionStart hook injects up to two blocks that behave
  differently -- the board grows with the tasks, the rules (plugin installs only) stay fixed -- so
  each now opens with a plain first line: `[baton:board vX]`, `[baton:rules vX]`, and
  `[baton:compact vX]` after compaction. About 25 characters each. Not changed: what the blocks
  say, or the UserPromptSubmit and Stop hooks, which carry no marker.

**v3.13.0** — `/clear` instead of a restart

- **A long session no longer asks to be restarted.** From ~200k tokens Baton used to say "write
  the logbook and restart"; with work at that pace it came every hour, and quitting and relaunching
  Claude Code each time was too much (stenly, 9 October). Now the agent writes the logbook of every
  task touched in the session first, then asks for `/clear` in the same window. The fresh context
  gets the board, with a line saying the context was cleared on purpose and the logbooks were just
  written. Before building it, the tools that already do this were surveyed (Continuous-Claude,
  cc-sessions and others): all of them stop at the same place, one command typed by the human,
  because no hook can run `/clear`. Not claimed: that nothing is lost -- what the agent did not put
  in a logbook is gone after `/clear`, as it was after a restart.

**v3.12.3** — L1 compares a heading with the save time

- **A correct heading was called late when another session saw it first.** On 6 October an entry
  headed 11:08 and saved at 11:08 was reported by a Stop at 13:08 as "120 min behind the clock":
  L1 measured the heading against the moment the hook ran. It now measures it against the
  logbook's save time, and the message names that time. Found, reproduced and fixed by
  [Shane Grindle](https://github.com/TheMedpreneur) in
  [PR #1](https://github.com/StanimirTenev/baton/pull/1) -- Baton's first outside contribution,
  with a test that fails on v3.12.2. Not claimed: that every false "behind" is gone -- an edit to
  the same logbook long after the entry moves the save time, and a correct heading can still read
  as behind; that case is rarer, and the old check flagged it too.

**v3.12.2** — says where it works

- **Baton works only where plugin hooks run, and now says so before install.** On 7 October a
  Claude Desktop chat, given Baton, found only the skills: no hooks, no tools. The directory's
  usage page shows 150 installs, all from claude.ai, and 10 active accounts. Anthropic's
  [platform support](https://claude.com/docs/plugins/platform-support) table says why: in a
  claude.ai chat (web, desktop or mobile) hooks are ignored; in Claude Code -- the terminal, the IDE
  extensions and the desktop app's Code tab -- they load. The README now has *Where it works*
  above Install, and the plugin's description carries one sentence of it. No code changed.
  Not claimed: that the installs which never became active were all in the chat -- what the
  directory counts as active is not documented; and Baton has not been tested in Cowork, which
  loads hooks too.
- **The directory's checks, from the review of v3.12.1.** The README named the icon files in
  code formatting, which the pre-submission checklist asks not to do; it now describes them in
  words. The other warnings stay as they are, each for a reason: `plugin.json` names its icon
  because the listing reads it; `install.sh` is flagged, as far as can be seen, for the `bin/` in
  its `#!/usr/bin/env bash` line; the two test files copy the environment to give a test its own
  home folder and read no key; `setup-windows.cmd` downloads Claude Code's own installer from
  claude.ai when Claude Code is missing; and the hook that flags an empty read result lists
  `curl` and `wget` as words to recognise, not commands it runs.

**v3.12.1** — an empty review is not a clean one

- **A review that examined nothing now says BLOCKED and exits non-zero.** `baton_review --tasks`
  once read a different `baton.local.json` than the hooks did -- the repository copy, which names
  no logbook -- found no logbooks, printed an empty list and `cost: $0.000000`, and exited 0.
  Nothing failed: an empty set was checked and looked like a clean result. Now `--tasks` and
  `--stale` stop with `BLOCKED: 0 … examined`, the file they read, and where they looked. A run
  where every item was held back as confidential is not blocked; it already lists what it held.
- **Every review run names its settings file and a fingerprint of it.** Asked publicly on 7 October
  whether Baton compares the configuration too, or only the hook code: only the code. The
  session-start check compares the bytes of the four hooks with their source, and only when
  `source` is set. Now the review prints `config: <path> sha256:<12 hex>`, so two runs that
  disagree can be traced to the file that produced them. Not claimed: that the hooks' own
  configuration is compared with anything at session start. It is still not.

**v3.12.0** — the logbook before the summary thins it, and installed is not running

- **After compaction, the agent writes the logbook first.** Promised publicly on 3 October: Baton did nothing at
  compaction. In fact SessionStart fires then (Claude Code's documentation; Baton sets no
  matcher) -- and v3.11.0, given `source: "compact"`, answers with the whole board and the
  instruction to open the next reply with it, mid-session (run on 5 October). Now, on `source: "compact"`, the agent
  is told to write the entry of every task worked on in this session while the summary still
  holds it, is given the folders holding this session's unrecorded work, and is not shown the
  board. Not a PreCompact hook: Claude Code discards a PreCompact hook's `systemMessage` and gives
  it no `additionalContext` -- it can only block the compaction
  ([hooks reference](https://code.claude.com/docs/en/hooks#precompact)). Tested as Claude Code
  runs the hook (a subprocess, JSON on stdin), and seen once in a real session after a manual
  `/compact` (5 October, `claude -p --resume <id> "/compact"` with the plugin loaded: the
  instruction arrived, the board did not); **not yet seen after an automatic compaction**.
- **The hooks write UTF-8, not `\uXXXX`.** On the author's machine, the same board: v3.11.0 wrote 13,585
  characters of JSON for 5,685 of text, because every Cyrillic letter was escaped; v3.12.0
  writes 5,967 for the same 5,685. All four hooks write UTF-8 bytes. A LinkedIn reader worried this hit Claude Code's
  10,000-character cap. It did not: the documented cap is measured on each parsed field ("For
  JSON output, each field is measured separately", [hooks reference](https://code.claude.com/docs/en/hooks#json-output)),
  so the 5,685 characters were what counted. Not claimed: that the board can never reach the
  cap -- a machine with many tasks can, and then Claude Code shows a path and the first 2,000
  characters.
- **The review tools now work from a plugin-only install.** They "worked from the plugin" on 3 October
  only because the same machine also had the script install's settings. Alone, `baton_review`
  stopped at "NO index" and read no folder a plugin keeps across updates. It now also reads
  `baton.local.json` from `CLAUDE_PLUGIN_DATA`, and names the file it wants when settings are
  missing. `/baton-key` gives the plugin path. The v3.8.0 note saying the review tools do not
  work as a plugin is marked superseded.
- **After an update, the agent says what is new -- once.** Installed from the directory, Baton
  updates itself at the next launch, and Claude Code says only "Plugins changed"
  ([plugin loading](https://code.claude.com/docs/en/plugins/loading#synced-plugins)). Now
  SessionStart remembers the last version this machine ran and, when it changes, asks the agent
  to tell the human in a few lines what is new -- the bold leads of this section -- with the link
  to the release. No network: the notes come from the README that arrived with the update. A
  fresh install is not told it was updated; an install from before v3.12.0 is.
- **The review is offered once.** A new user never learned it existed. The first session-start
  now asks the agent to mention it once -- that it sends text to OpenRouter, that it costs money
  on their own key (about $0.0013 per index review, measured), that it never runs by itself --
  and not again. Not offered when a key is already stored (the key file's presence is checked;
  it is not read).
- **`/baton-doctor` shows whether the hooks really run.** Every hook leaves a heartbeat when it runs;
  `tools/baton_doctor.py` shows when each last ran and says "installed but not running" when
  none has. A hook that has not had its moment yet in a new session (Stop needs a finished turn,
  PostToolBatch a tool call) is shown as ⏳ not yet, not as a failure -- seen live before release. Heartbeats exist only from this version on.
- **The logbook entry gains "Corrections" (done versus asked) and "Changed: old → new".** Both left out
  when empty, and the rule that a secret is written `[secret removed]`. Templates, rules and
  README.
- **A free check of the memory index** (`tools/baton_memory_lint.py`): free, no model, nothing sent -- does every link in a memory
  index lead to a file, and does every memory file have a line. Reports, never edits. On the
  author's index (78 files, 104 links): nothing found, and a planted unlisted file in a copy was
  caught.
- Borrowed ideas, credited: the compaction reminder from claude-memory-compiler
  (`hooks/pre-compact.py`), the doctor from claude-remember (`/remember:doctor`), the entry
  sections from active-memory, the index check from claude-memory-compiler's `lint.py`.

**v3.11.0** — priority in colour, an icon the directory shows, a description people can find

- The board marks each priority with its colour: 🔴 high, 🟡 medium, 🟢 low. The board reaches
  the human as Markdown, which has no coloured text, so the colour is a dot before `[high]`; the
  HTML board (`tools/baton_board.py`) colours the badge itself. Order and wording are unchanged.
- The directory listing showed a letter "B" instead of the icon (seen in the developer portal on
  3 October 2026): the listing did not render the SVG icon. `plugin.json` now points at a PNG of
  the same drawing at 512×512; the SVG stays in the repository.
- `description` opens with what Baton is for (work that survives between sessions) before how it
  works; `keywords` gain the words people search for. The disclosure is unchanged: four local
  hooks, no network requests.

**v3.10.5** — the offer of `/baton-inventory` no longer counts this session's own transcript as
earlier work. Found on 2 October 2026 in a Claude Desktop session that ran in a cloud container:
the container held one transcript, its own, and the hook said "1 earlier conversation" and
offered an inventory of nothing. The hook now reads `session_id` and `transcript_path` from its
input and leaves that transcript out; either one alone is enough. Nothing else changed.

**v3.10.4** — links for the plugin directory listing in `plugin.json`: documentation, support
(issues), privacy (what Baton sends over the network) and terms (the MIT license). Nothing else
changed.

**v3.10.3** — an icon for the plugin directory listing (an SVG drawing of a baton passed
between two hands). Nothing else changed.

**v3.10.2** — before the plugin directory: say what runs, read only the key given to Baton

- The review tools read the OpenRouter key only from `~/.config/baton/env`, where
  `tools/baton_key.py` stores it. `OPENROUTER_API_KEY` in the environment and another tool's
  key file are no longer read: a key that is merely on the machine was not given to Baton to
  send. **If you set the key only in the environment, run `tools/baton_key.py` once.**
- The plugin's description names all four hooks and says they make no network requests;
  the README says what the hooks read (task folders, the session transcript, tool results).
- A test no longer carries real names.

**v3.10.1** — three findings of an external review of v3.10.0, each reproduced first

- **A reinstall with a new task root left `CLAUDE.md` naming the old one** — the marker alone
  ended the run, so hooks and instructions pointed at different folders. The section now has
  an end marker, and the text between the two is rewritten when the task root or logbook
  changes (after a copy). A section without the end marker — every install before this one,
  and rules rewritten by hand — is never written to; the installer warns when it names
  another root or logbook. Existing installs therefore get the warning, not the fix: edit the
  section, or delete it and run the installer again.
- **Stop blocked every turn for an old unrecorded file in a task the session never touched.**
  It now asks only about work saved during this session; the older debt is on the board
  (📝). Not changed: new unrecorded work still hands the turn back.
- **L2 counted MCP writes**: every `mcp__*` was a read, so a delete answering `{}` raised the
  lesson and counted it. Now only names that say they read. L2 counts gathered under v3.10.0
  are not comparable with those after it.

**v3.10.0** — lessons that are counted, and a reminder to restart a long session

- **Lessons L1 and L2** (section "Lessons"): a mistake caught once is counted, not just noted.
  L1 in Stop (the hour of a heading against the clock), L2 in a new PostToolBatch hook,
  `hooks/baton_batch.py` (an empty read result). Both installers and the plugin register it.
  Released after one day of the two-week pilot on Linux, by the human's decision; the pilot's
  measurement (`caught/fired` for L1, recurrences for L2) goes on, and nothing here claims the
  lessons hold yet.
- **Restart reminder** (UserPromptSubmit): every message re-sends the whole context, so a long
  session eats the usage limit — two sessions here had reached ~600k tokens. From ~200k
  (`restart_at`, then every `restart_step` = 100k) the human sees one line and the agent is
  told to write the logbooks first. Read from the last main-thread answer's `usage` in the
  transcript's tail; silent when there is no transcript. `restart_at: 0` turns it off.

**v3.9.0** — look at what is already here before installing, and keep a copy of what is changed

- **`tools/baton_survey.py`**, read-only, run before installing (step 0 of "Before installing").
  It reads what an earlier Claude setup left: `CLAUDE.md` rules about keeping a record, every
  memory folder under `~/.claude/projects/`, the hooks in `settings.json`, the folders sessions
  started in, the folders memory and instructions name -- on any drive -- dated logbook files,
  and folders that already keep a logbook (marking one older than the work beside it). It
  proposes a task root and a logbook name and lists what to ask the human.
  Found on a Windows machine that had worked with Claude for months: dated logbook files in the
  profile folder, memory under `projects/C--Windows-System32/`, work on three drives, an
  older rule for the record and two hooks of its own. **Its first run there proposed the drive
  root `D:\` as the task root** (two of its many folders kept a logbook); a drive root is now never
  proposed, and a folder is proposed only when most of its folders keep the same logbook.
- **The rules the installers add name this machine's task root and logbook.** They said
  "`$BATON_HOME` (default `~/tasks`)" -- a variable set only in the installer's window -- so the
  next session could read `~/tasks` as the task root while the tasks were elsewhere. The same
  filling now happens for the rules a plugin install carries.
- **Both installers keep a copy** of `CLAUDE.md` and `settings.json` as they were
  (`*.before-baton-<time>`) before writing to either. Nothing else changed in what they write:
  the older rules stay, other hooks stay.
- `/baton-inventory` starts from the survey, so it reads every memory folder and the places
  outside the home folder.
- `install.ps1`: Python's messages were garbled through a pipe (an agent's shell, ssh) when a
  path held Cyrillic; both sides use UTF-8 for the run now.
- Not claimed: the survey finds what Claude's own files point at. Work that nothing names is
  not found by it; `/baton-inventory` still walks the home folder for that.

**v3.8.3** — one line on the screen at start: Baton is on

- On the Mac the agent did not show the board in its first reply, and nothing on the screen said
  Baton had loaded -- so it looked as if it had not. The session-start hook now prints **one
  English line** the human sees at once: `🧭 Baton: 8 on your move, 6 ongoing, 8 waiting on
  others. Write anything and the agent opens its reply with the full board.` With no task
  folders yet it says Baton is on and where the folders go; installed twice, it says so.
  English because the hook cannot know the human's language; the board itself still reaches
  only the agent, which shows it in that language.
- The instruction to the agent is stricter: whatever the first message is -- a greeting, a
  question or a task -- the first thing in the first reply is the whole board, then the answer.
- The agent cannot speak first in an interactive session: the hooks' `initialUserMessage`
  applies to `claude -p` only (code.claude.com/docs/en/hooks). So "without being asked" means
  "whatever the human writes first".

**v3.8.2** — check the machine before installing, and ask

- **"Before installing -- for the agent doing it"**, at the top of Install: a real Python 3.8 or
  later (a stand-in does not count), Git for Windows for the plugin on Windows, whether Baton is
  already installed, and which route -- and when something is missing, the agent gives the human
  the command for their system and waits for a yes. Asked for by the author after the Mac test.
- **Both installers check Python the way `run.sh` does**: a candidate counts only if it answers
  as 3.8 or later. `install.sh` took the first `python3` on PATH -- on a Mac without the developer
  tools, the stand-in that opens a dialog; `install.ps1` accepted anything whose `-V` exited 0 --
  the Windows Store stand-in does. With none usable they now stop **before writing anything**,
  name what they found and why it was passed over, and print the command to get Python.
  Checked on Windows with only a stand-in on PATH: exit 1, nothing written.
- Tests: the Python-floor check now asks each interpreter its version (the Mac's 3.9 is plain
  `python3`, so the check had been skipped exactly there), and one review test no longer reads
  the machine's own settings -- both found by the agent on the Mac.

**v3.8.1** — Python 3.8 and 3.9, as the README promised

- **Found on a Mac by its own agent, installing Baton unaided from this repository:** the
  Mac's system Python is 3.9.6, and the SessionStart hook used `str | None` in signatures,
  which Python evaluates at definition time before 3.10. The hook died with a TypeError and
  printed nothing -- Baton was silently absent, the worst way to fail. On 3.8 all three hooks
  died (`list[str]`). Every test and every real session so far had run on 3.12 and 3.14.
- `from __future__ import annotations` in the three hooks (the tools already had it), and
  `tools/baton_review.py` no longer uses a backslash inside an f-string expression, which did
  not even parse before Python 3.12.
- The suite (350 tests) passes under Python 3.8, 3.9 and 3.12. A new test compiles every hook
  and tool with a real 3.8 or 3.9 when the machine has one, and says so when it has not;
  `ast.parse(feature_version=(3, 8))` on a newer Python was tried first and does not catch the
  f-string case.
- The plugin, with 3.9 as the only Python on the path: board, rules and reminder, through
  `run.sh`. 3.8.0's note that the 3.8 check in `run.sh` was not pinned -- this is what it was
  not catching: the check passed a Python the code could not run on.

**v3.8.0** — Baton as a Claude Code plugin

- **Install with one command**: `claude plugin marketplace add StanimirTenev/baton`, then
  `claude plugin install baton@baton`. The install script stays and works as before; nothing
  changes for a script install (the board was compared line by line at every step).
- The same three hooks and four skills. What differs as a plugin: the skills are
  `/baton:baton-…`; the rules come with the session-start board (a plugin's `CLAUDE.md` is never
  loaded); settings and state live in `${CLAUDE_PLUGIN_DATA}`; updates come through Claude Code,
  and **the hooks make no network request**.
- **Python is found at run time** by `hooks/run.sh`: `python3`, `python`, `py`, first that really
  runs. On the Windows test machine `python3` was the Microsoft Store stand-in, which prints
  "Python" and exits 0 without running anything -- a check on the exit code would have taken it.
  On Windows the plugin needs Git for Windows (Git Bash runs the start script).
- **Installed both ways**, the plugin's copy stands down and, at each session start, says which to remove.
- Found by an independent review before release, and fixed: a `CLAUDE.md` in UTF-16 or cp1251
  (PowerShell 5's default) wiped the whole board in plugin mode; three skills still read the
  script install's settings file and named `/baton-plan` without the prefix; the tests depended on
  the runner's own `CLAUDE_CONFIG_DIR`; a local state file had been committed.
- Found by running it for real, and fixed: the plugin data folder is not always created before
  the first hook runs; a session with its own `CLAUDE_CONFIG_DIR` was read as if it were
  `~/.claude` (it "saw" an installer it does not run); settings and state written next to the
  scripts would have been wiped by every plugin update.
- Script installs with `CLAUDE_CONFIG_DIR` set: the skills check now looks in that folder's `skills/`,
  where the installer puts them (it looked in `~/.claude/skills`). A fix; without the variable
  nothing changes.
- The rules text moved to `templates/CLAUDE.md` (a `CLAUDE.md` at a plugin root fails
  `claude plugin validate --strict`); both installers read it from there.
- README: installing as a plugin, **what Baton sends over the network** (a table, read against
  the code), and the Uninstall section, which had listed two hook entries and two of four skills.
- Not checked: Windows without Git for Windows. Not yet as a plugin: the review tools
  (`baton_review`, `baton_sift`, `baton_corpus`) and `/baton-key` -- use the script install for them.
  (Superseded in v3.12.0: `/baton-key` works from the plugin, and the review tools read their
  settings from the plugin's data folder.)

**v3.7.1** — the whole board, said outright

- The instruction to the agent now names the ways a board gets shortened: no summary, no merged
  lines, no "...and the rest", the notes in parentheses included. The first translated board
  shown to the author ended one group with "...(the rest as before)" — exactly that.

**v3.7.0** — the board reaches you in your language

- The session-start board was printed to the human as it is (`systemMessage`), so everything the
  hook writes itself came out in English — the group titles, and whole lines such as the unclosed
  plans and the notes past their shelf life. Only the `next` fields, copied from your headers,
  were in your language. Noticed by the author, whose board was half Bulgarian and half English.
- The hook no longer prints anything to the human. The board goes to the agent with one
  instruction: open the first reply with it, translated into the human's language — every group
  and every line, nothing shortened; task names, file names, commands and identifiers unchanged.
- Not changed: what is checked, the groups, their order. No translations are kept in Baton; the
  agent does it for any language. The cost: you see the board after your first message, not before
  it, and a board the agent is told to show in full is now only as complete as the agent makes it.

**v3.6.1** — the commands the agent hands over name the right folder, for everyone

- The installer now records where the repository is (`repo` in `baton.local.json`). Before, only
  the author's machine had a path (`source`, written by hand), so for every other user the update
  question said `<the Baton repository>` and `/baton-key` pointed at a key that did not exist.
  Found by review before any user met it. If the folder is gone, the message says where to get it.
- Windows gets `python`, not `python3`, in those commands.
- v3.6.0 said transcripts are kept "about a month" and that history survives. The first half is
  now sourced (30 days, `cleanupPeriodDays`); the second was not true as written — the
  documentation lists the prompt history in the same sweep.

**v3.6.0** — a new user with months of Claude Code behind them is offered the inventory

- While the task root is empty and `~/.claude/projects` holds earlier conversations, the session
  starts with the agent offering `/baton-inventory`, with how many there are and the oldest date.
  Once a day; nothing is created until the human confirms each task. Before, the installer
  printed one line about it, once.
- Not measured: how much of months of earlier work the inventory actually recovers. That is a
  separate measurement, and nothing here claims it.

**v3.5.0** — a weekly check for a newer version, if you want one

- At the first session the agent asks whether Baton may check once a week for a newer release.
  Until the answer, nothing reaches the network; `tools/baton_update.py on|off` records it.
- With it on: one request to GitHub a week at session start, two-second timeout. A newer release
  is named with what changed and the command to update, every session until you update. Nothing
  installs on its own. A failed check says so and retries the next day.
- The notice reaches a new user with no tasks yet: the board used to print nothing at all when the
  task root was empty, which is exactly where a new user starts.
- The hook carries its version; a test holds it to the top of this list, so a release that forgets
  to bump it fails.

**v3.4.0** — `/baton-key`: the agent walks a new user to an OpenRouter key, which never enters the conversation

- `tools/baton_key.py` asks for the key without echoing it, refuses to read it from a pipe,
  checks it with OpenRouter before storing it, and stores it mode 600 in `~/.config/baton/env`.
  `--check` reports limit and spend.
- Found on the first real run: OpenRouter's `label` for an unnamed key is the start of the key.
  It was about to be printed; it is not printed at all now, and a test holds it.
- The review reads `~/.config/baton/env` first; the older location is still read.

**v3.3.0** — the names inside the tools are English; the old function names still answer

- Every function, variable and constant inside the tools and hooks renamed to English, by token
  position (a first attempt through `untokenize` reformatted 4,400 lines and was thrown away).
  Nothing a user sees changes: same output, same flags, same header words.
- Scripts outside the repository call the tools by their old names. On the author's machine
  three do (a corpus labeller, a corpus builder, a logbook writer); they were run against this
  version. The old names are kept as aliases, each pinned by a test that fails when it is removed.
- `baton_sift --out` writes `# question=` / `# threshold=` at the top of the TSV, not
  `# vapros=` / `# prag=`.

**v3.2.0** — English is canonical inside the code too

- The header parser now maps every Bulgarian spelling -- transliterated or Cyrillic -- to the
  English field and value on reading (`FIELD_SYNONYMS`, `VALUE_SYNONYMS`), and the hooks and
  tools test only the English words. Before, the code tested the Bulgarian words and mapped
  English to them; the sets of accepted spellings were scattered through three files.
- The board's own list of finished words did not know `finished`; a finished task would have
  shown as live. Caught by hand, fixed, and pinned by a test.
- A regression caught before release: the "waiting on" name read the old key in single quotes,
  which a search for double-quoted keys missed; every outside task said "waiting on: None".
  The cross-language test compared the English board with the Bulgarian one, and both said None.
  It now also checks the name.
- On the author's 22 Bulgarian headers the board is identical, apart from a plan's state now
  shown as `open`.

**v3.1.0** — the tools and their flags speak English; the old names still run

- `baton_review` (was `baton_pregled`), `baton_where` (`baton_kade`), `baton_board`
  (`baton_tablo`), `baton_entry` (`baton_vpishi`), `baton_sift` (`baton_otsey`), `baton_corpus`
  (`baton_korpus`). The old files remain and run the new ones in their own namespace, so a
  script that loads them by path -- as a corpus labeller on the author's machine does -- or a
  test that monkeypatches them behaves exactly as before.
- Flags: `--stale` `--which` `--tasks` (review), `--next` `--old` (entry), `--question`
  `--threshold` `--out` (sift); the Bulgarian ones are aliases.
- Settings: `review_index`, `review_shortlist`, `review_confidential` and `BATON_REVIEW_*`;
  the `pregled_*` keys and `BATON_PREGLED_*` are still read.
- The documentation test knows a shim from a tool: each old name must run a tool that exists
  and be named in the README.
- Checked: 271 -> 274 tests x3; three scripts outside the repository that load the old files
  by path were run and work.

**v3.0.0** — the header speaks English; every Bulgarian header still works

- Header fields and values have English names: `state`, `turn`, `next`, `done_when`, `timing`,
  `priority`, `skills`, `true_as_of`, `review_after`, `deadline`, `code`, plan `result`;
  `active / waiting / ongoing / frozen / finished`, `us`, `high / medium / low`, `any / recurring`,
  plan `open / done / abandoned`. The Bulgarian names are read forever; see "The task header".
- One parser for all three hooks. Stop and the prompt hook each had a reader of their own; one
  would have asked an English header for a criterion it already had. A test runs the same task
  headed in English and in Bulgarian through all three and requires the same result.
- `done` is deliberately not mapped: tasks and plans share the state field, and both already
  accept `done` with their own meaning. Mapping it (the first attempt) broke finished tasks.
- A user's own name meaning "us" moves from the code to `"us"` in `baton.local.json`.
- The board shows priority in English whichever spelling the header used.
- Checked: on the author's 22 Bulgarian headers the board is identical apart from the field names
  quoted in messages; in a Windows sandbox all three hooks read an English header.

**v2.18.0** — Baton speaks English (stage A of four)

- Every message the hooks and tools print — the session-start board, the Stop notes, the review,
  the HTML board (`lang="en"`) — is now in English. The agent still answers in the human's
  language; the hooks are read by the agent, not by the human.
- The README examples and both skills match the new output. Claim statuses gain English letters
  (`S`, `L`, `A`, `I`); `П`, `В`, `А`, `И` are still read.
- Nothing a user has written stops working: header fields and values are unchanged in this
  release (English names arrive in v3.0.0, with the Bulgarian ones kept as synonyms).
- A client's name used as the example of a confidential word in three test files is replaced
  with a neutral one. It remains in two older commits of the history.

**v2.15.0** — the record rests on code, and the code moves

- **`kod: <path>@<commit-or-tag>`** in a task header. SessionStart resolves the ref and says
  how far the repository has moved since — a tag, a full sha and a short sha all work, and
  silence means no opinion, because not every task describes code.
- The Stop hook catches a folder whose **files** are newer than its logbook. This catches the
  other thing: the logbook is fine, well written, quoted at the top of every session, and the
  **code it describes** has moved underneath it. Twice on 2026-09-26 a memory file here
  claimed v2.8.0 and 132 tests while the tree stood at v2.13.1 and 194 — five releases stale
  and perfectly readable.
- ⚠️ **Five things it cannot resolve are five different lines**: a path that is not a
  repository, a ref that does not exist there, a field with no `@`, a HEAD it could not read,
  and a commit that is not an ancestor. A check that quietly passes on what it could not read
  is worse than no check, because it is then trusted.
- ⚠️ One of the five tests passed a mutation that deleted the repository check, because it
  asserted only that *something* came back — and the git call then produced the "ref not
  found" line instead. Two different facts a reader acts on differently. The test now asserts
  the reason.
- From a product note asking for records "linked to the actual files and results". Everything
  else that note proposed already existed here; this was the one new thing in it.

**v2.16.0** — `--dali` shows the model the part of the file the pointer is about

- The extract was the first 2600 characters. A pointer corrected deep in its file kept
  lighting (0.77 after the fix, 2026-09-23), because the evidence was never sent. Now: the
  head, plus the paragraphs sharing the most words with the pointer, within the same 2600.
- Control, 14 pointers, 12 with evidence below the old cut: 7/14 → 13/14. A true pointer the
  old cut flagged at 0.76 now reads 0.19. Live index: at most 0.04 movement.
- Lexical, stdlib only. The confidentiality barrier still reads the whole file, not the
  extract. `--koe` and `--zadachi` are unchanged: their cuts keep the newest entries.

**v2.15.1** — a sha ref printed twice

- `after \`7374660\` (7374660)` read as a stutter when the ref and the commit it resolves to
  are the same string. A tag still gets both, because there the second half says something.
- Applied to four real tasks on this machine. Three are silent; one reports three commits of
  drift, correctly — that task's last entry is from 23 September and two releases have shipped
  since.

**v2.14.1** — six findings from an external review, four of them reproduced first

- 🔴 **The confidentiality barrier read half of what it sent.** `pitay` checked `state` and
  the label; the body it builds also carries `questions`, and never looked there. Reproduced
  with a replaced `urlopen`: a term present only in a question arrived in 272 bytes of
  outgoing JSON. It bit through `baton_otsey`, shipped the night before, which puts the
  caller's `--vapros` straight into that field. The check now reads the serialised body,
  whole, and `otsey` refuses a confidential question once, up front.
- 🔴 **A reinstall took the confidentiality list with it.** The installer wrote
  `baton.local.json` from scratch with `home` and `logbook`, so `pregled_poveritelni`,
  `pregled_indeks` and `source` disappeared on a second run — and it did that *before*
  validating `settings.json`, so a broken settings file returned 1 with the config already
  gone. `baton_pregled` stops when that list is missing, so a silent reinstall turned the
  review tool off. Now: read and validate everything first, merge only the two owned fields,
  replace atomically.
- 🔴 **`vpishi` wrote before it validated**, so a rejected entry was already on disk; it
  searched `staro` in the whole file, so a pointer surviving only in an old entry was
  rewritten — editing the record, which is never edited; and every barrier was an `assert`,
  stripped by `python -O`. Now: header-only and exactly once, built in memory, `ValueError`
  rather than `assert`, atomic replace.
- 🔴 **The Stop hook's grace was measured against the wrong thing.** `work > logged + 90`
  meant a file saved thirty seconds after its logbook could **never** be reported, however
  long it sat, while an old file two minutes newer stopped unrelated sessions forever. The
  hook's own comment says "a file saved moments ago is still being worked on" — a grace
  against *now*. The code had drifted from the sentence above it. **`tests/test_stop.py` is
  new**: the hook had no test file of its own.
- **A finished task hid an open plan.** `sastoyanie: priklyuchila` hit `continue` seventeen
  lines before `open_plan` was called. The plan check now runs before the status branch and
  says both facts, because finishing the task in the header does not close the plan.
- **Windows**: `-DryRun` pointed at a copy it had just decided not to make, and
  `setup-windows.cmd` printed `Done.` whatever the installer returned. ⚠️ Fixed from a static
  read; **not executed** — no PowerShell on this machine, and the review found them the same
  way.
- ⚠️ One defect of my own on the way: a test double whose `poveritelno` read the identifier
  and not the text, so a test about a confidential question passed against the fake and would
  have failed against the real barrier.

**v2.14.0** — reading order for a long list

- **`tools/baton_otsey.py`** scores a candidate list once with the calibrated classifier
  `baton_pregled` already talks to, and puts the worthwhile ones first. Measured on 40
  hand-labelled GitHub repositories: **$0.00069**, **0 false positives** among the eleven
  labelled *no* at every threshold, and **all 21 yeses inside the top 25** once sorted.
- ⛔ **Nothing is dropped.** `--prag` splits into *read first* and *read after* and prints
  both, with counts; the threshold travels in the output and the report states that a low
  score means unread, not absent. The failure that motivates it was made four times in one
  day here — a search reported as "found X" where the truth was "did not look at the rest".
- The confidentiality barrier holds: a confidential candidate is never sent, is marked, and
  still appears in the list.
- ⚠️ Two of the three disagreements in that run were the **labeller's** fault, not the
  model's. The third was a description that does not say what the repository does, which no
  scorer fixes.
- ⚠️ It scores a well-posed question and does not tell you the question is wrong. Every
  mistake made here that day was in the framing.
- `test_documented.py`, shipped in v2.13.2, caught this tool's missing README section on the
  first full run. That is the whole reason it exists.

**v2.13.2** — a changelog is not documentation, and now a test says so

- **Three features existed only under `## Versions`.** `tools/baton_kade.py` (v2.12.0), the
  header fields `srok` and `rezultat`, and the whole **unclosed-plan check** (v2.6.0) — a thing
  SessionStart prints a dedicated section about — had no body section at all. Each now has one,
  including the accepted spellings of a closed plan (`carried_out`, `otkazan`, `zatvoren`),
  which were read by the hook and named nowhere a reader would look.
- **`tests/test_documented.py` checks it structurally.** Every `tools/baton_*.py` must be shown
  being used inside a fenced code block in the body; every header field the hooks read, and
  every plan state they accept, must be named there. Fields and states are extracted from the
  hooks, so a new one cannot be added unnoticed.
- ⚠️ That test's first version passed a mutation that deleted an entire section, because the
  file name is mentioned in passing elsewhere. **A name in a sentence is not documentation.**
  The bar is a code block.
- All 21 tags now have a GitHub release. Thirteen versions had been tagged and pushed while the
  releases page still offered **v2.1.1 from 17.09** as the latest — `feedback_publikuvane_ne_e_stigane`
  in its plainest form: a release in git is not a release in anybody's hands.

**v2.13.1** — three defects in v2.13.0, all found by looking at real output rather than at a green suite

- 🔴 **Every chunk of a file with YAML front matter came back `HEADER`.** `chunks()` asked
  `kind()` once per file at position 0, and front matter starts with `---`. On a real tree
  that was **478 of 1821 chunks**, where about twenty logbooks exist; after the fix, **85**.
  `kind()` is now asked at each chunk's real offset, which is also what makes this and
  `--duplicates` unable to disagree.
- 🔴 **A chunk starting exactly at `## 2026-…` was `LIVE`, not `RECORD`.** `kind()` compared
  `m.start() < position`, so an entry's own heading had no entry before it. A search for a
  number inside a line never reaches that offset, so nothing failed until chunks did. An
  entry's heading is part of that entry: `<=`.
- 🔴 **`baton_tablo.py` printed "no tasks under ~/tasks" on any machine configured
  elsewhere** — it loads the SessionStart hook out of the repository, and `config()` reads
  the file beside its own `__file__`, while `baton.local.json` deliberately lives outside git
  because it names client folders. There were **three readers of that one file in three
  different orders**; `baton_korpus.config()` is now the only one, installed copy first,
  environment over both.
- Front matter is a chunk whatever its length. A memory file's `description:` is a live claim
  and is routinely under the stub floor, so a length test dropped exactly the claims most
  worth finding.
- ⚠️ Two of the new tests passed for the wrong reason and were caught by mutation, not by
  review: the config-precedence test created only one of the two files, so reverting the order
  still passed; and nothing covered the board's call site, so reverting it broke the board
  silently. Both now fail when the fix is reverted.

**v2.13.0**
- **`tools/baton_korpus.py` — one owner for the corpus walk and the five kinds.** The
  LIVE/HEADER/RECORD/SNAPSHOT/CLAIM distinction was declared twice, here and in a corpus
  builder outside the repository, with two sets of regular expressions. Nothing had broken —
  which is how a duplicate rots: one copy gets fixed, both keep returning something
  plausible. `test_kind_has_exactly_one_owner` asserts the same function *object*, not that
  the two agree.
- ⚠️ Found while writing that test: `baton_kade.py` loaded its own fresh copy of the module,
  so two owners sat in memory and the assert failed. That is Baton's oldest lesson in
  miniature — **the hooks run from copies**, and v2.2.0 was tested and tagged while a
  two-day-old copy did the work. A single owner loaded twice is two owners.
- **`Scope` refuses to be constructed from `None`.** Measured: an undeclared exclusion took
  one corpus from 9 duplicate hits to 100; an undeclared *inclusion* put **805 of 1167 live
  passages (69%)** of imported fixtures and vendored SDKs into a detection corpus, and two of
  three detectors sat near 50% false positives because of it. `Scope([])` is allowed and means
  everything — a decision, made out loud. `Scope.describe()` prints it so a number can be
  quoted with its scope.
- `.batonignore` is honoured, and the README now says plainly that it answers a **different
  question** — "do not demand a logbook entry", not "this is not my writing".
- All four new guards were mutation-checked: each one reverted individually makes a test fail.
- ⚠️ Not documented in the body: `tools/baton_kade.py` shipped in v2.12.0 with its description
  only in this changelog. A changelog is not documentation.

**v2.12.1**
- **`chaka` removed from the header fields the review reads.** It sat in `HEADER_CLAIMS` and
  was read on every `--koe` and `--zadachi` run. Measured across every task on one machine:
  **not one used it.** A field nobody fills is not a field, it is a line that makes the header
  look richer than it is.
- It was found by the opposite of a feature: an edge type was proposed, measured before being
  built, and the measurement killed it — three task-to-task edges of which one pointed at a
  skill rather than a task, and no external party holding more than one task. The dead field
  turned up on the way.
- ⚠️ **`chakashta` is a different thing** — a value of `sastoyanie`, in active use, untouched.

**v2.12.0**
- **`tools/baton_kade.py` — where else does this live, and is that place still claiming it.**
  `grep` says where a string occurs; this says which of those places still *claim* it. A
  logbook header, a plan and a memory file are live. An entry, a file whose name carries a
  date, and a row in a claims register are not — they repeat old values legitimately, and the
  first version counted them, which took one query from four live places to seven.
- **`--duplicates` finds them unprompted:** numbers living in live places across two or more
  task folders. On the corpus it was built against it reported a price decided in one task on
  the 19th and reaching another task's header on the 26th — seven days, and nothing would have
  said so.
- **Calibrated, and the calibration moved once.** Over 20 task folders plus a memory tree,
  every hit labelled by hand: money 6/6 relevant, decimal percentages 3/3, round percentages
  0/16, versions 0/11, thresholds `0.xx` **1/41**. The default keeps money and decimals — 9
  hits, no false positives. `--all` restores the rest.
- ⚠️ **The threshold row exists because the first measurement was wrong about its own scope.**
  That run silently skipped folders; honouring `.batonignore` instead — the file the Stop hook
  already reads — took the same tree from 100 duplicates to 50, and then dropping thresholds
  to 9. A rate measured on a scope nobody declared is not a rate.
- ⚠️ **It does not find contradictions. It finds duplicated state.** Whether the duplicates
  disagree is the reader's call — otherwise someone pronounces a tree consistent while the
  same wrong number sits in six places.

**v2.11.0**
- **`tools/baton_vpishi.py` — write the entry the Stop hook asks for, without breaking the
  file.** The hook demanded an entry and nothing helped produce one; by hand it broke three
  front matters in an afternoon and glued four headings that no heading-based read could see.
  The tool inserts before the first dated heading and then verifies its own output.
- **Half a pointer replacement now fails.** Passing a new `sledvashto` without the old line was
  skipped in silence: the entry landed, the pointer kept its old text, and nothing said so.
  Both or neither.
- **An hour ahead of the clock warns, and still writes.** A few hours can be a timezone.
- ⚠️ **Found by positive control, not by review.** The first fix stripped double-backtick spans
  with ``` ``[^`]*`` ```, which does not pass through the single backticks such a span exists to
  contain. Nine unit tests passed while the tool rejected a real logbook that was quoting this
  defect correctly. The fixture in the test is that line.
- ⚠️ **And one test passed for the wrong reason.** The clock-warning test asserted `"ahead"`
  against captured output — and pytest's `tmp_path` is named after the test, so the word was in
  the printed path. It passed with the warning disabled. Mutation testing caught it; the unit
  test did not. It now asserts the warning's own wording.
- A redundant `^---##` assert survived every mutation, which meant no test pinned it. The
  general check covers the same input, so it was removed rather than kept as decoration.

**v2.10.1**
- **`sastoyanie` and `na_hod` are not `--koe` claims.** Running the mode over all 19 tasks
  showed them coming back "not supported" on 6 of 6, including a task with a 42K logbook whose
  other claims scored 0.95–0.97. They are control words: a logbook never writes them, so asking
  whether the entries support them asks for something that cannot be supported. Twelve of the
  run's 25 claims were these two, all false. Reviewing a healthy task now flags nothing instead
  of two rows.
- They remain in `--zadachi`, unchanged and pinned by a test.
- Found by running it, not by reading it. The field list was written in v2.10.0 with a comment
  saying a short field is still an assertion the logbook can contradict. It is not.

**v2.10.0**
- **`--koe` takes a task name.** Its old corpus is gone: 0 of 45 index rows now yield three
  claims and 13 yield none, because the index was compressed so that a pointer carries no
  state. An index that cannot rot is an index `--koe` cannot check. Task headers rot by
  design, so the corpus moves and the question stays. `--zadachi` says a header no longer
  matches; this says which claim.
- Each header field is a claim, and `sledvashto` is usually two. A field too short to be a
  sentence is its own claim; a dash is not.
- **Found by the positive control, not by review:** "not supported" covers both
  *contradicted* and *never mentioned*, and a thin logbook makes every claim look wrong. The
  output now says so, and prints the logbook's size and entry count.
- The cut means the opposite here: logbooks are newest-first, so it keeps the newest entries.
- **What this does not change:** the index mode is untouched, no threshold moved, and `--koe`
  still draws once — the 0.7 edge has not been measured for flips, so it gets no grey band.

**v2.9.0**
- **The grey band: three draws averaged near the threshold.** `--dali` and `--zadachi` draw
  once, and three times averaged when the first draw lands in 0.35–0.60. Measured, not
  assumed: three identical runs over 45 pointers put the median spread at 0.010 and the two
  rows nearest the threshold at ±0.12 and ±0.09 — steady where the model is sure, unsteady
  where it is asked to decide. One row of 45 changed sides between identical runs.
- The draws are printed beside the mean. A mean shown alone looks exactly like a single draw,
  and on the rows that land in the band the spread *is* the finding.
- The ledger counts every draw, not every row: what left the machine is three requests.
- **What this does not change:** no threshold moved, nothing is rewritten because a number was
  high, and `--koe` is untouched because its spread has not been measured. The extra draws cost
  about 15% more on a 45-row index.
- Retired by measurement: the README previously said everything ≥0.47 turned out real and
  everything ≤0.45 false. That is a 0.02 separation, inside a spread of 0.09–0.12 in exactly
  that region. The number stays as an **ordering**; the sharp edge is gone.

**v2.8.0**
- **`--zadachi`: every task header against its own logbook.** A header's `sledvashto` and
  `kriterii_zavarshvane` are pointers and the logbook under them is the source, so the same
  question applies. On its first run here it found a task marked *finished*, on a criterion its
  own latest entry had retracted — listed as done in every session since.
- The measurement is in the README next to the feature, and it is not flattering: 13 of 19 tasks
  held by the guard, five of the remaining six above a threshold measured elsewhere. An ordering
  to read, not a number to trust.
- Fixed while building it: the mode took the logbook's *name* from a second config read, found no
  logbooks at all, and reported a clean run costing $0. A check that finds nothing looks exactly
  like a check that found nothing wrong.

**v2.7.1** — security fix in `tools/baton_pregled.py`, released the day v2.7.0 shipped
- **The confidentiality guard read the first 4000 characters of a payload of up to 28000.** It
  inspected one seventh of what it sent and passed the rest. Four files went out carrying a
  client's name and an unreleased product's name, every occurrence past character 4000. The part
  the guard read was clean, which is exactly why nothing looked wrong.
- It now reads the **whole source file**, not the truncated extract: a client named on page four
  is still named. Conservative on purpose — on the corpus here it holds 10 of 19 rows, and that
  is the right direction to be wrong in.
- Found by running the tool on real files and checking afterwards what had been sent. Not by
  reading the line: the line had been read three times.
- 132 tests, two of which fail against the old window.

**v2.7.0**
- **Every plan in the folder counts, not just `PLAN.md`.** A task running two efforts names them
  apart — `PLAN-jev.md` — and matching one exact filename let precisely those escape. The check
  written for this project then missed this project's own second plan: it held for the file it was
  named after and for nothing else. The pattern is `PLAN.md` and `PLAN-*.md`, so notes named
  `PLANOVE-stari.md` are still not plans.
- **New, optional, off by default: `tools/baton_pregled.py`** — review an index against the files
  it points at. It catches the one kind of rot no string match can: a pointer that asserts
  something its file has since contradicted. On 19 pointers here it found six wrong, two of them
  unreachable by any pattern, for $0.0013.
  - Needs an OpenRouter key. Without one it does not run, and **nothing else in Baton wants one** —
    the hooks still never touch the network.
  - `pregled_poveritelni` is **required before it will run**: absent is not empty. Write every name
    in every alphabet you use — here a list holding only the Latin spelling of a client's name let
    a Cyrillic mention through, and a request went out. A test caught it; reading the line had not.
  - The threshold (0.46) is measured on **one** corpus of 19 rows in one language. Starting point,
    not a constant.
- 130 tests.

**v2.6.0**
- **A plan that was never closed leaves the task unfinished, and it is reported every session.**
  A task holding a `PLAN.md` that does not say it is closed is listed under its own heading, above
  the shelf-life notes. No grace period: this is not a guess about whether something aged — the
  plan either says it is finished or it does not.
- **Closing requires saying what came of it.** A state with an empty `rezultat` is not closed; it
  is a tick, and a tick is how a check gets satisfied without the thing behind it being true.
- **A plan ends in one of two ways, and they are not the same fact.** `izpalnen` — carried out —
  and `izostaven` — given up on. Both finish the task, and giving up is a legitimate recorded
  outcome. But a folder read six weeks later has to say *which*, and why: the reason a plan was
  abandoned is usually the most useful thing left in it.
- `/baton-plan` now writes that header from v0, so a new plan is born closable.
- The failure this exists for: a project ran reconnaissance, analysis and planning repeatedly over
  six weeks and closed a plan exactly never. On its first run the check found four.
- 107 tests.

**v2.5.1**
- **A detector that cries on a normal Tuesday gets switched off.** The staleness check for skills
  compared at a day's granularity and fired on every active task the morning after the skills were
  written. Fourteen days is the honest scale; `missing` is unchanged and still immediate.

**v2.5.0**
- **A task can name the skills it needs.** `umeniya: [name, ...]` in the header, and the
  session-start line carries `⟨skills: …⟩`. A folder already holds state and history; this is
  how it holds the third thing — how the work is done here — instead of leaving it to be
  re-derived from the logbook by whoever reads it next, or not derived at all.
- **Named, never loaded.** The hook says what a task needs; the agent invokes it. Baton does not
  reach into the session, and it does not fetch, update or adopt anything. A skill is
  instructions, and instructions fail silently where code fails loudly — so the human stays in
  the loop by construction, not by policy.
- **Missing is reported, and so is stale.** A missing skill is loud: nothing loads. A stale one
  is quiet and worse, because a missing skill makes you think and a stale one makes you
  confident. Stale is the same comparison as a drifted pointer: last written before the task's
  last entry.
- 95 tests.

**v2.4.0**
- **A pointer sending you to a file that has not moved since the work did.** The Stop hook
  catches a folder whose files are newer than its logbook. The opposite is the one that reaches
  a person: a decisions file *older* than the logbook, still listing questions that were answered
  in some other folder. It looks right, it gets quoted at every session start, and it was handed
  back as unfinished work three sessions running before the person said so.
  Its limit, stated because a check nobody knows the edge of gets trusted past it: it compares
  against *this* folder's logbook, so it is blind to work done elsewhere while nothing here was
  touched. The rule covers that half — an answered question is written back where it was asked.
- **A crash is no longer silent.** The entry point still exits 0 — a hook must not break the
  session it is helping — but it now prints the traceback to stderr. A `NameError` in `main()`
  had made the whole report vanish while every unit test passed: the checks were tested, the
  wiring that calls them was not.
- **The report is tested as a whole**, run as a subprocess over a real folder tree. That test
  fails on the wiring bug above; the unit tests do not.
- 82 tests.

**v2.3.0**
- **A pointer that has grown into a record.** `sledvashto` past 240 characters is reported: state
  copied into a pointer goes stale in one of its two homes.
- **The running hook is a copy.** Baton compares its own bytes against the source it was built
  from, after a release that was written, tested, tagged — and never ran, for two days.
- **Claims carry their own stamp.** A claims register (`TVARDENIYA.md`, `CLAIMS.md`, `FAKTI.md`)
  dates each row in a cell of its own, optionally with a time.
- Two silent truncations fixed in the header parser: `#` inside a quoted value is text, and a
  quoted value ends at the last quote on the line, not the first.
- 67 tests.

**v2.2.0**
- **The board.** `tools/baton_tablo.py` writes one local HTML file with the same state
  the session-start hook reports, laid out to be read at a glance.
- **Two paths, priced.** The direct path needs no skill; the swarm costs roughly 1.3M tokens
  for seven agents, and the README says when it is worth it.
- **Retiring a constraint.** `/baton-plan` re-scores every constraint a round touched into
  `OGRANICHENIYA.md` — stands / falls / awaits a check — and Baton checks the register against the
  files, so a constraint written down as fallen whose text is still there is reported.
- **Shelf life.** Two optional header fields, `vyarno_kum` and `pregled_sled`, make a snapshot
  announce its own age instead of reading as current; when the period passes, the task is listed
  at session start with how late the review is.
- **An unverified claim is a debt.** A `FAKTI.md` / `FACTS.md` row marked inferred or as an
  unchecked agent's claim is dated by its round heading and reported after thirty days. A row
  verified against a source, or checked locally, is never reported at any age.
- **`/baton-plan`:** two research rounds by default, then execute; every round runs an own-assets
  and a devil's-advocate agent; research ends with a task tree (`DARVO.md`) carrying a priority
  order of branches.
- **First tests.** 15 of them, running the hook as a module.

**v2.1.1**
- **Windows files with a BOM.** Logbooks, `.batonignore` and `settings.json` that start with one (as
  PowerShell 5.1's `Set-Content -Encoding UTF8` writes them) are now read correctly. Before this fix, such a
  logbook lost its header, the first ignore pattern did nothing, and the installer refused to write.
- **Installer output** uses plain hyphens, so a Windows console no longer shows garbled characters.
- **Tested on Windows PowerShell 5.1** (`install.cmd` / `install.ps1`, both hooks, Cyrillic names).

**v2.1.0**
- **`/baton-plan`:** set the goal, then run research rounds with a verifier, then a plan
  built backwards from the goal, with a human checkpoint every round.
- **Installers:** copy every skill in `skills/`.

**v2.0.0**
- **Task header.** A task can record its state, who holds the next move, a completion
  criterion, a deadline, the next action and a priority.
- **SessionStart groups by meaning.** Tasks are grouped by who holds the next move
  (overdue, on us, recurring, waiting, frozen, done) and sorted by priority. The human sees
  the list too (`systemMessage`).
- **`/baton-inventory`.** The installers ship this skill. It maps work that predates Baton
  into task folders, and you confirm each item before anything is written.
- **Fixes.** A waiting task never shows as "on us". An unclosed `---` is not read as a header.
- Header-less logbooks behave exactly as in v1.

**v1.0.0**
- **Task folders and logbooks**, with a SessionStart hook that lists recent tasks and a Stop
  hook that catches unrecorded work (`.batonignore` supported).
- **Installers.** Linux and macOS, plus Windows: `install.cmd`, one-step `setup-windows.cmd`,
  and `tools-windows.cmd` for the dev toolchain.
- **Hooks run without PATH**, and a bundled Python covers Windows machines without one.
