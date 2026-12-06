"""Row 238 (02.12.2026, the first shared task linux <-> Windows): on Windows the install's key
was refused by ssh-keygen -- "UNPROTECTED PRIVATE KEY FILE ... too open" -- and `--invite` said
only "ssh-keygen did not sign".

Reproduced on the Windows machine on 06.12 with v3.50.0: a key made by Git's ssh-keygen (what a
hook run through bash finds first on PATH) keeps the folder's inherited ACL, and Windows' own
ssh-keygen, which `--invite` finds from PowerShell, then refuses it. A key made by Windows'
ssh-keygen is not refused. So the key is made owner-only with icacls before it is moved into
place, and a refusal names its cause and the command that fixes it.
"""
from __future__ import annotations

import importlib.util
import os
import shutil
import stat
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "hooks" / "baton_session_start.py"
PAGE = ROOT / "tools" / "baton_page.py"

needs_keygen = pytest.mark.skipif(not shutil.which("ssh-keygen"), reason="ssh-keygen is not here")


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@needs_keygen
@pytest.mark.skipif(os.name == "nt", reason="the fake icacls is a shell script")
def test_on_windows_the_new_key_is_made_owner_only_before_it_is_moved_in(tmp_path, monkeypatch):
    log = tmp_path / "icacls.log"
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    fake = bin_ / "icacls"
    # Records its arguments and whether the key is still in the folder it was made in.
    fake.write_text(f'#!/bin/sh\nfor a in "$@"; do printf "%s\\n" "$a"; done >> "{log}"\n'
                    f'echo --- >> "{log}"\n')
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_) + os.pathsep + os.environ.get("PATH", ""))
    monkeypatch.setenv("USERNAME", "дигитал сълюшънс")
    ident = tmp_path / "identity"
    monkeypatch.setenv("BATON_IDENTITY", str(ident))
    mod = _load(HOOK, "bss_acl")
    monkeypatch.setattr(mod, "WINDOWS", True)
    assert mod.own_id()
    args = log.read_text("utf-8").split("\n")
    key_arg = args[0]
    assert Path(key_arg).name == "baton_ed25519" and Path(key_arg).parent != ident, \
        "icacls ran on the key where it was made, before it was moved in"
    assert args[1:4] == ["/inheritance:r", "/grant:r", "дигитал сълюшънс:F"]
    assert (ident / "baton_ed25519").is_file()


@needs_keygen
def test_not_on_windows_icacls_is_not_run(tmp_path, monkeypatch):
    import subprocess
    monkeypatch.setenv("BATON_IDENTITY", str(tmp_path / "identity"))
    mod = _load(HOOK, "bss_acl_posix")
    monkeypatch.setattr(mod, "WINDOWS", False)
    called, real = [], subprocess.run
    monkeypatch.setattr(subprocess, "run", lambda argv, *a, **k: (called.append(str(argv[0])), real(argv, *a, **k))[1])
    assert mod.own_id()
    assert called and not any("icacls" in c for c in called)


@needs_keygen
@pytest.mark.skipif(os.name == "nt", reason="file modes are POSIX here")
def test_a_key_others_can_read_is_said_with_its_cause_and_the_fix(tmp_path, monkeypatch):
    ident = tmp_path / "identity"
    monkeypatch.setenv("BATON_IDENTITY", str(ident))
    page = _load(PAGE, "page_acl")
    assert page.hook().own_id()
    key = ident / "baton_ed25519"
    key.chmod(0o644)
    with pytest.raises(page.PageError) as got:
        page.make_invite("hello")
    msg = str(got.value)
    assert "permissions" in msg and str(key) in msg
    assert "chmod 600" in msg
    key.chmod(stat.S_IRUSR | stat.S_IWUSR)
    assert page.make_invite("hello")


@needs_keygen
def test_the_cli_says_it_too(tmp_path):
    """`--invite` as the agent runs it: exit 1 and the cause, not "did not sign"."""
    if os.name == "nt":
        pytest.skip("file modes are POSIX here")
    import subprocess
    env = dict(os.environ, BATON_IDENTITY=str(tmp_path / "identity"), BATON_PAGE="off", BATON_BOX="off",
               HOME=str(tmp_path / "home"))
    subprocess.run([sys.executable, "-c", "import importlib.util as u, sys; s = u.spec_from_file_location"
                    "('h', sys.argv[1]); m = u.module_from_spec(s); s.loader.exec_module(m); m.own_id()",
                    str(HOOK)], env=env, check=True, timeout=60)
    (tmp_path / "identity" / "baton_ed25519").chmod(0o644)
    out = subprocess.run([sys.executable, str(PAGE), "--invite", "hi"], env=env, capture_output=True,
                         text=True, timeout=60)
    assert out.returncode != 0
    assert "permissions" in out.stderr + out.stdout and "chmod 600" in out.stderr + out.stdout
