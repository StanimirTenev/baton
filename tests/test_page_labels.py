"""ZA-OPRAVYANE row 225 (29.11): unslop-anything's detector, run on Baton's page (`PAGE` in
tools/baton_page.py) and on the entry page (.baton-etap.html from tools/baton_entry.py), named
the card headings set in small capitals with tracking -- `text-transform:uppercase;
letter-spacing:.06em` -- the mark of a generated interface, and `.toast{transition:.2s}`, a
transition on every property. The headings are sentences now, in the body face, without
tracking; the toast moves only its opacity and position. The `:hover` rules it also named stay:
they are feedback only, nothing hides behind them.
"""
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name + "_row225", ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _rules(css: str, selector: str) -> list[str]:
    """The declarations of every rule whose selector is exactly `selector`, in order."""
    return [m.group(1) for m in re.finditer(r"(?:^|[}\s])" + re.escape(selector) + r"\s*\{([^}]*)\}", css)]


def _last(css: str, selector: str, prop: str) -> str | None:
    """The value `prop` ends with for `selector` -- the last rule that sets it wins."""
    found = None
    for body in _rules(css, selector):
        for m in re.finditer(r"(?:^|;)\s*" + re.escape(prop) + r"\s*:\s*([^;]+)", body):
            found = m.group(1).strip()
    return found


def test_the_page_card_headings_are_sentences_without_tracking():
    css = _load("baton_page").PAGE
    assert _rules(css, ".card h2"), "the rule is gone, not fixed"
    assert _last(css, ".card h2", "text-transform") in (None, "none")
    assert _last(css, ".card h2", "letter-spacing") in (None, "0", "normal")


def test_the_toast_moves_only_opacity_and_position():
    css = _load("baton_page").PAGE
    assert _last(css, ".toast", "transition") == "opacity .2s, transform .2s"


def test_the_entry_page_headings_are_sentences_without_tracking(tmp_path):
    be = _load("baton_entry")
    book = tmp_path / "LOGBOOK.md"
    book.write_text("# demo\n", "utf-8")
    page = be.stage_page(book, book.read_text("utf-8"), "## 2026-11-29 10:00 — x\n\nbody", 0.0)
    html = page.read_text("utf-8")
    css = html[html.index("<style>"):html.index("</style>")]
    assert "<h2>The entry</h2>" in html
    assert _last(css, "h2", "text-transform") in (None, "none")
    assert _last(css, "h2", "letter-spacing") in (None, "0", "normal")
