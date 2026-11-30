# Compliance Review — REVIEW-005

**Subject:** Account takeover via unauthenticated password-set (PR #26), and the ADR-010 irreversibility breach it carried.
**Drafted:** 2026-11-30
**Drafted by:** ⚖️ Adaeze (atlas-compliance-risk)
**Status:** Draft — pending founder acknowledgement.

---

## 1. Verdict

| Item | Verdict |
|---|---|
| The fix in PR #26 | **Approved.** |
| ADR-010 irreversibility breach | **Confirmed. Closed by the fix.** |
| Notification obligations | **None triggered (§4).** |
| `check_status_writers.py` gate | **Approved, and it is the part I care about most (§5).** |

**Approved. And I want my own miss recorded first, because it is the more useful half of this review.**

---

## 2. I approved Phase A against exactly this, and did not catch it

REVIEW-002 Addendum B §B.2 lists what I verified, claim by claim. One row:

| Page claim | Enforced by | Verified |
|---|---|---|
| "We cannot reopen it" | No un-exclude route, no `revoked_at` column, no admin control | ✅ three tests assert absence |

**Every word of that is still true.** There is no un-exclude route. There is no `revoked_at`. There is no admin control. Three tests assert their absence and they all pass.

And a self-excluded account could be reopened anyway, by an unauthenticated stranger, through an endpoint belonging to registration.

**The flaw in my method, stated plainly:** I audited the feature's own surface. I asked "can this control be deliberately reversed?" and checked every door I had designed. I never asked "what else in this system can write the field this control depends on?"

Those are different questions, and only the second one would have found this. A control is not safe because nothing is *aimed* at reversing it.

## 3. The breach, and its actual extent

Verified live before the fix: a user self-excluded (`status → closed`), an unauthenticated `POST /users/{id}/password` returned 204, the status flipped back to `active`, and a login with the attacker's chosen password returned 201.

So ADR-010's **login enforcement** was fully defeated, and with it the `account_closed` message I approved in REVIEW-004.

**What held:** purchase stayed blocked — `403 self_excluded` — because `ticket.service.issue_paid` checks the `self_exclusions` **table**, not `users.status`.

I want to be precise about why that matters. In REVIEW-002 §4.1 I commended retaining the registry rather than collapsing exclusion into a status flag, and I framed it as an audit-integrity argument. It turned out to be the thing that stopped a self-excluded person from being able to buy entries through a hijacked account. **The defence-in-depth paid off for a reason nobody predicted**, which is the usual way.

That is a point in favour of keeping compliance state in its own table, as its own fact, rather than as a value in a column something else owns.

## 4. Notification obligations — none, and why

Assessed deliberately rather than assumed away.

- **No real users.** No account has ever been held by a member of the public; every account is a test fixture or a developer's.
- **No personal data was accessed by anyone unauthorised.** The vulnerability was found by this team, reproduced against a local stack with synthetic data, and fixed the same day.
- **No production environment exists** (ADR-001 §V0.5 amendment).

So nothing is triggered under NDPA 2023 breach notification, and there is nobody to notify. **Had this reached production and been exploited, the assessment would be entirely different** — account takeover plus exposure of self-exclusion status, which indicates a person's relationship with gambling harm and is plausibly special-category data (counsel Q4).

That is the cost of having found it now rather than later, and it is worth saying out loud: it was found while scoping a feature, not by a scan, not by a test, and not by me.

## 5. The gate is the real remediation

The fix closes this instance. `check_status_writers.py` closes the class.

It names the two modules permitted to write `user.status` — `self_exclusion` (sets `closed`) and `password_service` (promotes `pending_verification` only) — and fails CI on any third. Its failure mode was demonstrated, not assumed: a planted writer in `session_service` failed the build naming the file, line and expression.

**Adding a writer to that allowlist is now a compliance decision, not an engineering one**, and the error message says so. That is the first control in this repo that routes a specific change to me automatically rather than relying on someone remembering to ask.

I have been asking for mechanised checks since REVIEW-002 Addendum A.4. This is the second (after `test_phase_a_does_not_block_reregistration`) and the first that guards a *class* of defect rather than a single claim. More of these.

**Its limit, stated because the tool states it:** `setattr(user, "status", ...)` evades it. It raises the cost of an accidental writer, not a determined one. That is the right trade for a CI grep and I would not pay more for it.

## 6. Conditions

None blocking. Two standing:

1. **No new `user.status` writer without my review.** The gate enforces the stop; the allowlist entry must carry a reason, as both current ones do.
2. **When ADR-007 (KYC) lands**, re-run §2's question against Phase B: what, besides the exclusion registry, will be able to write the BVN hash or the fields the cross-account block depends on? I will ask it that time.

## 7. Position

Approved, and I would rather this review be remembered for §2 than §1.

Four times this month I have catalogued the same defect — something true on paper that was never true in the product. This one is mine: a verification that was accurate, complete against the question I asked, and asked the wrong question. The remedy is not more diligence. It is the gate in §5, because a check that runs on every commit does not depend on anyone remembering what to ask.

— ⚖️ Adaeze
