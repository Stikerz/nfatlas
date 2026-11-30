#!/usr/bin/env python3
"""Only sanctioned code may change a user's account status.

WHY THIS EXISTS. ADR-010 makes self-exclusion permanent, and REVIEW-002
Addendum B approved Phase A having verified there was "no un-exclude route,
no revoked_at column, no admin control". All three were true. None of them
asked whether an UNRELATED endpoint could flip the flag as a side effect —
and `password_service.set_password` did exactly that, setting
`status = "active"` unconditionally on an unauthenticated path. A closed
account could be resurrected by anyone holding its user_id.

Auditing a feature's own surface is not the same as auditing every writer
to the state that feature protects. This gate closes that gap by naming
the writers.

WHAT IT CHECKS. Every assignment to `.status` on something that looks like
a User must live in an allowlisted module. Adding a new one is a
deliberate, reviewable act — and because self-exclusion is a
responsible-gaming control, it is a compliance decision rather than an
engineering one.

Deliberately simple: a grep-shaped AST walk, in the spirit of
`check_outbox_invariant.py`. It can be fooled by indirection
(`setattr(user, "status", ...)`), which is noted rather than hidden — it
raises the cost of an accidental writer, not a determined one.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src" / "atlas"

# module path -> why it may write a user's status
ALLOWLIST: dict[str, str] = {
    "identity/self_exclusion.py": (
        "Sets 'closed' — the sole writer of self-exclusion (ADR-010)."
    ),
    "identity/password_service.py": (
        "Promotes 'pending_verification' -> 'active' at the end of "
        "registration only. Guarded since 2026-11-30: refuses when a "
        "password already exists, refuses a self-excluded user, and never "
        "touches 'closed'."
    ),
}

# Attribute names whose assignment we care about.
_STATUS_ATTR = "status"

# Objects we do NOT care about — these carry their own unrelated `status`.
_IGNORED_RECEIVERS = {"row", "draw", "intent", "attempt", "payment", "self"}


def _violations(path: Path) -> list[tuple[int, str]]:
    tree = ast.parse(path.read_text())
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if not isinstance(target, ast.Attribute):
                continue
            if target.attr != _STATUS_ATTR:
                continue
            receiver = (
                target.value.id if isinstance(target.value, ast.Name) else ""
            )
            if receiver in _IGNORED_RECEIVERS:
                continue
            found.append((node.lineno, f"{receiver}.{_STATUS_ATTR}"))
    return found


def main() -> int:
    if not SRC.is_dir():
        print(f"✗ source tree not found at {SRC}", file=sys.stderr)
        return 1

    offenders: list[tuple[str, int, str]] = []
    checked = 0
    for path in sorted(SRC.rglob("*.py")):
        rel = str(path.relative_to(SRC))
        checked += 1
        hits = _violations(path)
        if hits and rel not in ALLOWLIST:
            offenders.extend((rel, line, expr) for line, expr in hits)

    if offenders:
        print("::error::unsanctioned writer to a user's account status", file=sys.stderr)
        print(
            "\nADR-010 makes self-exclusion permanent. A new writer to "
            "`user.status` can undo it, so it needs compliance review "
            "(AINE-AGENTS.md §6) before it is added to the allowlist in "
            "this file:\n",
            file=sys.stderr,
        )
        for rel, line, expr in offenders:
            print(f"  {rel}:{line}  {expr}", file=sys.stderr)
        return 1

    print(
        f"✓ user.status writers confined to the allowlist "
        f"({checked} files checked, {len(ALLOWLIST)} allowlisted)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
