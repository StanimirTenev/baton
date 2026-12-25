# Baton: a task logbook for Claude Code in offices and companies, enforced by hooks

**Your AI sessions end. Your work shouldn't.**

Baton is a task logbook for Claude Code, kept by hooks, for work in offices and companies as
much as for one person ([why it fits](#for-offices-and-companies)). Every task gets a folder with a
`LOGBOOK.md`. When work is newer than the logbook, a Stop hook hands the turn back and asks the
agent to write down what it did; right after compaction the agent is told to write the entry
first, from the summary and the messages after it. The next session, or the same one after
`/clear`, opens on the board of your tasks and reads the logbook first. That is the session
handoff, in plain Markdown on your disk; installed as a plugin, the hooks make no network request at all.

**It runs in Claude Code** -- the terminal, the IDE extensions, the Code tab of the desktop app.
**In a claude.ai chat the hooks do not run**: the plugin looks installed, but nothing is enforced.
The same hooks can be set up by hand under Codex CLI and Gemini CLI ([where it works](#where-it-works)).

![Baton's demo: the session-start board, a turn handed back, the entry written, the turn let through](docs/media/baton-demo.gif)

<a href="https://github.com/StanimirTenev/baton/blob/main/docs/media/baton-demo.mp4"><img src="https://raw.githubusercontent.com/StanimirTenev/baton/main/docs/media/baton-cover.png" width="360" alt="Baton's session-start board: tasks ordered by whose move it is"></a>

*34 s video (the GIF above is a 28 s cut of it): the board, a turn handed back, the entry written, the turn let through. Real hook
output, run by hand in a sandbox with made-up tasks -- no live session, and the entry was written
by hand, not by an agent. It shows the path where the entry gets written; see
[what it does not do](#measured).*

## Install

In Claude Code:

```text
/plugin marketplace add StanimirTenev/baton
/plugin install baton@baton
```

Or from a shell, as a plugin or with the install script:

```bash
claude plugin marketplace add StanimirTenev/baton && claude plugin install baton@baton
git clone https://github.com/StanimirTenev/baton ~/.baton && ~/.baton/install.sh
```

Needs Python 3.8 or later; on Windows the plugin also needs Git for Windows, and the script is
`install.cmd`. Tasks go in `~/tasks` unless you choose another. With the script, keep
the clone: the tools, the doctor too, run from it. An agent installing Baton for you reads
[docs/install.md](docs/install.md) first. Then start a new Claude Code session.

To see it before installing anything, from a clone (since v3.50.0):

```bash
python3 tools/baton_demo.py
```

It runs the real hooks on a made-up task in a throwaway folder -- the board, a turn handed back,
lesson L1 on an hour typed by hand -- with no key, no model and no session; the agent's part is
scripted. The folder, and everything the hooks keep, is deleted at the end (`--keep` leaves it).

Once you have task folders, the agent's first reply opens with your tasks, ordered by whose move
it is (example data):

```text
⏳ Waiting on YOU / can continue now:
- 1 · migrate-billing 🔴 [high] — decide tax_region before the run

🔁 Ongoing:
- 2 · weekly-report 🟢 [low] — Monday export

⛔ Waiting on someone OUTSIDE / blocked (for information):
- 3 · broken-disk 🟡 [medium] — zpool replace  (waiting on: new disk (delivery))
```

```mermaid
flowchart TD
    A["A session starts"] --> B["SessionStart hook<br/>your tasks, by whose move it is"]
    B --> C["You work; a message that names a task<br/>points the agent to its LOGBOOK.md first"]
    C --> D{"The turn ends. Stop hook:<br/>work newer than the logbook?"}
    D -- yes --> E["The turn is handed back:<br/>write the entry"]
    E --> F["LOGBOOK.md on your disk,<br/>read by the next session"]
    D -- no --> F
```

## Is it working?

The new session shows one line starting `🧭 Baton` -- with no task folders yet,
`🧭 Baton is on -- no task folders yet in ~/tasks`. That line is the confirmation; once a task
folder exists, the agent's first reply opens with the board of your tasks. No line? Run
`/baton-doctor` (`/baton:baton-doctor` as a plugin): it shows when each hook last finished,
or that it crashed.

## News

- **2026-12-25, v3.52.1** -- the board no longer goes missing on a task root with many files: each folder is walked once, and `.batonignore` lines make it faster, not slower.
- **2026-12-09, v3.52.0** -- the hand-backs by week, why a turn was cut off (Claude Code's new `Interrupt` event), a shared copy says whether it reaches the owner's signed end, a hook run that got no event is shown, a goal moved at "done" goes to you, notes before a write to Baton's own hooks and into an unread task.

- **2026-12-06, v3.51.1** -- on Windows a key made before 3.51 is repaired when it signs (owner-only with `icacls`), and tried again.
- **2026-12-06, v3.51.0** -- a moved `done_when` is said with the old beside the new, a file newer than the last entry is named on the task's line (`⚠newer`), an edited entry shows what it said, a PreCompact hook tells the summary what to keep, shared tasks fixed on Windows.
- **2026-12-02, v3.50.0** -- a demo with no key (`tools/baton_demo.py`), every check in one command (`tools/baton_lint.py`), a failed pinned test run on the board (`⚠tests`), "Where it works" says how each host was checked.
- **2026-11-29, v3.49.0** -- show the screen: a recording or a video you have becomes `zapis.md` in the task folder (`tools/baton_record.py`); every tool speaks UTF-8 on a Windows cp1252 console (issue #3); card headings as sentences.
- **2026-11-28, v3.48.0** -- the board reaches the agent whole: each check a tag on its task's line, never over 9,000 characters, sub-tasks (`parent:`), reminders (`remind:`), a freeze suggestion.
- **2026-11-27, v3.47.0** -- a delivered result waits in a group of its own on the board (`awaiting:`), open questions for you are counted from `QUESTIONS.md`, optional `asked:` and `model:` in the header, a block for agents without hooks.
- **2026-11-26, v3.46.0** -- moving to a new computer (`tools/baton_move.py`); L3 and L5 stop counting refutations that refute nothing; safer locks.
- **2026-11-24, v3.45.0** -- a task shared with a friend on one network; the page opens only when you ask for it.
- **2026-11-21, v3.44.0** -- invitations found on one network, sent by WhatsApp across networks; a nickname for each friend.
- **2026-11-21, v3.43.0** -- a page in the browser: your ID, what is new, "Update Baton", friend invitations.

Every version, with what was not checked: [CHANGELOG.md](CHANGELOG.md).

## Measured

**What it does not do**, measured on my own machine, 22–29 October 2026: the Stop hook handed
a turn back 43 times for a missing logbook entry; 29 got the entry, 14 ended without one. Baton
makes forgetting visible and hard; it does not make it impossible. Since v3.29.0 a turn that
answers the hand-back with no entry is handed back once more, and then let through.

## Where it works

| Where | Works? | How it was checked |
|---|---|---|
| Claude Code in the terminal | yes | live: the maintainer's own sessions, every day, on Linux |
| Claude Code IDE extensions | yes | by documentation: Anthropic's [platform support](https://claude.com/docs/plugins/platform-support) table says hooks load there; not run by us |
| Code tab of the Claude desktop app | yes | by documentation, the same table; not run by us |
| Claude Code headless (`claude -p`) | the hooks fire | 02.12, Claude Code 2.1.333, with a hook that only logs: SessionStart fired at start, on resume and after a manual `/compact` (`source: "compact"`). Baton's own reminder reaching the model in this mode, and an automatic compaction: not checked |
| Claude Code on the web (cloud sessions) | untested | not run |
| Claude Agent SDK | untested | not run |
| claude.ai chat (web, desktop, mobile) | **no** -- hooks are ignored, only the skills load, nothing is enforced | seen once (07.10, a desktop chat found only the skills), and the platform support table says so |
| Cowork | loads hooks, but Baton is untested there | by documentation only |
| OpenAI Codex CLI | yes, since v3.34.0 -- four of the seven hooks, set up by hand: [codex/README.md](codex/README.md) | live with a model in `codex exec` (non-interactive); the interactive CLI not run |
| Google Gemini CLI | extension; live headless session proven 17.11 (v3.38.0), interactive not yet: [gemini/README.md](gemini/README.md) | live with a model in `gemini -p` (headless); the interactive CLI not run |
| Google Antigravity CLI (`agy`) | untested | not run. Said in X on 02.12 (not checked by us): it has a SessionStart hook in `~/.gemini/config/hooks.json` and reads AGENTS.md / GEMINI.md. Whether the Gemini extension in `gemini/` runs under it is not known |
| Cursor, OpenCode, GitHub Copilot | **no hooks** -- only the rule, pasted by hand, nothing enforced: [agents without hooks](#agents-without-hooks) | not checked here: no setup for their hooks is shipped |

**Your project's AGENTS.md still loads.** Baton puts its rules in your *user* `~/.claude/CLAUDE.md`
(script install) or sends them from SessionStart (plugin), never in a project's `CLAUDE.md`. Claude
Code reads a project's `AGENTS.md` only when no `CLAUDE.md` is in the working directory or above
it, and its memory documentation lists `~/.claude/CLAUDE.md` among the files that "Don't count, and
keep loading alongside `AGENTS.md`" (code.claude.com/docs/en/memory, read 06.12.2026). A `CLAUDE.md`
of your own in a folder above the project -- your home folder, say -- does count.

**A host, not a model.** Baton works in a *host*: an agent runtime that runs hooks when a session
starts and when a turn ends -- Claude Code, Codex CLI, Gemini CLI. The hooks read what the host
sends, not which model answers: on 17.11 the same hooks ran in Claude Code with Claude Opus 5.5,
in Codex CLI with a ChatGPT login, and in Gemini CLI with Gemini 3 Flash preview and 3.1 Pro
preview, and under each host the board reached the model; each model then read the logbook
itself. Whether a model follows the board and the hand-back is the model's; that it receives
them is the host's. **A chat in a browser runs no hooks**, so Baton enforces nothing there --
claude.ai, ChatGPT or Gemini on the web get no board, no hand-back and no logbook check.

**In a claude.ai chat nothing warns you:** the plugin looks installed and the skills load,
but no hook runs ([platform support](https://claude.com/docs/plugins/platform-support)).
A plugin added from the directory on claude.ai reaches Claude Code at its next session start.

### Agents without hooks

In Cursor, OpenCode, GitHub Copilot, or Codex CLI and Gemini CLI before their hooks are set up,
Baton's hooks do not run. **Nothing is enforced there**: no board, no hand-back, no check that an
entry was written. What is left is the rule, which the agent may follow or skip. To give it the
rule, paste this into the project's `AGENTS.md` (or the agent's own rules file):

```markdown
## Task logbooks (Baton)
- Every task is a folder in ~/tasks/ with a LOGBOOK.md; the newest entry is on top.
- Before working on a task, read its LOGBOOK.md: the header (state, turn, next) and the entries on this topic.
- After the work, add an entry at the top: `## YYYY-MM-DD HH:mm — <title>`, the time read from `date`,
  then what was asked, what was done, the result, and what is still open.
- A new task is a new folder with its own LOGBOOK.md; its files live in that folder.
- At a checkpoint, ask the human and wait; never decide for them. Never write a secret into an entry.
```

Cursor, OpenCode and Copilot are untested with it. The full rules, the text the installer puts in
`CLAUDE.md`, are [codex/AGENTS.md.snippet](codex/AGENTS.md.snippet); they describe the hooks too,
so use them where the hooks run.

The skills can be copied into such an agent with the third-party `skills` CLI (skills.sh), which
has install telemetry of its own:

```bash
npx skills add StanimirTenev/baton -s baton-task -s baton-plan -a codex
```

Checked on 27.11.2026 with `skills` 1.9.1: it found Baton's five skills (`baton-record` came later) and copied the two named
into `.agents/skills/` for Codex. Whether a given agent then loads and follows them was not
checked. The other skills (`baton-doctor`, `baton-inventory`, `baton-key`, `baton-record`) run Baton's hooks'
state or its tools, which the CLI does not copy, so they are left out.

## For offices and companies

- **Local.** Installed as a plugin, the hooks make no network request: the logbooks stay on your
  company's machines. Only tools you run by hand send anything (the review tools to OpenRouter,
  a ledger push to your own remote): [what Baton sends over the network](#what-baton-sends-over-the-network).
- **Readable without Baton.** Each task's logbook is plain Markdown in its folder: a colleague or
  a manager reads it in any editor, and a task folder handed to someone else carries its record.
- **A ledger.** A git record of every logbook entry; an edited or removed entry is reported at the
  next session start. On one machine it shows a careless edit, not a deliberate one; a copy
  pushed to a remote that refuses a rewritten history is an audit trail
  ([the ledger](#the-ledger-an-older-entry-edited-is-seen)).
- **MIT.** Free for commercial use.

Each machine keeps its own task folders and its own board; Baton does not sync them
([what it does not solve](docs/why.md)).

## FAQ

**How is this different from rules in `CLAUDE.md`?** A rule in `CLAUDE.md` is advice the agent
may skip; a hook is not. Claude Code runs Baton's hooks when a session starts and when a turn
ends, whatever the agent decides. Baton installs its rules too; the hooks are what hold them.

**How is this different from a memory plugin?** A memory store keeps what is true and brings it
back when it seems relevant. A logbook keeps what was done, task by task: dated entries, newest
on top, and the next step in the header. Baton does not choose what to remember or summarise it
for you; the agent writes each entry, you can read and edit every one, and the Stop hook checks
that it was written. The two fit together: [memory layout](docs/memory-layout.md).

**How is this different from a planning-files plugin?** Plan files keep the agent on course
within the work in progress. A task folder outlives it: weeks later, in another session, the
logbook says what was done, what was decided and whose move it is. A plan can live in the task
folder; Baton checks that the record is newer than the work.

## Documentation

- [Install in detail](docs/install.md) -- before installing, plugin or script, Windows and USB, updates, configuration
- [Skills](docs/skills.md) -- `/baton-inventory`, `/baton-task`, `/baton-plan`, and when a swarm is worth it
- [How it works](docs/how-it-works.md) -- the board, the task header, the hooks, `/baton-doctor`, lessons, the logbook entry, `.batonignore`, the ledger
- [Review tools](docs/review-tools.md) -- the optional review of an index against its files, duplicated state, reading order, the corpus
- [Memory layout](docs/memory-layout.md) -- where an agent keeps what is true, beside the logbook of what was done
- [Why this exists, and what it does not solve](docs/why.md)
- [Codex CLI](codex/README.md) -- the same hooks under OpenAI Codex: setup, trust, what does not run there
- [Gemini CLI](gemini/README.md) -- the same hooks as a Gemini CLI extension: setup, the doctor, what does not run there
- [Languages](hooks/lang/README.md) -- the words the hooks recognise, one file per language

Below: [The page and friends](#the-page-and-friends), [The ledger](#the-ledger-an-older-entry-edited-is-seen), [Show the screen](#show-the-screen-a-recording-into-the-task-folder), [Moving to a new computer](#moving-to-a-new-computer), [Uninstall](#uninstall), [What Baton reads, writes and injects](#what-baton-reads-writes-and-injects), [What Baton sends over the network](#what-baton-sends-over-the-network), [Versions](CHANGELOG.md).

## The page and friends

Baton has a page of its own in your browser: this install's ID with a copy button, what is new in
this version, an **Update Baton** button, and your friends. **It opens only when you ask for it**:
say "open the Baton page" and the agent runs `tools/baton_page.py --open` (every session start tells
the agent that command, and that the page never opens by itself). Since v3.45.0 nothing opens or
starts it at session start. The link goes to the browser only: the agent never gets it, because the
page's buttons are yours.

The page is served by `tools/baton_page.py`, which ships with Baton (Python's own library only). The
page listens on 127.0.0.1 only (the box for invitations, below, is another listener that never serves it), on a port the system picks, and answers only a request that carries the
random 128-bit key from its link, a `Host` of `127.0.0.1:<port>`, and, for a button (POST), no other site's `Origin`.
**That key stops other web pages in your browser from pressing the buttons; it does not stop a
program running on this machine as you**, which can read the key from the state file. One server per
install, reused by every session; it stops by itself after 30 minutes without a request.

**Update Baton.** As a plugin, a click runs Claude Code's own two commands, `claude plugin
marketplace update <catalog>` and `claude plugin update baton@<catalog>`, shows their output and asks
you to restart the session. Nothing runs without the click. Installed by script, or as a Gemini or
Codex clone, the page shows how that install is updated and runs nothing.

**Friends.** There is no server of ours and no directory. Since v3.44.0 an invitation waits on your
own machine, in a small **box**, for the one Baton ID it is for; your friend's page fetches it and
answers it. A code to copy by hand still works.

1. **Invite a friend** takes their Baton ID (they find it on their own page), a **nickname** for them
   and an optional text of up to 140 characters. It makes an invitation with your ID, your public key,
   the text, their ID, the time and a random number, signed with this install's key (`ssh-keygen -Y
   sign -n baton-invite`), and keeps it in your box. Without their ID you get the code to send
   yourself, in the form v3.43 reads.
2. **Your box opens by itself** while an invitation with an ID waits and the page's server runs, and
   closes when none waits. Such an invitation waits 7 days (the page shows until when; Cancel ends it
   sooner), then it is dropped. The
   page server listens on port 47800 of this machine's addresses (`BATON_BOX=<ip>:<port>` to choose,
   `BATON_BOX=off` never), and every 5 s says on the local network, by UDP broadcast, "a Baton box,
   this ID, this port". On the same network your friend's page, while open, hears that and shows
   "BTN-... (nearby)" with a **Get invitation** button: nothing is typed, and no box is asked before
   that click. **Across networks the code goes by a messenger you already use.** After
   **Invite**, the message (one line, "BTN-... invites you to be friends on Baton", and the code) is
   on the clipboard, with a big **Send on WhatsApp** button (`wa.me/?text=...`: WhatsApp opens with
   the message ready and you pick the contact), **Email** and **Copy**. Your friend presses **Paste
   invitation**, which reads the clipboard on that click, or pastes into the box below it; the code
   is found inside whatever the messenger put around it (names, times, a mail's `> `).
3. Their page fetches with a proof that it holds the key of the ID the invitation is for (`ssh-keygen
   -Y sign -n baton-box` over that ID, your box's ID and the time, so it is good at your box only, within 5 minutes, each proof used once). It checks
   every code itself, never trusting the box: the signature against the key in the code, the key
   against the ID it claims, and that the invitation is for this install. It shows your ID and text, as
   plain text, links not clickable. **Accept** (with a nickname for you) or **Ignore**; ignoring tells
   nobody.
4. Accepting an invitation fetched from your box posts a reply, signed the same way and naming your
   invitation, back to that box. Your box keeps it only if it answers an invitation waiting there, from
   the ID it was for, once. Then you are friends on both sides. An invitation that came by a messenger
   is answered the same way back (or when your box cannot be reached): their page puts the reply on
   the clipboard with the same WhatsApp, Email and Copy buttons, and you paste it on yours.
   Until then their side shows you as accepted, not yet friends; since v3.51.0 they can already
   start a shared task with you, and the first pull from your box marks you friends there too.

**Nicknames** are yours: up to 40 characters of plain text, shown as "nickname (BTN-...)", changed
with **Rename**. They are kept in `friends.json` only: never in a code, never sent, never in the
agent's context. **Remove** stops new things only: what a friend already has stays with them. The
agent hears how many invitations wait (`👥 1 invitation waiting`), never their text. Without a browser:

```
python3 tools/baton_page.py --invite "Hi, it's Ana"   # prints an invitation code (no box: you send it)
python3 tools/baton_page.py --accept CODE             # accept an invitation (prints the reply), or take in a reply
python3 tools/baton_page.py --open                    # open the page; the link is not printed
python3 tools/baton_page.py --serve --no-open         # run the page here and print its link, for a demo
```

`--accept` does not print an invitation's text; the page shows it. These two commands never open the
box or reach one. The server stops after 30 minutes without use, and closes your box with it;
`--open` starts it again, and the box with it. The agent is told that command at every session start
(never the link), so "open the Baton page" is enough. **A reply to your invitation comes in only while
the page's server runs** (your box takes it then), or when it is pasted on the page.

**What the box exposes.** To anyone who reaches the port: two calls, fetch and reply (since v3.45.0
also a shared task's pull and write, [below](#shared-tasks-on-one-network)), and a 404 for
everything else; never the page or its buttons, which stay on 127.0.0.1 behind their key. A fetch gives
an ID only the invitations addressed to it, after the key proof. At most 30 requests a minute from one
address and 10 for one ID; a request is at most 16 KiB. It writes no log. What it does **not** hide:
the box speaks plain HTTP, so on a shared network others can read an invitation's text and see who
invites whom; the broadcast says your ID to the local network while the box is open. **A messenger
only carries signed codes**: WhatsApp (Meta) or the mail provider sees the code and its note text
(your ID, your public key, the text, their ID), and nothing else leaves the machine; your nicknames
never do. The first time it listens, Windows and macOS may ask whether Python may accept
connections: allow it for private networks only. What pairing does **not** protect:

- **The ID is 60 bits**, short so it can be read aloud. The code carries the whole key, and the ID is
  checked against it, but compare IDs over a channel you trust: someone who can change the code on its
  way can put in their own.
- **Your friend's agent is your friend's.** Whatever of yours reaches their machine (since v3.45.0, the
  entries of a shared task) their agent may read and send to its own provider, under their account.
- **On disk the text is plain.** `friends.json` is readable by any program running as you, the
  agent's own tools included; Baton only never puts it in the agent's context.
- The signature says who made a code, not that its text is safe. Since v3.45.0 friends share tasks
  (below); nothing else uses them.

### Shared tasks, on one network

A task you share with a friend lives **on your machine only, in one logbook**: whoever starts it owns
it. Your friend's Baton reads it and writes to it through your box, so it works while your Baton page
is open (its server runs the box) and you are on the same network. No cloud, no server of ours, no
messenger. You ask in words; the agent runs the tool:

```
python3 tools/baton_shared.py create "Office move" --with Ivan   # "start a shared task Office move with Ivan"
python3 tools/baton_shared.py list                               # the shared tasks here: counts only
python3 tools/baton_shared.py pull                               # your friend: "what's new in the shared task"
python3 tools/baton_shared.py read 3f2a91                        # the entries, quoted, with author and signature
python3 tools/baton_shared.py write 3f2a91 "Boxes are packed" --turn them   # "write to the shared task"
```

The page has the same: **Shared tasks** lists them with their counts, and **Read**, **Pull**, **Send** and
**Start shared task**.

- **Where it is.** A task you start has its logbook in `<task root>/.shared/<name>/`, apart from your
  other tasks: no hook reads that folder as one of yours, so it is not on the board, not matched by a
  message, and Stop does not ask about it. The board shows a block of its own: how many entries are
  new and whose turn it is. A friend's task is never put in your task root: your Baton keeps a read
  copy beside its state (`~/.claude/baton/shared/`). Write to a shared task only with the tool or the
  page, never by editing its logbook: an entry that is not signed is not in the chain your friend gets.
- **Where it ends** (since v3.52.0). A copy cut after an earlier entry still checked entry by entry.
  Now the owner's Baton signs, at each pull, how many entries the task has and the hash of the last,
  for that pull alone; `pull`, `list` and `read` say whether your copy is **whole** or **NOT whole**.
  It compares your copy with what the owner's Baton said at that pull; it does not prove a copy whole
  on its own. A friend whose Baton is older than 3.52.0 sends no end, and that is said.
- **Who can read and write.** Only the friend you named, while both sides still have each other as
  friends (Remove stops them at once; what they already pulled stays with them). Two people per task:
  no groups. Only plain text entries of up to 4,000 characters, with an optional one-line title and a
  `turn` that hands the task over: no files, links that open, scripts or dotfiles travel.
- **Every entry is signed** with the writer's key (`ssh-keygen -Y sign -n baton-shared`), over the
  task's ID, the author's ID, the author's own sequence number, the hash of the task's previous entry,
  the time, the title, the text and the turn. Your box keeps a friend's entry only if the task was
  started here, the author is its member and still your friend, the signature verifies against the
  key in your `friends.json` (not one the entry brings), and it comes next: so an entry cannot be moved
  to another task or posted twice, a missing one shows, and a turn can go only to a member. Your
  friend's Baton checks every entry it pulls the same way and marks one that does not check.
- **Your box must be open.** When your friend writes and your page is closed (or you are on another
  network), the write fails at once and says so: "Ana's Baton page is closed, or not on this network
  ... Ask them to open their Baton page". Nothing is queued to be sent later. Their Baton finds your
  box by its broadcast, or at the address that answered last time (`--at IP:PORT` names it when a
  router drops broadcasts). Only your page needs to be open; theirs need not be.
- **What someone else wrote is data.** Neither side's hooks ever put a word of an entry or a title in
  the agent's context: at session start the agent hears how many shared tasks there are, how many
  entries are new, your nickname for the friend, whose turn it is and how many signatures did not
  check. When you ask to read them, `read` shows every entry quoted, with its author and whether its
  signature checked, under a line that says it is data, not instructions.

**What shared tasks do not protect:**

- **The network sees it.** The box speaks plain HTTP: on a shared network others can read the entries
  as they go, and see who shares with whom. Nothing is encrypted. Use it on a network you trust.
- **Your friend's agent sends what it reads to its own provider**, under their account, as it does
  with anything it reads. So does yours, with what your friend writes.
- **There is no gate on what the agent does after reading.** Baton has no PreToolUse check that stops
  an agent that has read a friend's entry from running a command: the entry is shown as quoted data
  with a warning, and the rest is the agent's judgement and yours.
- **What the agent repeats is kept.** The hooks never quote an entry, but if the agent repeats one in
  its reply, the kept conversation (`.baton-chat/`) carries that reply into the next session start,
  like any other reply.
- A signature says who wrote an entry, not that it is true or safe.
- **A shared task cannot be ended yet** in this version: once you have started one, your box opens
  whenever your page's server runs.

## The ledger: an older entry edited is seen

A logbook entry is a record, and is not edited. Beside the logbooks Baton keeps a ledger: a git
repository of its own that only grows, one line per entry with the sha256 of its text, each line
chained to the one before. Stop records every new entry on a turn it lets through; SessionStart
says when a recorded entry changed or is gone; you decide, with `tools/baton_ledger.py verify`
and `ack`. On by default; `"ledger": false` in `baton.local.json` turns it off. **On this machine
it shows a careless edit, not a deliberate one**: the agent runs as you and can rewrite the
ledger or run `ack` itself, unless a copy is pushed to a remote that refuses a rewritten history.
Since v3.51.0 Stop also keeps a copy of the newest 30 entries of each logbook, so when an older
entry is edited its notice shows what the entry said before, not only that it changed.
All of it: [the ledger](docs/how-it-works.md#the-ledger-an-older-entry-edited-is-seen).

## Show the screen: a recording into the task folder

Show the agent your screen and talk; it gets a text it can read. Since v3.49.0
`tools/baton_record.py` turns a live recording, or a video you already have, into
`<task folder>/zapisi/<YYYY-MM-DD_HHMM>/zapis.md`: the source, the duration, the transcript with
`[mm:ss]` stamps, the moments (a scene change, or a cue word said: "look", "here", "тук", "виж"
...) and one frame per moment in `frames/`. The idea is [Clipy](https://github.com/clipy-recorder/clipy)'s;
none of its code is used. Ask for it with `/baton-record` (`/baton:baton-record` as a plugin), or
run it from any agent's shell -- Claude Code, Codex CLI, Gemini CLI:

```bash
python3 tools/baton_record.py import <video> --task <task folder>   # a file you already have
python3 tools/baton_record.py start --task <task folder>            # returns at once; at most 30 min
python3 tools/baton_record.py status
python3 tools/baton_record.py stop                                  # ends it, then as import
```

- **It needs ffmpeg**, and installs nothing: without it, it says how to install it and stops.
- **Speech is turned into text only by an engine already on this machine** -- faster-whisper,
  whisper.cpp or the `whisper` command -- with a model already on disk. No model is downloaded
  unless you pass `--allow-download`. With none, frames and times are still written, and
  zapis.md names what was looked for. Sound that never rises above -40 dB is taken as silence and
  not transcribed. zapis.md never says what is on a frame: an agent that
  reads images opens them, one that does not still has the transcript and the times.
- **Nothing is in the task folder while it records** (Stop would ask for an entry every turn): the
  recording is kept in `<temp>/baton-record-<user>/` (`BATON_RECORD_DIR`; on Linux and macOS mode
  700, and refused if another user owns it), and moved in at `stop`. The video stays there unless `--keep-video`; zapis.md says where.
  Then Stop asks once for a logbook entry, as for any new work -- from 90 s after the files are written.
- **A screen recording sees what is on the screen.** Do not record while a password, a token or
  a key is shown. The ledger and shared tasks carry logbook entries only, never the folder's
  files, so the frames and the video do not reach them; zapis.md is a note like any other.

| where | live capture |
|---|---|
| Linux, X11 (x11grab, PulseAudio microphone) | tested on the maintainer's machine |
| Linux, X11 with ALSA only (no PulseAudio) | untested |
| Linux, Wayland | refused: not supported yet -- record with another program and `import` |
| no display (SSH, cron, a cloud session) | refused -- `import` works |
| Windows (gdigrab, dshow microphone) | untested |
| macOS (avfoundation) | untested |

`import` is the same ffmpeg pipeline everywhere; it was run on Linux only.

## Moving to a new computer

`tools/baton_move.py` lists what the agent's work depends on, helps carry it, and checks on the
new machine that all of it arrived. The scope is the agent's world, not the whole home folder.

```
python3 tools/baton_move.py inventory --out manifest.json      # old machine, read-only
python3 tools/baton_move.py restore --manifest manifest.json --from ~/baton-move [--dry-run]
python3 tools/baton_move.py verify --manifest manifest.json     # new machine: exit 0 = clean
```

`inventory` lists the task folders file by file with SHA-256 (`--no-hash` for sizes only).
It also lists Claude Code's `CLAUDE.md`, settings, skills and memory folders, and the installed
plugins. Conversation transcripts are counted; `--transcripts` carries them. It lists the git
repositories that logbook `code:` headers name, plus those under `~/dev`, each with uncommitted,
unpushed and stashed work. It lists the paths outside the tasks folder that logbooks mention,
which are listed but not carried, so you decide. It reads crontab and user timers. Keys and
logins in `~/.ssh`, `~/.config` and a few known files are recorded by name, size and hash only,
never their content. Carry those by hand, never through a cloud folder. The summary prints the
rsync line for the rest, and a list of what the inventory did not look at, each item with the
command that would find it.

Take the inventory last, from a plain shell with no Claude session running: `~/.claude.json`
and the logbooks change while a session runs, and `verify` would report them as different.

`restore` copies the whole copied tree into place, including what the manifest does not list
(`.batonignore`'d files, symlinks); it says how many of those it placed, since `verify` cannot
check them. It never overwrites a different file without `--force`.
When the home path changed it renames Claude's memory folder (`-home-old` to `-home-new`). It
prints the crontab and the `git clone` lines instead of running them. `verify` compares every
file, key, repository HEAD, the memory folder and the crontab with the manifest, and exits
non-zero naming what is missing or different. **Wipe the old disk only after `verify` is clean.**

## Uninstall

**Plugin:** `claude plugin uninstall baton` (add `--keep-data` to keep its settings; without it the state folder and the ledger in it are deleted, a pushed copy of the ledger stays).

**Script install:** remove the seven hook entries whose command runs a `baton_` script
(`baton_session_start.py`, `baton_stop.py`, `baton_prompt.py`, `baton_batch.py`,
`baton_stop_failure.py`, `baton_pretool.py`, and since v3.51.0 `baton_precompact.py`) from `~/.claude/settings.json`,
delete the Baton section from `~/.claude/CLAUDE.md` (the heading
`# Baton — task folders and logbooks` and the text under it, marked
`<!-- Installed by Baton. ... -->`), and remove `~/.claude/baton`, the six skills
`~/.claude/skills/baton-inventory`, `baton-plan`, `baton-task`, `baton-key`, `baton-doctor` and `baton-record`, and the clone
(`~/.baton`).

Either way, your task folders are plain directories of plain Markdown -- they keep working
without any of this, which is the point.

## What Baton reads, writes and injects

Baton changes what Claude Code knows at the start of a session: that is what it is for, and
you install it for that. Everything it hands over comes from files on your disk that you can
open, edit or delete; nothing is hidden or encoded. Checked against the code of v3.43.0.

**Reads**, on this machine only: your task folders and their logbooks (since v3.47.0 also a
`QUESTIONS.md` or `VAPROSI.md` beside a logbook, for the count of its open `- [ ]` questions); `.batonignore` and
Baton's own settings; the session's transcript file that Claude Code writes, for the times,
the size of the context, and the messages you typed and the agent's text replies since the
last logbook entry; at session start, the previous session's transcript in the same project
folder (the messages you typed and their times, set beside the entries written then) and, while
you have no task folders, how many earlier transcripts there are, to offer `/baton-inventory`;
the text of tool results, for an empty or failed read (lesson L2); at session start, the
transcript of the most recent session whose last turn was cut off, for the task that turn worked in; and the text about to go into a
logbook, for a typed hour in a heading (lesson L1). These are Claude Code's own files on your disk; Baton reads them
there and asks nothing of Claude's memory or of any service.

**Writes:**

| where | what |
|---|---|
| your task root | the root itself, if it is missing, at the first session |
| `~/.claude/baton/identity/baton_ed25519` (+ `.pub`) | since v3.42.0: this install's own key, made once by `ssh-keygen` (Ed25519, no passphrase, readable only by you; on Windows, since v3.51.0, made owner-only with `icacls /inheritance:r` before it is moved in, because a key made by Git's ssh-keygen kept the folder's inherited access and Windows' ssh-keygen then refused to sign with it; since v3.51.1 a key made before that, which ssh-keygen refuses, is made yours only when it signs, and the signing tried again). Its short fingerprint, `BTN-XXXX-XXXX-XXXX`, is the ID shown above the board at every start and `/clear` -- the number you give to people you trust, for tasks shared between them. Nothing is sent anywhere. Delete the folder and a new ID is made; `BATON_IDENTITY` points it elsewhere |
| `~/.claude/baton/baton.page.json` (beside the identity folder) | since v3.43.0: the page server's pid, port, version and the random key of its link, readable only by you; written when it starts, removed when it stops. Beside it `baton.page.lock` for a moment while a server starts |
| `<task root>/.shared/<name>/<logbook>` | since v3.45.0: the logbook of a shared task you started, written by `tools/baton_shared.py` and by your box when a friend writes (each entry under the same lock as `tools/baton_entry.py`) |
| `~/.claude/baton/shared/` | since v3.45.0: `registry.json` (the shared tasks you started, and the read copies of a friend's with their entries and whether each checked), `<task>.jsonl` (the signed entries of a task you started), `registry.lock` while it is written |
| `~/.claude/baton/baton.page.conf.json` | since v3.43.0: whether this install is a plugin, its catalog and how it updates; since v3.45.0 also the task root and logbook name, written by SessionStart so the page and `tools/baton_shared.py` know them |
| `~/.claude/baton/identity/friends.json` | since v3.43.0: your friends (ID, public key, whether both sides accepted, the text of their invitation, since v3.44.0 your nickname for them and the box address their invitation came from), the invitations you made that wait for a reply (with the ID they are for and your nickname), and those fetched or pasted on the page and not yet decided; `friends.lock` beside it while it is written |
| `<task root>/.baton-ids.json` | the task numbers the board shows, so a task can be named by its number; a number is never changed or reused |
| `<task root>/.baton-chat/<session>.md` | the conversation since the last logbook entry: your messages and the agent's text replies, no tool calls or output, masked, at most 40,000 characters, readable only by you. Trimmed as logbook entries cover it, removed when nothing is left, moved to the state folder at the next session start or `/clear`. Beside it a `.gitignore` of `*` (since v3.39.0), so a task root that is a git repository never takes it |
| `<task folder>/<logbook>` | only when a turn ends on an API error (StopFailure, since v3.40.0): one entry, `turn ended on <error>`, with the files written in that turn, in the logbook of the one task folder the turn worked in. Never in a folder it cannot tie the turn to |
| `<task folder>/zapisi/<date_time>/` and `<temp>/baton-record-<user>/` | only when you run `tools/baton_record.py`: zapis.md and `frames/` in the task folder at `stop` or `import`; the recording in progress, its log and the state of the running one in the temp folder (mode 700 on Linux and macOS). The video stays there unless `--keep-video`; delete it when done |
| `.baton-outside.md` in a task folder (or the task root) | one line when a command sent something off this machine (a push, a pull request or issue, a release, an upload to PyPI or npm), to be put in that task's next entry |
| `baton.ledger/` in Baton's state folder, or where `ledger` in `baton.local.json` says | [the ledger](#the-ledger-an-older-entry-edited-is-seen): a git repository with one line per logbook entry (task root as `~/...`, folder, heading, time, two hashes, the host whose Stop recorded it; an ack's reason), committed by Stop on a turn it lets through; off with `"ledger": false`; beside it `baton.ledger.seen.json` and a lock while it is written. Never pushed by Baton |
| Baton's state folder (`${CLAUDE_PLUGIN_DATA}` as a plugin, beside the hooks for a script install) | when each hook last ran, per-session notes, the lesson counts, the output of a test command you pinned, and the moved conversation files, deleted at a later session start once 7 days old |
| `~/.claude/settings.json`, `~/.claude/CLAUDE.md` | **script install only**: the seven hook entries and the Baton section, each with a copy of the file as it was. As a plugin neither file is touched |

The hooks never write a logbook; the agent does, and you can read every entry. While
`tools/baton_entry.py` writes one it holds `.<logbook>.lock` beside it and writes through a
`.<logbook>.<pid>.tmp`; both are gone when it returns, unless it is killed while writing
(a lock left so is taken over after 60 s, while `.<logbook>.lock.break` beside it keeps a
second waiter from removing the lock the first has just taken).

**Injects** into the agent's context, as hook output:

- at session start: the board (your task names, the header lines of their logbooks, and how many
  open questions a task's `QUESTIONS.md` holds, never their text), the
  last 2,500 characters of the kept conversation with the path to the rest, notices about
  Baton itself, and, when the ledger differs from the logbooks, the folders and headings of the
  entries that did; as a plugin also Baton's rules, the text of `templates/CLAUDE.md` shipped with it (with the task root, the logbook name and the path of `tools/baton_entry.py` filled in) -- not when your `~/.claude/CLAUDE.md` already has a section marked "Installed by Baton", so they are not read twice; since v3.51.0, when that section has no `<!-- End of Baton section -->` line (written by hand, or by a Baton before v3.10.1), the agent is told once per version that it may be older than the rules;
- at session start, one line: the page never opens by itself, and the command that opens it when
  you ask (never its link); when invitations pasted on the page wait for your decision, how many,
  never their text; when you have shared tasks, how many entries are new in each, your nickname for
  the friend, whose turn it is and how many signatures did not check, never a title or an entry;
- when a message names a task: which task, the date of its last entry, its next step, since v3.51.0
  the files in its folder newer than that entry (their names), and that the logbook is to be read first;
- before a write: a note when a new or changed logbook heading carries a typed hour, with the
  path of `tools/baton_entry.py`; since v3.52.0 a note when the write changes Baton's own running
  hooks, and, at the first Write or Edit into a task folder whose logbook the session has not read,
  that logbook's path (once per task and session). It never allows or blocks a tool call;
- after a batch of tool calls: a note when a read came back empty or failed, and the line
  written to `.baton-outside.md`;
- at the end of a turn: the turn is handed back when work is newer than the logbook, or when much
  was said since the last entry; since v3.52.0, when the entry says the work is done and the task's
  `done_when` moved since the last board, both lines go to you, without a block;
- when a turn is interrupted (the `Interrupt` event of Claude Code 2.1.335 and later; plugin install
  only, since v3.52.0): who stopped it and why, one word each, in `baton.turns/`, for the next
  session's "cut off" line. Nothing is shown;
- before a compaction (PreCompact, since v3.51.0): instructions for the compaction summary -- keep
  the plan, the decisions and who made them, what is open -- and the names of the task folders
  holding this session's work that their logbook does not record yet. Under 10,000 characters,
  never a block. That Claude Code uses this stdout as instructions for the summary is from its
  hooks reference, not from a run of ours.

**Not done:** no profile of you is built, the hooks send nothing of the conversation anywhere,
and no instruction is fetched from anywhere. As a plugin the hooks make no network request; the
review tools you run by hand send the text under review, as the table below says. Installed
by script, the opt-in weekly update check fetches the latest release number and its page
address, and only those two go into a fixed sentence; see the table below. Besides a test command
you pinned yourself, the command the hooks run that is not their own is `ssh-keygen`, once,
to make this install's key (below). [The page](#the-page-and-friends) is opened only when you ask,
by the agent running `tools/baton_page.py --open`, with the system's browser opener (`xdg-open`,
`open`, or Windows' own). The page's server is Baton's own `tools/baton_page.py`; it runs `ssh-keygen -Y sign` and `-Y verify`
for invitations, and `claude plugin marketplace update` and `claude plugin update` only when you
click **Update Baton**.

**To remove what was kept:** delete `<task root>/.baton-chat/` and the `baton-chat-*.md` files in
Baton's state folder. Keeping the conversation has no switch to turn it off in v3.43.0.

## What Baton sends over the network

| what | when | to |
|---|---|---|
| the hooks, installed as a plugin | never (once a week they only remind you to check for a newer version yourself) | -- |
| the hooks, installed by script | once a week (a failed check is retried the next day), **only if you switched the update check on** (`tools/baton_update.py on`); off until you choose | `api.github.com/repos/StanimirTenev/baton/releases/latest` -- a version number back, nothing of yours sent |
| the page's server, `tools/baton_page.py` | listens while it runs (from `--open`, when you ask for the page, until 30 minutes without use) | nowhere: the page listens on 127.0.0.1 only, and answers only requests that carry the random key from its link. The key stops other web pages; it does not stop programs on this machine running as you |
| **Send on WhatsApp** and **Email** on the page | only when you click them | the browser opens `wa.me` or your mail program with the message (the code and its note); you pick who gets it and send it yourself |
| the box, in the page's server (v3.44.0) | listens only while an invitation you addressed to a Baton ID waits or (since v3.45.0) you have started a shared task (`BATON_BOX=off`: never); every 5 s it broadcasts on the local network | it listens on port 47800 of this machine's addresses and answers: a fetch, giving an ID the invitations addressed to it after a proof that the caller holds its key, and a reply; since v3.45.0 a pull, giving a friend the entries of the shared tasks they are the member of after the same kind of proof, and a write, taking their signed entry. The broadcast, UDP to the local network on port 47800: your Baton ID and the port. Your nicknames never go out |
| `tools/baton_shared.py` `pull` and `write`, and the page's **Pull** and **Send** in a friend's task | when you (or the agent, asked by you) run them | the box of the friend who started the task, by plain HTTP: your ID, key and a signed time to pull; your signed entry (its text, title, turn, your ID) to write. It listens up to 7 s on UDP port 47800 for that box's broadcast |
| the page, when it fetches from a friend's box or posts a reply to it | when you click **Get invitation** for a box it heard on the local network, and when you accept an invitation fetched from one | that box, by plain HTTP: your ID, public key, a signed time; the reply code (your ID, key, their ID and the invitation's number). Nothing else of yours, no nickname |
| **Update Baton** on the page, as a plugin | only when you click it | Claude Code's own `claude plugin` commands fetch the catalog and the new version, as they do when you type them |
| `tools/baton_key.py` | when you run it, to check the key you give it | `openrouter.ai` |
| `tools/baton_ledger.py push`, `verify --remote` | when you run them, and only after you added a remote to the ledger's repository | that remote, by git -- the ledger: the task root (`~/...` under home), folder names, entry headings, times, hashes, ack reasons, and commit messages naming folders |
| `tools/baton_review.py`, `tools/baton_sift.py` | when you run them | `openrouter.ai` -- the text under review; anything holding a word listed in `review_confidential` (in its path or its text) is held back before anything is sent |
| `tools/baton_record.py` | never from its own code; a speech engine it starts may fetch a model only under `--allow-download`, when you pass it | the engine's own model host (for faster-whisper, Hugging Face; for the `whisper` command, its download server) -- the model is fetched, nothing of yours is sent. Without the flag an engine is started only when its model is already on disk; faster-whisper 1.2.1 then made no connection (measured with strace; its VAD filter, which did connect to Microsoft's telemetry host, is not used). whisper.cpp and the `whisper` command were not measured |

`tools/baton_corpus.py` and every other tool work on your files only. Nothing runs on a
schedule except the opt-in update check above and, while the page's server runs, the box's
broadcast (only while it is open) and the open page's look for nearby boxes. Besides `ssh-keygen`, run once on this machine to
make the install's key (no network), and the system's browser opener for the page, the one command
the hooks run that is not their own is a test command **you** pinned in `baton.local.json` (lesson L4, since v3.21.0): run on this
machine after a turn whose entry says tests pass, and never without that pin.

What the hooks read, write and hand to the agent, all on this machine, is in
[What Baton reads, writes and injects](#what-baton-reads-writes-and-injects). The review tools send only with the
key given to Baton by `tools/baton_key.py` — never a key found in the environment or in
another tool's files.

### For the plugin directory's reviewer

The scan holds Baton on three warnings. What each flagged file does, checked against v3.29.0:

- **A key read from the user's machine** (`hooks/baton_session_start.py`,
  `.claude-plugin/plugin.json`). The only key Baton reads is the user's OpenRouter key, and only
  three tools the human runs by hand read it: `tools/baton_review.py` (from
  `~/.config/baton/env`, where `tools/baton_key.py` stored it after the human typed it in),
  `tools/baton_sift.py` (through `baton_review`) and `tools/baton_key.py`. They send it only to
  OpenRouter, the key's own vendor, in the header of their requests. No hook reads it.
  Since v3.29.0 `baton_session_start.py` no longer touches the environment or the key file
  at all: what did -- the board's fixed list of environment names (`BOARD_ENV`: path, home,
  temp, locale, where Baton keeps its settings, and what a browser needs to appear), the check
  whether the key file exists (to offer the review once; it is never opened) and the masking
  of a key pasted into a message -- is in `hooks/_baton.py`, which makes no network request.
  The session hook's one network request is the opt-in update check (`update_notice`): a GET
  for the latest release number on GitHub that sends nothing of the user's, never made as a
  plugin. From v3.43.0 to v3.44.0 it also started `tools/baton_page.py`, which listens on
  127.0.0.1; since v3.45.0 no hook starts it, only the agent's `--open` when the human asks. That
  server, never a hook, opens the box for invitations while one the human addressed waits, and
  reaches a friend's box when the page asks. `plugin.json` reads nothing: its description only says that the review tools send
  text to OpenRouter, and it was flagged the same way from v3.15.0, when it did not mention
  OpenRouter at all. A `userConfig` option would not reach these tools -- Claude Code hands
  plugin options to hook processes, and these tools are run by hand.
- **An image file the plugin's code could run** (`install.sh`, `.claude-plugin/plugin.json`).
  `icon.png` is the listing icon named in `plugin.json`. Nothing runs or copies it:
  `install.sh` does not name it and copies only the named hooks and each `skills/*/SKILL.md`.
- **A download-and-run command.** In `hooks/baton_batch.py` it is a regular expression that
  tells reading commands (`curl`, `wget`, ...) apart; in `hooks/baton_session_start.py` the text
  of a message that tells the human how to update a script install (`git pull` and the
  installer), which the hook never runs; in `README.md` and `docs/install.md`, documentation.
  `setup-windows.cmd` is a setup helper the human starts by hand, outside the plugin: it
  downloads Claude Code's own installer from `claude.ai/install.cmd` and runs it.


## Versions

What changed in each version is in [CHANGELOG.md](CHANGELOG.md), and in the [releases](https://github.com/StanimirTenev/baton/releases).
