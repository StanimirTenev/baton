#!/usr/bin/env python3
"""Show the agent your screen and talk: a transcript, the moments and one frame per moment, in the task folder.

    python3 tools/baton_record.py import <video> --task <folder>   # from a video you already have
    python3 tools/baton_record.py start --task <folder> [--max-minutes 30]
    python3 tools/baton_record.py status
    python3 tools/baton_record.py stop                             # ends the recording, then as import

    options of import and stop: --keep-video  --model NAME  --allow-download

The idea is Clipy's (github.com/clipy-recorder/clipy, Apache-2.0): the human shows the screen and
talks, and the agent gets text it can read. No code of it is used here. What comes out is
`<task>/zapisi/<YYYY-MM-DD_HHMM>/zapis.md` -- source, duration, the transcript with [mm:ss]
stamps, the moments (a scene change, or a cue word said: "look", "here", "тук", "виж" ...) with
their frames -- and `frames/*.jpg`. The file is useful without the pictures: Codex and Gemini may
not read images, and this tool never says what is on a frame.

**Two commands, not one.** An agent's shell call has a time limit, so a recording that blocks
until it ends cannot be started by one. `start` launches ffmpeg detached and returns; `stop` ends
it. ffmpeg's own `-t` ends a forgotten one at --max-minutes.

**Stopping so the file is readable.** The recording is Matroska (.mkv) on every system: a .mkv
cut off mid-write still plays up to the cut, where an .mp4 without its index does not. On Linux
and macOS `stop` sends SIGINT, which ffmpeg answers by finishing the file (then SIGTERM, then
SIGKILL, each after a wait). Windows has no SIGINT for a detached process, so there it is ended
outright. The file is written in clusters of at most a second, flushed as they go, so an end
like that loses about the last second (checked on Linux with SIGKILL; on Windows not yet). In
every case the file is then copied once more by ffmpeg (`-c copy`, a remux), which rewrites its
duration and index: before it, a killed file claims the whole --max-minutes.

**Nothing in the task folder until the end.** The Stop hook asks for a logbook entry whenever a
task folder holds a file newer than its logbook, so a recording growing in the folder would
interrupt every turn. It is kept in this tool's own folder (BATON_RECORD_DIR, else
`<temp>/baton-record-<user>`, mode 700 on POSIX), and the task folder gets the result in one move at
`stop`/`import`. After that, Stop asking once for an entry is what should happen.

**Speech only from what is installed.** faster-whisper (in this Python, or the one in
BATON_WHISPER_PYTHON), whisper.cpp (`whisper-cli`, `whisper-cpp`, or `main` with
BATON_WHISPER_MODEL), the `whisper` command -- in that order, and only with a model already on
disk. Nothing is installed and no model is fetched unless --allow-download is given. With no
engine the frames and times are still written, and zapis.md names what was looked for. Sound
that never rises above -40 dB is taken as silence and not transcribed: a muted microphone kept
faster-whisper inventing text for minutes. Its VAD filter is not used: with it, on 29.11, a
connection to Microsoft's telemetry host was made (strace); without it, none.

**Privacy.** A screen recording sees whatever is on the screen: do not record while a password or
a token is shown. The video stays out of the task folder unless --keep-video. The ledger and
shared tasks carry logbook entries only, never files of a task folder, so frames and video do not
reach them; zapis.md is text and follows the rules of any other note in the folder.

This code makes no network request, and starts a speech engine only with a model on disk (or
under --allow-download, when the engine may fetch one). What an installed engine does by itself is
the engine's: faster-whisper 1.2.1 made no connection here (strace, 29.11); whisper.cpp and the
`whisper` command were not measured.
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

FPS = 10
SCENE = 0.25          # ffmpeg's scene score above which a frame counts as a new scene
GAP = 2.0             # moments closer than this, in seconds, are one moment
CAP = 30              # frames at most
EVERY = 10.0          # with nothing detected: a frame every this many seconds (3 at least)
FILL = 15.0           # a stretch longer than this with no moment gets interval frames
CUES = {"here", "this", "look", "breaks", "broken", "bug",
        "тук", "това", "виж", "чупи", "счупено", "грешка"}
WAIT_S = 1.5          # after starting ffmpeg: still running then, it is recording
STOP_WAIT_S = 10.0
SILENT_DB = -40.0     # the loudest moment below this: nothing was said; not transcribed
NOTE_IMAGES = ("> This file does not say what is on the frames. If you can read images, open the "
               "frames listed under Moments.")
INSTALL_FFMPEG = {"linux": "sudo apt install ffmpeg  (Fedora: sudo dnf install ffmpeg)",
                  "darwin": "brew install ffmpeg",
                  "win32": "winget install Gyan.FFmpeg  (then open a new terminal)"}
INSTALL_ENGINE = ("Install one by hand, then fetch a model once yourself: `pip install faster-whisper` "
                  "(set BATON_WHISPER_PYTHON if it is in another Python), whisper.cpp "
                  "(`whisper-cli` and a ggml model file, BATON_WHISPER_MODEL=<file>), or "
                  "`pip install openai-whisper`. Or run once with --allow-download.")
MODEL_ORDER = ("small", "base", "medium", "tiny", "large-v3", "large-v2", "small.en", "base.en", "tiny.en")


class Refused(Exception):
    """Said to the human as it is; the tool exits non-zero."""


# --- where things live -------------------------------------------------------------------------

def state_dir() -> Path:
    raw = os.environ.get("BATON_RECORD_DIR")
    if raw:
        d = Path(raw).expanduser()
    else:
        try:
            user = getpass.getuser()
        except Exception:
            user = "user"
        d = Path(tempfile.gettempdir()) / f"baton-record-{re.sub(r'[^A-Za-z0-9_.-]', '_', user)}"
    d.mkdir(mode=0o700, parents=True, exist_ok=True)
    if os.name != "nt":        # a shared /tmp: a folder of that name made by someone else is refused
        if d.stat().st_uid != os.getuid():
            raise Refused(f"{d} belongs to another user; set BATON_RECORD_DIR to a folder of yours.")
        os.chmod(d, 0o700)
    return d


def state_file() -> Path:
    return state_dir() / "recording.json"


def read_state() -> dict | None:
    try:
        return json.loads(state_file().read_text("utf-8"))
    except (OSError, ValueError):
        return None


# --- ffmpeg ------------------------------------------------------------------------------------

def need_ffmpeg() -> tuple[str, str]:
    ff, fp = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ff or not fp:
        missing = " and ".join(n for n, p in (("ffmpeg", ff), ("ffprobe", fp)) if not p)
        hint = INSTALL_FFMPEG.get(sys.platform, INSTALL_FFMPEG["linux"])
        raise Refused(f"{missing} not found on PATH. Nothing is installed by Baton. "
                      f"Install ffmpeg by hand: {hint}")
    return ff, fp


def run(cmd: list, timeout: float | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
    out = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout, env=env)
    out.stdout = out.stdout.decode("utf-8", "replace")
    out.stderr = out.stderr.decode("utf-8", "replace")
    return out


def probe(fp: str, video: Path) -> tuple[float, bool]:
    """(duration in seconds, has an audio stream)."""
    out = run([fp, "-v", "error", "-show_entries", "format=duration", "-of",
               "default=noprint_wrappers=1:nokey=1", str(video)])
    try:
        duration = float(out.stdout.strip().splitlines()[0])
    except (ValueError, IndexError):
        duration = 0.0
    audio = run([fp, "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                 "-of", "csv=p=0", str(video)]).stdout.strip() != ""
    return duration, audio


def loudest(ff: str, video: Path) -> float | None:
    """The loudest moment of the sound, in dB. A silent microphone made faster-whisper invent text
    for minutes (29.11: 6 s of -46 dB, 3 min); measured first, it is not sent to the engine."""
    out = run([ff, "-hide_banner", "-nostdin", "-i", str(video), "-vn", "-af", "volumedetect", "-f", "null", "-"])
    m = re.search(r"max_volume:\s*(-?[0-9.]+|-inf) dB", out.stderr)
    return None if not m else (-999.0 if m.group(1) == "-inf" else float(m.group(1)))


def scene_times(ff: str, video: Path) -> list:
    out = run([ff, "-hide_banner", "-nostdin", "-i", str(video), "-an", "-vf",
               f"scale=320:-2,select='gt(scene,{SCENE})',showinfo", "-f", "null", "-"])
    return [float(m.group(1)) for m in re.finditer(r"showinfo.*?pts_time:\s*([0-9.]+)", out.stderr)]


# --- speech ------------------------------------------------------------------------------------

FW_SCRIPT = r"""
import json, sys
from faster_whisper import WhisperModel
audio, model, allow = sys.argv[1], sys.argv[2], sys.argv[3] == "1"
try:
    m = WhisperModel(model, device="cpu", compute_type="int8", local_files_only=not allow)
    # No vad_filter. Measured 29.11 with strace (faster-whisper 1.2.1, onnxruntime 1.30): with it,
    # 8 connects and a DNS lookup of mobile.events.data.microsoft.com; without it, none. That
    # onnxruntime, which the filter loads, makes them is an inference. Not conditioning on the previous text keeps a
    # quiet microphone from looping on one invented word.
    segs, info = m.transcribe(audio, condition_on_previous_text=False)
    print(json.dumps({"language": getattr(info, "language", ""),
                      "segments": [[s.start, s.end, s.text.strip()] for s in segs]}))
