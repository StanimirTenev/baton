"""tools/baton_record.py: the screen and the voice into a task folder's zapisi/.

A Clipy-like recorder (the idea, not the code): an existing video or a live capture becomes
`<task>/zapisi/<stamp>/zapis.md` -- transcript, moments, one frame each -- with no network and no
install. Built on a synthetic video (ffmpeg's own test sources); skipped where ffmpeg is absent.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from conftest import child_env

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "baton_record.py"
FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")
needs_ffmpeg = pytest.mark.skipif(not FFMPEG, reason="ffmpeg is not installed")

spec = importlib.util.spec_from_file_location("baton_record", TOOL)
rec = importlib.util.module_from_spec(spec)
sys.modules["baton_record"] = rec
spec.loader.exec_module(rec)


def _task(tmp_path: Path) -> Path:
    task = tmp_path / "tasks" / "demo"
    task.mkdir(parents=True)
    (task / "LOGBOOK.md").write_text("# demo\n", "utf-8")
    return task


def _ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", *args], check=True, timeout=60)


@pytest.fixture
def talk(tmp_path):
    """6 s of the test picture and a tone: no scene cut, no words."""
    out = tmp_path / "in.mp4"
    _ff("-f", "lavfi", "-i", "testsrc=duration=6", "-f", "lavfi", "-i", "sine=duration=6",
        "-shortest", "-y", str(out))
    return out


@pytest.fixture
def no_engine(monkeypatch):
    monkeypatch.setattr(rec, "find_engine", lambda model, allow: (None, ["faster-whisper: (test) none"]))


def _zapis(task: Path) -> Path:
    found = list((task / "zapisi").glob("*/zapis.md"))
    assert len(found) == 1, found
    return found[0]


# --- import -------------------------------------------------------------------------------------

@needs_ffmpeg
def test_import_writes_zapis_and_frames_and_not_the_video(tmp_path, talk, no_engine):
    task = _task(tmp_path)
    assert rec.main(["import", str(talk), "--task", str(task)]) == 0
    md = _zapis(task)
    text = md.read_text("utf-8")
    for part in ("- Source: file ", "- Duration: 00:06", "- Date: ", "- Video: ", "- Speech engine: none",
                 "## Transcript", "## Moments", "| time | why | frame |", rec.NOTE_IMAGES):
        assert part in text, part
    frames = sorted((md.parent / "frames").glob("*.jpg"))
    assert len(frames) == 3, "nothing detected in 6 s: the even-interval fallback, three frames"
    assert "even interval (nothing detected)" in text
    for f in frames:
        assert f"frames/{f.name}" in text
    assert str(talk) in text and "not copied" in text
    assert not list(md.parent.glob("video*")), "the video is not kept unless --keep-video"
    assert talk.is_file()


@needs_ffmpeg
def test_keep_video_copies_it_in(tmp_path, talk, no_engine):
    task = _task(tmp_path)
    assert rec.main(["import", str(talk), "--task", str(task), "--keep-video"]) == 0
    md = _zapis(task)
    assert (md.parent / "video.mp4").is_file() and talk.is_file()


@needs_ffmpeg
def test_hard_cuts_are_scene_moments(tmp_path, no_engine):
    cuts = tmp_path / "cuts.mp4"
    _ff("-f", "lavfi", "-i", "color=red:s=320x240:d=3", "-f", "lavfi", "-i", "color=blue:s=320x240:d=3",
        "-f", "lavfi", "-i", "color=green:s=320x240:d=3", "-filter_complex",
        "[0][1][2]concat=n=3:v=1:a=0", "-y", str(cuts))
    assert [round(t) for t in rec.scene_times("ffmpeg", cuts)] == [3, 6]
    task = _task(tmp_path)
    assert rec.main(["import", str(cuts), "--task", str(task)]) == 0
    text = _zapis(task).read_text("utf-8")
    assert text.count("| scene change |") == 2 and "even interval" not in text
    assert "no audio track" in text


@needs_ffmpeg
def test_a_second_import_in_the_same_minute_gets_its_own_folder(tmp_path, talk, no_engine):
    task = _task(tmp_path)
    assert rec.main(["import", str(talk), "--task", str(task)]) == 0
    assert rec.main(["import", str(talk), "--task", str(task)]) == 0
    assert len(list((task / "zapisi").glob("*/zapis.md"))) == 2


# --- moments ------------------------------------------------------------------------------------

def test_moments_merge_close_ones_and_keep_both_reasons():
    got = rec.moments([10.0, 30.0], [(10.5, 'said "look"')], 60)
    found = [m for m in got if not m[1].startswith("interval")]
    assert found == [(10.0, 'scene change; said "look"'), (30.0, "scene change")]


def _gaps(got, duration):
    times = [0.0] + [t for t, _ in got] + [duration]
    return [b - a for a, b in zip(times, times[1:])]


def test_a_long_stretch_without_a_moment_gets_interval_frames():
    """Row 227 (the Windows test, 29.11): 77 s, no speech engine, one scene change at 00:02 -- one
    frame and nothing to the end. The interval frames ran only when nothing at all was found."""
    got = rec.moments([2.0], [], 77)
    assert got[0] == (2.0, "scene change")
    assert max(_gaps(got, 77)) <= rec.FILL, got
    assert len(got) == len({round(t) for t, _ in got}), "no two frames at the same second"


def test_interval_frames_never_push_out_a_found_moment_and_stay_capped():
    got = rec.moments([2.0, 900.0], [(1500.0, 'said "look"')], 1800)
    assert len(got) <= rec.CAP
    assert {t for t, why in got if not why.startswith("interval")} == {2.0, 900.0, 1500.0}
    full = rec.moments([float(t) for t in range(0, 300, 3)], [], 1800)
    assert len(full) == rec.CAP and all(not why.startswith("interval") for _, why in full)


def test_moments_are_capped_and_spread_over_the_whole_video():
    got = rec.moments([float(t) for t in range(0, 300, 3)], [], 300, cap=30)
    assert len(got) == 30 and got[0][0] == 0.0 and got[-1][0] == 297.0


def test_nothing_detected_falls_back_to_an_even_interval():
    assert [round(t) for t, _ in rec.moments([], [], 100)] == [5, 15, 25, 35, 45, 55, 65, 75, 85, 95]
    assert len(rec.moments([], [], 3)) == 3
    assert len(rec.moments([], [], 3600)) == rec.CAP


def test_cue_words_in_english_and_bulgarian():
    got = rec.cue_moments([(1.0, 2.0, "Look, it breaks here."), (4.0, 5.0, "nothing to see"),
                           (7.0, 8.0, "Виж тук, това се чупи")])
    assert got == [(1.0, 'said "look", "breaks", "here"'), (7.0, 'said "виж", "тук", "това", "чупи"')]


# --- speech: only what is installed, nothing downloaded -----------------------------------------

FAKE = '''
import json, os
class _S:
    def __init__(self, a, b, t): self.start, self.end, self.text = a, b, t
class _I: language = "en"
class WhisperModel:
    def __init__(self, name, **kw):
        open(os.environ["FAKE_FW_LOG"], "w").write(json.dumps({"name": name, **kw,
             "offline": os.environ.get("HF_HUB_OFFLINE")}))
    def transcribe(self, audio, **kw):
        return iter([_S(0.5, 1.5, "look here it breaks"), _S(3.0, 4.0, " and then")]), _I()
'''


@pytest.fixture
def fake_fw(tmp_path, monkeypatch):
    lib = tmp_path / "fakelib" / "faster_whisper"
    lib.mkdir(parents=True)
    (lib / "__init__.py").write_text(FAKE, "utf-8")
    monkeypatch.setenv("PYTHONPATH", str(lib.parent))
    monkeypatch.setenv("FAKE_FW_LOG", str(tmp_path / "fw.json"))
    monkeypatch.setenv("HF_HUB_CACHE", str(tmp_path / "hub"))
    monkeypatch.delenv("BATON_WHISPER_PYTHON", raising=False)
    monkeypatch.delenv("BATON_WHISPER_MODEL", raising=False)
    monkeypatch.setenv("PATH", str(Path(shutil.which("ffmpeg") or "/x").parent))
    return tmp_path / "fw.json"


@needs_ffmpeg
def test_a_cached_model_is_used_offline_and_cues_become_moments(tmp_path, talk, fake_fw):
    (tmp_path / "hub" / "models--Systran--faster-whisper-tiny").mkdir(parents=True)
    task = _task(tmp_path)
    assert rec.main(["import", str(talk), "--task", str(task)]) == 0
    called = json.loads(fake_fw.read_text("utf-8"))
    assert called["name"] == "tiny" and called["local_files_only"] is True and called["offline"] == "1"
    text = _zapis(task).read_text("utf-8")
    assert "- Speech engine: faster-whisper (model tiny)" in text
    assert "[00:00] look here it breaks" in text and "[00:03] and then" in text
    assert '| 00:00 | said "look", "here", "breaks" |' in text


@needs_ffmpeg
def test_no_cached_model_means_no_download_and_says_so(tmp_path, talk, fake_fw):
    task = _task(tmp_path)
    assert rec.main(["import", str(talk), "--task", str(task)]) == 0
    assert not fake_fw.exists(), "the engine was not even started: it would have fetched a model"
    text = _zapis(task).read_text("utf-8")
    assert "- Speech engine: none" in text and "--allow-download" in text
    assert "whisper.cpp" in text and "openai-whisper" in text, "names every engine looked for"


@needs_ffmpeg
def test_allow_download_is_the_only_way_to_fetch(tmp_path, talk, fake_fw):
    task = _task(tmp_path)
    assert rec.main(["import", str(talk), "--task", str(task), "--allow-download"]) == 0
    called = json.loads(fake_fw.read_text("utf-8"))
    assert called["name"] == "small" and called["local_files_only"] is False and called["offline"] is None


@needs_ffmpeg
def test_a_silent_microphone_is_not_sent_to_the_engine(tmp_path, fake_fw):
    """29.11, live: 6 s at -46 dB kept faster-whisper inventing text for three minutes."""
    (tmp_path / "hub" / "models--Systran--faster-whisper-tiny").mkdir(parents=True)
    quiet = tmp_path / "quiet.mp4"
    _ff("-f", "lavfi", "-i", "testsrc=duration=4", "-f", "lavfi", "-i", "sine=duration=4,volume=-50dB",
        "-shortest", "-y", str(quiet))
    task = _task(tmp_path)
    assert rec.main(["import", str(quiet), "--task", str(task)]) == 0
    assert not fake_fw.exists(), "the engine was not started"
    text = _zapis(task).read_text("utf-8")
    assert "- Speech engine: none -- the sound never rose above" in text and "check the microphone" in text


# --- refusals -----------------------------------------------------------------------------------

def test_without_ffmpeg_it_says_how_to_install_and_fails(tmp_path):
    task = _task(tmp_path)
    empty = tmp_path / "bin"
    empty.mkdir()
    out = subprocess.run([sys.executable, str(TOOL), "import", str(tmp_path / "x.mp4"), "--task", str(task)],
                         capture_output=True, text=True, env=child_env(PATH=str(empty)), timeout=60)
    assert out.returncode != 0
    assert "ffmpeg" in out.stderr and "not found" in out.stderr and "Install ffmpeg by hand" in out.stderr
    assert not (task / "zapisi").exists()


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the Linux back end")
def test_wayland_is_refused_with_the_reason(monkeypatch):
    monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")
    monkeypatch.setenv("DISPLAY", ":0")       # XWayland sets one too; it still is Wayland
    with pytest.raises(rec.Refused, match="Wayland.*not supported yet"):
        rec.capture_inputs("ffmpeg")


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the Linux back end")
def test_no_display_is_refused_and_nothing_starts(tmp_path, monkeypatch):
    monkeypatch.delenv("XDG_SESSION_TYPE", raising=False)
    monkeypatch.delenv("DISPLAY", raising=False)
    with pytest.raises(rec.Refused, match="no display"):
        rec.capture_inputs("ffmpeg")
    if FFMPEG:
        task = _task(tmp_path)
        env = child_env()
        env.pop("DISPLAY", None)
        env.pop("XDG_SESSION_TYPE", None)
        out = subprocess.run([sys.executable, str(TOOL), "start", "--task", str(task)],
                             capture_output=True, text=True, env=env, timeout=60)
        assert out.returncode != 0 and "no display" in out.stderr
        assert not rec.state_file().exists()


# --- live capture, with ffmpeg's test sources for a screen -----------------------------------

@pytest.fixture
def fake_screen(monkeypatch):
    monkeypatch.setattr(rec, "capture_inputs", lambda ff: (
        ["-re", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=10"],
        ["-re", "-f", "lavfi", "-i", "sine"], "test sources"))
    monkeypatch.setattr(rec, "WAIT_S", 0.5)


@needs_ffmpeg
@pytest.mark.skipif(os.name == "nt", reason="SIGINT is the POSIX stop")
def test_start_writes_nothing_in_the_task_folder_until_stop(tmp_path, fake_screen, no_engine, capsys):
    task = _task(tmp_path)
    before = sorted(p.name for p in task.rglob("*"))
    assert rec.main(["start", "--task", str(task), "--max-minutes", "1"]) == 0
    st = json.loads(rec.state_file().read_text("utf-8"))
    assert rec.alive(st["pid"])
    time.sleep(2.5)
    assert sorted(p.name for p in task.rglob("*")) == before, "nothing in the task folder while recording"
    assert Path(st["video"]).parent == rec.state_dir() and Path(st["video"]).stat().st_size > 0
    assert rec.main(["status"]) == 0 and "recording: since" in capsys.readouterr().out
    assert rec.main(["start", "--task", str(task)]) == 2, "one recording at a time"
    assert rec.main(["stop"]) == 0
    assert not rec.alive(st["pid"]) and not rec.state_file().exists()
    text = _zapis(task).read_text("utf-8")
    assert "- Source: live screen capture (test sources)" in text
    assert "- Duration: 00:0" in text and "- Duration: 00:00" not in text
    assert Path(st["video"]).is_file(), "the video stays outside, where zapis.md says"
    assert st["video"] in text


@needs_ffmpeg
@pytest.mark.skipif(os.name == "nt", reason="the kill is POSIX; this stands in for Windows' hard stop")
def test_a_recording_killed_outright_is_still_readable(tmp_path, fake_screen, no_engine):
    """Windows has no SIGINT for a detached ffmpeg: it is ended outright. The .mkv and the remux
    are what make that readable -- checked here with SIGKILL, the same kind of end."""
    task = _task(tmp_path)
    assert rec.main(["start", "--task", str(task)]) == 0
    st = json.loads(rec.state_file().read_text("utf-8"))
    time.sleep(3)
    os.kill(st["pid"], signal.SIGKILL)
    assert rec.main(["stop"]) == 0
    text = _zapis(task).read_text("utf-8")
    assert "- Duration: 00:00" not in text and len(list(_zapis(task).parent.glob("frames/*.jpg"))) >= 1


@needs_ffmpeg
@pytest.mark.skipif(os.name == "nt", reason="POSIX stop")
def test_a_recording_past_its_cap_ends_by_itself_and_stop_still_builds(tmp_path, fake_screen, no_engine, capsys):
    task = _task(tmp_path)
    assert rec.main(["start", "--task", str(task), "--max-minutes", "0.05"]) == 0   # 3 s
    st = json.loads(rec.state_file().read_text("utf-8"))
    end = time.time() + 15
    while time.time() < end and rec.alive(st["pid"]):
        time.sleep(0.3)
    assert not rec.alive(st["pid"]), "ffmpeg's own -t ended it"
    capsys.readouterr()
    assert rec.main(["status"]) == 0 and capsys.readouterr().out.startswith("ended")
    assert rec.main(["stop"]) == 0
    assert "- Duration: 00:03" in _zapis(task).read_text("utf-8")


@needs_ffmpeg
@pytest.mark.skipif(os.name == "nt", reason="POSIX processes")
def test_a_pid_reused_after_the_cap_is_never_signalled(tmp_path, talk, no_engine):
    """The recording ended at its cap long ago; its pid now belongs to another program."""
    task = _task(tmp_path)
    other = subprocess.Popen(["sleep", "30"])
    try:
        video = rec.state_dir() / "rec-old.mkv"
        _ff("-i", str(talk), "-c:v", "libx264", "-c:a", "aac", "-y", str(video))
        rec.state_file().write_text(json.dumps({
            "pid": other.pid, "started": "2026-01-01T10:00:00", "task": str(task), "video": str(video),
            "log": str(video.with_suffix(".log")), "capture": "x", "max_minutes": 30}), "utf-8")
        assert rec.main(["stop"]) == 0
        assert other.poll() is None, "the other program was not touched"
        _zapis(task)
    finally:
        other.kill()
        other.wait()


@pytest.mark.skipif(os.name == "nt", reason="a symlink and a stub without .exe")
def test_only_ffprobe_missing_is_named_as_such(tmp_path):
    task = _task(tmp_path)
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    real = shutil.which("ffmpeg")
    if real:
        os.symlink(real, bin_ / "ffmpeg")
    else:
        (bin_ / "ffmpeg").write_text("#!/bin/sh\n", "utf-8")
        (bin_ / "ffmpeg").chmod(0o755)
    out = subprocess.run([sys.executable, str(TOOL), "import", str(tmp_path / "x.mp4"), "--task", str(task)],
                         capture_output=True, text=True, env=child_env(PATH=str(bin_)), timeout=60)
    assert out.returncode != 0 and "ffprobe not found" in out.stderr and "ffmpeg and" not in out.stderr


@pytest.mark.skipif(os.name == "nt", reason="file owners are POSIX")
def test_a_state_folder_owned_by_someone_else_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(rec.os, "getuid", lambda: os.stat(tmp_path).st_uid + 1)
    with pytest.raises(rec.Refused, match="another user"):
        rec.state_dir()


@pytest.mark.skipif(os.name == "nt", reason="POSIX processes")
def test_a_second_stop_while_the_first_runs_is_refused(tmp_path, capsys):
    other = subprocess.Popen(["sleep", "30"])
    try:
        rec.state_file().write_text(json.dumps({
            "pid": 1, "started": "2026-01-01T10:00:00", "task": str(tmp_path), "video": "x.mkv",
            "log": "x.log", "capture": "x", "max_minutes": 30, "stopping": other.pid}), "utf-8")
        assert rec.main(["stop"]) == 2 and "already turning" in capsys.readouterr().err
        assert rec.state_file().is_file()
    finally:
        other.kill()
        other.wait()


@needs_ffmpeg
@pytest.mark.skipif(os.name == "nt", reason="POSIX processes")
def test_a_stop_that_died_leaves_the_next_one_free_and_keep_video_moves_it_in(tmp_path, talk, no_engine):
    """A `stop` killed mid-way leaves its pid in the state; the next `stop` goes on."""
    task = _task(tmp_path)
    gone = subprocess.Popen(["true"])
    gone.wait()
    video = rec.state_dir() / "rec-old.mkv"
    _ff("-i", str(talk), "-c:v", "libx264", "-c:a", "aac", "-y", str(video))
    rec.state_file().write_text(json.dumps({
        "pid": gone.pid, "started": "2026-01-01T10:00:00", "task": str(task), "video": str(video),
        "log": str(video.with_suffix(".log")), "capture": "x", "max_minutes": 30, "stopping": gone.pid}),
        "utf-8")
    assert rec.main(["stop", "--keep-video"]) == 0
    md = _zapis(task)
    assert (md.parent / "video.mkv").is_file() and not video.exists(), "moved in, not copied"
    assert "- Video: video.mkv, in this folder (--keep-video)" in md.read_text("utf-8")
    assert not rec.state_file().exists()


@needs_ffmpeg
@pytest.mark.skipif(os.name == "nt", reason="POSIX processes")
def test_a_killed_build_s_folder_is_removed_and_a_running_one_is_not(tmp_path, talk, no_engine):
    """A `stop` killed outright never reaches build()'s `finally`: its build folder, with the
    whole sound as audio.wav, stayed in the state folder. The next build removes it -- but not
    the folder of a build still running (an `import` in another terminal)."""
    gone = subprocess.Popen(["true"])
    gone.wait()
    other = subprocess.Popen(["sleep", "30"])
    try:
        dead = rec.state_dir() / f"build-{gone.pid}-abc"
        live = rec.state_dir() / f"build-{other.pid}-def"
        for d in (dead, live):
            d.mkdir()
            (d / "audio.wav").write_bytes(b"RIFF")
        assert rec.main(["import", str(talk), "--task", str(_task(tmp_path))]) == 0
        assert not dead.exists(), "the killed build's folder is left behind"
        assert (live / "audio.wav").is_file(), "a running build's folder was removed"
        assert sorted(p.name for p in rec.state_dir().glob("build-*")) == [live.name]
    finally:
        other.kill()
        other.wait()


def test_stop_with_nothing_recording_fails(capsys):
    assert rec.main(["stop"]) == 2 and "nothing is recording" in capsys.readouterr().err


def test_the_state_folder_is_private(tmp_path):
    d = rec.state_dir()
    assert d == tmp_path / ".baton.record"
    if os.name != "nt":
        assert d.stat().st_mode & 0o077 == 0


# --- where the output goes next -----------------------------------------------------------------

HOOK = ROOT / "hooks" / "baton_stop.py"
_s = importlib.util.spec_from_file_location("bs_record", HOOK)
bs = importlib.util.module_from_spec(_s)
sys.modules["bs_record"] = bs
_s.loader.exec_module(bs)


def _with_output(task: Path, age: float):
    out = task / "zapisi" / "2026-11-29_1000"
    (out / "frames").mkdir(parents=True, exist_ok=True)
    (out / "frames" / "01_00-00.jpg").write_bytes(b"\xff\xd8 not a real jpeg")
    (out / "zapis.md").write_text("# Recording\n", "utf-8")
    then = time.time() - age
    os.utime(task / "LOGBOOK.md", (then - 600, then - 600))
    for f in out.rglob("*"):
        os.utime(f, (then, then))


def test_stop_asks_for_an_entry_once_the_output_is_written(tmp_path):
    task = _task(tmp_path)
    _with_output(task, age=120)
    got = bs.unrecorded(task.parent, "LOGBOOK.md")
    assert len(got) == 1 and got[0].startswith("demo (newest: zapisi")
    _with_output(task, age=30)
    assert bs.unrecorded(task.parent, "LOGBOOK.md") == [], "within Stop's 90 s grace: not yet"


def test_through_the_hook_the_stop_call_s_output_is_this_session_s_work(tmp_path):
    """Run as the harness runs Stop. The files are written by the Bash call that ran `stop`
    (which names no folder): the call's time window makes them this session's, so the turn is
    handed back for an entry. Written by another session's call, they are only said, once."""
    from test_whose_work import ELSEWHERE, _stop, _task as task_, _transcript
    for case, calls, blocks in (
            ("mine", [ELSEWHERE, ("Bash", {"command": "python3 tools/baton_record.py stop"}, 310, 20)], True),
            # `stop` in the background, outside any call's window: `start --task` named the folder
            ("started", [ELSEWHERE, ("Bash", {"command": "python3 tools/baton_record.py start --task "
                                              + str(tmp_path / "started" / "tasks" / "demo")}, 1500, 1)], True),
            ("other", [ELSEWHERE], False)):
        here = tmp_path / case
        folder = task_(here, "demo")
        out_dir = folder / "zapisi" / "2026-11-29_1000"
        (out_dir / "frames").mkdir(parents=True)
        for f in (out_dir / "zapis.md", out_dir / "frames" / "01_00-00.jpg"):
            f.write_text("x", "utf-8")
            os.utime(f, (time.time() - 300, time.time() - 300))
        out = _stop(here, _transcript(here / "t.jsonl", calls))
        if blocks:
            assert out.get("decision") == "block" and "zapisi" in out.get("reason", ""), out
        else:
            assert out.get("decision") != "block" and "zapisi" in out.get("systemMessage", ""), out


def test_corpus_reads_zapis_md_and_never_the_pictures_or_the_video(tmp_path):
    spec = importlib.util.spec_from_file_location("bc_record", ROOT / "tools" / "baton_corpus.py")
    corpus = importlib.util.module_from_spec(spec)
    sys.modules["bc_record"] = corpus
    spec.loader.exec_module(corpus)
    task = _task(tmp_path)
    _with_output(task, age=0)
    (task / "zapisi" / "2026-11-29_1000" / "video.mkv").write_bytes(b"\x1a\x45\xdf\xa3")
    names = sorted(f.name for _, f in corpus.walk([task.parent], corpus.Scope([])))
    assert names == ["LOGBOOK.md", "zapis.md"]


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
def test_the_ledger_records_entries_only_never_the_recording(tmp_path):
    from test_ledger import World
    w = World(tmp_path)
    log = w.task()
    _with_output(log.parent, age=0)
    w.through()
    lines = w.records()
    assert lines, "the ledger recorded the entries"
    blob = json.dumps(lines)
    assert "zapisi" not in blob and ".jpg" not in blob and "zapis.md" not in blob
