#!/usr/bin/env python3
"""Fail CI when a banned regulated term reaches consumer-facing copy.

Mechanises §1 of `docs/compliance/copy/README.md`. Requested by ⚖️ Adaeze
in REVIEW-002 Addendum A.4, repeated in REVIEW-005 §5, and specified in
REVIEW-006 Condition 3.

WHY A FLAT BAN. "Lottery", "raffle", "sweepstake" and the betting verbs
carry statutory meaning under the Lagos State Lotteries and Gaming
Authority Law 2021. Atlas's classification is unresolved and pending
counsel. A single surviving instance — in a WhatsApp template, an
app-store description, a release note — is admissible as Atlas's own
characterisation of its model, and no later argument outweighs the
operator's own word about itself.

WHAT THIS DOES NOT DO, stated because the tool should state its limits.
It checks words, not truth. The worse defect in this project's history is
the *claim rule* — copy describing a control that does not exist, found
five times in six weeks (see the copy standard §2). That cannot be
grepped and stays a human review. This gate catches the cheap half
automatically so the expensive half gets the attention.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# Consumer-readable source. Admin's (public) routes are the trust-story
# pages a user can reach; the rest of admin is operator-only and out of
# scope.
SEARCH_ROOTS = [
    ("mobile/lib", {".dart"}),
    ("admin/src/app/(public)", {".tsx", ".ts"}),
]

BANNED = {
    "lottery": "draw / prize draw / prize competition",
    "lotteries": "draws",
    "raffle": "draw",
    "raffles": "draws",
    "sweepstake": "prize competition",
    "sweepstakes": "prize competitions",
    "jackpot": "prize",
    "gamble": "enter / play",
    "gambling": "enter / play",
    "bet": "entry",
    "betting": "entering",
    "wager": "entry",
    "wagering": "entering",
}

# The one permitted use, per the copy standard §1. `gambling` may name the
# HARM — a person looking for help searches for the word they know — but
# never the product. Keep this list exact rather than permissive: a
# substring match on "gambling" alone would re-open the whole ban.
ALLOWED_PHRASES = [
    "gambling-related harm",
    # Proper noun of an independent Nigerian non-profit, carried in the
    # self-exclusion screen and on the responsible-play page. Banning
    # "gamble" would otherwise make it impossible to name the organisation
    # a user in distress is being sent to, which inverts the purpose of
    # the ban. Added 2026-12-02 by ⚖️ Adaeze — the tool says adding an
    # exception is a compliance decision, and this is one.
    "gamble alert",
]

# Compliance prose quoting the ban, or naming the statute, is not consumer
# copy. Nothing under docs/ is scanned anyway; this covers in-source
# comments that cite a review.
COMMENT_PREFIXES = ("//", "///", "#", "*", "/*")


def scrub_allowed(text: str) -> str:
    """Blank out the permitted phrases, preserving line structure.

    Done over the WHOLE file, and tolerant of the ways source wraps prose,
    because an allowed phrase is routinely split by the language rather
    than by the writer. Two real cases, both of which produced false
    positives on first run:

      JSX  — `gambling-related\n harm` (page.tsx, line wrap)
      Dart — `'gambling-related '\n          'harm.'` (adjacent literals)

    So the separator permits whitespace and the string-delimiter and
    concatenation characters that sit between adjacent fragments, and
    nothing else. Matched characters become spaces while newlines are
    kept, so reported line numbers still point at the real line.

    The gate flagged its own correct copy twice before this was right,
    which is the argument for mutation-testing a checker rather than
    trusting a clean run.
    """
    scrubbed = text.lower()
    for phrase in ALLOWED_PHRASES:
        # Between words: whitespace, optionally crossing a string break
        # such as `' <newline> '` or `" + "`.
        gap = r"[\s]*(?:['\"+]+[\s]*)*"
        pattern = gap.join(re.escape(w) for w in phrase.split())
        scrubbed = re.sub(
            pattern,
            lambda m: re.sub(r"[^\n]", " ", m.group(0)),
            scrubbed,
        )
    return scrubbed


def offending_terms(line: str) -> list[str]:
    return [
        term
        for term in BANNED
        if re.search(rf"\b{re.escape(term)}\b", line)
    ]


def main() -> int:
    findings: list[tuple[Path, int, str, list[str]]] = []

    for root, suffixes in SEARCH_ROOTS:
        base = REPO / root
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if path.suffix not in suffixes or not path.is_file():
                continue
            raw = path.read_text(encoding="utf-8")
            scrubbed = scrub_allowed(raw).splitlines()
            for lineno, (line, original) in enumerate(
                zip(scrubbed, raw.splitlines()), start=1
            ):
                if original.lstrip().startswith(COMMENT_PREFIXES):
                    continue
                hits = offending_terms(line)
                if hits:
                    findings.append(
                        (path.relative_to(REPO), lineno, original.strip(), hits)
                    )

    if not findings:
        print(f"consumer copy clean — {len(BANNED)} banned terms checked")
        return 0

    print("Banned regulated terms in consumer-facing copy:\n", file=sys.stderr)
    for path, lineno, text, hits in findings:
        for term in hits:
            print(
                f"  {path}:{lineno}: '{term}' — use {BANNED[term]}",
                file=sys.stderr,
            )
        print(f"      {text[:110]}", file=sys.stderr)
    print(
        "\nSee docs/compliance/copy/README.md §1. Adding an exception is a "
        "compliance decision (⚖️ Adaeze), not an engineering one.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
