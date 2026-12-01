# Atlas go-live — accounts, vendors and approvals

**For:** Bee, taking ownership of everything Atlas must sign up to, pay for, or be approved by before it can go live.
**Compiled:** 2026-12-01
**Compiled by:** 🛡️ Tobi (DevSecOps) with 📋 John (scope) and ⚖️ Adaeze (regulatory)
**Source of truth:** ADR-001 (topology), ADR-007/008 (vendor adapters), ADR-011 (observability), ADR-012 (secrets), `prize-photography-scope.md`, `research/nigerian-draw-classification-research-2026-11-23.md`.

---

## 0. Read this first — the one thing that reorders everything else

**Atlas almost certainly needs a Nigerian State gaming licence, and does not have one.**

On 22 November 2024 the Supreme Court nullified the National Lottery Act 2005. Lottery and gaming became **exclusively State matters** and the NLRC lost national licensing authority. In Atlas's launch market the operative law is the **Lagos State Lotteries and Gaming Authority Law 2021**, which defines "Gaming" as any scheme distributing prizes by lot or chance **with no payment element in the definition**, and expressly classes promotional competitions as "Other lotteries".

Atlas removed both of the mechanics it once relied on to sit outside that perimeter — the free entry route (23 Nov) and the skill question (26 Nov) — because neither did anything under this law. **The model is now "paid prize draw operating under a licence".**

Three consequences for your list:

1. **At least four items below are gated on the licence**, not merely improved by it: the payment processor, both app stores, and any public marketing spend.
2. **Nigerian gaming counsel has not been engaged.** That is item 1 in §1 and nothing else should be paid for ahead of it.
3. **Do not spend on marketing before the licence is held.** Advertising or promoting an unlicensed scheme may itself be an offence under the Lagos regime. This is stricter than the usual "don't launch early" — it bars the spend, not just the launch.

> Everything in this document is derived from the project's own decisions and a single-pass desk research report of self-reported medium confidence. **It is not legal advice.** Counsel's answers may reorder it.

---

## 1. Blocking — nothing ships until these are done

| # | What | Who issues it | Cost | Lead time | Notes |
|---|---|---|---|---|---|
| 1 | **Nigerian gaming counsel engaged** | A Lagos firm — the brief names Banwo & Ighodalo, Aluko & Oyebode, Templars, Olaniwun Ajayi as candidates | Fixed/capped fee, to be quoted | 4–6 weeks for the full opinion | `legal/counsel-engagement-brief.md` is written and revised; it has **not been sent**. Ask for a preliminary note on Q7/Q1 ahead of the full opinion — those two gate engineering spend |
| 2 | **State gaming licence (or a proportionate permit)** | Lagos State Lotteries and Gaming Authority | **Unverified: ~₦100m/yr per category, ~₦150m initial, ₦100m share capital, ₦100m bank guarantee** — order ₦250–400m year one | 3–6 months at best | **Get counsel to confirm or replace these figures.** Counsel Q7.4 asks whether a cheaper promotional-competition permit exists — that answer is the single highest-leverage unknown in the project |
| 3 | **Nigerian company + corporate bank account** | CAC; a Nigerian bank | Standard incorporation | Weeks | Prerequisite for everything below. The licence likely requires minimum share capital held in-country |
| 4 | **NDPC registration + DPO** | Nigeria Data Protection Commission | Modest | Weeks | NDPA 2023. Atlas is a data controller. Required before processing real users' KYC data, and KYC vendors will ask |

**Do not pay for anything in §2 or §3 before item 1 has reported.** Several of them are refundable only in the sense that you can stop paying.

---

## 2. Gated on the licence — sign up only once it is held

These will each ask for licensing evidence. Applying early risks a rejection on your account record.

### 2.1 Payment — Paystack

- **Blocker:** Paystack's merchant terms prohibit *"any other activity with an entry fee and a prize … games of skill (whether or not it is legally defined as a lottery) and sweepstakes"* without prior approval.
- V1 ships **Paystack only** (ADR-008), so this is a **single point of failure**. If Paystack declines, there is no rail.
- **Action:** approach Paystack's compliance team *before* the licence lands, to find out what evidence they want and whether they will onboard this category at all. That conversation is free; discovering the answer after a licence purchase is not.
- Needed: live secret key, public key, **webhook signing secret** (the backend already verifies signatures), settlement bank account.
- **Backup worth scoping now:** Flutterwave or Moniepoint. The payment adapter (ADR-008) was built so a second rail is not a rewrite.

### 2.2 Apple App Store

