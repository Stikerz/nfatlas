# AMEND-005 — ADR-008: vendor payloads are projected, not redacted

**Status:** Proposed — requires 🏗️ Winston (architecture) and ⚖️ Adaeze (compliance)
**Raised:** 2026-12-09
**Amends:** ADR-008 §Interface (`raw_response_redacted`, `raw_event_redacted`), §Invariants
**Trigger:** Founder question — *"to avoid unnecessary data protection checks do we have to store all payment data on our end?"*

---

## 1. What ADR-008 said, and what the code did

ADR-008 names the fields `raw_response_**redacted**` and `raw_event_**redacted**`, and the protocol docstring required adapters to strip *"authorization codes, card-number fragments, CVVs, and any field that could regenerate a PAN."*

`PaystackAdapter` implemented that as a **five-key denylist**: `authorization_code`, `bin`, `last4`, `signature`, `card_type` removed, everything else persisted to `payment_intents.raw_response` — a JSONB column, indefinite retention, in every backup.

Measured against Paystack's documented verify response rather than against our own stub, that filter keeps:

| Kept today | Why it matters |
|---|---|
| `exp_month`, `exp_year` | Card expiry. The docstring's own "could regenerate a PAN" test, failed |
| `account_name` | The cardholder's name, as the bank holds it |
| `bank`, `brand`, `country_code`, `reusable` | Financial profile of an identified person |
| `ip_address` | Personal data under the NDPA, and a location proxy |
| `log` | Attempt history, timings, device hints |
| `customer{}` | id, first and last name, phone, customer code — a second copy of data `users` already holds under access control |

**Nothing in Atlas reads any of it.** Every decision the service makes comes off the typed `PaymentResult` / `WebhookEvent` fields; the blob is archival only.

## 2. Why it survived five months

Two reasons, and the second is the uncomfortable one.

**The fixtures were too kind.** `paystack_fixtures` carries only the fields Atlas parses, so every payload test agreed with the code by construction. The stub never contained the fields the filter was failing to strip, so no test could see them.

**A test pinned the leak in place.** `TestRedaction::test_authorization_code_is_stripped` asserted `auth["bank"] == "Test Bank"` — it *required* the issuing bank to be kept. A change that stopped storing it would have failed CI as a regression. A test that looks like it protects something can be the thing holding a defect still.

## 3. The amendment

Replace redaction with **projection**. The adapter contract becomes: return only an allowlisted set of fields, not the vendor payload with known-bad keys removed.

The polarity is the substance. **A denylist is a filter against a shape the vendor controls.** Paystack can add a field on any deploy and it arrives in our database the same day, with nobody here deciding it should. An allowlist fails closed: an unknown field is dropped because it is unknown.

Kept, as the minimum that identifies, prices and evidences a transaction: `id`, `reference`, `amount`, `currency`, `channel`, `fees`, `status`, `paid_at`, `created_at`, `gateway_response`, plus envelope `event` / `status` / `message`.

**Scalars only.** An allowlisted key whose value arrives as an object or list is also dropped, so widening a permitted name cannot carry a nested payload through a list of field names that looked safe.

### Changes to ADR-008

- §Interface: `raw_response_redacted` / `raw_event_redacted` are **allowlist projections**. The names are kept — renaming them across the protocol, both adapters and the ORM is churn for no behavioural gain — but the contract is restated in `providers/protocol.py`.
- §Invariants: add — *"Adapters return an allowlist projection of the vendor payload. Extending the allowlist is a compliance decision (⚖️ Adaeze), not an engineering one, and requires a stated reason per field."*

## 4. Why this is not merely tidying

**It shrinks what has to be protected rather than protecting more.** Data never stored needs no retention schedule, no access control, no DSAR handling, no breach assessment, and no line in the NDPA data inventory. For a company that has not yet registered with the NDPC (`bee.md` §2), the cheapest inventory is the one that does not exist.

**It keeps the PCI posture honest.** Card data never touches Atlas — Paystack's hosted checkout collects it and the app opens that in an external browser, which is what puts us in the lightest self-assessment category. Persisting expiry, BIN-adjacent fields and cardholder name on our side undercuts that claim without anyone having decided to accept it.

**It removes a second copy of identity data.** `customer{}` duplicates email, phone and name that `users` already holds, keyed, access-controlled and deletable. The duplicate is reachable by anything that can read a payment row.

## 5. Verification

Thirteen tests in `backend/tests/payment/test_payload_minimisation.py`, written against a fixture shaped like Paystack's documented response rather than our own stub.

The property asserted is **"only allowlisted keys survive"** — not "these particular keys are removed" — because that is the one that still holds when the vendor adds a field nobody here has heard of. One test adds `device_fingerprint` and asserts it is dropped.

Four mutations verified:

| Mutation | Result |
|---|---|
| Reinstate the five-key denylist | 10 tests fail |
| Allowlist the scalar `ip_address` | the IP test fails, alone |
| Remove the scalars-only guard | the smuggling test fails, alone |
| Allowlist the nested `authorization` | **still passes** — the scalars guard holds it out independently, which is the defence in depth working |

296 backend tests pass, ruff and mypy clean.

## 6. What this does not fix

- **Already-stored rows.** Nothing real has been written — Paystack is in stub mode and there is no production environment — so there is no backfill. If that changes before this ships, a migration must scrub existing `raw_response` values, and that is a schema-touching change through Winston.
- **`metadata_`** is a separate column holding what *we* send. Out of scope here; it is ours and it is small.
- **The audit log** is hash-chained and append-only (ADR-005). Nothing vendor-shaped goes into it today; it must stay that way, because a payload mistake there cannot be deleted.

---

*Raised by 🛡️ Tobi with ⚖️ Adaeze. Needs Winston for the ADR change and Adaeze for the allowlist as a compliance control.*
