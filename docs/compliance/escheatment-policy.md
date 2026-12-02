# Escheatment policy — unclaimed user balances

**Owner:** ⚖️ Adaeze (Compliance & Risk)
**Status:** Draft — requires Legal Counsel approval before it governs a real balance
**Written:** 2026-12-02
**Required by:** ADR-010 §Consequences and §Amendment 3; R-FIN-06
**Approves:** nothing yet. No real money has moved through Atlas.

---

## 0. Why this is late, and what that cost

This policy was due in Phase 0. ADR-010 cited it as drafted when it was not. I recorded it as overdue against myself in REVIEW-002 §6 on 2026-11-24 and again in AMEND-004, and then did not write it for eight days.

The cost was not hypothetical. **ADR-010 Amendment 3 had to defer the wallet refund entirely** — a closed account's balance is now *held* rather than refunded — for two reasons, and one of them was me: there is no Paystack refund call, and there was no policy saying what happens when a refund is impossible. The first is engineering's. The second was mine, and it is the reason a self-excluded user's money currently sits in a state with no defined exit.

This document closes the second. The first remains open.

---

## 1. Scope

This policy governs **money in a `user_wallet` ledger account that Atlas cannot return to the person it belongs to.**

It applies in three situations:

| | Situation | How the balance arises |
|---|---|---|
| **A** | **Closed account (ADR-010)** | A self-excluded user's balance. Closure is permanent and irreversible, so the user cannot spend it |
| **B** | **Refund impossible** | The originating payment method is dead — card expired, account closed, gateway record beyond its retention window |
| **C** | **Unreachable winner or holder** | Contact details fail and the person does not respond across the full contact schedule |