- **Guideline 5.3.4** — real-money gaming and lotteries must hold *"necessary licensing and permissions in the locations where the App is used"*.
- **5.3.1** — the sweepstakes must be sponsored by the developer of the app, so the Atlas entity must be the account holder.
- Expect App Review to require: licensing evidence, **geo-restriction to licensed territories**, and the app offered as a **free download**.
- **Apple Developer Program:** $99/yr. Account must be the company, not an individual.

### 2.3 Google Play

- Play's Real-Money Gambling policy gives *"games that accept money in exchange for an opportunity to win a physical or monetary prize"* as an example of a violation absent a gambling licence.
- **Google has no prize-competition category — only Lottery.** There is a separate application form, and approval is per-country.
- **Google Play Console:** $25 one-off. Company account; identity verification required.
- **Worth knowing:** Atlas is **mobile-only** — consumer web was cut from V1. If both stores decline, there is no consumer surface at all. A progressive web app is the fallback and is not currently built.

### 2.4 Marketing channels

**Nothing here is bought before the licence is held** — see §0.3. Includes any influencer agreement, paid social, or out-of-home.

---

## 3. Infrastructure — can be chosen now, provisioned when funded

ADR-001 commits to a **managed platform**; the choice itself was deferred on 2026-07-02 and is Phase 0 work. All four candidates can host the three artefacts (backend, worker, admin web) plus managed Postgres, managed Redis, and S3-compatible storage.

| Item | Candidates | Cost | Notes |
|---|---|---|---|
| **Managed platform** | Fly.io, Railway, Render, AWS App Runner | $50–300/mo at launch scale | **Decide once, on the criteria in §3.1.** Records as an ADR-001 amendment |
| **Managed Postgres** | Platform-native | Included or $20–100/mo | Must support point-in-time recovery |
| **Managed Redis** | Platform-native | Included or $10–50/mo | Idempotency + rate limiting |
| **S3-compatible storage** | Platform-native or Cloudflare R2 / Backblaze B2 | Pennies | **Two buckets, two policies — see §3.2** |
| **Domain + DNS** | Any registrar; Cloudflare for DNS | ~$15/yr | Not yet purchased. Needed for the app, the admin console and the public proof pages |
| **TLS** | Platform-managed or Let's Encrypt | Free | |
| **Sentry** | Sentry (ADR-011) | Free tier → ~$26/mo | **Three separate projects** — backend, mobile, admin. Source maps for admin, dSYMs for mobile |
| **On-call paging** | PagerDuty or equivalent | ~$20/user/mo | `delivery-framework.md §10` requires a defined rotation before launch |
| **Email delivery** | Postmark, Resend, SES | ~$15/mo | Currently **Mailhog**, which is a local dev stub. Real delivery is unbuilt |
| **SMS delivery** | Termii, Twilio, Africa's Talking | Per-message | **OTP is the login mechanism.** Currently Mailhog. Nigerian sender-ID registration takes time — start early |
| **WhatsApp Business API** | Meta BSP (Twilio, 360dialog) | Per-conversation | PRD lists it for V1 outbound. Meta applies its own policy to prize-draw operators — check before committing |

### 3.1 Choosing the platform — the criteria that actually differ

Do not pick on price. The four are close enough that these matter more:

1. **Nigerian latency.** Test from Lagos, not from a laptop elsewhere. The 90-second cold-start gate is a settled W3 decision and a distant region will breach it.
2. **Secret manager quality** — ADR-012 puts every secret in the platform's native manager, including the BVN pepper, which **can never be rotated** without invalidating the self-exclusion registry.
3. **Postgres point-in-time recovery**, not just nightly snapshots. The ledger is double-entry and the audit log is hash-chained; losing an hour is not a tidy rollback.
4. **Whether they will host this business at all.** Some PaaS terms exclude gambling-adjacent operators. Ask before migrating.

### 3.2 Object storage — two buckets, not one

This is an architectural requirement, not a preference, and it is cheapest to get right on day one:

| | KYC documents | Prize photography |
|---|---|---|
| Audience | One operator, under audit | Every visitor, logged out |
| Access | Strict, time-limited, logged | Public, CDN-cacheable |
| Contains PII | A face and an ID | None |
| Retention | Regulatory (counsel Q4) | Delete when the draw archives |

**One bucket with one policy gets one of these wrong, and the expensive direction is making KYC documents public.** A managed image service (Cloudinary, imgix) on an Atlas-owned account is a reasonable answer for the prize half; KYC must stay in private object storage.

---

## 4. Vendors needing a commercial decision

