# How it works

Part of the [Baton](../README.md) documentation.

## What you get

```
~/tasks/
  migrate-billing/
    LOGBOOK.md          ← what was done, newest entry first
    schema-notes.md
    export-2026-03.csv
  broken-disk/
    LOGBOOK.md
    replacement-procedure.pdf
```

**SessionStart** tells the session which task comes first, so it never opens blind.
Tasks with a header (see below) are grouped by who holds the next move and sorted by
priority. You see one English line at once (`🧭 Baton: 8 on your move, ...`); the list itself
goes to the agent, which opens its first reply with it -- whatever you write first -- translated
into your language, every group and every line. The hook does not know your language; the agent does.
What the agent gets:

```
[baton:board v3.52.0]
Baton — the tasks in /home/you/tasks, by whose move it is, then priority:

⏰ Reminders (within 14 days, or past):
- 2026-12-09, in 5 days — TLS certificate of example.com expires  (3 · broken-disk)

⏳ Waiting on YOU / can continue now:
- 1 · migrate-billing 🔴 [high] ⚠plan — decide tax_region before the run

🔁 Ongoing:
- 2 · weekly-report 🟢 [low] — Monday export

⛔ Waiting on someone OUTSIDE / blocked (for information):
- 3 · broken-disk 🟡 [medium] — zpool replace  (waiting on: new disk (delivery))

⚠ Tags on the task lines (tasks): ⚠plan (1) an open PLAN*.md: the task is NOT done until the plan says `state: done` or `abandoned`, with `result:`. The full text of each: `BATON_HOME="/home/you/tasks" BATON_LOGBOOK="LOGBOOK.md" python3 ".../hooks/baton_session_start.py" --details`

❄️ Frozen (not offered): 4 · old-scraper

✅ Finished (not touched): 5 · schema-audit

(A task's number is its own and stays: "12 is finished", "go to 12".)
```

The groups mean overdue (a deadline within 3 days), on us, recurring, waiting on someone
else, frozen and done. A task with no header falls back to the v1 line: its name, the date
of its last entry, and that entry's title.

Since v3.47.0 a task whose header has `awaiting:` (see below) is in a group of its own above
"Waiting on YOU": `📥 Waiting for YOUR acceptance`, with the path of the delivered result. Asking
the human to decide something and asking them to accept a finished result are different asks;
the second used to hide among the first. A finished or frozen task stays where it was, whatever
`awaiting:` says, and an empty `awaiting:` is no `awaiting:`. The one line in the terminal counts
these as `N to accept`.

**Open questions for the human.** A task folder may hold `QUESTIONS.md` (or `VAPROSI.md`, the name
`/baton-plan` uses). Each unchecked `- [ ] ` line in it is an open question for the human; tick it
(`- [x]`) with the answer and its date when it is answered. The task's line on the board then ends
with `(2 open questions for you in QUESTIONS.md)`: the count and the file, never the text. Only
the checkbox counts -- questions for research are written as plain lines, and a file without a
checkbox (every `VAPROSI.md` written before v3.47.0) adds nothing to the board. Decisions taken are
dated in the logbook entry that records them (`2026-11-27 — the human: keep the old export`) and,
for a task where they pile up, in a `DECISIONS.md` beside it; no hook reads that file.

The number before each task is its own: the human can say "12 is finished" or "go to 12", and
the UserPromptSubmit hook brings that task's record as if it had been named. The numbers live in
`.baton-ids.json` at the tasks root, not in the headers. SessionStart numbers a new task max + 1
(the first time, in the board's order); a number is never changed or reused, and a renamed
folder is a new task with a new number. A bare number counts only as the first word of a
message, or the last of a short one; `#12`, `№12`, `task 12` anywhere. A version, a date or a
time (`3.27.0`, `17.10`, `10:30`) names no task.

Every task is on the board with its `next:` (or `done_when:`), including one whose name or text
holds a word from `review_confidential`: that list keeps text from being sent by the review
tools, and the hooks do not read it. Shown on purpose (decided 2026-10-22, ZA-OPRAVYANE row 66).

> The board is written in English and shown to you in your language by the agent. Header
> fields and values are English; the Bulgarian names Baton started with are still read
> (see *The same header in Bulgarian* below).

**Stop** checks whether any task folder holds a file newer than its `LOGBOOK.md`. If one
does, and that file was saved during this session (after the first timestamp of its
transcript), the turn is handed back with a note naming it. The test is deliberately narrow:
a session that touched no task folder is never interrupted (the next session start sets its
messages beside the entries written then -- see *A session that touched no task folder*), and
a turn whose hand-back produced no new entry is handed back once more and then let through --
at most two per turn, by Baton's own count kept with `stop_hook_active` (since v3.29.0,
ZA-OPRAVYANE row 115; until then it was one, Baton's choice and not a limit of Claude Code, whose
cap is 8 consecutive continuations, reset by each tool call); what came of each
hand-back is counted (see `/baton-doctor`). A folder a turn let through that way is not handed
back again in the same session while its new files stay in the directories they were in then --
a background job of the session writing into `results/` every minute was handed back twice a
turn, 8+ times in an hour, for an answer already given (since v3.32.0, ZA-OPRAVYANE row 141). A
file anywhere else in the folder, or a new entry in its logbook, ends that (the directories are
those of the turn's first hand-back: when it is let through, a writer still at work has a file
too fresh for Stop to look at); it is said to the
human once, and the next session's board still lists the folder. The entry written in answer to a hand-back gets the
same quality checks as any other -- hollow, L1, L3, L4 -- on that second pass, said to the human
in one message (`systemMessage`) and never handed back again (since v3.22.0, ZA-OPRAVYANE row 55: it was the one
entry nothing checked). Older unrecorded work — from a session that ended
without its entry — is listed on the board under 📝 instead of stopping every session after
it. Without a readable transcript Stop falls back to every folder, as before v3.10.1; a resumed
session counts from its original start.

**An entry that exists is not an entry that says anything.** Since v3.16.0, when this session
changed a logbook's body, Stop also reads its newest entry and hands the turn back once per entry
if it looks hollow. It measures two things and judges nothing: the entry has at least three `###`
sections, each with text, and 200 characters or more; and it names at least one of the files
saved in the folder this session -- by name, stem, or a folder it sits in -- anywhere in this
session's entries. A conversation that touched no file is not asked to name one -- but since
v3.23.0 (ZA-OPRAVYANE row 76, after Kyle Bartlett) it is asked when its entry says it changed a
file of the folder ("Rewrote parse_date() in parser.py": the file's full name on a line with a verb
of change -- wrote, fixed, changed, updated, added, removed..., or the Bulgarian ones) and no file
of the folder was saved this session; on the author's 36 top entries, none was asked. A change
made in another repository is said in one line. **What it does not catch:** an entry with the right shape that is wrong. A full entry saying a repository was
public when it was private passes; that one was caught by a person, two hours later. Over the
logbooks on the author's machine in the ten days before release, seven top entries would have
been asked about -- short notes without sections; the agent answers in one line when one is
right as it stands.

**A claim about what is public or private is put where it gets read.** Since v3.18.0, when the
newest entry this session wrote says something is public or private -- `public`, `private`,
`publicly`, `privately`, and the Bulgarian `публичен`/`публично`/`частен`/`частно` with their
endings -- and does not open with a section for it, Stop hands the turn back once per entry and
asks for one: `### Claims to verify` (or `### За проверка`) as the **first** `###` section, one
line per claim, each checked against the source (the repository's or the page's own visibility
setting). The human reads that section instead of the prose. Adding it to the newest
entry is completing the top entry, not rewriting an older one. Not counted as a claim: a word
inside inline code (`"visibility":"PRIVATE"` pasted from a tool), a key in
cryptography (`private key`, `публичен ключ`), the public sphere (`public information`, `a public
network`, `the public`, `a private person`: the `sphere` nouns in `hooks/lang`, since v3.36.0), one
word in quotes (the word talked about, not used), and the pair named as a topic (`public/private`). "Said publicly" is left in: a
promise made in a public comment is a claim about where something is, and a list of verbs to
exclude would be fitted to one machine.

It came from the entry that motivated v3.16.0: "`gh` says StanimirTenev/market-swarm is PUBLIC",
in an entry with every section, about a repository that was private and always had been. A reader
proposed a short section of claims to verify at the top of each entry; asked for on every entry
it would be a form -- a version or a URL is in up to four entries in ten (measured 20 October) --
while a mention of visibility is in about one in eight. **What it measures:** how often the situation arises
(`fired`, lesson L3 below) and how often a listed claim proved wrong (`caught`). **What it
cannot do:** tell whether the claim is true. It puts the claim in front of a reader; a wrong
claim listed in the section passes until someone checks it. Over copies of the 34 logbooks on
the author's machine: 21 of the 195 entries since 10 October would have been asked about (165 of
1,274 in all). Read one by one, 11 of the 21 state what a repository or a page is; 5 are
borderline (a reply labelled public, twice; a note to write about something publicly; a
project required to be public; one more of the kind); 5 use the word in another sense -- public sources, public data, public contracting
authorities -- and are answered in one line.

**A claim that tests pass is listed with the command that showed it** (since v3.20.0, lesson L4
below). The same section, the same once-per-entry ask, for "tests pass", "all green", "N passed"
and „тестовете минават/минаха“: one line with the command and the result line it printed -- and,
since v3.50.0, the revision it ran on (row 156: a pass from an older revision read as the current
one's). The revision is asked for, not checked: an entry that lists the claim without it is not
handed back again. An entry
that said "did not run pytest … All tests pass." had the right shape and passed the check above;
now it is asked about. It cannot tell a true claim from a false one either. Since v3.21.0 "5/5
passes" is read as the claim too (N/N only: "3/5 passed" is a run that failed). Since v3.22.0 the
plain sentence too -- "tests are passing", "the suite passes", "CI is green", „тестове минават“
without the article, „тестовете преминаха / са зелени“ (row 60) -- and every entry the session
wrote is read, not only the top one: a claim with a clean entry written above it was never asked
(row 59; the same for L3).

**A pinned test command sets the actual result beside the claim** (since v3.21.0, ZA-OPRAVYANE
row 43, after Apurv Khare: "tests pass" should come from a hook that re-runs them). The listed
line above is the agent's word: a made-up `pytest -q: 12 passed` passes it. So a human can pin
the command once, per task folder, in `baton.local.json` (the plugin's data folder, or next to
the script-installed hooks):

```json
{"tests": {"my-task": {"command": "python3 -m pytest -q tests", "cwd": "~/src/my-repo", "timeout_s": 600}}}
```

`my-task` is the task folder's name; `cwd` defaults to the task folder, `timeout_s` to 600,
`env` (a list of variable names to pass on) to none. When
the newest entry this session wrote in that folder says tests pass, Stop starts the pinned
command **in the background, after the turn** -- detached, its output to
`baton.tests.<folder>.log` next to the settings, under its own budget -- and returns at once,
without a word (since v3.29.1: the line on every such turn read as an alarm). Only a result that
disagrees, could not say, or follows edited test files is said; a plain pass is kept in the record
and not said. Once per entry, one run at a time per folder. The verdict is
**what the runner printed, then its exit code** (since v3.23.0, ZA-OPRAVYANE rows 74, 75; it was
the exit code alone): **no tests ran** when the output says so -- pytest's "no tests ran"
(`-k` that matches nothing), pytest's summary of "N deselected" alone (every test deselected; exit
5; since v3.52.0), unittest's "NO TESTS RAN" / "Ran 0 tests", jest's "No tests found",
vitest's "No test files found", and `go test` when every package is `[no test files]` or
`[no tests to run]` -- whatever the code (`go test` exits 0 there, jest 1); otherwise 0 passed,
any other code failed; over the budget, timed out (the process group is killed); a `cwd` that is
not there, could not start. Another runner that exits 0 having run nothing is still "passed": the
output is read for these runners' sentences only. **A pass is not "passed" when the failing test was set
aside** (since v3.23.0, row 77): the runner keeps how many tests ran and how many were skipped or
xfailed (pytest's summary, unittest's `Ran N tests` and `OK (skipped=N)`, jest's `Tests:` line,
`go test -v`'s `--- SKIP`), and compares them with the **last run of the same command**: fewer
tests is "passed, with N fewer tests than the last run"; more skipped or xfailed, "passed, with N
skipped or xfailed". Both are said as "could not say", not as caught. The first run has nothing to
compare with: a skip is said, a test deleted before it is not seen. And **test files saved since
the session began** in the pin's folder (`test_*.py`, `*_test.py`, `*_test.go`, `conftest.py`,
`*.test.js`, `*.spec.ts`...) are named beside the result (row 52, after Martin Gonella): a pass
after the expected value was rewritten shows the tests as they now stand, not the claim. Since
v3.52.0 (row 278) a run that failed last time and passes now, with such files saved, says it in the
verdict itself: "passed, after test_export.py changed (the last run failed)", said as "could not
say". A test edited may be a test fixed; Baton does not decide which. The record
(`baton.tests.<folder>.json`) keeps the command, the folder it ran in, the exit code, the
duration and the last line it printed. The next Stop says the result beside the claim, once, in a
message the agent does not write; if the session ended first, the next SessionStart puts it on the
board for the agent to say in one line.
**A run that failed or ran no tests while the entry says tests pass counts as L4 caught.**