It does **not** apply to: entry fees for a draw that has closed (those are not refundable and were never the user's money after purchase); prize-pool funds before a draw is revealed; or any operator account.

---

## 2. The principle this policy exists to protect

**Money that belonged to a user never becomes Atlas's income.**

Escheatment is a change of *custody*, not of *ownership*. The user's claim survives it, indefinitely, and is payable on production of identity whenever they appear.

Everything below follows from that sentence. The policy is short because the principle does most of the work.

Three consequences stated explicitly, because each is a thing a reasonable operator might do and Atlas will not:

1. **No escheated balance may ever be credited to `operator_revenue`.** Not after a dormancy period, not as a write-back, not as "ageing out". An operator that profits from its users' unreachability has an incentive to be unreachable.
2. **No dormancy fee, administration charge, or deduction of any kind** is applied to a held or escheated balance. The amount owed on the day of escheatment is the amount owed in year ten.
3. **A closed account under ADR-010 does not forfeit its balance.** The app already says this — `self_exclusion_screen.dart`: *"If you have money in your account, closing it does not forfeit the balance."* That sentence is now backed by a policy rather than by intention.

---

## 3. The waterfall

A balance moves through these stages in order. It never skips one, and it never moves backwards except by a claim under §5.

### Stage 1 — Return it (days 0–30)

Refund to the originating payment method via the Payment module.

**Not built.** `payment/service.py` has no refund call. Until it exists, every eligible balance arrives at Stage 2 by default, which is a defect in the implementation of this policy and not a design choice.

### Stage 2 — Hold and reach out (days 30–180)

The balance stays in the user's `user_wallet` account. It is not moved, not renamed, not aggregated.

Contact schedule — at day 30, day 90 and day 170, by every channel on file:

- state the amount;
- state that it is theirs and will remain theirs;
- state how to claim it;
- for a closed account, say explicitly that claiming the balance **does not reopen the account and does not require it to be reopened.** A self-excluded person must never be made to choose between their money and their exclusion.

Support can pay out at any point in this stage on verified identity.

**Partly built.** The balance is held (ADR-010 Amendment 3). There is no contact schedule, no support payout runbook, and transactional email and SMS are a local development stub.

### Stage 3 — Escheat to custody (day 180)

The balance transfers from the user's `user_wallet` to a single operator-level custody account, by ordinary double-entry transaction, with the user id recorded on the transaction so the claim is reconstructible from the journal alone.

**The account type does not exist.** ADR-003's V1 chart of accounts has `user_wallet`, `operator_revenue`, `prize_pool`, `refund_payable`, `payment_gateway_clearing` and `tax_payable`. None of them is correct here: `refund_payable` means *owed and about to be remitted*, which this is not, and using it would misstate the liability. An `unclaimed_user_funds` account type is required and **must come through an ADR-003 amendment via 🏗️ Winston** — I am not defining a ledger account inside a compliance document.

Escheatment is reported in the monthly reconciliation as a separate line. A balance that escheats silently is a balance nobody is looking for.

### Stage 4 — There is no Stage 4

The balance remains in custody until claimed. **There is no expiry, no write-off and no terminal date**, unless and until counsel identifies a Nigerian statutory regime that requires remittance to a public authority (§6).

---

## 4. The 180-day figure

ADR-010 mentions a 90-day refund window, which is the gateway's practical limit on reversing a payment to its origin, not a limit on Atlas's obligation. Those are different clocks and this policy keeps them apart: 90 days is roughly when Stage 1 stops being *possible*; 180 days is when Atlas stops *expecting* the person to answer.

The gap is deliberate. It puts the final contact attempt (day 170) inside the hold period rather than after it, so the last thing that happens before a transfer of custody is an attempt to avoid it.

180 days is my judgement, not a legal requirement, and it is the number in this policy that I would most readily change on counsel's advice.

---

## 5. Claiming after escheatment

A claim is payable at any time, forever.

- Identity is verified to the standard in force for withdrawals.
- The balance returns by the same double-entry route, reversed.
- **A claim by a self-excluded user is paid without reopening the account**, and the request must not be treated as a request to reopen. ADR-010 permits no reversal; this policy must not become one, and the two must never be bundled into a single conversation with the user.
- No proof is required of why they did not respond earlier. They do not owe Atlas an explanation for their own money.

---

## 6. What counsel must confirm

Added to `legal/counsel-engagement-brief.md` as **Q9**. (Q8 is already taken — property prizes.)

1. **Is there a Nigerian statutory regime requiring unclaimed customer balances to be remitted to a public authority, and does it reach a non-bank operator?** The obvious analogue is the Unclaimed Balances Trust Fund operated under the Central Bank for dormant bank accounts. Atlas is not a bank and I do not believe that regime binds it — **this is desk reasoning, not advice, and it is the question most likely to change this document.**
2. **Does indefinite custody create a tax event?** This policy deliberately never recognises escheated funds as income; confirm that holding them does not create one anyway.
3. **Does a State gaming licence, once held, impose its own treatment of unclaimed balances?** Gaming regimes commonly do, and such a condition would override §3.
4. **Does holding a balance for a self-excluded person conflict with any responsible-play duty** — can returning money to someone who asked to be barred be the wrong act? My position is no: the balance is theirs, refusing it is punitive, and §5 keeps payment separate from reopening. Confirm it.

---

## 7. Dependencies — what must exist before this policy can operate

Listed so that "we have a policy" is not mistaken for "this is handled".

| | Required | State |
|---|---|---|
| 1 | Paystack refund call (Stage 1) | **Not built** |
| 2 | `unclaimed_user_funds` account type | **Not defined** — ADR-003 amendment required |
| 3 | Real transactional email and SMS (Stage 2) | **Not built** — local stub |
| 4 | Support payout runbook with identity standard | **Not written** |
| 5 | Escheatment line in monthly reconciliation | **Not built** |
| 6 | Counsel sign-off on §6 | **Not sought** — brief still unsent |

Until 1–5 exist, a balance in situation A, B or C is **held indefinitely at Stage 2 with no contact attempts**. That is the true current state, and it is what `self_exclusion_screen.dart` describes when it says *"We hold it and support will arrange payment to you"* — a sentence that is accurate about the holding and optimistic about the arranging.

**None of this is urgent in the sense of money being at risk today**, because no real money has moved through Atlas. It becomes urgent on the day the first real deposit lands, and it is cheaper now.

---

## 8. Review

Reviewed on any change to ADR-003 or ADR-010, on receipt of counsel's Q8 answer, and quarterly otherwise. Changes logged in `docs/AI-INTEGRATION-LOG.md`.

— ⚖️ Adaeze