| Item | Shortlist | Decision owner | Notes |
|---|---|---|---|
| **KYC / BVN verification** | Smile Identity, Dojah, Prembly (ADR-007) | Founder + Adaeze | **Nothing is built yet.** ADR-007 commits the adapter shape only; vendor choice is a Phase 0 ADR amendment. Compare on BVN coverage, document-OCR quality, latency and price |
| **Payment** | Paystack primary; Flutterwave / Moniepoint as fallback | Founder + Finance | See §2.1 — approach compliance early |
| **Prize indemnity insurance** | Specialist brokers | Founder | Worth a quote. It may be cheaper than designing prize-substitution mechanics, and it lets Atlas say "this car is going to someone, whatever happens" |

**Free and needing no account:** the public entropy sources. ADR-006 uses Bitcoin block hashes from **at least two independent block explorers** (values must match) and the **drand League of Entropy** endpoint. No contracts, no keys — but if a chosen explorer requires an API key at volume, that is a small signup to track.

---

## 5. What is NOT needed, so you do not buy it

- **Kubernetes, or any orchestration.** ADR-001 is a modular monolith on a managed platform, deliberately.
- **Prometheus / Grafana / Loki / a trace collector.** ADR-011 explicitly cuts the self-hosted stack for V1: OpenTelemetry SDK in code, Sentry, and the platform's built-in logs and metrics.
- **HashiCorp Vault.** ADR-012 rejects it for V1 in favour of the platform's native secret manager.
- **A CDN tier, initially.** Prize photography is not built; the admin console is low-traffic.
- **Push notification services.** PRD §2 cuts push and SMS marketing from V1 — email and WhatsApp outbound only. (Transactional SMS for OTP is a different thing and **is** needed, §3.)
- **Consumer web hosting.** Cut from V1; mobile only. Revisit only if both app stores decline (§2.3).

---

## 6. Rough first-year cost, excluding the licence

| | Annual |
|---|---|
| Infrastructure (platform, DB, Redis, storage, domain) | ~$1,500–4,500 |
| Sentry + paging | ~$600–1,200 |
| Apple + Google developer accounts | ~$125 |
| Email + SMS | Usage-based; SMS scales with signups |
| KYC verification | Per-check, usage-based |
| **Subtotal** | **~$2,500–6,000** |
| **Licence (if a full gaming licence is required)** | **Order ₦250–400m — unverified** |
| Counsel | Fixed/capped fee, to be quoted |

**The licence is not one line item among many. It is roughly two orders of magnitude larger than everything else combined, and it decides whether the business proceeds in its current form.** Counsel Q1.3 asks for a figure a firm will stand behind; treat the number above as an order of magnitude only.

---

## 7. Suggested order

1. **Engage counsel.** Ask for a preliminary note on Q7 (which State regime governs) and Q1 (licensable, at what cost) ahead of the full opinion.
2. **In parallel, cost-free:** talk to Paystack compliance about the business category; get a prize-indemnity quote; test platform latency from Lagos.
3. **Decide the platform** on §3.1's criteria and record the ADR-001 amendment. Nothing is provisioned yet.
4. **On counsel's answer** — licence or permit application, incorporation and bank account if not already done, NDPC registration.
5. **Once the licence is held** — Paystack live account, Apple and Google developer accounts and submissions, marketing spend unlocked.
6. **Then** — provision infrastructure, select the KYC vendor, stand up email and SMS.

---

## 8. Things Bee should know are not ready, regardless of procurement

Not your workstream, but they will reach you as surprises otherwise:

- **No production environment exists.** No deploy pipeline either — CI builds and tests, and stops there.
- **KYC is entirely unbuilt** (ADR-007 is an adapter shape with no implementation), so Phase B self-exclusion — blocking re-registration by the same person — cannot work yet.
- **No password reset.** A user who forgets their password has no in-app recovery.
- **No refund path.** The payment module has no refund call.
- **Prize photography is not built**, and no one has been made responsible for photographing prizes. That is a recurring content obligation nobody has costed.
- **Transactional email and SMS are Mailhog**, a local dev stub. Real delivery is unbuilt.

---

## 9. Open questions for Bee to drive

1. Does a **proportionate promotional-competition permit** exist in Lagos, or is it a full gaming licence? (counsel Q7.4) — **the highest-leverage unknown in the project.**
2. Will **Paystack** onboard this business category at all, and on what evidence?
3. Is a **staged launch** available — one State, capped prize value, invite-only — while a full licence is pursued? (counsel Q7.5)
4. What is the **directors' personal exposure** for operating unlicensed? Penalties are reported as criminal, and the founder is sole director. (counsel Q7.6)
5. Who **photographs the prizes**, and at what recurring cost?

---

*Figures marked unverified come from a single-pass desk research report and have not been confirmed by counsel. Confirm before relying on any of them.*
