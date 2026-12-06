"""Row 239 (02.12.2026, the first shared task linux <-> Windows): friends made by copying the codes
-- an invitation pasted, the reply sent back by hand -- leave the side that accepted at
`accepted-by-me` for good: nothing comes back to tell it the reply arrived. On v3.50.0 that side
could not start a shared task ("no friend ... that both sides accepted"), nor pull one.

The side that accepted trusted the key by its own decision, so a shared task with it is allowed
from there; and once that friend's box serves a pull, the friend has the reply, and the status
becomes `mutual`. The pairing here is the real one, through `baton_page.py --invite/--accept`, not
friends.json written by hand (which is what hid this).
"""
from __future__ import annotations

import json
import shutil
import socket
import subprocess
import sys

import pytest

from test_shared import PAGE, Install, _free, _id, _task, _wait_box

pytestmark = [pytest.mark.page,
              pytest.mark.skipif(not shutil.which("ssh-keygen"), reason="ssh-keygen is not here")]


def _page(inst, *args, stdin=None):
    out = subprocess.run([sys.executable, str(PAGE), *args], input=stdin, capture_output=True, text=True,
                         env=inst.env, timeout=120)
    assert out.returncode == 0, (args, out.stdout, out.stderr)
    return out.stdout


def _status(inst, other):
    return json.loads((inst.dir / "identity" / "friends.json").read_text())["friends"][_id(other)]["status"]


@pytest.fixture
def copied(tmp_path):
    """a invites, b pastes it and accepts, a pastes b's reply: the copy path, by the CLI."""
    udp = _free(socket.SOCK_DGRAM)
    a = Install(tmp_path, "a", udp, "127.0.0.2")
    b = Install(tmp_path, "b", udp, "127.0.0.3")
    invite = _page(a, "--invite", "hello")
    reply = _page(b, "--accept", "-", stdin=invite)
    assert "accepted your invitation" in _page(a, "--accept", "-", stdin=reply)
    assert _status(a, b) == "mutual" and _status(b, a) == "accepted-by-me"
    yield a, b
    for x in (a, b):
        if x.ticket:
            x.close_page()


def test_the_side_that_accepted_can_start_a_shared_task_and_both_write(copied):
    a, b = copied
    b.open_page()
    task = _task(b.cli("create", "From the accepting side", "--with", _id(a)).stdout)
    _wait_box(b)
    assert "1 shared task(s)" in a.cli("pull").stdout
    a.cli("write", task, "from the inviter", "--turn", "them")
    book = next((b.root / ".shared").iterdir()) / "LOGBOOK.md"
    assert "> from the inviter" in book.read_text()
    b.cli("write", task, "and back")
    assert "> and back" in book.read_text()


def test_the_side_that_accepted_can_pull_and_then_knows_it_is_mutual(copied):
    a, b = copied
    a.open_page()
    task = _task(a.cli("create", "From the inviter", "--with", _id(b)).stdout)
    _wait_box(a)
    assert "1 shared task(s)" in b.cli("pull").stdout
    assert _status(b, a) == "mutual", "their box served us: they have the reply"
    b.cli("write", task, "pulled and written")
    assert "> pulled and written" in (next((a.root / ".shared").iterdir()) / "LOGBOOK.md").read_text()
