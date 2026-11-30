# Wireframe 17 — Sign in (Screen 1.0)

**Drafted:** 2026-11-30
**Drafted by:** 🎨 Sally (bmad-agent-ux-designer)
**Covers:** The screen `01-register-otp-login.md` assumed and never drew. Raised as FINDING-001.
**Surface:** Flutter consumer app. Entry point for returning users.
**Pairs with:** `01-register-otp-login.md`, `tone-doc.md §Palette`, `tokens.md`.

---

## 0. Why this wireframe exists

Wireframe 01 is named `01-register-otp-login.md`. Its §2 specifies an *"Already have an account? **Sign in**"* inline navy link, and its §Navigation describes returning *"to sign in"* when registration was entered from it.

**It never drew the screen.** Its flow diagram runs 1.1 → 1.2 → 1.3 → 1.4 — register, OTP, password, welcome. A screen was referenced twice and specified nowhere, the link shipped with no tap handler, and the consequence is FINDING-001: a returning user with a lapsed session had no route back into their account.

This is Screen 1.0 because it sits **before** registration in the returning-user journey, and because renumbering wireframe 01 would break every reference to it.

---

## 1. Where it sits

```
   ┌──────────────┐  New to Atlas?  ┌──────────────┐
   │ Screen 1.0   │────────────────▶│ Screen 1.1   │──▶ 1.2 ──▶ 1.3 ──▶ 1.4
   │  Sign in     │◀────────────────│  Register    │
   └──────┬───────┘  Already have   └──────────────┘
          │          an account?
          ▼
      Home (authenticated)
```

**Both links are `pushReplacement`, not `push`.** A user toggling between sign-in and register should not build a back stack of alternating screens, and neither is a step in the other's flow.

**The splash router's unauthenticated destination is Screen 1.0, not 1.1.** That single change is most of the fix: a lapsed session now lands on "Welcome back" instead of "Create an account".

---

## 2. Layout

```
┌─────────────────────────────────────────┐
│  Atlas                                  │ ← display.card, brand wordmark
│                                         │
│  Welcome back                           │ ← display.section
│  Sign in to see your tickets and the    │ ← body.default, text.secondary
│  draws you have entered.                │
│                                         │
│  EMAIL                                  │ ← label.micro
│  ┌─────────────────────────────────┐    │
│  │ you@domain.com                  │    │
│  └─────────────────────────────────┘    │
│                                         │
│  PASSWORD                               │
│  ┌─────────────────────────────┬───┐    │
│  │ Your password               │ o │    │ ← reveal affordance
│  └─────────────────────────────┴───┘    │
│                                         │
│  ┌─────────────────────────────────┐    │
│  │           Sign in               │    │ ← full-width, large
│  └─────────────────────────────────┘    │
│                                         │
│  Forgotten your password? Contact       │ ← body.small, text.secondary
│  support — we cannot reset it in the    │
│  app yet.                               │
│                                         │
│  New to Atlas? Create an account        │ ← inline navy link
└─────────────────────────────────────────┘
```

Deliberately the shortest screen in the app. A returning user is not being persuaded of anything — they have already decided. Two fields and a button.

## 3. Copy

| Element | Copy |
|---|---|
| Heading | Welcome back |
| Subhead | Sign in to see your tickets and the draws you have entered. |
| Reset note | Forgotten your password? Contact support — we cannot reset it in the app yet. |
| Register link | New to Atlas? **Create an account** |

"Welcome back" rather than "Sign in" as the heading: the button already says what the action is, and the heading is the only place to acknowledge that this person has been here before.

The subhead names **what is behind the door** — tickets and entered draws — rather than describing the form. A returning user's motivation is their stuff, not the act of authenticating.

### 3.1 The reset copy is the point, not an apology

Password reset does not exist. The conventional move is a *"Forgot password?"* link that opens a "coming soon" sheet, or worse, goes nowhere.

**That is the exact defect this screen was built to fix.** Wireframe 01's sign-in link was styled as a link and did nothing, and a user trusted it. Repeating that pattern one screen later, for a user who by definition cannot get in, would be the worst possible place to do it.

So: no link, plain statement, and a route that actually exists. It reads as slightly embarrassing — which is appropriate, because it is.

**Replace this copy when reset ships. Not before.**

## 4. States

| State | Behaviour |
|---|---|
| Empty / malformed email / empty password | Submit disabled. Same validator as registration (`emailWellFormed`) so the two screens agree on what an email is |
| Busy | Button label "Signing in…", spinner, input disabled |
| Bad credentials | Danger banner above the fields carrying **the server's message**, user stays put, fields retain their values |
| Closed account | Banner carries the server's `account_closed` message — *"This account has been closed and cannot be reopened."* Per REVIEW-004 that text is only reachable after a correct password, so this screen cannot be used to enumerate exclusions |

Errors go **above the fields**, not under the button. A user who has mistyped looks at the fields.

## 5. Out of scope

- **Password reset** — FINDING-001 §5.2 recommends it in the same cut; it is not in this screen.
- **Social login** — wireframe 01 §Out of scope already defers it. Not reopened.
- **MFA at sign-in** — PRD §3.2 makes TOTP optional, mandatory only before a winner claims.
- **Biometric unlock** — V2.
- **"Remember me"** — the 8-hour TTL is a founder decision (2026-07-13). Changing it is an ADR conversation, not a checkbox.

## 6. Note for whoever extends this

The screen deliberately does **not** read `state.email` from the shared registration controller. A returning user arrives with an empty controller, and binding the two would let one flow populate the other's fields. If you add "remember my email", store it separately.

---

🎨 *The screen that was assumed twice and specified nowhere. Drawn after the fact, which is the wrong order and worth noticing.*
