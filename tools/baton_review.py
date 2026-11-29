#!/usr/bin/env python3
"""Review an index against the files it points at, with Jev (TypeSafe System One).

    python3 tools/baton_review.py --stale           # has a pointer gone stale?
    python3 tools/baton_review.py --which <file>    # which claim is unsupported?
    python3 tools/baton_review.py --tasks           # do the task headers still match?

(The Bulgarian flags from before v3.1.0 -- --dali, --koe, --zadachi -- still work.)

Optional, and off unless you configure it. **The hooks never call this and never
touch the network.** Logbooks carry client matter; that is not a thing to send
anywhere on a schedule. This is a separate move a person makes on purpose, and it
needs an OpenRouter key -- without one, nothing here runs and the rest of Baton is
unaffected.

The problem it addresses is the one Baton cannot check with string matching: an
index line that asserts something the file it points at has since contradicted.
There is no textual signature for a contradiction. Either someone re-reads both,
or it rots. Measured here on 19 such pointers: six were wrong, two in ways no
pattern could have found.

⚠️ **The individual answer is not a verdict.** In TypeSafe's own words: calibration
is measured across groups of predictions and does not guarantee that an individual
answer is correct. This ranks and says "look here". A person opens the file and
decides. Nothing is rewritten because a number was high.

## The two questions want OPPOSITE amounts of evidence

Measured 2026-09-23, not assumed, and the easiest thing here to get backwards:

| question | evidence | what the other way does |
|---|---|---|
| "has the pointer gone stale?" | an EXTRACT (~2600 chars), see `izvadka` | the whole file drops real cases 0.73 → 0.43 |
| "which claim is unsupported?" | the WHOLE file | an extract gives false ones: 0.02 against 0.97 |

One reason both ways: a summary judgement is DILUTED by a long text, while a single
claim has its evidence SOMEWHERE in it -- and a cut above that evidence fails the
claim innocently.

## `--zadachi`: the header against its own logbook

Same shape, different corpus: a task header's `sledvashto` and `kriterii_zavarshvane` are
pointers, and the logbook below them is the source. A header saying "waiting for the
supplier" over a logbook whose last three entries are about something else is the same
rot as a stale index line, and equally invisible to string matching.

⚠️ **The threshold below was NOT measured on this corpus.** It was measured on a memory
index. Task headers are shorter, logbooks are longer and newest-first. Treat `--zadachi`
output as an ordering to look at, and measure your own threshold before trusting a number.

## The threshold, and the band around it

`PRAG = 0.46`, measured by hand on 14 of 19 pointers checked personally.

⚠️ It was once written here that everything ≥0.47 turned out real and everything
≤0.45 false. **Retired by measurement on 2026-09-23**: that is a 0.02 separation,
and three identical runs over 45 pointers put the spread at 0.09–0.12 in exactly
that region. The number is an ORDERING. There is no sharp edge.

That measurement is why `SIVA = (0.35, 0.60)` exists: inside the band a single draw
is partly a coin flip, so `--dali` and `--zadachi` draw three times and average.
See `stoynost()` for the numbers.

⚠️ Both are measured on ONE corpus of 19 rows, in one person's writing, in Bulgarian.
A starting point, not a constant. Run it on your own index, check what it flags by
hand, and move the numbers to where they separate yours.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

ENDPOINT = "https://openrouter.ai/api/alpha/decisions"
MODEL = "~typesafe/jev-latest"

THRESHOLD = 0.46          # measured, not assumed -- see the module docstring
GREY_BAND = (0.35, 0.60)  # the band where one draw is partly a coin flip -- measured
DRAWS = 3        # draws inside that band, averaged
EXTRACT_CHARS = 2600      # for --dali: the extract that question wants
WHOLE_CHARS = 28000        # for --koe: a CEILING, not a promise; it announces itself

LINK = re.compile(r"\[([^\]]+)\]\(([^)#]+\.md)\)")

HOOK = Path(__file__).resolve().parent.parent / "hooks" / "baton_session_start.py"

# What a task header asserts about where the work stands. These are the pointers;
# the logbook under them is the source of truth, exactly as an index line points at
# a detail file.
# `chaka` was here until 2026-09-26 and was read on every run. Measured across
# every task on the machine: not one used it. A field nobody fills is not a field,
# it is a line that makes the header look richer than it is. (`chakashta`, a value
# of `sastoyanie`, is a different thing and is in active use.)
HEADER_CLAIMS = ("next", "done_when", "state", "turn")

# Control words, not claims -- `--koe` skips them; `--zadachi` still reads them.
#
# Measured 2026-09-23 across all 19 tasks: these two came back "not supported" on
# 6 of 6 reviewed tasks, 0.02-0.13 and 0.07-0.35. The deciding row is a task with a
# 42,317-character logbook and 33 entries whose three real claims scored 0.95, 0.97
# and 0.97 -- and whose own logbook "does not support" `postoyanna`.
#
# A logbook never writes "sastoyanie: postoyanna". It is the word that names where
# the work stands, not something the entries assert, so asking whether they support
# it asks for something that cannot be supported. Twelve of the 25 claims in that
# run were these two fields and every one was a false positive: the majority of the
# output, and its most visible part.
#
# ⚠️ `na_hod` sometimes carries a name rather than an enum ("Ledger (editor
# Burley)"). That case was NOT measured separately on a full logbook -- the three
# thick-logbook rows all read `nie`. It is excluded with the field, not on evidence
# of its own.
#
# They remain in `--zadachi`, which reads the whole header together. Judging where
# the work stands is that mode's job; naming which claim broke is this one's.
CONTROL_FIELDS = ("state", "turn")


def _hook():
    """The hook's own header parsing, reused rather than reimplemented.

    Two readers of one header that disagree is a defect waiting to happen, and the
    one that sends things over the network should not be the one that guessed.
    """
    spec = importlib.util.spec_from_file_location("baton_session_start", HOOK)
    module = importlib.util.module_from_spec(spec)
    sys.modules["baton_session_start"] = module
    spec.loader.exec_module(module)
    return module


def config() -> dict:
    """Settings from `baton.local.json` next to the hooks, overridable by env.

    Same file the hooks read, so there is one place to configure Baton rather than
    two that can disagree.
    """
    # One reader of the file, in `baton_corpus` -- this used to try the repository copy
    # first while `baton_where` tried the installed one first. Two orders over one file.
    spec = importlib.util.spec_from_file_location(
        "baton_corpus", Path(__file__).resolve().parent / "baton_corpus.py")
    _k = sys.modules.get("baton_corpus")
    if _k is None:
        _k = importlib.util.module_from_spec(spec)
        sys.modules["baton_corpus"] = _k
        spec.loader.exec_module(_k)
    found = _k.config()
    cfg, where = found["raw"], found["where"]

    # English names from v3.1.0; the Bulgarian ones every existing install carries are read too.
    confidential = os.environ.get("BATON_REVIEW_CONFIDENTIAL", os.environ.get("BATON_PREGLED_POVERITELNI"))
    out = {
        "index": (os.environ.get("BATON_REVIEW_INDEX") or os.environ.get("BATON_PREGLED_INDEKS")
                   or cfg.get("review_index") or cfg.get("pregled_indeks")),
        "shortlist": (os.environ.get("BATON_REVIEW_SHORTLIST") or os.environ.get("BATON_PREGLED_PODBOR")
                   or cfg.get("review_shortlist") or cfg.get("pregled_podbor")),
        "home": os.environ.get("BATON_HOME") or cfg.get("home") or str(Path.home() / "tasks"),
        "required": (os.environ.get("BATON_REVIEW_REQUIRED", "").lower() in ("1", "true", "yes")
                     or cfg.get("review_required") is True),
        "logbook": (os.environ.get("BATON_LOGBOOK") or cfg.get("logbook") or "LOGBOOK.md"),
        "confidential": ([w.strip() for w in confidential.split(",") if w.strip()]
                        if confidential is not None else
                        cfg.get("review_confidential", cfg.get("pregled_poveritelni"))),
    }
    if not out["index"]:
        sys.exit(f"NO index. Put `review_index` in {where} — the file with\n"
                 "the pointers to check (for example, your memory index).")
    if out["confidential"] is None:
        # Fail closed on a decision nobody has made. An absent list is not an empty
        # one: it means the question was never asked, and the answer matters more
        # here than anywhere else in Baton, because this is the one thing that sends.
        sys.exit(
            "NO list of confidential words. It is NOT empty by default —\n"
            "what stays on this machine is decided once, on purpose.\n\n"
            f"In {where}:\n"
            '  "review_confidential": ["client-name", "Client Name", "unreleased-product"]\n\n'
            "If truly nothing is held back, write an explicitly empty list: []\n"
            "⚠️ Write every name in EVERY alphabet you use — matching is by string.")
    # The Bulgarian keys, for scripts outside this repository that read them (a corpus
    # labeller on the author's machine reads `config()["poveritelni"]`).
    out["indeks"], out["podbor"], out["poveritelni"] = out["index"], out["shortlist"], out["confidential"]
    out["source"] = found["source"]
    return out


def config_line(cfg: dict) -> str:
    """Which file this run was configured from, and a fingerprint of its bytes.

    The hooks' copy is compared with its source; the configuration was not, and a
    run that read the wrong baton.local.json looked exactly like a run that read the
    right one (2026-10-07). Printing the file and its hash makes two runs that
    disagree traceable to the file that produced them.
    """
    source = cfg.get("source")
    if not source:
        return "config: no config file -- environment and defaults only"
    try:
        digest = hashlib.sha256(Path(source).read_bytes()).hexdigest()[:12]
    except OSError:
        digest = "unreadable"
    return f"config: {source} sha256:{digest}"


def blocked_if_empty(examined: int, held: int, what: str, cfg: dict) -> None:
    """Zero items examined is not a clean review. It exits non-zero and says why.

    The defect this exists for: `tasks` read a config that named no logbook, found
    none, printed an empty list and "cost: $0", and exited 0. Nothing failed -- an
    empty set was verified and reported as done.
    """
    if examined or held:
        return
    sys.exit(f"\nBLOCKED: 0 {what} examined. An empty review is not a clean one.\n"
             f"Check where it looked -- {config_line(cfg)}\n"
             f"home: {cfg.get('home')}  logbook: {cfg.get('logbook')}  index: {cfg.get('index')}")


def account(expected: int, examined: int, held: list, missing: list, what: str) -> None:
    """What the run was pointed at against what it read, the gap named.

    BLOCKED catches zero. It said nothing when ten were expected and seven read: the
    config hash matches, the input is smaller, and the output looks whole (Abhillash
    Jadhav, 17.10.2026). A count alone would let a renamed folder and a deleted one look
    the same, so each one not read is named with the reason.
    """
    print(f"\nACCOUNT: {expected} {what} expected -- {examined} reviewed, {len(held)} held, "
          f"{len(missing)} not read")
    for name, reason in missing:
        print(f"  ⚠️ not read: {name} ({reason})")


def partial_if_missing(expected: int, missing: list, what: str, cfg: dict) -> None:
    """Some read, some not: PARTIAL, exit 2. With `review_required`, BLOCKED, exit 1.

    `account` named the gap and the run still exited 0 -- seven of ten looked like a
    finished review to anything that reads the exit code. Abhillash Jadhav, 17.10.2026:
    BLOCKED if the ten are required, otherwise the seven shown as a partial result with the
    three named. Zero read is `blocked_if_empty`'s, called first.
    """
    if not missing:
        return
    names = ", ".join(name for name, _ in missing)
    if cfg.get("required"):
        sys.exit(f"\nBLOCKED: {len(missing)} of {expected} {what} not read ({names}), "
                 f"and review_required is set.")
    print(f"\nPARTIAL: {expected - len(missing)} of {expected} {what} read; not read: {names}")
    sys.exit(2)


def get_api_key() -> str:
    """Only the key given to Baton: the one `baton_key.py` stored in ~/.config/baton/env.
    Not the environment, not another tool's file -- a key that is merely present on the
    machine was not given to Baton to send anywhere (v3.10.2, before the plugin directory's
    review: "don't read a credential already set in the user's environment")."""
    value = ""
    path = Path.home() / ".config/baton/env"
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("OPENROUTER_API_KEY="):
                value = line.split("=", 1)[1].strip()
    if not value:
        sys.exit("NO key. This review needs an OpenRouter key. Ask the agent for /baton-key, or\n"
                 "run in your own terminal:  python3 tools/baton_key.py\n\n"
                 "Without a key the review does not run. The rest of Baton does not need one.")
    return value


def held_word(text: str, label: str, words: list[str]) -> str:
    """Which configured word held this back, or "" if it is clear.

    Checks the path AND the content: material can sit in an innocent folder and
    still recount a client's business. Deliberately coarse -- a false hold costs
    one question, a false send does not come back.

    **The whole text, every time.** The first version scanned the first 4000
    characters of what it was about to send, while `--koe` sends up to 28000: the
    guard inspected one seventh of the payload and passed the rest. Four files went
    out carrying a client's name and an unreleased product's name, each of them
    past character 4000. A barrier that samples is not a barrier, and the sampling
    was invisible precisely because the part it read was clean.

    Callers pass the WHOLE source file, not the truncated extract: the question is
    whether this document is about confidential matter, not whether the bytes that
    happened to fit contained the word.
    """
    lower = f"{label} {text}".lower()
    for word in words:
        if word.lower() in lower:
            return word
    return ""


def value_of(api_key: str, state: str, questions: dict, label: str,
             words: list[str], answer_key: str = "stale") -> tuple[float, list[float], float]:
    """One draw, or `TEGLENIYA` averaged inside the grey band.

    Measured 2026-09-23 on 45 pointers, three identical runs of the same request:
    the spread is negligible where the model is confident -- median 0.010, and 6
    of 45 rows identical all three times -- and LARGEST exactly where the decision
    is made. The two rows whose mean sat between 0.38 and 0.55 gave ±0.12 and
    ±0.09, the largest in the corpus, and one of the 45 changed sides of the
    threshold between identical runs: 0.41 / 0.47 / 0.38. It would have been
    flagged in one run out of three.

    So the model is steady where it is sure and unsteady where it is asked to
    decide, and the average hides it: 0.02 sounds calm. Inside the band the mean
    of three costs about three hundredths of a cent for the handful of rows that
    land there; outside it, a second draw buys a hundredth of a point.

    ⚠️ The band, like `PRAG`, is measured on ONE corpus. It is not a constant.

    Returns (value, draws, cost) -- `draws` so the caller can print what it paid
    for, because a mean printed alone looks exactly like a single draw.
    """
    out = ask(api_key, state, questions, label, words)
    draws = [out["answers"][answer_key]["noul"]]
    cost = out.get("usage", {}).get("cost", 0)
    if GREY_BAND[0] <= draws[0] <= GREY_BAND[1]:
        for _ in range(DRAWS - 1):
            # No `uid`: the audit that measured all this also measured that the
            # cookbook's uid trick ADDS variance rather than revealing it.
            again = ask(api_key, state, questions, label, words)
            draws.append(again["answers"][answer_key]["noul"])
            cost += again.get("usage", {}).get("cost", 0)
    return sum(draws) / len(draws), draws, cost


def ask(api_key: str, state: str, questions: dict, label: str, words: list[str]) -> dict:
    """One call. A missing or malformed answer is an ERROR, never "clean".

    Issues closed in `jkudish/jev-mcp` for exactly this: a null `answers` envelope,
    a missing envelope, a malformed answer. Read as "no problem found", such a
    reply makes the review lie precisely when it is least able to be caught.
    """
    body = {"model": MODEL, "state": state, "questions": questions}
    # Last barrier inside the only function that touches the network: callers check
    # too, but a future caller may forget, and this is the one that sends.
    #
    # 🔴 It used to check `state` and the label and nothing else, while the body it
    # builds also carries `questions` -- so a confidential word appearing only in a
    # question reached the wire. Reproduced 2026-09-27 from an external review of
    # v2.14.0: a term present solely in `instructions` arrived in the outgoing JSON.
    # `baton_sift`, shipped the night before, puts the caller's own `--question`
    # straight into that field, which is how a barrier that reads only half of what
    # it sends becomes a barrier that does not hold.
    #
    # So the check reads what is actually sent: the serialised body, whole.
    held_by = held_word(json.dumps(body, ensure_ascii=False), label, words)
    if held_by:
        sys.exit(f"⛔ refused: \"{held_by}\" appears in {label}. "
                 f"It does not leave the machine.")
    request = urllib.request.Request(
        ENDPOINT, data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            out = json.loads(response.read())
    except (urllib.error.HTTPError, urllib.error.URLError, json.JSONDecodeError) as err:
        detail = err.read().decode()[:200] if hasattr(err, "read") else str(err)
        sys.exit(f"⛔ the call failed ({label}): {detail}")

    answers = out.get("answers")
    if not isinstance(answers, dict) or set(answers) != set(questions):
        sys.exit(f"⛔ incomplete answer for {label}: returned {sorted(answers or [])}, "
                 f"asked {sorted(questions)}. Not read as \"clean\".")
    for name, value in answers.items():
        if not isinstance(value.get("noul"), (int, float)):
            sys.exit(f"⛔ malformed answer for {label}/{name}: {value}")
    return out


def log_spend(home: str, mode: str, which: str, n_questions: int, cost: float) -> None:
    """What was sent, when, and what it cost. Without this line the review is an
    invisible expense and nobody can say what left the machine."""
    path = Path(home).expanduser() / ".pregled-dnevnik.tsv"
    path.parent.mkdir(parents=True, exist_ok=True)
    nov = not path.exists()
    with path.open("a", encoding="utf-8") as handle:
        if nov:
            handle.write("when\tmode\twhat\tquestions\tcost_usd\n")
        handle.write(f"{datetime.now():%Y-%m-%d %H:%M}\t{mode}\t{which}\t{n_questions}\t{cost:.6f}\n")


def pointers(index_file: Path, shortlist: Path | None) -> list[tuple[str, str]]:
    """(pointer line, target) for every link in the index, optionally narrowed.

    `podbor` is any file that names some of the targets -- a shortlist of the rows
    that actually carry state, so a long index does not have to be paid for whole.
    """
    wanted = None
    if shortlist is not None and shortlist.is_file():
        wanted = {m.group(2) for m in LINK.finditer(shortlist.read_text(encoding="utf-8"))}
    out = []
    for line in index_file.read_text(encoding="utf-8").splitlines():
        match = LINK.search(line)
        if not match:
            continue
        target = match.group(2)
        if wanted is not None and target not in wanted:
            continue
        out.append((line.strip().lstrip("- "), target))
    return out


def detail(root: Path, target: str, limit: int) -> tuple[str, str]:
    """The extract AND the whole text: the caller needs both.

    The whole text is what the confidentiality guard reads, and its length is what
    says whether the extract cut anything.

    For `--dali` the cut is the rule and stays quiet. For `--koe` it is a ceiling,
    and a silent ceiling is the very defect this tool exists for: a claim whose
    evidence sits below the cut fails innocently and looks like a finding.
    """
    path = root / target
    if not path.is_file():
        return "", ""
    text = path.read_text(encoding="utf-8", errors="replace")
    if text.startswith("---"):
        parts = text.split("---", 2)
        text = parts[2] if len(parts) > 2 else text
    text = text.strip()
    return text[:limit], text


HEAD_CHARS = 1000   # for --dali: the head always goes; retrieval fills the rest of OTRYAZAK
_WORD_RE = re.compile(r"\d+(?:[.:]\d+)+|\w+")


def _words(text: str) -> set[str]:
    """Words as crude stems: lower case, first five letters, four or more letters.

    Lexical, not semantic -- Baton is stdlib only. Five letters is enough to meet
    Bulgarian endings halfway (e.g. a plural and a singular); dates stay whole (14.09).
    """
    return {w[:5] if w.isalpha() else w
            for w in _WORD_RE.findall(text.lower()) if len(w) >= 4}


def extract(text: str, pointer: str, limit: int = EXTRACT_CHARS) -> str:
    """The head of the file, plus the paragraphs the pointer is about, within `limit`.

    Measured 2026-09-23: `project_linkedin_strategiya.md` kept scoring 0.77 AFTER its
    pointer was corrected, because the evidence for the correction sat below the
    2600-character cut. The model answered the question it was shown; it was not shown
    the part of the file the pointer was about.

    The head stays because it is why the extract beat the whole file (0.73 against
    0.43): these files put what is true now at the top. The size stays because the
    whole file dilutes. What changes is which paragraphs fill the rest -- the ones
    sharing the most (rare) words with the pointer, in file order, each gap marked
    `[…]` so stitched pieces do not read as one statement. No paragraph shares a
    word: the old extract, unchanged.
    """
    head = text[:HEAD_CHARS]
    words = _words(re.sub(r"\]\([^)]*\)", "]", pointer))
    chunks, pos = [], 0
    for para in re.split(r"\n\s*\n", text):
        start = text.find(para, pos)
        pos = start + len(para)
        if start >= HEAD_CHARS and para.strip():
            chunks.append((start, para.strip()[:800]))
    df: dict[str, int] = {}
    for _, para in chunks:
        for w in _words(para) & words:
            df[w] = df.get(w, 0) + 1
    scored = []
    for start, para in chunks:
        score = sum(math.log((len(chunks) + 1) / (df[w] + 0.5)) for w in _words(para) & words)
        if score > 0:
            scored.append((score, start, para))
    chosen, room = [], limit - len(head)
    for _, start, para in sorted(scored, key=lambda s: (-s[0], s[1])):
        if len(para) + 5 <= room:
            chosen.append((start, para))
            room -= len(para) + 5
    if not chosen:
        return text[:limit]
    return head + "".join(f"\n[…]\n{para}" for _, para in sorted(chosen))


def stale(api_key: str, cfg: dict, izbrani: set[str]) -> None:
    index_file = Path(cfg["index"]).expanduser()
    shortlist = Path(cfg["shortlist"]).expanduser() if cfg.get("shortlist") else None
    words, root = cfg["confidential"], index_file.parent
    results, spent, held, sent = [], 0.0, [], 0
    expected, missing = 0, []
    print(config_line(cfg))
    try:
        for pointer, target in pointers(index_file, shortlist):
            if izbrani and not any(part in target for part in izbrani):
                continue
            expected += 1
            body, whole = detail(root, target, EXTRACT_CHARS)
            if not body:
                print(f"  ⚠️ no file — {target}")
                missing.append((target, "no file"))
                continue
            body = extract(whole, pointer)
            state = (f"INDEX LINE (a pointer in an index):\n{pointer}\n\n"
                     f"DETAIL FILE ({target}), the source of truth:\n{body}")
            # A confidential row stops ITSELF, not the review: otherwise the only
            # way to get a review is to remove the barrier. Judged on the WHOLE
            # file, not the extract -- a client named on page four is still named.
            held_by = held_word(f"{pointer}\n{whole}", target, words)
            if held_by:
                held.append((target, held_by))
                print(f"  ⛔ held ({held_by}) — {target}")
                continue
            sent += 1   # counted BEFORE the send: the ledger records what left
            value, draws, cost = value_of(api_key, state, {"stale": {
                "type": "noul",
                "instructions": ("The index line is only a pointer; the detail file is the source "
                                 "of truth. Does the index line assert anything the detail file "
                                 "contradicts, has superseded, or now reports differently?"),
                "criteria": {"true": "The index says something the file no longer supports",
                             "false": "Consistent, or asserts nothing the file covers"}}},
                target, words)
            sent += len(draws) - 1   # the band's extra draws also left
            spent += cost
            results.append((value, target))
            # The draws are printed, never only the mean: a mean of three shown
            # alone is indistinguishable from one draw, and the spread IS the
            # finding on the rows that land here.
            povtoreno = f"  ({' '.join(f'{d:.2f}' for d in draws)})" if len(draws) > 1 else ""
            print(f"  {value:<5.2f} {target}{povtoreno}")
    finally:
        # Written even when the run falls over: text that left the machine does not
        # come back because the reply did not.
        log_spend(cfg["home"], "dali", index_file.name, sent, spent)

    if held:
        print(f"\nHELD ({len(held)}) — not sent:")
        for target, word in held:
            print(f"  ⛔ {target} ({word})")
    print(f"\nABOVE THE THRESHOLD ({THRESHOLD}) — look at them, do not trust them:")
    flagged = [r for r in sorted(results, reverse=True) if r[0] >= THRESHOLD]
    for value, target in flagged:
        print(f"  🔴 {value:.2f}  {target}")
    if not flagged:
        print("  (none)")
    print(f"\ncost: ${spent:.6f}")
    account(expected, len(results), held, missing, "pointers")
    blocked_if_empty(len(results), len(held), "pointers", cfg)
    partial_if_missing(expected, missing, "pointers", cfg)


def tasks(api_key: str, cfg: dict, izbrani: set[str]) -> None:
    """Every task header against the logbook it sits on top of."""
    hook = _hook()
    root = Path(cfg["home"]).expanduser()
    # The name comes from the SAME config chain as everything else here. Taking it
    # from hook.config() read a different baton.local.json -- the source copy, which
    # has none -- and the run silently found no logbooks at all and cost $0.
    logbook_name = cfg["logbook"]
    words = cfg["confidential"]
    results, spent, held, sent = [], 0.0, [], 0
    expected, missing = 0, []
    print(config_line(cfg))
    try:
        every = sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("."))
        kept = hook.task_folders(root)
        # Declared not a task (row 31): neither expected nor missing -- and named, not hidden.
        skipped = [p.name for p in every if p not in kept]
        if skipped:
            print(f"  skipped (the task root's .batonignore): {', '.join(skipped)}")
        for folder in kept:
            if izbrani and not any(part in folder.name for part in izbrani):
                continue
            expected += 1
            book = folder / logbook_name
            if not book.is_file():
                # Skipped in silence until 3.15.0: a folder whose logbook was renamed
                # or deleted simply was not there.
                missing.append((folder.name, f"no {logbook_name}"))
                continue
            whole = book.read_text(encoding="utf-8", errors="replace")
            fm = hook.parse_frontmatter(whole)
            claims = {k: v for k, v in fm.items() if k in HEADER_CLAIMS and str(v).strip()}
            if not claims:
                print(f"  ⚠️ no header — {folder.name}")
                missing.append((folder.name, "no header"))
                continue
            body = whole.split("---", 2)[2].strip() if whole.startswith("---") else whole
            pointer = "\n".join(f"{k}: {v}" for k, v in claims.items())
            held_by = held_word(f"{pointer}\n{whole}", folder.name, words)
            if held_by:
                held.append((folder.name, held_by))
                print(f"  ⛔ held ({held_by}) — {folder.name}")
                continue
            state = (f"TASK HEADER (what it claims about where the work stands):\n{pointer}\n\n"
                     f"LOGBOOK ({logbook_name}), newest entries first, the source of truth:\n"
                     f"{body[:EXTRACT_CHARS]}")
            sent += 1
            value, draws, cost = value_of(api_key, state, {"stale": {
                "type": "noul",
                "instructions": ("The header is only a pointer; the logbook is the source of "
                                 "truth. Does the header assert anything the recent entries "
                                 "contradict, have superseded, or now report differently — a "
                                 "next step already taken, a state that has changed, someone "
                                 "who is no longer the one holding the move?"),
                "criteria": {"true": "The header says something the logbook no longer supports",
                             "false": "Consistent, or asserts nothing the entries cover"}}},
                folder.name, words)
            sent += len(draws) - 1
            spent += cost
            results.append((value, folder.name))
            povtoreno = f"  ({' '.join(f'{d:.2f}' for d in draws)})" if len(draws) > 1 else ""
            print(f"  {value:<5.2f} {folder.name}{povtoreno}")
    finally:
        log_spend(cfg["home"], "zadachi", root.name, sent, spent)

    if held:
        print(f"\nHELD ({len(held)}) — not sent:")
        for name, word in held:
            print(f"  ⛔ {name} ({word})")
    print(f"\nORDERED BY SUSPICION — ⚠️ the threshold was NOT measured on this corpus:")
    for value, name in sorted(results, reverse=True):
        print(f"  {'🔴' if value >= THRESHOLD else '  '} {value:.2f}  {name}")
    print(f"\ncost: ${spent:.6f}")
    account(expected, len(results), held, missing, "task folders")
    blocked_if_empty(len(results), len(held), f"task logbooks ({logbook_name})", cfg)
    partial_if_missing(expected, missing, "task folders", cfg)


def claims(line: str) -> list[str]:
    """Cut a pointer line into separate claims, on the separators prose uses."""
    body = re.sub(r"^\[[^\]]*\]\([^)]*\)\s*[—-]\s*", "", line)
    body = re.sub(r"\*\*|`|⚠️|⭐|✅|⛔|🔴|⏳", "", body)
    parts = re.split(r"(?<=[.;])\s+|\s+·\s+", body)
    return [p.strip() for p in parts if len(p.strip()) > 25][:9]


def header_claims(fm: dict) -> list[tuple[str, str]]:
    """(field, claim) for every assertion a task header makes.

    A header is multi-claim by construction -- five fields, and `sledvashto`
    routinely carries two sentences ("steps 0-7 are done and checked. What
    remains is X"). `--zadachi` asks one question of the lot and answers "this
    header no longer matches"; this answers WHICH part.

    A field too short to be a sentence is its own claim: a one-line
    `kriterii_zavarshvane` names something the entries can contradict. A dash is
    not -- that is what someone types to mean "nothing here".

    ⚠️ `sastoyanie` and `na_hod` are skipped; see `KONTROLNI` for the measurement
    that took them out. It was written here first that `sastoyanie: aktivna` is an
    assertion the logbook can contradict. It is not, and running the mode over
    every task is what showed it.
    """
    out = []
    for field in HEADER_CLAIMS:
        if field in CONTROL_FIELDS:
            continue
        value = str(fm.get(field, "")).strip()
        if len(value) < 3 or not any(ch.isalnum() for ch in value):
            continue
        out.extend((field, piece) for piece in (claims(value) or [value]))
    return out


def which_task(api_key: str, cfg: dict, name: str, book: Path) -> None:
    """Every claim a task header makes, against the logbook under it.

    The corpus `--koe` was built for -- index lines cut into claims -- is gone.
    Measured 2026-09-23 on this machine: 0 of 45 index rows yield three claims and
    13 yield none, because the index was compressed on purpose, so that a pointer
    carries no state. That was right, and it left this mode without input: an index
    that cannot rot is an index `--koe` cannot check.

    Task headers rot by design -- that is what `sledvashto` is for -- and `--zadachi`
    already asks the whole-header version of this question against these same
    logbooks. So the corpus moves and the question stays.

    ⚠️ One thing genuinely differs from the index corpus. There, a file cut at
    `TSYAL` failed claims innocently: the evidence could sit anywhere, including
    below the cut. A logbook is NEWEST-FIRST, so the same cut keeps the newest
    entries -- which is the evidence a header's currency is judged against. The cut
    is still announced, but it no longer means "a claim may fail for nothing".
    """
    hook = _hook()
    words = cfg["confidential"]
    whole = book.read_text(encoding="utf-8", errors="replace")
    pairs = header_claims(hook.parse_frontmatter(whole))
    if not pairs:
        sys.exit(f"the header of {name} carries no claims to check")
    body = whole.split("---", 2)[2].strip() if whole.startswith("---") else whole
    pointer = "\n".join(f"{field}: {claim}" for field, claim in pairs)
    # The WHOLE logbook, not the part that fits: a client named on page four is
    # still named. Same rule as everywhere else here, and the reason is 13:20.
    held_by = held_word(f"{pointer}\n{whole}", name, words)
    if held_by:
        sys.exit(f"⛔ refused: \"{held_by}\" appears in {name}. It does not leave the machine.")

    questions = {f"c{i}": {
        "type": "noul",
        "instructions": f"Does the logbook support this specific claim: \"{claim}\"?",
        "criteria": {"true": "The entries state or confirm it",
                     "false": "Not stated, contradicted, or reported differently"}}
        for i, (_, claim) in enumerate(pairs)}
    state = f"LOGBOOK ({book.name}), newest entries first:\n{body[:WHOLE_CHARS]}"
    spent = 0.0
    try:
        out = ask(api_key, state, questions, name, words)
        spent = out.get("usage", {}).get("cost", 0)
    finally:
        log_spend(cfg["home"], "koe-zadacha", name, len(pairs), spent)

    entries = body.count("\n## ") + body.startswith("## ")
    print(f"### {name} — the header against its own logbook\n")
    # Said before the numbers, all three, because each changes how they read.
    print("⚠️ The 0.4 / 0.7 boundaries were NOT measured on this corpus. An ordering, not a verdict.")
    # Found by the positive control, 2026-09-23: a task whose header spoke of a
    # review, a board and a submission came back "unsupported" on all four claims
    # -- correctly, because its logbook is 562 characters and one entry, and
    # mentions none of it. The criterion the model is given reads "Not stated,
    # contradicted, or reported differently", so NEVER WRITTEN DOWN and WRITTEN AND
    # THEN CONTRADICTED arrive as the same low number. They are not the same
    # finding: one says the header is wrong, the other says the logbook is thin.
    print("⚠️ \"Not supported\" means BOTH \"contradicted\" AND \"never mentioned\". "
          "The two are not the same.")
    # Built outside the f-string: a backslash inside an f-string expression is Python 3.12+,
    # and this file would not even load on the 3.9 a Mac ships with (found 2026-09-30).
    weight = ('thin, so a low score means "not written" rather than "not true"'
              if len(body) < 2000 else 'enough to carry a contradiction')
    print(f"   The logbook here is {len(body)} characters, {entries} entries — {weight}.\n")
    if len(body) > WHOLE_CHARS:
        print(f"⚠️ THE LOGBOOK IS CUT at {WHOLE_CHARS} of {len(body)} characters. A logbook is "
              f"newest first, so what is cut are the OLDEST entries — the opposite "
              f"of the index, where the cut failed claims innocently.\n")
    for value, field, claim in sorted(
            (out["answers"][f"c{i}"]["noul"], f, c) for i, (f, c) in enumerate(pairs)):
        mark = "🔴 NOT SUPPORTED" if value < 0.4 else (
            "🟡 unclear      " if value < 0.7 else "   supported    ")
        print(f"{mark} {value:.2f}  {field}: {claim[:88]}")
    print(f"\ncost: ${spent:.6f}")


def which(api_key: str, cfg: dict, target: str) -> None:
    # A bare task name wins over an index target. Nothing in an index resolves to
    # a task folder -- index targets carry a path, task names do not -- but the
    # rule is written down and pinned rather than left to that staying true.
    book = Path(cfg["home"]).expanduser() / target / cfg["logbook"]
    if book.is_file():
        return which_task(api_key, cfg, target, book)
    index_file = Path(cfg["index"]).expanduser()
    words, root = cfg["confidential"], index_file.parent
    pointer = next((p for p, t in pointers(index_file, None) if t == target), "")
    if not pointer:
        sys.exit(f"no line in {index_file.name} for {target}")
    body, whole = detail(root, target, WHOLE_CHARS)
    pieces = claims(pointer)
    if not pieces:
        sys.exit("no claims could be extracted from the line")

    questions = {f"c{i}": {
        "type": "noul",
        "instructions": f"Does the detail file support this specific claim: \"{claim}\"?",
        "criteria": {"true": "The file states or confirms it",
                     "false": "Not stated, contradicted, or reported differently"}}
        for i, claim in enumerate(pieces)}
    state = f"DETAIL FILE ({target}):\n{body}"
    held_by = held_word(f"{pointer}\n{whole}", target, words)
    if held_by:
        # Here the whole move stops: a person named this one file.
        sys.exit(f"⛔ refused: \"{held_by}\" appears in {target}. It does not leave the machine.")
    spent = 0.0
    try:
        out = ask(api_key, state, questions, target, words)
        spent = out.get("usage", {}).get("cost", 0)
    finally:
        log_spend(cfg["home"], "koe", target, len(pieces), spent)

    print(f"### {target}\n")
    if len(whole) > WHOLE_CHARS:
        # Said BEFORE the numbers, because it changes how they read: below the cut
        # nothing can support anything, and a low score there means "don't know".
        print(f"⚠️ THE FILE IS CUT at {WHOLE_CHARS} of {len(whole)} characters "
              f"({100 - WHOLE_CHARS * 100 // len(whole)}% not sent). "
              f"A claim whose evidence is below the cut fails INNOCENTLY.\n")
    for value, claim in sorted((out["answers"][f"c{i}"]["noul"], c)
                               for i, c in enumerate(pieces)):
        mark = "🔴 NOT SUPPORTED" if value < 0.4 else (
            "🟡 unclear      " if value < 0.7 else "   supported    ")
        print(f"{mark} {value:.2f}  {claim[:110]}")
    print(f"\ncost: ${spent:.6f}")


# The names before 3.3.0, for scripts outside this repository that call them.
pitay, poveritelno, klyuch = ask, held_word, get_api_key


def _utf8_console() -> None:
    """GitHub issue #3: on a cp1252 console (Windows) `--help` crashed on a character cp1252 lacks,
    and an entry piped on stdin was read as cp1252, garbled in silence. UTF-8 both ways; what the
    console cannot show is replaced, never a crash."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main() -> None:
    _utf8_console()
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stale", "--dali", dest="stale", nargs="*", metavar="PART",
                        help="has a pointer gone stale? (optionally: parts of paths)")
    parser.add_argument("--which", "--koe", dest="which", metavar="FILE", help="which claim exactly is unsupported?")
    parser.add_argument("--tasks", "--zadachi", dest="tasks", nargs="*", metavar="PART",
                        help="each task header against its own logbook")
    args = parser.parse_args()
    if args.stale is None and args.tasks is None and not args.which:
        parser.error("choose --stale, --which or --tasks")
    cfg = config()
    api_key = get_api_key()
    if args.which:
        which(api_key, cfg, args.which)
    elif args.tasks is not None:
        tasks(api_key, cfg, set(args.tasks))
    else:
        stale(api_key, cfg, set(args.stale))


if __name__ == "__main__":
    main()