except Exception as e:
    print(json.dumps({"error": type(e).__name__ + ": " + str(e)[:300]}))
"""


def _hf_hub() -> Path:
    if os.environ.get("HF_HUB_CACHE"):
        return Path(os.environ["HF_HUB_CACHE"])
    if os.environ.get("HF_HOME"):
        return Path(os.environ["HF_HOME"]) / "hub"
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "huggingface" / "hub"


def _pick(cached: list, wanted: str | None) -> str | None:
    if wanted:
        return wanted if wanted in cached else None
    for name in MODEL_ORDER:
        if name in cached:
            return name
    return cached[0] if cached else None


def find_engine(model: str | None, allow: bool) -> tuple[dict | None, list]:
    """(the engine to use, or None; what was looked for, one line each)."""
    looked = []
    # faster-whisper: models in the Hugging Face cache as models--Systran--faster-whisper-<name>
    pythons = [p for p in (os.environ.get("BATON_WHISPER_PYTHON"), sys.executable) if p]
    py = next((p for p in pythons
               if run([p, "-c", "import faster_whisper"], timeout=60).returncode == 0), None)
    if not py:
        looked.append("faster-whisper: not importable in " + ", ".join(pythons))
    else:
        hub = _hf_hub()
        cached = sorted(d.name.split("faster-whisper-", 1)[1]
                        for d in hub.glob("models--Systran--faster-whisper-*") if d.is_dir())
        if model and Path(model).is_dir():
            return {"name": "faster-whisper", "python": py, "model": model}, looked
        name = _pick(cached, model)
        if name:
            return {"name": "faster-whisper", "python": py, "model": name}, looked
        if allow:
            return {"name": "faster-whisper", "python": py, "model": model or "small",
                    "download": True}, looked
        looked.append(f"faster-whisper: found ({py}), but no model {model or ''} in {hub}"
                      " -- it would have to be downloaded (--allow-download)")
    # whisper.cpp: a binary and a ggml model file; it never downloads
    names = ["whisper-cli", "whisper-cpp"] + (["main"] if os.environ.get("BATON_WHISPER_MODEL") else [])
    binary = next((shutil.which(n) for n in names if shutil.which(n)), None)
    if not binary:
        looked.append("whisper.cpp: no " + ", ".join(names) + " on PATH")
    else:
        files = [Path(os.environ["BATON_WHISPER_MODEL"])] if os.environ.get("BATON_WHISPER_MODEL") else []
        if model and Path(model).is_file():
            files.insert(0, Path(model))
        for base in (Path.home() / ".cache" / "whisper.cpp", Path.home() / "whisper.cpp" / "models",
                     Path(binary).resolve().parent.parent / "models",
                     Path("/usr/share/whisper.cpp/models"), Path("/usr/local/share/whisper.cpp/models"),
                     Path("/opt/homebrew/share/whisper-cpp")):
            files += sorted(base.glob("ggml-*.bin"))
        file = next((f for f in files if f.is_file()), None)
        if file:
            return {"name": "whisper.cpp", "binary": binary, "model": str(file)}, looked
        looked.append(f"whisper.cpp: {binary} found, but no ggml-*.bin model file (BATON_WHISPER_MODEL)")
    # the whisper command (openai-whisper): models in ~/.cache/whisper/<name>.pt
    binary = shutil.which("whisper")
    if not binary:
        looked.append("whisper (openai-whisper): not on PATH")
    else:
        cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "whisper"
        name = _pick(sorted(p.stem for p in cache.glob("*.pt")), model)
        if name or allow:
            return {"name": "whisper", "binary": binary, "model": name or model or "small",
                    "download": not name}, looked
        looked.append(f"whisper (openai-whisper): {binary} found, but no model in {cache}"
                      " -- it would have to be downloaded (--allow-download)")
    return None, looked


def transcribe(engine: dict, wav: Path, work: Path) -> tuple[list, str]:
    """([(start, end, text)], an error or '')."""
    if engine["name"] == "faster-whisper":
        env = dict(os.environ) if engine.get("download") else dict(os.environ, HF_HUB_OFFLINE="1")
        out = run([engine["python"], "-c", FW_SCRIPT, str(wav), engine["model"],
                   "1" if engine.get("download") else "0"], env=env)
        try:
            data = json.loads(out.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return [], "faster-whisper gave no answer: " + out.stderr.strip()[-300:]
        if "error" in data:
            return [], data["error"]
        return [tuple(s) for s in data["segments"]], ""
    if engine["name"] == "whisper.cpp":
        prefix = work / "speech"
        out = run([engine["binary"], "-m", engine["model"], "-f", str(wav), "-oj", "-of", str(prefix), "-np"])
        try:
            data = json.loads(Path(str(prefix) + ".json").read_text("utf-8", "replace"))
            return [(s["offsets"]["from"] / 1000, s["offsets"]["to"] / 1000, s["text"].strip())
                    for s in data.get("transcription", [])], ""
        except (OSError, ValueError, KeyError) as e:
            return [], f"whisper.cpp: {type(e).__name__} {out.stderr.strip()[-300:]}"
    out = run([engine["binary"], str(wav), "--model", engine["model"], "--output_format", "json",
               "--output_dir", str(work), "--fp16", "False"])
    try:
        data = json.loads((work / (wav.stem + ".json")).read_text("utf-8", "replace"))
        return [(s["start"], s["end"], s["text"].strip()) for s in data.get("segments", [])], ""
    except (OSError, ValueError, KeyError) as e:
        return [], f"whisper: {type(e).__name__} {out.stderr.strip()[-300:]}"


# --- moments -----------------------------------------------------------------------------------

def cue_moments(segments: list) -> list:
    found = []
    for start, _end, text in segments:
        words = [w for w in re.findall(r"\w+", text.lower()) if w in CUES]
        if words:
            found.append((float(start), 'said "' + '", "'.join(dict.fromkeys(words)) + '"'))
    return found


def moments(scenes: list, cues: list, duration: float, cap: int = CAP) -> list:
    """[(time, why)], sorted; close ones merged; at most `cap`; evenly spaced when none, and
    interval frames in any stretch longer than FILL without a moment, as far as `cap` allows."""
    items = sorted([(t, "scene change") for t in scenes] + list(cues))
    merged = []
    for t, why in items:
        if merged and t - merged[-1][0] < GAP:
            if why not in merged[-1][1]:
                merged[-1] = (merged[-1][0], merged[-1][1] + "; " + why)
        else:
            merged.append((t, why))
    if not merged:
        n = max(3, min(cap, int(duration // EVERY)))
        return [(duration * (i + 0.5) / n, "even interval (nothing detected)") for i in range(n)]
    if len(merged) > cap:
        merged = [merged[round(i * (len(merged) - 1) / (cap - 1))] for i in range(cap)]
    # Row 227: one scene change at 00:02 of 77 s was one frame and nothing to the end. A stretch
    # (and the tail) longer than FILL gets frames in it; they never push out a moment found.
    fill = []
    times = [0.0] + [t for t, _ in merged] + [duration]
    for a, b in zip(times, times[1:]):
        k = -int(-(b - a) // FILL) - 1          # points that split (a, b) into pieces <= FILL
        fill += [(a + (b - a) * j / (k + 1), f"interval (no moment for {FILL:g} s)")
                 for j in range(1, k + 1)]
    room = cap - len(merged)
    if len(fill) > room:
        fill = [fill[round(i * (len(fill) - 1) / max(1, room - 1))] for i in range(max(0, room))]
    return sorted(merged + fill)


def stamp(t: float) -> str:
    t = int(t)
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60:02d}:{t % 60:02d}"


# --- the pipeline ------------------------------------------------------------------------------

def sweep_builds() -> None:
    """A `stop` or `import` killed outright never reaches build()'s `finally`, so its folder --
    the whole sound as audio.wav, the frames -- stayed. The folder carries its build's pid; it is
    removed once that process is gone, and a build still running keeps its own."""
    for d in state_dir().glob("build-*"):
        m = re.match(r"build-(\d+)-", d.name)
        if m and d.is_dir() and int(m.group(1)) != os.getpid() and not alive(int(m.group(1))):
            shutil.rmtree(d, ignore_errors=True)


def build(video: Path, task: Path, source: str, when: datetime, keep_video: bool,
          model: str | None, allow: bool, move_video: bool = False) -> Path:
    """Write <task>/zapisi/<when>/ (zapis.md, frames/); return the path of zapis.md."""
    ff, fp = need_ffmpeg()
    duration, has_audio = probe(fp, video)
    sweep_builds()
    work = Path(tempfile.mkdtemp(prefix=f"build-{os.getpid()}-", dir=str(state_dir())))
    try:
        segments, speech = [], ""
        if not has_audio:
            speech = "none -- the video has no audio track"
        elif (loud := loudest(ff, video)) is not None and loud < SILENT_DB:
            speech = (f"none -- the sound never rose above {loud:.1f} dB (below {SILENT_DB:g} dB is taken "
                      "as silence and not transcribed; check the microphone)")
        else:
            engine, looked = find_engine(model, allow)
            if not engine:
                speech = "none -- looked for:\n" + "".join(f"  - {x}\n" for x in looked) + "  " + INSTALL_ENGINE
            else:
                wav = work / "audio.wav"
                run([ff, "-v", "error", "-nostdin", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000",
                     "-y", str(wav)])
                segments, error = transcribe(engine, wav, work)
                what = f"{engine['name']} (model {engine['model']})"
                speech = f"{what} -- failed: {error}" if error else what
        found = moments(scene_times(ff, video), cue_moments(segments), duration)
        frames = work / "out" / "frames"
        frames.mkdir(parents=True)
        rows = []
        for i, (t, why) in enumerate(found, 1):
            at = max(0.0, min(t, duration - 0.2)) if duration else t
            name = f"{i:02d}_{stamp(at).replace(':', '-')}.jpg"
            run([ff, "-v", "error", "-nostdin", "-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1",
                 "-vf", "scale='min(1280,iw)':-2", "-q:v", "4", "-y", str(frames / name)])
            rows.append((at, why, f"frames/{name}" if (frames / name).is_file() else "(no frame)"))
        if keep_video:
            where = f"video{video.suffix}, in this folder (--keep-video)"
        else:
            where = f"{video} -- not copied into the task folder"
        lines = [f"# Recording {when:%Y-%m-%d %H:%M}", "",
                 f"- Source: {source}",
                 f"- Duration: {stamp(duration)}",
                 f"- Date: {when:%Y-%m-%d %H:%M}",
                 f"- Video: {where}",
                 f"- Speech engine: {speech}",
                 f"- Frames: {sum(1 for r in rows if r[2] != '(no frame)')}, in frames/",
                 "", NOTE_IMAGES, "", "## Transcript", ""]
        lines += [f"[{stamp(s)}] {text}" for s, _e, text in segments if text] or [
            "(no speech recognised)" if speech.startswith(("faster-whisper", "whisper")) else "(none)"]
        lines += ["", "## Moments", "", "| time | why | frame |", "|---|---|---|"]
        lines += [f"| {stamp(t)} | {why} | {frame} |" for t, why, frame in rows]
        (work / "out" / "zapis.md").write_text("\n".join(lines) + "\n", "utf-8")
        target = task / "zapisi" / f"{when:%Y-%m-%d_%H%M}"
        n = 2
        while target.exists():
            target = task / "zapisi" / f"{when:%Y-%m-%d_%H%M}-{n}"
            n += 1
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(work / "out"), str(target))
        if keep_video:     # last: until here a failure leaves the only copy where it was
            (shutil.move if move_video else shutil.copy2)(str(video), str(target / f"video{video.suffix}"))
        return target / "zapis.md"
    finally:
        shutil.rmtree(work, ignore_errors=True)


# --- live capture ------------------------------------------------------------------------------

def _dshow_audio(ff: str) -> str | None:
    err = run([ff, "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"], timeout=30).stderr
    m = re.search(r'"([^"]+)"\s*\(audio\)', err)
    if m:
        return m.group(1)
    part = err.split("DirectShow audio devices", 1)
    m = re.search(r'\]\s*"([^"]+)"', part[1]) if len(part) == 2 else None
    return m.group(1) if m else None


def capture_inputs(ff: str) -> tuple[list, list, str]:
    """(video input args, audio input args or [], what they are). Refused where it cannot work."""
    q = ["-thread_queue_size", "512"]
    if sys.platform.startswith("linux"):
        if os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland" or (
                os.environ.get("WAYLAND_DISPLAY") and not os.environ.get("DISPLAY")):
            raise Refused("this is a Wayland session: screen capture under Wayland is not supported yet. "
                          "Record the screen with another program and use `import <video>`.")
        if not os.environ.get("DISPLAY"):
            raise Refused("no display here (DISPLAY is not set: an SSH session, cron or a cloud session). "
                          "Run it in a terminal on the machine's own desktop, or use `import <video>`.")
        video = q + ["-f", "x11grab", "-framerate", str(FPS), "-i", os.environ["DISPLAY"]]
        if shutil.which("pactl") and run(["pactl", "info"], timeout=10).returncode == 0:
            return video, q + ["-f", "pulse", "-i", "default"], "x11grab, microphone: PulseAudio default"
        try:
            cards = Path("/proc/asound/cards").read_text("utf-8", "replace")
        except OSError:
            cards = ""
        if re.search(r"^\s*\d+ \[", cards, re.M):
            return video, q + ["-f", "alsa", "-i", "default"], "x11grab, microphone: ALSA default"
        return video, [], "x11grab, no microphone found"
    if sys.platform == "win32":
        video = q + ["-f", "gdigrab", "-framerate", str(FPS), "-i", "desktop"]
        mic = _dshow_audio(ff)
        return (video, q + ["-f", "dshow", "-i", f"audio={mic}"] if mic else [],
                f"gdigrab, microphone: {mic}" if mic else "gdigrab, no microphone found")
    if sys.platform == "darwin":
        err = run([ff, "-hide_banner", "-f", "avfoundation", "-list_devices", "true", "-i", ""],
                  timeout=30).stderr
        vids, _, auds = err.partition("audio devices")
        screen = re.search(r"\[(\d+)\] Capture screen", vids)
        if not screen:
            raise Refused("no screen to capture found by avfoundation (allow Screen Recording for this "
                          "terminal in System Settings > Privacy & Security).")
        mic = re.search(r"\[(\d+)\] ", auds)
        return (q + ["-f", "avfoundation", "-framerate", str(FPS), "-capture_cursor", "1", "-i",
                     f"{screen.group(1)}:{mic.group(1) if mic else 'none'}"], [],
                "avfoundation, " + ("microphone: device " + mic.group(1) if mic else "no microphone found"))
    raise Refused(f"live capture is not supported on {sys.platform}; use `import <video>`.")


def alive(pid: int) -> bool:
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259        # STILL_ACTIVE
    try:                                             # a child of this process: reap it
        if os.waitpid(pid, os.WNOHANG)[0] == pid:
            return False
    except ChildProcessError:
        pass
    except OSError:
        pass
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _launch(ff: str, args: list, video: Path, log: Path, seconds: int) -> subprocess.Popen:
    cmd = [ff, "-hide_banner", "-nostdin", "-loglevel", "warning", *args, "-t", str(seconds),
           "-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency", "-crf", "32",
           "-pix_fmt", "yuv420p", "-flush_packets", "1", "-cluster_time_limit", "1000",
           "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:a", "aac", "-y", str(video)]
    kw = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL}
    if os.name == "nt":
        kw["creationflags"] = 0x00000200 | 0x00000008   # CREATE_NEW_PROCESS_GROUP | DETACHED_PROCESS
    else:
        kw["start_new_session"] = True
    with open(log, "ab") as err:
        return subprocess.Popen(cmd, stderr=err, **kw)


def _tail(log: Path) -> str:
    try:
        return "\n".join(log.read_text("utf-8", "replace").strip().splitlines()[-6:])
    except OSError:
        return ""


def start(task: Path, max_minutes: float) -> int:
    ff, _ = need_ffmpeg()
    if not task.is_dir():
        raise Refused(f"no task folder {task}")
    st = read_state()
    if st:
        if running(st):
            raise Refused(f"already recording since {st['started']} for {st['task']}: run `stop` first.")
        raise Refused(f"a recording that has ended is waiting ({st['video']}): run `stop` to turn it "
                      "into the task folder's zapis.md first.")
    sweep_builds()
    video_in, audio_in, what = capture_inputs(ff)
    when = datetime.now()
    video = state_dir() / f"rec-{when:%Y-%m-%d_%H%M%S}.mkv"
    log = video.with_suffix(".log")
    seconds = max(1, int(max_minutes * 60))
    proc = _launch(ff, video_in + audio_in, video, log, seconds)
    time.sleep(WAIT_S)
    if proc.poll() is not None and audio_in:
        what += " (failed; recording without sound: " + (_tail(log).splitlines() or ["?"])[-1] + ")"
        proc = _launch(ff, video_in, video, log, seconds)
        time.sleep(WAIT_S)
    if proc.poll() is not None:
        raise Refused("ffmpeg stopped at once:\n" + _tail(log))
    state_file().write_text(json.dumps({
        "pid": proc.pid, "started": when.isoformat(timespec="seconds"), "task": str(task),
        "video": str(video), "log": str(log), "capture": what, "max_minutes": max_minutes}), "utf-8")
    print(f"Recording: {what}. Since {when:%H:%M:%S}, ends by itself after {max_minutes:g} min.")
    print(f"It is kept in {video} -- not in the task folder until `stop`.")
    print("Do not show a password or a token while it records. To end it: "
          f'{Path(sys.executable).name} "{Path(__file__).resolve()}" stop')
    return 0


def running(st: dict) -> bool:
    """Is the recording's ffmpeg still running? Past its own -t (and a margin) it is not, whatever
    holds that pid now -- so a reused pid is never signalled."""
    over = datetime.fromisoformat(st["started"]).timestamp() + st["max_minutes"] * 60 + 60
    return time.time() < over and alive(st["pid"])


def status() -> int:
    st = read_state()
    if not st:
        print("Not recording.")
        return 0
    size = Path(st["video"]).stat().st_size if Path(st["video"]).is_file() else 0
    state = "recording" if running(st) else "ended (max reached or stopped from outside); run `stop`"
    print(f"{state}: since {st['started']}, {st['capture']}, for {st['task']}\n"
          f"  file {st['video']} ({size // 1024} KiB), at most {st['max_minutes']:g} min")
    return 0


def stop(keep_video: bool, model: str | None, allow: bool) -> int:
    ff, _ = need_ffmpeg()
    st = read_state()
    if not st:
        raise Refused("nothing is recording (no `start` waiting).")
    if st.get("stopping") and st["stopping"] != os.getpid() and alive(st["stopping"]):
        raise Refused(f"another `stop` (pid {st['stopping']}) is already turning this recording into "
                      "zapis.md; wait for it -- transcribing takes longer than the recording.")
    state_file().write_text(json.dumps(dict(st, stopping=os.getpid())), "utf-8")
    pid = st["pid"]
    steps = [(signal.SIGTERM, 5.0)] if os.name == "nt" else [
        (signal.SIGINT, STOP_WAIT_S), (signal.SIGTERM, 5.0), (signal.SIGKILL, 5.0)]
    for sig, wait in steps:
        if not running(st):
            break
        try:
            os.kill(pid, sig)
        except OSError:
            break
        end = time.time() + wait
        while time.time() < end and running(st):
            time.sleep(0.2)
    video = Path(st["video"])
    if not video.is_file() or video.stat().st_size == 0:
        state_file().unlink()
        raise Refused("the recording left no video:\n" + _tail(Path(st["log"])))
    fixed = video.with_name(video.stem + ".fixed.mkv")
    if run([ff, "-v", "error", "-nostdin", "-i", str(video), "-c", "copy", "-y", str(fixed)]).returncode == 0:
        os.replace(fixed, video)
    when = datetime.fromisoformat(st["started"])
    out = build(video, Path(st["task"]), f"live screen capture ({st['capture']})", when,
                keep_video, model, allow, move_video=True)
    state_file().unlink()
    print(f"Written: {out}")
    print(f"Video: {out.parent / 'video.mkv' if keep_video else video} "
          f"{'' if keep_video else '(outside the task folder; delete it when done)'}")
    return 0


def _utf8_console() -> None:
    """GitHub issue #3: on a cp1252 console (Windows) `--help` crashed on a character cp1252 lacks,
    and an entry piped on stdin was read as cp1252, garbled in silence. UTF-8 both ways; what the
    console cannot show is replaced, never a crash."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv=None) -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description="Screen and voice into a task folder's zapisi/.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("import", "stop"):
        p = sub.add_parser(name)
        if name == "import":
            p.add_argument("video")
            p.add_argument("--task", required=True)
        p.add_argument("--keep-video", action="store_true", help="copy the video into the task folder")
        p.add_argument("--model", help="speech model name (or a model path)")
        p.add_argument("--allow-download", action="store_true",
                       help="let the speech engine download a model (network)")
    p = sub.add_parser("start")
    p.add_argument("--task", required=True)
    p.add_argument("--max-minutes", type=float, default=30)
    sub.add_parser("status")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "import":
            video, task = Path(args.video).expanduser(), Path(args.task).expanduser()
            need_ffmpeg()
            if not video.is_file():
                raise Refused(f"no video file {video}")
            if not task.is_dir():
                raise Refused(f"no task folder {task}")
            out = build(video.resolve(), task.resolve(), f"file {video.resolve()}", datetime.now(),
                        args.keep_video, args.model, args.allow_download)
            print(f"Written: {out}")
            return 0
        if args.cmd == "start":
            return start(Path(args.task).expanduser().resolve(), args.max_minutes)
        if args.cmd == "stop":
            return stop(args.keep_video, args.model, args.allow_download)
        return status()
    except Refused as e:
        print(f"Baton record: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
