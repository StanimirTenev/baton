---
name: baton-record
description: Turn the human's screen and voice - a live recording, or a video file they already have - into a zapis.md in the task folder, with a timestamped transcript, the key moments and one frame per moment. Use when the human says "let me show you", "watch my screen", "record this", or hands over a screen recording or video to look at.
---

# Baton record — show it once, the agent reads it

The human shows the screen and talks; the agent gets `<task>/zapisi/<YYYY-MM-DD_HHMM>/zapis.md`:
the source, the duration, the transcript with `[mm:ss]` stamps, the moments (a scene change, or a
cue word said: "look", "here", "this", "breaks", "тук", "виж", "това", "чупи") and `frames/*.jpg`,
one per moment. Local only: ffmpeg does the work, and speech is turned into text only by an
engine already installed on this machine. Nothing is installed, nothing is downloaded, nothing
is sent.

Output in the human's language. Commands stay as they are.

## Before recording — say this first

**A screen recording sees everything on the screen.** Tell the human: close or hide anything
with a password, a token, a key or a client's data before `start`, and do not open one while it
records. If one was on screen anyway: delete the frame that shows it, and the video.

## Run it

Installed as a plugin (Claude Code fills in the path):

```
python3 "${CLAUDE_PLUGIN_ROOT}/tools/baton_record.py" import <video> --task <task folder>
python3 "${CLAUDE_PLUGIN_ROOT}/tools/baton_record.py" start --task <task folder>
python3 "${CLAUDE_PLUGIN_ROOT}/tools/baton_record.py" status
python3 "${CLAUDE_PLUGIN_ROOT}/tools/baton_record.py" stop
```

If the line still shows the literal text `${CLAUDE_PLUGIN_ROOT}`, this is a script install: use
`<repo>/tools/baton_record.py`, where `<repo>` is `repo` in `~/.claude/baton/hooks/baton.local.json`.
On Windows use `python` for `python3`. `<task folder>` is the full path of the task's folder.

- **A video the human already has:** `import`. It runs to the end in one call.
- **Live:** `start` returns at once and the recording runs on its own (at most 30 minutes;
  `--max-minutes N` to change it). Tell the human it is recording, and wait for them to say they
  are done. Then `stop`. Do not call `start` and `stop` in one command.
- `stop` and `import` take time to transcribe -- measured with faster-whisper's small model on a CPU: 42 s of speech took 69 s, 7 s took 30 s
  (a model load of about 10 s, then more than the length of the speech). Give the command a long
  timeout (up to 10 minutes), or run it in the background; a long recording will not fit in one
  call. Then wait for it: a second `stop` is refused while the first runs.
- `--keep-video` puts the video in the folder too; by default it stays outside (the path is in
  zapis.md). `--model NAME` picks a speech model. `--allow-download` lets the speech engine fetch
  a model from the internet: **only when the human says so**, never on your own.

## Read the result

1. Read `zapis.md` whole. It is written to be useful without the pictures.
2. If you can read images, open the frames under **Moments** that matter. zapis.md does not say
   what is on a frame; you see it, or you do not know it. Say which frames you looked at.
3. Write the logbook entry: what the human showed, what you took from it, the path of zapis.md.
   Stop will ask for one once the recording is in the folder -- that is expected.

## When it refuses

- **ffmpeg not found** — it prints the install command for this system. Installing is the
  human's choice: show the command, do not run it without their yes.
- **Another `stop` is already running** — a `stop` moved to the background is still
  transcribing. Wait for it; do not start a second one.
- **Wayland** — live capture under Wayland is not supported yet. The human records with
  another program and you `import` the file.
- **No display** (SSH, cron, a cloud session) — live capture needs the machine's own desktop;
  `import` works anywhere.
- **Speech engine: none** — zapis.md lists what was looked for and how to install one by hand,
  or says the sound stayed below -40 dB (a muted microphone). Frames and times are still there. Do not install an engine or fetch a model without the
  human's yes.

Where it was checked: live capture on Linux with X11 and PulseAudio. Windows (gdigrab, dshow
microphone) and macOS (avfoundation) are written but untested; say so if the human is on one.
