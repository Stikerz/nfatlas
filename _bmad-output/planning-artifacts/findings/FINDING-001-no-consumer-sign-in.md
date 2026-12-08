# FINDING-001 — the consumer app has no sign-in

**Raised:** 2026-11-30
**Raised by:** 📋 John (bmad-agent-pm)
**Surfaced by:** 💻 Amelia, 2026-11-27, while trying to record a sign-in for `VISUAL-WALKTHROUGH.md`
**Severity:** **V1 launch blocker.**
**Status:** Open. Needs a founder decision on §5.

---

## 1. What is missing

There is no way for an existing user to sign in to the Atlas mobile app.

- `identityApi.login` is called in **exactly one place**: `identity_controller.submitPassword`, as the final step of registration.
- The *"Already have an account? Sign in"* text on the registration screen has **no tap handler**. It is styled as a link and does nothing.
- There is no sign-in screen, and no route to one.

The backend is fine. `POST /api/v1/sessions` works, is tested, and is exercised by every script in this repo. **The gap is entirely in the mobile client.**

## 2. Why it is a launch blocker, not a backlog item

`session_ttl_hours = 8` (founder decision, 2026-07-13).

So: a user registers, buys an entry, closes the app. Eight hours later their session expires. **They can never get back into their account.** Not after a support call, not after reinstalling — there is no mechanism.

They are locked out of: their tickets, their wallet balance, the draw they paid to enter, and the winner-claim flow if they win.

**There is no password reset either.** I checked. So even if sign-in shipped tomorrow, a user who forgets their password has no recovery path — though that is a smaller, separable gap.

Consider the worst case concretely: someone enters a draw, wins, and cannot log in to claim. Atlas has their money and owes them a car.

## 3. This is a build gap, not a scope gap

Worth stating precisely, because the two deserve different responses and this project has had both this month.

Prize photography was a **scope gap** — nobody ever wrote it down, so nobody built it. Fair enough.

Sign-in is different. **It was specified and then not built:**

| Artefact | What it says |
|---|---|
| `PRD.md` §3.2 | *"Login: email/phone + password. MFA via TOTP optional…"* |
| `wireframes/01-register-otp-login.md` | **Login is in the filename.** §2 specs the *"Already have an account? **Sign in**"* inline navy link, and §Navigation describes returning *"to sign in"* when registration was entered from it |

So the requirement existed, and the wireframe assumed a sign-in screen existed upstream of registration — but **never specified one**. Its flow diagram runs Screen 1.1 → 1.2 → 1.3 → 1.4: register, OTP, password, welcome. No login screen anywhere in it.

The link shipped non-tappable, which is also a wireframe deviation in its own right.

## 4. How it passed the gate — the part worth learning from

`week-3-build-plan.md` is where Identity was built. Two things let this through:

**The demoable outcome only promised registration.** §Demoable end-of-week: *"(a) Flutter app that walks full **register** flow on sim, (b) Next.js admin that walks **operator login**…"*. Consumer sign-in appears in no build plan, in any week.

**The acceptance check measured the audit trail, not the journey.** §410: *"`SELECT count(*) FROM audit_log` for a fresh register-through-login flow returns ≥ 5 chained rows (register + otp.issued + otp.verified + password_set + session.created)."*

Registration **ends by calling login**, so `session.created` appears in the chain. The check passed. The capability did not exist.

**That is the lesson, and it generalises:** an acceptance criterion that asserts an *event was emitted* passes whether a user could reach the journey or not. The W3 gate proved the backend could create a session. It never asked whether a human could.

It is the same family as the four defects Adaeze catalogued — something true on paper that was never true in the product — but arrived by a different route: not overclaiming copy, but a gate that measured the wrong thing.

## 5. Decisions needed

1. **Confirm it is a launch blocker.** My position: yes, unambiguously. A paid product where returning users are locked out is not shippable, and the "lost a winner's claim" case is a compliance exposure as much as a UX one.
2. **Scope — sign-in alone, or sign-in plus password reset?** My recommendation: **both**, in one slice. Shipping sign-in without reset just moves the dead end one step later, and the OTP machinery for reset already exists.
3. **Who writes the wireframe?** 🎨 Sally. There is no Screen 1.0, and the existing wireframe references one that was never drawn.
4. **Where does it sit against the licence?** This is client work with a working backend. It does **not** depend on the platform choice, object storage, or Phase 0. It can be built while counsel is engaged — unlike almost everything else currently queued.

## 6. What I am not proposing

- Not social login — wireframe 01 §Out of scope already defers it to V1 and I am not reopening that.
- Not MFA at sign-in. PRD §3.2 makes TOTP optional, mandatory only before a winner claims. Separate slice.
- Not biometric unlock. V2.

## 7. Recommendation

Put this at the front of the next build slice. It is small, it is unblocked, the backend already works, and it is the only thing currently on the board that would stop a real user from using the product after their first day.

— 📋 John

---

## 8. Closed — 2026-12-08

Both halves shipped.

**Sign-in** landed 2026-11-30, in the same session this finding was written. **Password reset** landed 2026-12-08, eight days later rather than in the same slice as §5.2 recommended — the build stopped mid-scope when an unauthenticated account-takeover surfaced in `set_password` (REVIEW-005), and closing that came first.

§2 said *"shipping sign-in without reset just moves the dead end one step later"*, and it did exactly that for eight days. In the meantime REVIEW-006 §4 found the other end of the same gap: the sign-in screen told a stranded user to contact support, and support had no published address. **The recovery route Atlas offered was a channel that did not exist** — which is the recurring defect of this project in its purest form, and it was introduced by my own interim copy here.

What shipped:

| | |
|---|---|
| `POST /api/v1/password-resets` | Always 202 — unknown address, closed account, no password yet, rate limited. One answer |
| `POST /api/v1/password-resets/confirm` | One error, `password_reset_failed`, for every failure |
| Screens 1.5 and 1.6 | Reachable from sign-in, carrying the typed email across |
| Session revocation | Every live session dies on reset |
| ADR-010 | Enforced at both ends — no code issued for a closed account, and a code issued before closure is refused after it |

Thirteen integration tests, four of them mutation-verified. Three claims registered in `docs/compliance/claims.toml`, so if any of these tests is deleted or renamed, CI fails while the copy still makes the promise.

**What §5.2 got right that I did not act on fast enough:** the OTP machinery did already exist, and reset took one sitting once it was started. The cost of the eight-day gap was not engineering effort. It was a product that told users to contact a support desk Atlas had not built.