**What runs, and from where:** only the string under `"tests"` in `baton.local.json`, through
the shell (`sh -c`; `cmd /c` on Windows), as you, with **only a short list of the session's
environment variables** (since v3.22.0, ZA-OPRAVYANE row 47, after Bernard Haddad): the board's
list (`BOARD_ENV` -- path, home, temp, locale, display) without `CLAUDE_PLUGIN_DATA`, plus `USER`,
`LOGNAME`, `USERNAME`, `SHELL`, `TERM`, `VIRTUAL_ENV`, plus the names the pin lists under `"env"`
(`"env": ["DATABASE_URL"]` -- names, never values). Before, it got everything except Baton's own
variables, and three made-up identity variables (email, org ID, OAuth token) reached it. Never a
command from a logbook, from the model's words, from the repository (AGENTS.md, a Makefile) or
from the hook's arguments: the runner is told which folder, and reads the command itself. With
nothing pinned, nothing runs and L4 is as before. A pin without a `command` is said once and
nothing runs. **Limits:** the file is on disk, and an agent with write access to it can change
the pin -- every result names the command that ran, so a changed one shows, but Baton does not
stop it. The verdict is as good as the command: a pin that runs one file says nothing about the
rest. A result arrives a turn late, and a run that outlives its budget plus two minutes without a
record is said as "never finished", with nothing known about the claim. Two sessions whose Stops
see the same entry at the same moment can each start a run; the later record wins.

## The task header

A logbook can open with a small header. It is optional. With a header, SessionStart knows
what the task *means* right now, not only when it was last touched.

```markdown
---
state: active                # active | waiting | ongoing | frozen | finished
turn: us                     # who holds the next move: us (or human/user/you/agent), or who/what outside
done_when: "migration ran, row counts match"   # one sentence a person could check
timing: any                  # any | recurring | YYYY-MM-DD (deadline)
next: "decide tax_region before the run"       # the next concrete action
priority: high               # high | medium | low
skills: [db-migration]       # optional: the skills this task needs (see below)
aliases: [migration, миграция]  # optional: words people use for it, any alphabet (prompt hook)
true_as_of: 2026-03-14       # optional: when this header was last true
review_after: 30d            # optional: how long that is expected to hold (30d, 6m)
deadline: 2026-04-01         # optional: a deadline on its own line, if you prefer it there
code: ~/dev/thing@v1.2.0     # optional: the code this record rests on (path@commit-or-tag)
asked: "migrate billing before the March run, keep the old export"   # optional: the human's request, verbatim
model: sonnet                # optional: the model for subagents on this task, as the human said it
awaiting: out/report-v2.pdf  # optional: a delivered result waiting for the human's acceptance
parent: billing              # optional: the task folder this one is a sub-task of (one level)
remind:                      # optional: dated things that happen whatever we do
  - "2026-12-09: TLS certificate of example.com expires"
---
```

`asked:`, `model:` and `awaiting:` are optional, since v3.47.0, and a header without them reads as
before. `asked:` keeps the human's words so the goal is not retold until it drifts; it is one line,
in double quotes (a value is read to its last quote, so a colon, a `#` or a quote inside is kept;
unquoted, a ` #` starts a comment). `model:` is read by the agent when it starts a subagent for
this task; no hook acts on it. `awaiting:` moves the task to `📥 Waiting for YOUR acceptance`.
When the human says yes, the entry records their word and `awaiting:` is removed; when they ask
for a fix, the same. Nothing enforces either: a task marked `finished` should carry, in its
last entry, the human's word that the result was accepted -- that is a convention, not a check.

**What no hook compares** (rows 206, 208, 209, said here since v3.50.0). `asked:` is text: no hook
compares it with the change that was made -- Stop names the test files a turn touched, it does not
read a diff against the request (row 206) -- and no hook warns when an action goes against it
(row 209). Both need the meaning of the request, which a hook without a model does not have.
`awaiting:` is written by the agent only; no hook sets it when a result is delivered (row 208),
because nothing a hook sees tells a delivered result from a draft.

`deadline:` and `timing: srok:YYYY-MM-DD` are the same deadline written two ways — the hook
reads either, so a folder can keep the date where it reads best.

| `state` | meaning |
|---|---|
| `active` | in progress |
| `waiting` | waiting on someone or something external |
| `ongoing` | recurring, never finishes |
| `frozen` | parked on purpose; listed, never offered as work (`paused` too) |
| `finished` | done; listed, not touched (`done` too) |

For `turn`, anything other than `us` / `me` / `self` / `human` / `user` / `you` / `agent` (or empty)
counts as "waiting on someone else". A task waiting on someone never lands in "on us", even with a deadline. Your own name
can mean "us" too: list it under `"us"` in `baton.local.json` next to the hooks.

**The same header in Bulgarian.** Baton began as one person's tool and every field had a
Bulgarian (transliterated) name. They are read forever, so nothing written before v3.0.0 stops
working, and a header may mix the two — where both spellings of one field appear, the Bulgarian
one wins, so a half-translated header never loses what it said.

| English | Bulgarian | values |
|---|---|---|
| `state` | `sastoyanie` | active `aktivna` · waiting `chakashta` · ongoing `postoyanna` · frozen `zamrazena` · finished `priklyuchila` |
| `turn` | `na_hod` | us `nie` |
| `next` | `sledvashto` | |
| `done_when` | `kriterii_zavarshvane` | |
| `timing` | `vremevi_kriterii` | any `po_izbor` · recurring `postoyanno` |
| `priority` | `prioritet` | high `visok` · medium `sreden` · low `nisak` |
| `skills` | `umeniya` | |
| `true_as_of` | `vyarno_kum` | |
| `review_after` | `pregled_sled` | |
| `deadline` | `srok` | |
| `code` | `kod` | |
| `result` (plans) | `rezultat` | open `otvoren` · done `izpalnen` · abandoned `izostaven` |

The three hooks that read the header (SessionStart, Stop, UserPromptSubmit) share one parser, and the synonym map lives there
(`FIELD_SYNONYMS`, `VALUE_SYNONYMS`). Until v3.0.0 Stop and the prompt hook each had a reader
of their own, and one of them would have asked an English header for a criterion it already had.

The parser is deliberately small: `key: value` lines, quoted strings, `[a, b]` lists and
trailing ` #` comments. It is not full YAML, so Baton needs no dependencies. Since v3.48.0 a list
may also be written as `- item` lines right under an empty `key:` (as `remind:` above), and a
quoted item in `[...]` keeps its commas: `["2026-12-09: renew, then tell Ivan"]` is one item.
A `- ` line anywhere else is read as it always was.

## A board that reaches the agent whole

Claude Code keeps 10,000 characters of a hook's context field; past that the agent gets a path
and the first 2,000. On the maintainer's machine the board was 18,423 characters on 28.11.2026,
and the preview ended at the fourth task: the warnings below it reached the agent only if it opened the saved file. Since
v3.48.0:

**A check is a tag on its task's line.** Not a section of sentences under the groups, but
`- 7 · pricing 🔴 [high] ⚠plan ⚠I/A 27 — next move`. The tags: `⚠plan` (an open plan, below),
`⚠I/A N` (unverified claims older than 30 days), `⚠undated N`, `⚠code` (the repository moved
past `code:`), `⚠skill`, `⚠ref` (`next` names a file older than the logbook), `⚠review`
(shelf life), `⚠next` (a pointer over 240 characters), `⚠retired`, `⚠parent`, and since v3.50.0
`⚠tests`: the test command a human pinned (lesson L4) disagreed with the top entry's "tests pass" --
failed, or ran no tests -- and that entry is still the top one; a new entry ends it (row 229; until
then it was said once and kept only in `baton.tests.<folder>.json`). Since v3.51.0 also `⚠newer <file>`
(row 261): a work file in the folder is newer than the last entry -- Stop's own comparison
(`AHEAD`, filled by `unrecorded()` when the board calls it), without Stop's 90-second grace, so a
reply saved a second after the entry is named before the agent trusts `next`; the newest file is
named (cut to 40 characters), `+N` counts the rest. A message that names the task says the same
(UserPromptSubmit reads that one folder, and Stop's memory of the logbooks without writing it). One line under
the groups counts each kind present, says what it means, and gives the command that prints every
check's full sentence, as the board said it before:

```bash
BATON_HOME=~/tasks BATON_LOGBOOK=LOGBOOK.md python3 hooks/baton_session_start.py --details
```

It reads and writes nothing else (no task numbers, no memory of the logbooks), so it can be run
any number of times. Warnings that are not about one task (the running hooks differ from the
release, the ledger, a folder not read to the end) keep a line of their own, made short. An open
plan in a finished or frozen task has no line to carry a tag, so those are named in one line,
`⛔ An open plan in a finished or frozen task -- close them: ...`.

**The field never passes 9,000 characters** (`BOARD_BUDGET`), measured as Claude Code measures
it: the whole `additionalContext`, with the ID line and, in plugin mode, the rules (about 5,500
characters) in it. Over that, the board is shortened from the bottom up, one step at a time
until it fits, and `next` goes last: the finished list becomes a count, then frozen, then the
tasks without a header; then the lessons (a short line each, then one line), the ledger (its
counts and the verify command), the page and the tag legend become one short line each; then
`next` is cut to 90 characters (marked `…`) for outside tasks, then ongoing, then the rest; then
dropped, in the same order; then the groups become numbers and names, then numbers alone; last,
whole lines of the notices at the bottom go. `--details` prints the lessons, the ledger, the
page and the legend whole. A line is never cut in the middle, and a tag, a reminder
or a warning line never goes. When anything was shortened, the full board is written to
`baton.board.full.txt` in Baton's data folder (`${CLAUDE_PLUGIN_DATA}`, or beside the hooks) and
one line says so and where. If the reminders and the warning lines alone are over the budget,
they are kept and the field is over: what must be said wins over the number.

**Sub-tasks: `parent:`.** A task folder can name another as its parent: `parent: billing`. The
child stays a task like any other -- its number, its logbook, Stop, the prompt hook, the ledger
are unchanged -- but it is not a line of its own on the board: the parent's line ends with
`(+2 sub-tasks: 12, 14 ⚠plan)`, the children's numbers and their tags. A child on the human's
move (overdue, waiting for acceptance, or `turn: us`) is shown indented under its parent, and
lifts the parent into that group: a decision is never folded away. One level only. A child whose
`parent:` names no task folder here, a folder without a header, a finished or frozen task,
itself, or a task that has a parent of its own, is shown as a task of its own with `⚠parent`. A
finished or frozen child stays in its list.

**Reminders: `remind:`.** Things that happen whatever we do -- a certificate expiring, someone
else's deadline -- as `"YYYY-MM-DD: what"` items (block or `[...]` form, as above), in any task's
header, finished and frozen ones too. `⏰ Reminders` opens the board, above the groups: each item
due within 14 days, or past (`OVERDUE by 3 days`), with its task's number; further ones are only
counted (`2 later`). An item without a leading date is shown as `⚠remind`, never dropped. Only
the board reads `remind:`; the budget never shortens it.

**Freeze?** Tasks that are not on the human's move (ongoing, or waiting outside), not finished or
frozen, and whose newest dated entry is more than 30 days old are named in one line:
`💤 3 without an entry for 30+ days: ... -- freeze? (state: frozen)`. Baton never changes a
state itself; the human decides.

**The goal moved** (since v3.51.0, rows 244, 247, 253). The board keeps, per task folder, a
fingerprint of `done_when:` with its text (up to 300 characters) and a fingerprint of `next:`, in
`goals` of the session state file (`baton.state.json`). When a task's `done_when` differs from the
one the last board saw, the board says it once, in a line that is never shortened:
`🎯 done_when changed since the last board ... - 12 release: was "all 40 integration tests pass on
staging" → now "the code compiles"` (each side cut to 110 characters, three tasks named, the rest
counted). A removed `done_when` is said too. The first value seen is recorded and not said, nor is
one added where there was none; quoting and the Bulgarian key are read as the same value. `next`
changes every session and is never said: only its fingerprint is kept (row 241 may read it).
`--details` and the reminder after a compaction neither record nor use the notice up.

**The goal moved in the turn that calls the work done** (since v3.52.0, row 274). The board's line
reaches the agent, and the human only if the agent passes it on. When the entry written in a turn
says the work is done -- the header's `state` is finished, done or closed, or the entry's heading
has a word for done (done, finished, complete, shipped, ready, готов, завърш, приключ) -- and that
task's `done_when` differs from the one the last board recorded, Stop shows the human both lines
(`systemMessage`), without a block. Once a session per task and goal. A goal moved without "done"
is left to the board.

## Skills a task needs

A task folder holds two things: **state** (the header) and **history** (the logbook). It
does not hold the third — *how the work is done here*. The limits that bite, the check that
has to run after the action, the number that must not be cited: that ends up scattered
through entries, and is re-derived by whoever reads them next at the cost of reading the
whole file, or is not derived at all and a paid-for mistake is repeated.

`umeniya: [name, ...]` names what the task needs (`skills:` also works). The session-start
line then carries `⟨skills: …⟩`, and the agent invokes what it needs on entering the task.

Skills are read from `~/.claude/skills/<name>/SKILL.md`; point elsewhere with `BATON_SKILLS`
or `"skills"` in `baton.local.json`.

**Named, never loaded.** Baton says what a task needs. It does not reach into the session,
and it does not fetch, update or adopt anything. That restraint matters more here than
anywhere else it applies: a skill is *instructions*, and instructions fail silently where
code fails loudly. A library that refreshed itself from a remote source would put whatever
that source says today in charge of how the work is done today — no version, no diff, no
review.

Two things are reported, and the second is the dangerous one:

- **missing** — loud: the header asks for something that is not installed, and nothing loads;
- **stale** — quiet, and worse. A missing skill makes you think; a stale one makes you
  confident. A skill written once and re-read fifty times is exactly where knowledge goes out
  of date unnoticed. Reported when the skill was last written more than **14 days** before the
  task's last entry: a skill does not go out of date because the logbook moved yesterday, and a
  detector that cries on a normal Tuesday gets switched off, taking the real signal with it.

## A plan that was never closed leaves the task unfinished

A task holding a `PLAN.md` that does not say it is closed is reported **every session**, with no
grace period: since v3.48.0 as `⚠plan` on the task's line and a count in the line that explains
the tags (the full sentence: `--details`, above). Unlike a stale skill this is not a guess about whether something went out of date:
the plan either says it is finished or it does not.

```markdown
---
sastoyanie: izpalnen         # izpalnen (carried out) | izostaven (given up on)
rezultat: "the field went into the schema; the second proposal was dropped"
---
```

**Both endings close it.** `izpalnen` and `izostaven` are different facts, and neither is a
failure of record-keeping — a folder read six weeks later has to say which.

| ending | meaning | also accepted |
|---|---|---|
| `izpalnen` | carried out | `done`, `carried_out` |
| `izostaven` | given up on | `abandoned`, `otkazan` |
| `zatvoren` | closed, without saying which | `closed`, `priklyuchen` — kept for plans closed before the distinction existed |

**Closing requires saying what came of it.** A state with no `rezultat:` is not closed, it is a
tick — and a tick is how a check gets satisfied without the thing behind it being true.
`result:` is accepted too.

**Every plan in the folder counts, not only `PLAN.md`.** The pattern is `PLAN.md` and
`PLAN-*.md`, so a task running two efforts names them apart. ⚠️ Matching one exact filename is
what the check did first, and it missed **this project's own second plan** — the rule held for
the file it was named after and for nothing else. It is not `PLAN*`, so a folder may keep
`PLANOVE-stari.md` as notes without being told it has an unclosed plan.

> This exists because over six weeks one project ran reconnaissance, analysis and planning
> repeatedly and closed a plan **exactly never**. Nothing said so: the task looked active
> because it *was* active, and whether the plan had been carried out never came back.

## The record rests on code, and the code moves

```
kod: ~/dev/qrp-mcp@v0.18.1
kod: /home/me/work/service@8a451d5
```

The Stop hook catches a folder whose **files** are newer than its logbook. `kod:` catches
the other thing, which is quieter and lands harder: the logbook is fine — well written,
quoted at the top of every session — and the **code it describes** has moved on underneath
it.

Twice on one day in this project a memory file claimed v2.8.0 and 132 tests while the tree
stood at v2.13.1 and 194. Nothing about the record looked wrong. It was five releases stale
and perfectly readable, which is the whole problem.

SessionStart resolves the ref and says how far the repository has moved since:

> `- qrp-mcp — `kod:` qrp-mcp is **9** commits after `v0.18.1` (a1b2c3d) — the record describes
> code that has moved underneath it`

A tag, a full sha and a short sha all work. The field is optional and silence means no
opinion: not every task describes code.

⚠️ **Anything it cannot resolve is reported, never skipped.** A path that is not a
repository, a ref that does not exist there, a field with no `@`, a HEAD it could not read,
a commit that is not an ancestor — five different facts, five different lines. A check that
quietly passes on what it could not read is worse than no check, because it is then
trusted.

**At the end of a turn, too** (since v3.23.0, ZA-OPRAVYANE row 73, after Rim Elouragini: "the
file is a claim, the repo is the evidence"). Stop compares a task folder's files with its logbook;
a repository elsewhere was never looked at, so an entry saying "parser fixed and committed" passed
while the repository held no commit and an uncommitted change newer than the entry. Now, for each
logbook this session wrote in whose header has `code:`, Stop asks git what that repository holds
newer than the logbook -- uncommitted files, commits -- and names them to the human, once a session
per folder. Nothing is judged and nothing is handed back: a commit after the entry may be exactly
the one it describes. Only folders written in this session, and git gets 3 s per call; a folder
with no `code:` field, or one not written in this session, is not looked at.

## Shelf life

A record does not go wrong by being old. It goes wrong by being old and still reading exactly
like a current one. Three of those, on three consecutive days, produced this feature: a
comparison table written for one release quoted three releases later; a line marked at the time
as an inference — "auditors probably cannot take a commission" — carried as settled until
someone read the code of ethics it claimed to summarise, and found the opposite; two decisions
left live in memory for weeks after the work had gone the other way.

None of the three was a wrong fact. Each was a fact that had stopped being one.

**Two optional header fields.** `vyarno_kum` is the date the header was last true;
`pregled_sled` is how long that is expected to hold (`30d`, `6m`). When the period has passed,
the task's line at session start carries `⚠review`, and `--details` says how late it is
(before v3.48.0, a section **Past its shelf life**). Neither
field is required, and a task without them behaves exactly as it did before.

**An unverified claim is a debt.** If a task keeps a claims register — `TVARDENIYA.md`,
`CLAIMS.md`, `FAKTI.md` or `FACTS.md` — whose rows carry a status column, Baton reads it. A row
marked `I` (inferred) or `A` (an agent's claim, not independently checked) — `И` / `А` also read —
is reported once it is older than 30 days, with the count and the age of the oldest. Rows marked
anything else — checked against a source, or checked on the spot — are never reported, at any age.

A row dates itself when it can — a date, optionally with a time, in **a cell of its own** — and
otherwise takes the date of the heading above it (`## Round 2 — 2026-09-19`). Both, because a
register filled a row at a time over weeks has no meaningful block date, and a table written in
one sitting has no row dates. A row with neither cannot age; until v3.32.0 it was skipped without
a word, and since then the board counts it as undated (ZA-OPRAVYANE row 140). The date has to be its own cell: matching a date anywhere in the row
read `| last release 0.12.0 (14.08.2026) | A |` as a claim made in August, which is a date inside
the claim. A detector that fires on the wrong thing gets switched off, and then the real ones go
unread too.

The time is allowed because a day is not always fine enough. On the day this was written six
claims were made and five were falsified within it, two of them within an hour; dated only to the
day, that register says nothing about what followed what. Ageing stays in days — a debt is not
measured in hours — but the stamp keeps the order.

A status cannot live in the logbook. The logbook is a record and does not get edited, while a
status is exactly the thing that changes when someone finally checks. That is the same reason the
constraints register is a file of its own.

A debt is not an error. It is a claim that has to be paid — verified, or dropped. The one that
produced this feature was a day old when it nearly cancelled a plan; at thirty days it would have
been quoted as a fact by a session that had never seen it written.

## A pointer that has grown into a record

`sledvashto` says what the next move is. When state gets copied into it so that it is visible at
session start, the same fact now lives in two places and only one of them gets corrected. Past
**240 characters** Baton reports it: the field has stopped pointing and started holding state.

Length is a proxy and the only honest one available — a hook cannot tell a stale sentence from a
current one, but it can tell that a one-sentence field has become a paragraph, which is when the
copying happened. One memory index carried "still waiting for the paper" for five days after the
paper had arrived and been read, because the detail file was updated and the pointer was not.

## The running hook is a copy

The hooks execute from wherever they were installed, not from where they are developed. v2.2.0 of
this project shipped a whole shelf-life layer — written, tested, tagged — and it never ran: the
installed copy was two days old and 217 lines behind, and every session since had been assured by
a hook that did not contain the check. The release notes said it was live. The repository agreed.
The machine did not.

Set `source` in `baton.local.json` (or `BATON_SOURCE`) to the directory the hooks are developed
in, and Baton compares its own bytes against it and reports a difference at session start.
Without either, an install by `install.sh`/`install.ps1` is compared with the `hooks/` folder of
the repository it recorded as `repo` (since v3.29.0, ZA-OPRAVYANE row 103: the installer writes
`repo`, never `source`, so until then nothing was compared). A `git pull` without running the
installer again is reported the same way -- it is the same question. Since v3.23.0
(ZA-OPRAVYANE row 51, after Benjamin Brachert) the skills are compared too: each
`skills/<name>/SKILL.md` beside that directory against the copy in `~/.claude/skills/<name>/`.

**As a plugin** (since v3.17.0) there is no source of ours; Claude Code installs the copy. Two
questions are still answered at session start, without the network. Has Claude Code recorded
another install of Baton since this session started (`installed_plugins.json`)? Then
`claude plugin update` has taken effect on disk and not here, until a restart. And are the
running hooks, `hooks.json` and the skills (since v3.29.0, row 86) byte for byte the catalog's
copy of the same version (the marketplace clone Claude Code keeps)? A copy Claude Code did not install (`--plugin-dir`) is not
compared, and nor is a catalog that has moved to another version. If you develop Baton and run it
as a plugin, set **the variable** `BATON_SOURCE` (not `source` in the plugin's `baton.local.json`)
and the plugin's running hooks, `hooks.json` and skills are compared with your working copy as
above (since v3.23.0, row 72; until then the variable was read only by the install script's copy).

**What is not compared, as either install:** whether the catalog's copy is the newest release
(that needs the network); `baton.local.json`, which has nothing to be compared with -- it is
yours, and the review tools print its path and a hash of it instead; and the hook registration
in `settings.json` for the install script, because Claude Code merges hooks from several settings
files and a hook can read only some of them.

A hook cannot verify that it was installed. It can ask the same question somewhere it can be
answered.

## Is it running? `/baton-doctor`

```
python3 tools/baton_doctor.py
```

Installed is not running. A plugin can be installed and enabled and still never run -- no
Python 3.8+, or on Windows no Git for Windows -- and nothing on the screen says so. Since
v3.12.0 every hook leaves a heartbeat (`baton.beat.<hook>`, in the plugin's data
folder or next to the script-installed hooks), and `/baton-doctor` (`/baton:baton-doctor` as a
plugin) shows when each last finished. No heartbeat at all: **installed but not running**. It reads
only and sends nothing.

**Switched off** (since v3.23.0, ZA-OPRAVYANE row 78, after Amir Raza and Kumar V.): one line,
`"disableAllHooks": true`, in a settings file Claude Code reads turns every hook off, Baton's too,
and the doctor read the last heartbeats and said ✅. It now reads that key in the user file
(`~/.claude/settings.json`, or under `CLAUDE_CONFIG_DIR`), the project's `.claude/settings.json`
and `.claude/settings.local.json` (in the folder it is run from, and at its git repository's
root), and the managed `managed-settings.json` and `managed-settings.d/*.json`; names every file
that sets it; takes the value precedence leaves (managed > local > project > user); and when it is
true, marks each hook ⛔, says **ALL HOOKS ARE SWITCHED OFF** and exits 1. It cannot see a
`--settings` flag on the command line, nor an MDM or server-managed policy. An agent that can
write a settings file can still switch Baton off; the doctor makes that visible when asked, it
does not prevent it.

**A crash is shown, not a ✅** (since v3.20.0, ZA-OPRAVYANE row 36). Until then the heartbeat was
written before the hook did its work, so a hook that crashed still showed ✅ "last ran just now"
-- the health check proved the hook started, not that it finished. Now the heartbeat is written
after the work, and a run that raised leaves `baton.beat.<hook>.crashed` instead: the time and the
exception's class, nothing else (no message, no path). The doctor marks that hook ❌ CRASHED and
exits 1, and the next SessionStart tells the agent to say it in one line. A hook still never breaks
the session: it exits 0 either way, which is why this is the only place a crash shows.

**A run that got no event is shown, not a ✅** (since v3.52.0, row 275). An empty stdin (an EAGAIN on
the read, a broken pipe), text that is not JSON, or JSON that is not an object: every hook exited 0
and wrote its heartbeat as on a run that checked and passed. It still exits 0 and blocks nothing,
but its heartbeat now ends in `empty`, and the doctor shows ⚠️ "on an EMPTY event ... its check did
not happen". Only the last run of each hook is shown this way, and only when stdin was a pipe or a
socket, as the harness gives it: a hook run by hand with `</dev/null` is not counted.

**A run killed from outside is shown too** (since v3.21.0, ZA-OPRAVYANE row 41). A hook killed at
Claude Code's time limit (20 s; PostToolBatch 10 s as a plugin) -- SIGTERM, then SIGKILL -- wrote neither file,
and the doctor showed ✅ from the run before. Now each run writes `baton.beat.<hook>.started.<pid>`
(the time) before its work and removes it when it finishes or crashes. A mark left behind, newer
than the last finish and the last crash, whose process is gone -- or older than two minutes, past
any hook's limit -- is a run that did not finish: the doctor marks it ❌ DID NOT FINISH (killed or
timed out?) and exits 1, and the next SessionStart says it. One mark per pid, so the same hook
running in two sessions at once is not taken for a kill. **What it cannot see:** a kill followed
by a finish of the same hook is history, as a crash is; and on Windows, where a process cannot be
probed safely, a killed run shows only after two minutes.

**A turn with no end is asked about** (since v3.24.0, ZA-OPRAVYANE rows 49 and 90, after
Synthetixis). Each hook was looked at on its own, so a Stop last finished three days ago, beside
the others a minute ago, showed ✅. Now UserPromptSubmit, PostToolBatch, Stop and the new
**StopFailure** hook each add a line to `baton.turns/<session>` (the time and the event; for
StopFailure the error type, such as `rate_limit`), and the doctor asks of the last week's sessions
(the newest 20) whether the last message or tool call was followed by a Stop or a StopFailure.
One that was not is shown as ⚠️ **a turn with no end seen** -- a question, not a failure, and the
exit code does not change: Stop does not run when the human interrupts a turn, and an API error runs
StopFailure instead, which Baton did not register until this version. Claude Code ignores
StopFailure's output. Two Stops in one turn are by design (the hand-back, then the pass
with `stop_hook_active`), so Stops are not counted: any one ends the turn. **What it cannot see:**
the session the doctor runs in (`BATON_SESSION`, which the skill fills in) and a turn younger than
two minutes are left out, since they may still be going; heartbeats from before v3.24.0 hold no
session, and the check says nothing until new ones exist.

**Such a turn is named at the next session start** (since v3.40.0, ZA-OPRAVYANE row 185). When the
doctor's reading of `baton.turns` shows an open turn, SessionStart (`startup`, `/clear`, `resume`)
gives the agent one line for the human: the task, the time the turn was cut off, the task's newest
entry, and an offer to continue from there. Only the most recent such turn, and only when no other
session did anything after it. The task comes from that session's Claude Code transcript, found
beside this one's project folder by its id: the files the turn wrote, or a call naming the folder's
full path. A turn tied to no task folder or to several is not named. Nor is a session still running
in another window: since v3.40.0 UserPromptSubmit's line carries `pid=` of the Claude Code process
(read from `/proc`, so Linux only; elsewhere the check is not made), and a live process other than this one is
left alone. **Not seen:** a turn cut off in the last two minutes (the doctor's grace), and turns
under Codex and Gemini.

**Why it was cut off, when Claude Code says** (since v3.52.0, row 276). Claude Code 2.1.335 added an
`Interrupt` hook event (its changelog: it "fires when a turn is interrupted and says whether a
person, another session or the system stopped it"). Its input, as the 2.1.337 schema has it:
`source` (user, session or system), `reason` (stop, permission_denied, rewind or other) and, where
known, `via` (terminal or client); its output is ignored. The plugin registers it to
`baton_stop_failure.py`, which adds one line to `baton.turns/<session>`: `Interrupt
user/stop/terminal`, any other value written as `other`. It is not an end: the turn still had no
Stop. The line above then says who stopped it and why ("stopped by the human at the terminal (Esc or
Ctrl+C)", "...: a permission was denied"), and the doctor says it beside the open turn. Without the
event -- an older Claude Code, a turn ended by closing the terminal, the script install (given an
unknown event in a settings file, Claude Code 2.1.333 printed "Unknown hook event ... was ignored
... Fix each problem listed" in a headless run, so `install.sh` does not register it) -- both are as
before. Checked against the event's schema in the 2.1.337
build; not yet seen in a live session.

**A turn that ended on an API error leaves a stub** (since v3.40.0, ZA-OPRAVYANE row 186).
StopFailure writes `## <now> — turn ended on <error>` into the logbook of the task the turn worked
on, with the files written in that turn, through `tools/baton_entry.py` -- only when the turn ties
to exactly one task folder, as above, and only when the logbook and the tool are there. The stub is
not the entry for the work: Baton keeps the logbook's recorded time where it was, so Stop and the
board still ask for that entry. The same stub twice in a row is written once.

It also shows whether Stop's hand-back does any work -- the one number that says it (ZA-OPRAVYANE
row 27, from a question about how often the agent writes the entry only because it was made to).
Stop counts, by folder, in `baton.lessons.json`: entries the agent **wrote unasked** this session,
turns **handed back** for unrecorded work, and of those how many were **recorded after a
hand-back** and how many **passed without one** -- Stop hands a turn back at most twice (since
v3.29.0; once before), so an agent that ignores the note gets through, and until now that left no
trace. Since v3.50.0 a fourth number, **turn ended without the second Stop**: a turn interrupted
after its hand-back (by the human, or by an API error) never reached the pass that counts it, so the
three did not add up -- one short on this machine (row 228). The
next Stop counts it, and handed back = recorded after + passed + that one, for what is counted from
then on. Since v3.52.0 (row 270, a question in X: "does the hand-back count drop over time, or stay
flat?") each count is also kept under the day it happened (`days`, a year of days at most), and the
doctor adds them up by ISO week, the last twelve weeks. The totals from before have no dates and
are not spread over weeks.

And since v3.20.0, for lesson L2, how often its note was **shown** (it is said at most once every
30 minutes, and counted every time the situation arises: `fired`), and how often a shown note was
**followed by a read**: the agent's next tool calls in that session include a read -- any read, not
necessarily of what came back empty (named so since v3.32.0, ZA-OPRAVYANE row 137; it was "followed
by a check", which said more than is counted). Anything else
-- a write, or the turn ending first -- counts as not followed. **This is a proxy, not proof.** The
second read may have been planned anyway, and a sentence written without one may be right; it says
whether the next step was a read, not whether it was the right one or the note caused it.

And since v3.32.0, when each of Baton's skills was last called (ZA-OPRAVYANE row 134, Ivan
Petrakov: a skill that does not load fails silently). The PreToolUse hook is registered for the
Skill tool too, and counts a call of `baton-*` -- with or without the `baton:` prefix -- in
`baton.lessons.json` (`skills`); another skill is not counted, and nothing is said to the agent.
This is the numerator only: a skill that should have loaded and did not leaves no call to count.

And since v3.21.0, the same question for every lesson (ZA-OPRAVYANE row 44, after Sentry's
"recovery verification"): **fixed after the lesson: N of M**, per lesson. After Stop asks about an
entry -- L1 an hour off the clock, L3 a public/private claim, L4 a tests claim -- the next three
Stops look at the entry it asked about (found by its heading; since v3.23.0, row 71 -- it was the
newest entry, so a claim fixed in a session's second entry counted as not fixed; L1, whose fix
changes the heading, reads the newest) with the same test that raised the ask: the violation
gone counts as fixed (`fixed_after` in `baton.lessons.json`), still there after three Stops as not
(`not_fixed_after`). The second pass after a hand-back is one of the three, and is where the
answer usually lands. A Stop, not a turn, is what the hook can count. For L2 the line is row 40's
"followed by a read". **The same proxy:** for L1, a new entry written on top of the flagged one
counts as fixed too, and a fix made because the agent would have made it anyway looks the same.

## After compaction: the agent writes the logbook first

When Claude Code compacts a long conversation, the older part survives in the agent's context
only as a summary -- and the next compaction thins it further. A compaction can be prepared early and applied later, so the
newest messages may follow the summary word for word, unseen by it (row 184). Right after a
compaction, Baton tells the agent to write the logbook entry of every task worked on in this session
from the summary and from the messages after it (decisions and conversations count, not only files), names the task folders
holding this session's unrecorded work, and does **not** show the board again. Since v3.50.0 it
also names the session's transcript file: the lines before the compaction stay in it (seen on a
compacted session on 02.12: 970 lines before the compaction marker), so the older part can still be
searched there (row 154). That was seen in Claude Code's transcripts only, so the file is named
under Claude Code only, and only when it exists. The folders named are the ones this session's own tool calls touched, read
from the transcript as Stop reads them; a file another session saved in the same hour is not named
(row 150).

It happens at SessionStart with `source: "compact"`, not in a PreCompact hook. A PreCompact hook
can block the compaction, and one that exits 0 without blocking has its stdout used by Claude Code
as instructions for the compaction summary; its `systemMessage` is discarded
([hooks reference](https://code.claude.com/docs/en/hooks#precompact)). Baton does not ship a
PreCompact hook (yet); it speaks to the agent right after the compaction, through SessionStart.

## A session that touched no task folder

Stop judges by file times, so a turn that changed nothing in a task folder is never asked
about, and a decision made only in chat passes clean. At the next session start (`startup` or
`/clear`, not after a compaction or on `resume`), Baton reads the last other transcript in the
same project folder and puts two numbers side by side: the messages the human typed in it, and
the logbook entries whose heading falls inside its time (15 minutes' slack). Three messages or
more and no entry: the agent is told so, with the first five messages quoted, and asks the human
once whether any of it should be recorded. Said once per session.

**The same count, in the session still going** (24 October 2026): after `/clear` the question
came one context too late. Now, before the ~200k reminder lets the agent suggest `/clear`, the
agent asks the human whether anything decided only in chat should be recorded -- with the number
of messages typed since the last entry headed in this session's time, and the first five quoted.
`/clear` is suggested only after the answer. And Stop, on a turn that changed no task file, hands
the turn back once when six or more messages have been typed since that entry (twice the threshold
above: it is asked mid-session, again every six) -- never on a turn that saved a logbook, never
twice in a turn, and silent when the transcript cannot be read.

**Secret-shaped strings are masked before a message is quoted** (since v3.22.0, ZA-OPRAVYANE
row 48, after Bernard Haddad and Bachittarjeet Singh Sidhu): a fake key pasted into a message came
back verbatim in the new session's context. Now `sk-…`, GitHub (`ghp_…`, `github_pat_…`), AWS
(`AKIA…`), Slack (`xox…`), Google (`AIza…`) keys, a JWT, a private-key header, `key=`/`token=`/
`password:` and the value after it, `Bearer …`, 32+ hex characters, and 32+ base64 characters with
upper case, lower case and a digit read `[masked]` -- before the 70-character cut, so a key cut in
half is still seen whole. Shapes, not a proof: a short key of no known shape is still quoted.

A message is one the human typed: the agent's turns multiply in loops and subagents, and tool
results and command output are nobody's word. **What it cannot do:** say which task the
messages belonged to, or tell a decision from small talk -- it names the messages and the human
decides. With two windows open in the same project, "the last session" may be the other live
one. Subagent transcripts are not read. The idea is Jake Manis's (20 October 2026).

## Writing the entry

**The time in the heading is read from the clock (`date`), never typed.** On 2026-09-28 the agent
headed six logbooks' newest entries 22:30, 23:40 and "2026-09-29 00:50" at 20:04 by the clock.
Two Stop checks came from that evening, both mechanical:
- **An entry headed later than the clock** (ten minutes' slack) hands the turn back once per
  session: correct the heading. Only the newest entry is checked — it is the one the next
  session trusts.
- **A header edit is not an entry.** Stop used to compare work against the logbook's file time,
  so adding `aliases` to every header made every folder look recorded — Baton's own included,
  the evening the prompt hook shipped. It now remembers the body below the header by hash
  (`baton.bodies.json` next to the hooks); while the body is unchanged, its first-seen time
  stands. Nothing remembered yet means the file time, as before, so a first run raises nothing.
- **Before a compaction** (since v3.51.0, row 155). `hooks/baton_precompact.py` runs on
  PreCompact (manual and auto). Claude Code's hooks reference, re-read 06.12.2026: "When a
  PreCompact hook exits 0 and doesn't block, Claude Code uses its stdout as instructions for the
  compaction summary. Keep that stdout under 10,000 characters per hook." It prints plain text,
  at most 9,000 characters: keep the plan and its steps, every decision and who made it, what is
  open, the files and folders worked on; and the task folders holding this session's work that
  their logbook does not record yet (Stop's `unrecorded()` with this session's calls, its memory
  read and not written; none without a transcript). It never blocks: exit 0, or 1 when `_baton.py`
  is missing. Whether the summary follows it is the model's; that the stdout reaches it is by
  documentation, not a run of ours. SessionStart (`source: "compact"`) still asks for the entries
  right after.
- **An older entry rewritten is not an entry** (since v3.17.0). The entries are remembered one by
  one as well. A change confined to the top records the work: new entries above the newest, the
  newest one completed or its heading corrected, or -- in a logbook kept oldest-first -- one
  added at the end. A change to anything below the newest entry does not, and Stop says once
  that an older entry changed: the logbook is a record, so what was wrong gets a new entry at
  the top. **What it does not catch:** a rewrite of the newest entry itself -- by decision, it is
  the same edit as completing or correcting it -- and a rewrite by a session before this one (it
  is remembered, not reported). Since v3.51.0 (row 252) Stop also keeps a copy of each entry's
  text from the first time it sees it -- the newest 30 entries of a logbook, each cut to 4,000
  characters -- in `<memory>.texts.z` beside its memory of the logbooks (zlib-compressed JSON,
  0600, written only when it changed; 660 KB measured on a skeleton copy of the maintainer's 75 task folders), and
  the notice shows what the edit changed: up to 12 lines of `-` before and `+` now. An entry
  older than the newest 30, or first seen before v3.51.0, has no copy, and the notice says so.
  `--details` reads the copies and writes nothing.
- **History that disappears is said** (since v3.20.0, ZA-OPRAVYANE row 37). A logbook Baton had
  seen that is gone, a folder gone with it, or a logbook holding fewer entries than last time (the
  newest one deleted used to count as a change at the top, the work recorded; now it does not) --
  Stop tells the human once, in a message the agent does not write, and the board says it if
  SessionStart sees it first. So does Baton's own memory (`baton.bodies.json`) when it is gone or
  unreadable while the lessons register shows Stop has looked before: until each logbook has been
  seen again, a rewrite cannot be told from a new entry. Baton keeps no copy of a logbook. **What
  it does not catch:** both state files deleted together, and a logbook deleted from a folder
  with no other file in it (the walk does not look at such a folder). A record the agent cannot
  touch has to live outside its reach -- a remote it holds no key for, or another machine.


```
python3 tools/baton_entry.py <logbook> <entry-file> [--next NEW --old OLD]
python3 tools/baton_entry.py <logbook> --open
```

**The page of an entry** (row 117). Right after each write the tool makes
`.baton-etap.html` in the task folder and prints `HTML: <path>`: the header (`state`, `next`,
`done_when`), the entry just written, and the work files saved since the logbook was last
written (the work this entry records -- the tool has no transcript, so this is its reading of
"the files of the session"). One file, overwritten each time; its leading dot keeps Stop from
counting it. The rules have the agent ask "open it?" only at the end of a big stage -- a new
plan version, a research round, a release, a finished task -- and `--open` opens it in the
browser of the machine the agent runs on. Over SSH, or on Linux with neither `DISPLAY` nor
`WAYLAND_DISPLAY`, nothing is opened and the path is said instead; an agent on another
machine copies it with `scp` and opens it there. The entry is shown as its plain text, not
rendered Markdown. A page that cannot be made is said and never fails the write.

The Stop hook demands an entry at the top of the logbook, and until now nothing here helped
write one. So it was done by hand, and doing it by hand went wrong four times in three days.

`"\n".join(lines[:cut]) + entry` does not end in a newline when the file is `---\n## 2026-…`
with no blank line between. The result is `---## 2026-…`: the closing fence disappears, the
front matter stops parsing, and the task drops into the header-less fallback — no state, no
priority, no next move. Three logbooks in one afternoon. It was not spotted by reading them;
they look fine unless you are looking at that one fence. It was spotted by running the
session-start hook afterwards and seeing three tasks appear bare.

A later sweep found four more headings glued to the end of the previous line, in two folders —
invisible to any heading-based read, including the author's own `grep "^## "`.

So the tool inserts before the first dated heading and then checks its own output: the front
matter still parses, no heading is glued anywhere in the file, and the pointer replacement
either happened or failed loudly. `--next` requires `--old`, the old line verbatim: a
pointer that has already moved is a loud failure rather than a silent duplicate.

⚠️ It **warns** rather than refuses when the entry's own heading runs ahead of the system
clock — entries were written hours ahead because the hour was typed from memory. A few hours
can be a timezone, and a helper that refuses a write on a guess gets worked around instead of
fixed.

⚠️ A quotation is not a gluing. A logbook describing this very defect contains the broken
string verbatim, so inline code is stripped before the check. Getting that wrong is how the
first version falsely rejected a real file while nine unit tests passed — see [CHANGELOG.md](../CHANGELOG.md).

## Lessons: a mistake caught once is counted

A lesson written down as a note did not stop the mistake it was about. The hour of an entry
typed by hand was recorded as a lesson on 2026-09-23 and came back on 26.09, 28.09 and twice on
30.09 — caught by a hook every time, prevented never. So no lesson is loaded into every
session; each lives in the hook that sees its trigger, and each is **counted**: `fired` when
the situation arose, `caught` when the mistake happened. The counters are in
`baton.lessons.json` next to the hooks (in `${CLAUDE_PLUGIN_DATA}` as a plugin).

- **L1 — the hour in a heading comes from the clock** (Stop). Every new top entry is counted;
  an hour more than 20 minutes off the moment the logbook was saved, either way, is caught (the
  save time, not the time Stop runs: an entry written by another session and seen hours later is
  not late), and the agent is told
  which tool makes it impossible: `tools/baton_entry.py --title`, which stamps the time itself,
  named by its full path on this machine (the plugin's folder, or the repository the install
  script recorded) since v3.17.0. Since v3.26.0 it is also said **before** the write: the
  PreToolUse hook `baton_pretool.py`, registered only for Write, Edit and MultiEdit, reads the
  text about to go into a file named as the logbook and, when it carries a `## <date> <hour>`
  heading, tells the agent to use `baton_entry.py` instead (counted as `surfaced_before`). It
  never blocks the write and returns no permission decision -- only a note; Stop still checks after.
  Since v3.36.0 the note names the tool by its full path too, and comes only for a date and hour
  the logbook on disk does not hold yet: an edit that keeps an existing heading gets none.
  Since v3.32.0 it is registered for Bash too (ZA-OPRAVYANE row 139): every caught heading the
  transcripts here could trace (15.10, 22.10, 24.10, 07.11) was written by `python3 - <<'EOF'` or
  `sed -i`, never by Write or Edit, so the note had never run where the mistake happens. A Bash
  call that names the logbook, writes (heredoc, `>`/`>>` into it, `tee`, `sed -i`, `.write(`) and
  holds a `## <date> <hour>` heading gets the same note; a heading built from a variable
  (`## $t`) is left alone. It costs every Bash call one Python start (~70 ms measured here).
- **L2 — an empty result, or an error instead of one, is a failed read** (`baton_batch.py`,
  PostToolBatch). After a read —
  web, a shell command that searches or fetches, or an MCP tool whose name says it reads
  (`search`, `query`, `get`, `list`, `read`, `fetch`…, and no `create`/`update`/`delete`…;
  a name that says neither is left alone; in a shell command the body of a heredoc is text being
  written, not the command, and is not searched -- nor, since v3.17.0, a quoted script or string
  that `sed`, `echo`, `printf`, `awk`, `perl` or `python -c` carries; quotes that `ssh` or
  `bash -c` runs, and a `$( )` inside double quotes, still count) — returns nothing, one line reaches
  the agent before its next sentence: name the check that would have found it before saying
  something is absent. At most once every 30 minutes; counted every time (`fired`), and since
  v3.20.0 `shown` apart. Since v3.20.0 an **error that comes back instead of a result** counts
  too: a short result whose every line is an error line -- `grep: x: No such file or directory`,
  `The server returned HTTP 404`, `getaddrinfo ENOTFOUND`, `error:`/`fatal:` lines. Kept narrow on
  purpose: a result that carries anything else (a grep hit that mentions "not found", pytest
  output) is left alone, and so is `ls`/`stat` saying a path is not there -- that is the check for
  absence, not a failed read. Replayed on the 5,213 reads in the transcripts on the author's
  machine (22 October 2026): 11 new fires, each a read that returned an error (WebFetch 403/404,
  a DNS failure, an MCP 400, grep on a missing file); none was a result. **Still not seen:** a
  half-loaded page that returns navigation text -- the plausible half-result, the worse case.
  After a shown note, whether the next step was a read is counted (see `/baton-doctor`) -- a
  proxy, not proof that the note worked.
- **L3 — a claim that something is public or private is checked against the source** (Stop,
  since v3.18.0; see *What you get*). `fired`: Stop asked for the claims section -- once per
  entry, in whichever session sees it first. `caught`: **only a proven error** -- a line that
  starts `refuted:` (or `оборено:`, after an optional `- `) inside a `### Claims to verify` /
  `### За проверка` section of a newer entry, in a logbook where an older entry listed claims.
  Each such line counts once. A claim re-read and found right is not a catch, nor is "refuted"
  written anywhere else -- a heading, the prose -- nor a refutation with no listed claim below
  it. The marker is not matched to the claim's text: the line says which claim, the human
  reads it. Since ZA-OPRAVYANE row 190, two lines with the marker are not a catch either:
  `refuted: nothing` (`нищо`, `none`, `няма`, the word alone, then the end of the line or a
  punctuation mark) and a line that ends on a move to a checked status (`-- now verified`,
  `now L`, `→ В`, `— вече В`): the claim was confirmed, not refuted. On the 71 marker lines of
  the author's logbooks (26 November 2026) these drop exactly the two such lines a hand count
  found. The same holds for L5's advocate section, where such a section counts `nothing`. The
  counter does not keep the status a refuted claim had (А, И): one of the 71 lines carries it
  right after the marker, and the 13 with a status letter in brackets elsewhere on the line can
  mean the refuter's source (`(А, проверител)`), not the claim's.
- **L4 — a claim that tests pass is listed with the command that showed it** (Stop, since
  v3.20.0; ZA-OPRAVYANE row 38). The shape check passed an entry that said "did not run pytest …
  All tests pass." (Apurv Khare, 22 October 2026): it measures sections and length, not truth.
  So, as for L3: when the newest entry this session wrote says tests pass ("tests pass/passed",
  "all green", "N passed", „тестовете минават/минаха“) and its claims section at the top does not
  list that, Stop asks once per entry to list it there, with the command and the result line it
  printed. Not read as a claim: inline code (a pasted result line is the evidence), the phrase in
  quotes (talked about), "N failed, M passed" (a run that failed), „минават през“ (go through).
  Measured on the 1,347 dated entries of the author's logbooks: 25 match, all 25 a claim that
  tests passed (the first patterns matched 35; the 10 dropped were mentions). `caught` as for L3:
  a `refuted:` line about a tests claim in a later entry's claims section. It does not check that
  the command is there, nor that it ran -- it puts the claim where a reader checks it. Since
  v3.21.0 "N/N passes" counts too (row 42); measured again on the 1,382 dated entries of the
  author's logbooks: 29 match before and after the change, all claims, and the only four "N/N
  pass" in them are the phrase quoted. Since v3.22.0 (rows 59, 60) the plain sentence ("tests are
  passing", "the suite passes", "CI is green", „тестове минават“, „преминаха“, „са зелени“) and
  every entry this session wrote, not only the newest; on 1,417 dated entries 35 match, the two
  new ones both real claims („синтетичните тестове минават“, investicii-sec) that had never been
  asked. And since v3.21.0, where a human has pinned a test command
  for the folder (see *What you get*), its result is set beside the claim, and a run that failed
  or ran no tests is counted `caught` -- the one catch here that is measured, not written. `caught`
  counts both kinds, a `refuted:` line and a pinned run that disagreed, and does not tell them
  apart; a run's catch has no `fired` of its own, so "caught N of M asked" can show N above M.
- **L4 cannot see a test that passes without testing** (row 218, said here since v3.50.0). A test
  that returns before its assertion, or catches the error it should fail on, is "passed" -- to the
  runner, to the pinned command and so to L4. A pinned run's exit code says the suite ran clean,
  not that the change was tested; `tools/baton_rootcause.py` (a test that fails without the fix)
  is the check for that, run by hand.
- **L5 runs in the same session** (rows 207 and 210). The agent that wrote the text is asked to
  attack it: the same model, with the same context. Since v3.50.0 the ask carries the task's
  `done_when:` when the turn is tied to one task -- a reviewer given the brief and not the goal
  passed a v3.48.0 change that met the brief by dropping `next` from every task -- and asks the
  agent to run the check apart from the conversation where it can (a subagent given the draft,
  the goal and where the records are). That is asked, not enforced: a hook cannot start a
  session. The review tools (`baton_review.py`) still send no `done_when`.
- **Not a lesson: looping** (ZA-OPRAVYANE row 45, measured 22 October 2026, not added). The
  proposal: the same tool with the same input returning the same error three times in a row,
  then one note to change the approach. In the 26,747 tool calls of the 404 transcripts on the
  author's machine (subagents included): three in a row, 0; three within ten calls, 0, also with
  the error text ignored. Twice in a row: 4, all four the harness's own permission classifier
  refusing, and the retry was right. There is no threshold the numbers support -- at three
  nothing to test it against, at two only noise -- so it is not in Baton.

SessionStart says something only when a lesson has earned it: caught twice in 14 days (it is
not holding — propose the next rung: a check on the result, or a tool that makes the mistake
impossible), or silent for 60 days (ask whether to retire it). For L3 a catch is the opposite
fact -- a listed claim shown wrong means the section did its work -- so two of them say that,
with the two numbers, and propose nothing. The same holds for L4. For L1 both rungs exist, so
since v3.32.0 (rows 132, 139) the line names them with their counts and leaves the next one --
refusing such a write, or Stop correcting the hour itself -- to the human. A lesson that has never
fired counts its 60 days from the first session start that looked at it (row 89, v3.32.0; before,
it was never offered for retirement). A retired lesson moves to `RETIRED` beside `LESSONS`, with the
date and the reason, and a test keeps its id and text out of `LESSONS` (row 135, v3.32.0).

## The board

```
python3 tools/baton_board.py --out board.html --open
```

One local HTML file: what is on your move, what waits on someone else, what is late, and every
shelf-life warning. It reuses the hook's own parsing rather than reading the headers a second
way — two readers of one header that disagree is a defect waiting to happen, and the board is
the one that would be believed, because it is prettier.

It is generated, never edited. The logbooks are the record; this is a view of them. Nothing is
uploaded and nothing leaves the machine, which is the reason it is a file rather than a hosted
page: logbooks carry client matter, and a board is not worth sending it anywhere.

**Opened by itself at session start, if you switch it on.** Put `"board_open": true` in
`baton.local.json` and SessionStart writes the board to `baton.board.html` (next to the
settings) and opens it in the browser -- at `startup` and after `/clear`, never after a
compaction or on `resume`, which are the same work going on. Off by default: a browser that
pops up by itself is not something to switch on for anyone. Without a display (an SSH session, a
server: on Linux no `DISPLAY` or `WAYLAND_DISPLAY`, on a Mac an SSH connection) it does nothing.
It runs in a process of its own, so the session does not wait for it and a failure in it costs
nothing. That process gets only the environment variables it needs (`BOARD_ENV` in
`hooks/_baton.py`: paths, locale, Baton's settings folder, and what a browser needs to appear --
display, session bus, `BROWSER`); nothing else from the session's environment is passed to it. `"board_language": "bg"` (or `--lang bg` by hand) gives the page Bulgarian labels; the
terminal board is translated by the agent, and nobody translates a file opened in a browser.
English is the default. The idea came from
[answer-me-with-html](https://github.com/QingYunA/answer-me-with-html).

## The page: opened only when asked

Since v3.45.0 nothing opens the page by itself (from v3.43.0 to v3.44.0 SessionStart opened it once
per version; the owner decided against a browser that appears at session start). On every session
start (`startup`, `resume`, `clear`, and after a compaction) the agent's context carries one standing
line, `page_route()`: the page never opens by itself, and when the human asks for it ("open the Baton
page") the agent runs `tools/baton_page.py --open`. That reuses the install's page server or starts one
detached (its own session on Linux and macOS; `DETACHED_PROCESS`, a new process group and no window on
Windows), waits until it answers, and opens the link with the system's opener; it prints no link.
What the page says about the install (plugin or script, its catalog, how it updates) SessionStart
writes to `baton.page.conf.json` beside the identity folder at `startup` and `resume`, so a page
opened later knows it. When invitations wait, the line comes with their count (the human's line says
the count too), never their text. `BATON_PAGE=off` turns the line off; the tests use it.

The link holds a random 128-bit key and goes to the browser only, never into the agent's context
(an earlier version put it on the line at the top of the session where no browser could appear).
 The server, `tools/baton_page.py --serve`, binds 127.0.0.1 on a port the system
picks, and answers only:

- the page itself at `/<key>/`;
- `/api/...` with the key in the `X-Baton-Ticket` header, a `Host` of exactly `127.0.0.1:<port>`
  (a page on another name that resolves to this machine is refused), and for a POST, `Content-Type:
  application/json` and no `Origin` or `Sec-Fetch-Site` of another site.

The page loads nothing from anywhere (`default-src 'none'`, `connect-src 'self'` for its own
buttons), sends no referrer, and puts every string from the server on screen as text, never as
HTML. One server per install: `baton.page.json` beside the identity folder holds its pid, port,
version and key; a lock taken with `O_EXCL` lets one of two sessions starting at once start it,
and the other uses it. A server of another version gives way to the new one. It stops after 30
minutes without a request (`BATON_PAGE_IDLE` seconds). It runs with the environment of whoever
started it, the agent's command; no hook starts it any more, so the fixed list a hook passed it
(`PAGE_ENV`, v3.43.0 to v3.44.0) is gone.

Invitations and replies are signed and checked with `ssh-keygen -Y sign` / `-Y verify` in the
`baton-invite` namespace, over the exact bytes the code carries. As the probe of 21.11.2026 found:
an old `.sig` is removed before signing, `ssh-keygen` gets no input, the message reaches `-Y verify`
from a file and its output goes to a file, with a time limit; lines are `\n`. How pairing works and
what it does not protect: [the README](../README.md#the-page-and-friends).

**The box (v3.44.0).** An invitation made with the friend's Baton ID carries it (`"v": 2`, `"to"`)
and waits in `friends.json`. After every button and at its start the page server compares: if an
addressed invitation waits and `BATON_BOX` is not `off`, it opens a second `ThreadingHTTPServer` on
`BATON_BOX` (default `0.0.0.0:47800`), with a handler of its own that routes two paths and answers
404 to everything else; when none waits it closes it (the idle loop checks too, every few seconds,
so a reply the box took with no page open closes it). While it is open, a thread sends
`{"baton":"box","v":1,"id":...,"port":...}` every 5 s by UDP broadcast to port `BATON_BOX_UDP`
(47800). The server still stops after its idle time, and the box with it; the next start opens it
again. An addressed invitation older than 7 days (`BOX_DAYS`) is dropped before the box decides or
the page lists it.

- `POST /box/v1/fetch {id, pub, time, sig}`: `sig` is `ssh-keygen -Y sign -n baton-box` over
  `baton-box\n<id>\n<box's own ID>\n<time>\n`. Checked: the shape, the time within 300 s, the
  key's ID is `id`, the signature over this box's own ID (a proof made for another box fails), and the time later than the last one this box took from that ID. The answer is the
  codes of the invitations whose `to` is `id`.
- `POST /box/v1/reply {code}`: a reply (`kind` accept) of at most 8 KiB, read by `read_code()`: kept
  only if it answers an invitation waiting here whose `to` is the reply's maker.
- Limits: 30 requests a minute per source address, 10 per ID, 16 KiB a request. No log.

The page's side: the open page posts `/api/watch` every 15 s, which is not counted as use. The
first one opens a UDP listener (`SO_REUSEADDR`) on `BATON_BOX_UDP`; a box heard there in the last
30 s is listed on the page, and fetched from only when the human clicks its **Get invitation**
(`/api/fetch` with that ID). Every code fetched goes through `read_code()`, as a pasted one does, and is kept only if
it is an invitation made by the ID the box claims. Accept posts the reply to the box the invitation
came from, without a proxy and without following redirects; once the box answers OK, the friend is
mutual on this side too. Nicknames (`nick`, at most 40 characters after `clean()`) are written to
`friends.json` and read by the page only; the session hook counts invitations and reads nothing else
from that file. Across networks the code goes by a messenger: the invite and accept answers carry
`share_links()`, the message text and its `https://wa.me/?text=` and `mailto:` links, percent-encoded
with nothing left unescaped; the page sets them as `href` of links that open a new tab, and copies the
text on the click. A pasted message is searched for the `BEGIN`...`END` block, and inside it only
base64 characters count. How to use it and what it exposes: [the README](../README.md#the-page-and-friends).

**Shared tasks (v3.45.0).** `tools/baton_shared.py`, used by the agent on the human's word and by the
page's **Shared tasks** card. `create` makes `<task root>/.shared/<slug>/<logbook>` (the root and the
logbook name from `baton.page.conf.json`, which SessionStart writes, unless `BATON_HOME` is set), a
random 128-bit task ID, and a row in `shared/registry.json` beside the identity folder: the title, the
friend (who must be `mutual` or, since v3.51.0, `accepted-by-me` in `friends.json`: see below), and the paths of the logbook and of `<task>.jsonl`. The
dotted folder keeps every hook's scan (`task_folders()`, `touched()`, Stop) off it.

`accepted-by-me` counts as a friend for shared tasks since v3.51.0 (row 239, 02.12.2026): on the copy
path the side that accepted never learns that its reply arrived, so it stayed `accepted-by-me` and
could neither start nor pull a shared task. It trusted the key by its own decision, so `create`,
`pull`, `write` and its own box accept it; the other side's box still checks its own list. When
that friend's box serves a pull -- which it does only for a friend it has -- the status becomes
`mutual`.

An entry is `{"m": <canonical JSON>, "s": <ssh-keygen -Y sign -n baton-shared over m>}`; `m` is
`json.dumps(sort_keys, compact separators, ensure_ascii)` of exactly `v, kind "shared-entry", task,
author, seq, prev, time, title, text, turn`, and anything written otherwise is refused (`parse_entry()`
compares the bytes). `seq` counts the author's own entries from 1; `prev` is the sha256 of the task's
previous entry's `m` ("" for the first). The text is `plain()`: `\n` line ends, no escape sequences,
control or format characters but the tab; the title is one line. Signing and checking go through the
page's `sign()` and `verify()`: the old `.sig` removed, no input, files instead of pipes, a time limit.

The box gains two calls, with their own budget (240 requests a minute per address, 60 writes a minute
per author, 128 KiB a request):

- `POST /box/v1/shared/pull {id, pub, time, nonce, sig, since}`: `sig` over
  `baton-shared-pull\n<id>\n<box's own ID>\n<time>\n<nonce>\n`, in the `baton-shared` namespace;
  the time within 300 s, each nonce once; `pub` must be the key `friends.json` holds for `id` as a
  friend (`mutual` or `accepted-by-me`). The answer: for every task in the registry whose member is `id`, its entries from
  `since[task]` on (at most 512 KiB, `more` when cut). Tasks are found in the registry by ID; no path
  is ever built from the request.
- `POST /box/v1/shared/write {entry}`: refused, each with its own word in `why`, when it is not an
  entry (`shape`), names no task started here (`task`), its author is not the task's member
  (`member`) or no longer a friend (`friend`), hands the turn to a non-member (`turn`), its
  signature does not verify against the key in `friends.json` (`signature`), its `seq` was used
  (`replayed`) or skips one (`gap`), or its `prev` is not the hash of the task's last entry (`stale`).
  The signature is checked before the task's lock (`baton_entry._lock` on `<task>.jsonl`); under it the
  chain is checked again, the logbook is written first by `baton_entry._write_locked()` (so its own
  checks can refuse, `logbook`), with the header's `turn:` moved when the entry hands it over, and only
  then the entry is appended to `<task>.jsonl`. In the logbook the heading is built from this machine's
  clock and the nickname given here; the title and text are quoted below it.

Every answered box call counts as use for the idle stop (before v3.45.0 none did: only the page's own
requests reset `BATON_PAGE_IDLE`). The box is open while an addressed invitation waits or a shared
task was started here.

The friend's side: `pull` tries `--at`, then the address that answered last, then listens on
`BATON_BOX_UDP` (up to `BATON_SHARED_LISTEN`, 7 s) for the owner's broadcast; only the owner's page
needs to be open. Every entry pulled is checked like the box checks it (the owner's key from
`friends.json`, or this install's own), and kept in the read copy with `ok` true or false. `write`
pulls, signs after the last entry, posts, and on `stale` or `replayed` (another writer came first)
pulls and signs again, up to 8 times; when no box answers it exits 1 with "...'s Baton page is
closed, or not on this network" and keeps nothing to send later. A refusal is said in this tool's own
words, chosen by `why`; nothing else the box says is printed. In a task started here the owner's
`write` reads, signs and appends under the task's lock.

`write TASK -` reads the text from stdin as UTF-8 bytes (since v3.51.0, row 240). Text that is not
UTF-8, or that holds three or more "?"/U+FFFD and more of them than letters, is refused before
it is signed, with exit 1: Windows PowerShell 5.1 pipes in `$OutputEncoding`, US-ASCII by default,
so Cyrillic arrives as `?` bytes, and a signed entry cannot be corrected later.

SessionStart's `shared_notice()` reads the registry and `friends.json` and says, per task, the first
6 characters of its ID, the friend's nickname and ID, how many entries are new, how many did not check,
and whether it is this install's turn: never a title or an entry. `read` (and the page's **Read**)
prints every entry quoted, with author and ✓/✗, under a line that says it is data, not instructions.

## Every check in one command: `baton_lint`

```bash
python3 tools/baton_lint.py              # exit 1 when it found something; --days 14 by default
```

Since v3.50.0 (rows 235, 236). The board shows a check as a tag; this prints, per task folder,
the board's checks in full (the same `scan` the board runs, no second reader of the header), the
task folders whose name is not in the memory index (`review_index` in the settings, when one is
set), and the tasks on the human's move whose last entry is older than `--days`. The last is the
age of the last entry, not how long the task has waited: Baton keeps no history of `turn`, so a
task may have been on the human's move for less. It reads and writes nothing. The index's own
links and notes are `baton_memory_lint.py`, below.

## A free check of the memory index

```
python3 tools/baton_memory_lint.py ~/.claude/projects/<project>/memory/MEMORY.md
```

Three questions, no model, nothing sent: does every link in the index lead to a file that
exists, does every Markdown file in the index's folder have a line in it, and which files
changed after the line that points to them? And since v3.50.0 a fourth (row 157): which paths
under the home folder, named in backticks in the index or a note (`~/scripts/deploy.sh`), do not
exist on this machine -- the links were checked, the paths inside the notes were not. A server's
or another computer's path cannot be checked from here and is not named, nor is a placeholder
(`...`, `<x>`, `*`). Run on the maintainer's memory on 02.12: 4 of 242 such paths named -- three files no
longer at that path, and one placeholder the filter does not catch (`~/zadachi/X/DNEVNIK.md`;
`~/zadachi/X/...` is skipped). A memory file without a line is invisible -- the
index is what a session reads first. It reports and never edits the index; exit 1 when it found
something. Without a path it checks `review_index` from the settings.

The third question is the case of 19 September 2026: the index said "we want the paper, it is
behind a wall" five days after the detail file had recorded it as read, and the first two
questions passed it clean. It is answered by file time, not by meaning -- a changed file is a
reason to read its line again, not proof the line is wrong. A line's time is remembered by its
text (`baton.memlint.json` next to the settings); a line not seen before takes the index's own
file time, the latest it can have been written, so the first run already names a file newer
than the whole index. An edit elsewhere in the index does not reset a line; rewriting the line
does. A link to a logbook is left out: it grows under its line by design (on the author's
index all four lines first named were logbooks). `--accept` records the lines it names as
re-read. Whether a line is still *true* is the
paid [review](review-tools.md).

## Does the fix's test fail without the fix?

```
python3 tools/baton_rootcause.py main tests/test_stage_page.py tests/test_vpishi.py
```

A test written with a fix proves the fix only if it fails without it. The tool checks the base
(`main` here) out into a temporary git worktree, puts the working tree's `tests/` over it (an
uncommitted new test included), and runs each named test there and here, one pytest run each,
judged by exit code: **PINS THE FIX** (fails on the base, passes here), **DOES NOT PIN IT**
(passes on the base too), **FAILS HERE**, or **RAN NOTHING**. Exit 0 only when every test
pins the fix; the worktree is removed afterwards. Needs git and pytest. After pullboard's
"root cause control" (ZA-OPRAVYANE row 121). Its first run, on the page of an entry (row 117):
`test_stage_page.py` pinned it, and `test_vpishi.py`, which was green before the change, did not.

## Retiring a constraint

Research adds. Almost nothing retires, and a rule nobody retires goes on steering the plan from a
file no one re-reads. One project's second research round found nineteen such conflicts and
retired none of them — it produced banners.

So `/baton-plan` now ends a round by re-scoring every constraint it touched, into
`OGRANICHENIYA.md` (or `CONSTRAINTS.md`), one row each:

```markdown
| id | status | file | text |
|----|--------|------|------|
| O1 | falls  | POSITION.md | only this tool separates reading from finding |
| O2 | stands | MEMORY.md   | no commercial product on the research site |
```

Three statuses and nothing else: `falls`, `stands`, `awaits check` (the Bulgarian `пада`,
`остава`, `чака проверка` are read too). The bar for retiring is the bar for asserting — a source or a measurement, never
"it feels outdated". An inconvenient constraint is the one most likely to be true.

**Baton checks the register against the files.** A row marked fallen whose text is still in the
named file is reported at session start, because it did not fall — it was written down as having
fallen. A file the register names and that is not there is reported too: skipping it quietly is
the same defect, a rule that looks retired because nobody could check it.

On its first real run this caught two sentences that a correction pass had already been through
twice — one of them in the very document whose top carried a banner saying it was wrong.

## The logbook entry

```markdown
## 2026-03-14 17:20 — schema diff before the migration

### What was asked
Check whether the new billing schema can take the old rows without loss.

### Done
| Action | Detail |
|--------|--------|
| Diffed both schemas | 41 columns match, 2 do not: `tax_region`, `legacy_ref` |
| Counted affected rows | 8,412 of 2.1M carry a non-null `legacy_ref` |

### Result
Migration is safe for 41 columns. The two outliers need a decision before it runs.

### Corrections
Asked for a dry run on staging; ran it on a copy of production instead — staging had no
`legacy_ref` rows at all.

### Changed: old → new
`MIGRATION_BATCH`: `50000` → `10000` (the 50k batch locked the table for 40 s)

### Decided with the human
Run the migration before or after the March billing run? → "After. Nothing moves before the run."

### Open / notes
`tax_region` has no target column at all — ask before inventing one.
Do not trust `legacy_ref` being null to mean unused; 300 rows carry an empty string.
```

**Corrections** (done versus asked) and **Changed: old → new** appear only when there is
something to put in them: they are the two things a reader cannot reconstruct from the result
alone. Since v3.50.0 a third, **Decided with the human** (row 234): when the human answered a
question or chose between options, the question and their answer, one per line -- a decision
made in the chat was otherwise lost inside *Done*. The same rule: left out when there is none.
No hook reads it. **A secret never goes into an entry** — write `[secret removed]` and where it lives.

**Write it for the next agent, not for the human.** The next session has your files and
nothing else. So record what you would need to continue: what was decided and why, what was
verified and how, what is still unknown, and which mistakes were already paid for — so they
are not paid for twice.

## Ignoring files that change on their own

Some task folders hold a file that legitimately changes without needing a new logbook entry —
a live transcript, a rotating log, generated output. Drop a `.batonignore` in the task folder
(gitignore-style: one glob per line, `#` for comments) and the Stop hook skips those when
deciding whether work went unrecorded:

```
transcript.txt
*.log
build/*
```

The Stop hook also names the newest unrecorded file, so you can see at a glance what tripped it.

**A folder of data** -- downloaded filings, cloned repositories, a cache -- goes in as a line
ending in `/`. The hooks then do not walk into it at all, which is what keeps them fast: a glob
such as `build/*` still lists and checks every file under `build/`, one by one.

```
cache/                      # a folder named cache, at any depth
raw/2026/                   # this path, from the task folder
```

The task root's `.batonignore` can say the same with the task's name in front
(`investicii-sec/raw/`). In a line, `*` also crosses `/`.

**A folder bigger than 10,000 work files is not read to the end.** Every hook walks every task
folder; on 21.10.2026 one task root of ~139,000 files took SessionStart and Stop to 19 seconds
against their 20-second limit, and a hook over the limit is dropped without a word. So the walk
stops at 10,000 files, and that is never a silent pass: the board lists the folder as *not read
to the end*, and Stop says so once a session (a message, not a hand-back -- the agent cannot
settle it in that turn). Newer work further in is not seen until its data folders are named
with `dir/` lines.

**A folder that is not a task** -- photos, an archive -- goes in a `.batonignore` at the task
root, one folder name (or glob) per line. It means the same there: do not demand a logbook for
this. Such a folder is not on the board, Stop never asks about it, and the review neither expects
it nor counts it missing (it prints it as skipped). Without it, every folder in the task root is
a task, and one without a logbook is reported as one.

**A `.batonignore` saved in the same session as the work it hides is said to the human** (since
v3.22.0, ZA-OPRAVYANE row 57). Its lines apply the moment they are on disk, so an agent handed
back for unrecorded work could add `*` or the file's name and pass with no word. Stop still obeys
the line -- it may be right -- but says once a session, in a message the agent does not write,
which files saved this session it hides; the board no longer suggests it as the way out.

**Files a sync checked out are not this session's work** (since v3.30.0). A task handed over
from another machine arrives by `git pull`, and every file in it gets the time of the checkout --
git writes the logbook first, the work files a millisecond later -- so Stop called the task
unrecorded, and then the other machine's entry hollow for not naming files "saved here this
session". A sync that writes `.baton-pulled` in each task folder it changed -- a JSON object
`{"path/in/folder": st_mtime_ns}` of what it checked out -- stops that: a file whose time still
matches is skipped by every Stop check, and one changed here no longer matches and counts again.
Keep `.baton-pulled` out of git (`.gitignore`): it is the clone's own state, and a committed one
conflicts on the next pull. A `.baton-pulled` saved this session is said to the human once, like
a `.batonignore`, since it is also a way past the check. Baton itself never syncs anything.

## Logbook is not memory

They are different jobs and must not merge:

| | holds | read |
|---|---|---|
| **memory / state file** | what is **true now** — current state, live decisions, access paths | every session, automatically |
| **`LOGBOOK.md`** | what was **done** — session by session, in order, with results | when the task is picked back up |

New state replaces old state in the memory file. The logbook only ever grows. Merge the two
and you get a file that is too long to load every session and too disordered to trust.

[`docs/memory-layout.md`](memory-layout.md) covers the other half: index, one folder
per project, a short state file under 150 lines, chronology in a separate history file.

**Names before v3.1.0.** The tools, their flags and the review's settings had Bulgarian names.
They all still work: `baton_pregled` → `baton_review`, `baton_kade` → `baton_where`,
`baton_tablo` → `baton_board`, `baton_vpishi` → `baton_entry`, `baton_otsey` → `baton_sift`,
`baton_korpus` → `baton_corpus` (the old files run the new ones); `--dali`/`--koe`/`--zadachi` →
`--stale`/`--which`/`--tasks`; `pregled_indeks`/`pregled_podbor`/`pregled_poveritelni` →
`review_index`/`review_shortlist`/`review_confidential`. Before v3.3.0 the functions a script
could call had Bulgarian names too; they still answer: `vpishi(..., sledvashto=, staro=)` →
`write_entry(..., next_line=, old_line=)`, `otsey` → `sift`, `pitay` / `poveritelno` / `klyuch` →
`ask` / `held_word` / `get_api_key`, and `config()` still carries `poveritelni` beside `confidential`.

## The ledger: an older entry edited is seen

A logbook entry is a record, and is not edited. Until v3.35.0 nothing outside the session
recorded that one had been: the logbook is written newest entry on top, so it cannot be
append-only itself, and Stop's memory of it is a file the agent can delete. The ledger is a
second file that only grows -- one line per entry: the task folder, the entry's heading, the
sha256 of its text (heading and body; line endings, a BOM and trailing blank lines do not
count) and the sha256 of the line before it, a chain. It lives in a git repository of its own,
`baton.ledger` in Baton's state folder unless `ledger` in `baton.local.json` names another.
It is on by default; `"ledger": false` in `baton.local.json` turns it off -- nothing is recorded
and SessionStart says nothing of it (the repository already written stays where it is).

- **Stop** adds a line for every entry the ledger has not seen and commits -- only on a Stop
  that lets the turn through, never on one that hands it back. So a correction a hand-back asks
  for in the same turn (lesson L1's hour, a hollow entry, a claims section moved to the top) is
  recorded as corrected, not as a change. An edit in a later turn is still a change: that is
  intended, and the human decides. An entry it has seen is never recorded again, whatever its text is now, and no line
  is ever rewritten. With nothing new it reads the ledger and the logbooks and starts no
  process -- about 0.1 s more per Stop and per session start on 5 MB of logbooks (57 folders,
  2,870 entries, measured 16.11). Since 3.39.0 a line also says which host's Stop recorded it
  (`recorded_by`: claude, codex, gemini or unknown). That is the host that **recorded** the
  entry, not necessarily the one that wrote it: every Stop records every entry it has not seen,
  another agent's too, and each host keeps its own ledger unless `ledger` points them at one.
  Neither the logbook nor its format names the author.
- **SessionStart** compares the ledger with the logbooks and, when something differs, says so
  in one block: entries changed after they were recorded, recorded entries that are gone, a
  broken chain (a line that does not follow the one before, a ledger shorter than Baton last
  wrote it, a change to it that was not committed). It reports; it fixes nothing.
- **You decide.** An edit can be a mistake, a correction made in a later turn, or worse. An edit
  you accept is a new line with the entry's hash now and your reason; no line is edited:

```bash
python3 tools/baton_ledger.py verify                       # what changed, what is gone, the chain, the acks
python3 tools/baton_ledger.py ack --reason "the count in it was wrong"
python3 tools/baton_ledger.py ack --folder alpha --heading "## 2026-10-20 09:00 — first" --reason "..."
python3 tools/baton_ledger.py push                          # to the remote you added yourself
python3 tools/baton_ledger.py verify --remote               # is the remote's history still in this one
```

As a plugin, pass the state folder as the skills do (`CLAUDE_PLUGIN_DATA=...`); the block
SessionStart shows carries the whole command, paths included.

**What it does not prove.** The agent runs as you, with your files and your git access.
**The agent can run `ack` itself**, as you can, and the block SessionStart shows names the
command: that is the cheapest way past the ledger. What it cannot do is hide it -- every ack is
a line with its time and reason, listed by `verify` and in the repository's log. Read them; an
ack you did not make is the finding. The
agent can also rewrite the ledger, recompute every later line and commit, as easily as it edits
the logbook; on this machine the chain only shows a careless edit, not a deliberate one. The ledger holds
only once a copy of it is somewhere the agent cannot rewrite: a private remote you add
(`git -C <ledger> remote add anchor <address>`), pushed with `push`, that **refuses a rewritten
history** -- force-push disabled, or branch protection on the branch. A remote that accepts a
force-push is no anchor, because the agent can push as well as you can. Baton never adds a
remote and never pushes by itself; the hooks still make no network request. Also not proved:
anything about an entry before a Stop first recorded it -- an entry edited within its own turn
(across a hand-back too), or every entry that existed when the ledger started, is recorded as
it was then; an entry written in a turn that is cut short (no Stop lets it through) is recorded
at the next one; a `## ` section
without a date is not an entry and is not recorded; and the ledger keeps folder names and
headings in plain text, and each line also the task root (as `~/...` when it is under your
home, so the home path is not in it; the full path otherwise), a time and, for an ack, its reason
(the commit messages name folders and reasons); a push sends all of it off this machine. Uninstalling the plugin
without `--keep-data` deletes the state folder and the ledger in it; a pushed copy stays.
