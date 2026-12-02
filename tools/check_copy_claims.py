#!/usr/bin/env python3
"""Fail CI when a consumer claim loses its copy or its evidence.

Enforces §2 of `docs/compliance/copy/README.md` — the claim rule:

    No consumer-facing copy may describe a control, protection, guarantee
    or entry route unless implementing code exists AND a test asserts it.

Asked for by ⚖️ Adaeze in REVIEW-002 Addendum A.4 (2026-11-24), repeated
in REVIEW-005 §5 and REVIEW-006 §5. Five instances of the defect were
found in six weeks, every one by a human reading prose.

Reads `docs/compliance/claims.toml` and, for each claim, asserts BOTH
halves still stand:

  * the copy is still present on the surface it is recorded against, so a
    disclosure cannot vanish while the register says it is shown;
  * every cited test still exists, so a test cannot be deleted while the
    copy keeps promising what it proved.

An `unbacked` claim — true, but asserted by nothing — must name who
accepted that and a review_by date. The gate fails once that date passes,
so an accepted gap expires rather than fades.

WHAT THIS CANNOT DO, stated because the tool should state its limits. It
cannot tell you a claim is TRUE. It checks that cited evidence exists, not
that the evidence is any good: a wrong test passes. Human review is still
the control. This stops the silent decay between reviews, which is how all
five instances got in.
"""

from __future__ import annotations

import datetime as dt
import re
import sys
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
REGISTRY = REPO / "docs" / "compliance" / "claims.toml"


def normalise(text: str) -> str:
    """Collapse source-level string splitting so prose can be matched.

    Consumer copy is never one literal. Dart wraps it across adjacent
    string literals and JSX across lines, so a plain substring search for
    a sentence fails on copy that is plainly present. Dropping quote and
    concatenation characters and collapsing whitespace makes the
    comparison about the words.
    """
    return re.sub(r"\s+", " ", re.sub(r"['\"+]", "", text)).strip()


def evidence_exists(ref: str) -> tuple[bool, str]:
    """`path::name` — the file must exist and must DEFINE that test.

    Deliberately a text search rather than a test-collection run. This
    gate has to be cheap enough to sit in the fast `module-boundaries`
    job, which provisions no database and no Flutter SDK; the real suites
    run in their own jobs anyway. What it catches is a *deleted or
    renamed* test still being cited as proof, which is the decay mode.

    A DEFINITION, not a mention. The first version of this function
    accepted any occurrence of the name in the file, and its own mutation
    test caught it: renaming
    `test_phase_a_does_not_block_reregistration` left the gate green,
    because that name also appears in the module docstring above it. A
    checker that passes when the thing it guards has gone is worse than
    no checker, so the patterns below anchor on the definition site.
    """
    path_part, _, name = ref.partition("::")
    path = REPO / path_part
    if not path.exists():
        return False, f"file not found: {path_part}"
    if not name:
        return True, ""

    text = path.read_text(encoding="utf-8")
    escaped = re.escape(name)

    patterns = [
        # Python: `def name(` / `async def name(`
        rf"\bdef\s+{escaped}\s*\(",
        # Dart: test('name' / group("name" / testWidgets('name'
        rf"(?:test|group|testWidgets)\s*\(\s*['\"]{escaped}['\"]",
    ]
    if any(re.search(p, text) for p in patterns):
        return True, ""
    return False, (
        f"no test named '{name}' is DEFINED in {path_part} "
        "(a mention in a comment or docstring does not count)"
    )


def main() -> int:
    if not REGISTRY.exists():
        print(f"::error::{REGISTRY} is missing", file=sys.stderr)
        return 1

    claims = tomllib.loads(REGISTRY.read_text(encoding="utf-8")).get("claim", [])
    today = dt.date.today()
    failures: list[str] = []
    unbacked = 0

    for claim in claims:
        cid = claim.get("id", "<no id>")

        surface = REPO / claim["surface"]
        if not surface.exists():
            failures.append(f"{cid}: surface not found — {claim['surface']}")
            continue
        if normalise(claim["copy"]) not in normalise(
            surface.read_text(encoding="utf-8")
        ):
            failures.append(
                f"{cid}: the copy is no longer on {claim['surface']}\n"
                f"      expected: {claim['copy'][:88]}\n"
                "      If the wording changed, update claims.toml in the same "
                "commit. If the disclosure was removed, that is a compliance "
                "decision (⚖️ Adaeze)."
            )

        status = claim.get("status")
        if status == "backed":
            for ref in claim.get("evidence", []):
                ok, why = evidence_exists(ref)
                if not ok:
                    failures.append(
                        f"{cid}: evidence gone — {why}\n"
                        f"      cited as: {ref}\n"
                        "      The copy still makes this promise. Restore the "
                        "test or change the copy."
                    )
        elif status == "unbacked":
            unbacked += 1
            review_by = claim.get("review_by")
            if not review_by or not claim.get("accepted_by"):
                failures.append(
                    f"{cid}: unbacked claims need accepted_by and review_by"
                )
            elif dt.date.fromisoformat(str(review_by)) < today:
                failures.append(
                    f"{cid}: acceptance expired on {review_by}\n"
                    "      An unbacked consumer claim was accepted until this "
                    "date. Write the test, remove the copy, or have ⚖️ Adaeze "
                    "re-accept it with a new date and a reason."
                )
        else:
            failures.append(f"{cid}: status must be 'backed' or 'unbacked'")

    if failures:
        print("Consumer claims are out of step with the product:\n", file=sys.stderr)
        for f in failures:
            print(f"  {f}", file=sys.stderr)
        print(
            "\nSee docs/compliance/copy/README.md §2 and "
            "docs/compliance/claims.toml.",
            file=sys.stderr,
        )
        return 1

    print(
        f"consumer claims hold — {len(claims)} checked "
        f"({unbacked} unbacked, within their accepted review dates)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
