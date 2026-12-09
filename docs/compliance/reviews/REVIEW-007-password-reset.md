# REVIEW-007 — Password reset

**Reviewer:** ⚖️ Adaeze (Compliance & Risk)
**Date:** 2026-12-08
**Subject:** `POST /api/v1/password-resets` and `/confirm`; screens 1.5 and 1.6; migration 0015.
**Why mandatory:** Identity, and specifically a new path that writes `password_hash` and touches the self-exclusion perimeter — `docs/AINE-AGENTS.md §6`.

---

## 1. Verdict

**Approved.** No conditions.

This is the first compliance-sensitive change in this project where the constraints I would have imposed were already in the code before I read it, with the reasoning written down at each one. I am reviewing to confirm, not to correct.

---

## 2. The thing I came to check

REVIEW-005 found an unauthenticated endpoint that set a password on any account someone held an id for, and reopened self-excluded accounts while doing it. **A password reset is the same shape**: unauthenticated by necessity, writing `password_hash`, reachable by anyone.

So the question is the one I said in REVIEW-005 §6 I would ask every time: *what else, besides the exclusion registry, can now write the fields the closure depends on?*

The answer is `password_service.confirm_reset`, and it is guarded at **both ends**:

- `request_reset` will not issue a code for a closed account;
- `confirm_reset` re-checks, so a code obtained **before** closure cannot be spent after it.

`test_closed_account_is_refused_even_holding_a_valid_code` exists precisely because last time one guard was assumed to be enough. Removing either check fails a test; I had that verified rather than asserted.

It writes `password_hash` and nothing else. **`status` is never touched** — the omission that caused the takeover, now covered by `test_reset_never_changes_account_status`, which exists because `check_status_writers.py` *cannot* catch a status write added inside `password_service`: that module is already on its allowlist. Knowing where your own gate is blind, and covering it by hand, is the part I want other work to copy.

## 3. Non-disclosure, which is a compliance property and not a security nicety

Every outcome of the request endpoint is 202 — unknown address, closed account, no password yet, rate limited.

The second of those is the one in my remit. An endpoint that answered differently for a closed account would disclose that a **named person closed their account over gambling-related harm**, to anyone who could type their email. That is a special-category disclosure about an identifiable individual, and it would be ours.

The rate-limit case is the one most implementations get wrong, and this one did not: `otp_service.issue` raises 429 on a second request inside a minute, and surfacing it would answer *"this address is registered"* for any account an attacker had just probed — the oracle rebuilt out of the limiter. Swallowed deliberately, with the reason in the code, and `test_rate_limiting_does_not_leak_through_the_status_code` fails if anyone un-swallows it.

**The UI holds the same line**, which is where this usually unravels. Screen 1.5 advances identically whatever is typed and says so to the user: *"We will not say whether that address has an account."* A server that protects a fact and an app that leaks it is a single system that leaks it.

## 4. Two things I would have asked for and did not have to

**Session revocation on reset.** Without it, a reset locks the owner back in while leaving an intruder's session alive — at the exact moment the owner is trying to take the account back. Done, tested, and disclosed to the user on screen 1.6.

**`password_reset` is not in the public `OTPPurpose`.** `POST /otps` is unauthenticated and takes a user id, so anything that enum admits, anyone holding an id can mint. Reset codes come only from the email-keyed endpoint. The database check constraint enforces the wider set and the schema enforces the narrower one — defence from two directions, and `test_the_public_otp_endpoint_cannot_mint_a_reset_code` keeps it that way.

## 5. What this fixes beyond the feature

REVIEW-006 §4 found that the sign-in screen sent a stranded user to a support address that does not exist. That copy is gone, replaced by a route that works.

It is worth naming what that was: **an interim message, written in good faith to be honest about a gap, that created a second false claim.** *"Contact support"* was as untrue as the free-entry route with no post box. Honesty about a missing feature is not a substitute for the feature, and it is not automatically true.

## 6. What is still not true, and is correctly said

- **The code goes by SMS, and SMS is a local development stub.** Nothing reaches a real phone yet. This is listed in `bee.md` §9 and `escheatment-policy.md` §7, and reset now joins the queue of things waiting on a messaging provider. The flow is correct; the delivery is not connected.
- **No security notification.** A password change on a prize account is exactly what a user should be told about — the owner noticing is how a takeover gets caught. `user.password_reset_completed` is allowlisted in the outbox gate as the **first candidate** for a notification consumer, and recorded as such in `docs/events.md`. I would like that channel.
- **Timing is not equalised.** The request endpoint does more work for a real account than a fictional one. A determined attacker with clean measurements could distinguish them. Not worth constant-time plumbing at V1 scale; recorded so the decision is deliberate.

## 7. Position

Approved. Three claims registered in `docs/compliance/claims.toml`, so if any of the tests behind them is deleted or renamed, CI fails while the copy still makes the promise — which is the gate I built last week doing the job I built it for, on the first change that came along.

— ⚖️ Adaeze
