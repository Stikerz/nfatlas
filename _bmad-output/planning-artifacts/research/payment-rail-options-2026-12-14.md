# Payment rails — Paystack and the alternatives

**Prepared:** 2026-12-14
**By:** 🛡️ Tobi with ⚖️ Adaeze
**For:** Founder, and Bee (`bee.md` §3.1, §5)
**Status:** Desk research. **Not legal advice, and not a substitute for talking to these companies.** Every quotation below is from a published page; none has been confirmed by a human at any of these firms.

---

## 0. The finding that reframes the question

The question was *"which other processor might take us"*. The honest answer starts somewhere else.

In **September 2026** the Lagos State Lotteries and Gaming Authority, acting jointly with the **Federation of State Gaming Regulators of Nigeria (FSGRN)** across its **24 member states**, declared Stake.com an unlicensed operator. The notice did not stop at the operator. It called on *"banks, payment service providers, fintech companies, media organisations and digital advertising platforms"* to conduct due diligence and **cease facilitating unlicensed gaming activity** — and the regulators said they would pursue enforcement against the operator, **its directors**, and *"any payment companies, financial institutions, advertising platforms or influencers"* found to be facilitating it.

Three consequences, and they matter more than any feature comparison below.

**1. Processor shopping does not route around the licence.** Paystack's terms are not an idiosyncrasy to be escaped by finding a more relaxed competitor. Every Nigerian rail is now on notice from the regulators of 24 states. A processor with laxer written terms is simply one with more to lose, and the ones most likely to say yes quickly are the ones least able to carry the risk.

**2. There is a live precedent for directors being named.** `R-REG-11` has carried "criminal exposure for the sole director" as desk reasoning since November. It is no longer only reasoning — a regulator has said it in public, about a specific operator, this year.

**3. `bee.md`'s marketing warning is independently confirmed.** It said do not spend on advertising before the licence, reasoning from the statute. The September notice names *advertising platforms and influencers* in the same breath as payment companies. That was an inference; it is now a stated enforcement intention.

> **One genuinely encouraging item.** The FSGRN acting as a federation of 24 states, with a single joint declaration, is the first evidence that a **multi-state path may exist** rather than 24 separate licence applications. That bears directly on `R-REG-02` and the deferred `AMEND-002`, and it is worth putting to counsel as part of Q7.2.

---

## 1. What the published terms actually say

Quoted verbatim. Where two of a firm's own documents disagree, that is recorded rather than resolved.

| | Published position on a paid prize draw | Reading |
|---|---|---|
| **Paystack** *(incumbent, ADR-008)* | Prohibits *"any other activity with an entry fee and a prize … games of skill (whether or not it is legally defined as a lottery) and sweepstakes"* **without prior approval** | **Approval-gated, not banned.** The parenthesis is deliberate and catches Atlas however the classification lands |
| **Monnify / Moniepoint** | Prohibits *"gambling, gaming and/or any other activity with an entry fee and a prize"* **unless the operator obtains prior approval and operates exclusively in jurisdictions where such activities are legal** — while separately listing **"Betting & gaming companies"** among the sectors it powers | **Approval-gated, and the approval is evidently granted.** The only candidate that both gates the category and advertises serving it |
| **Flutterwave** | Its prohibited-business page lists *"In-person gambling, sweepstakes, or contests, and fantasy sports leagues offering monetary or value prizes"*. Its terms separately put *"Sports Betting, sports forecasting or odds making with a monetary or material value prize or award"* behind pre-approval | **Ambiguous in its own documents.** The prohibition is written around **in-person** activity; Atlas is remote. Whether an online prize draw is prohibited, pre-approvable, or unaddressed cannot be settled by reading |
| **Squad (HabariPay / GTCO)** | Prohibits *"casino or companies where the principal source of income is gambling"* | **Most restrictive on its face**, and bank-owned, so the most conservative risk appetite — but note the clause turns on *principal source of income from gambling*, which an operator holding a gaming licence arguably is |

**The pattern is the point.** Three of the four are **approval-gated, not prohibitive**. None of them is a route around the licence; each of them is a conversation that starts with producing one.

---

## 2. What actually differs once a licence is held

Assume the licence exists. These are the criteria worth deciding on — not headline fees, which are within a few basis points of each other.

| Criterion | Why it decides something |
|---|---|
| **Will they write the approval down?** The single question. A verbal "should be fine" from a sales contact is worth nothing when the compliance team reviews the account at volume | Ask for the category approval in writing, naming prize competitions, before integrating |
| **Refunds** | Atlas has **no refund path at all** (`payment/service.py` has no refund call, `escheatment-policy.md` §7). Whichever rail lands must have a refund API we actually wire up — it is a gating dependency for ADR-010 closure balances, not a nicety |
| **Hosted checkout** | Keeps card data off Atlas entirely, which is what puts us in the lightest PCI self-assessment band. All four offer it. **Do not accept an inline/direct-collection integration** to save a redirect — AMEND-005 exists because that boundary had already eroded once |
| **Webhook signature verification** | Already mandatory at the adapter boundary (ADR-008 §Invariants). All four sign; the question is whether the scheme is documented well enough to verify without guessing |
| **Settlement timing and T+n** | Prize obligations are dated. A draw that closes Friday and settles T+3 has a funding gap somebody must cover |
| **Bank ownership** | Squad is GTCO's. A bank-owned processor is the most stable and the most conservative — the best counterparty and the likeliest to decline the category |
| **Does the adapter fit?** | ADR-008's protocol is five methods. All four are REST + webhooks and fit it. **This is not a differentiator** — the adapter was built so a second rail is a change, not a rewrite |

---

## 3. Recommendation

**Keep Paystack as the primary. Add Monnify as the designated second rail, and make the approach to both a single exercise.**

Reasons, in order:

1. **Monnify is the only candidate whose published position is both gated and demonstrably granted.** Terms that prohibit without approval, alongside a public claim to serve betting and gaming companies, describe a firm with an existing process for this category rather than one that will invent a view when asked.
2. **Flutterwave's ambiguity is a reason to ask, not a reason to assume.** Its prohibition is written around in-person activity and Atlas is remote. That could be favourable or could be a drafting artefact. It is worth a conversation and is not worth integrating against until the answer is in writing.
3. **Squad is the fallback for a different scenario** — if the others decline and a bank-grade counterparty with a licence in hand becomes the only route.
4. **Approach them all at once, before any licence spend.** `bee.md` §3.1 already recommends this for Paystack and the reasoning generalises: the conversation is free, the licence is not, and discovering that no rail will take the category is worth far more before ₦250m than after.

**What to ask each one**, in writing:

> We are a prize-competition operator preparing to apply for a State gaming licence in Nigeria. Before we apply, we need to know: (a) will you onboard this category at all; (b) what licensing evidence do you require; (c) will you confirm the approval in writing before we integrate; (d) does your refund API cover our case; and (e) what is your settlement timing on NGN card and transfer collections?

A firm that will not answer (c) has answered the question.

---

## 4. What this does **not** change

- **ADR-008 stands.** Paystack-first with a provider protocol was the right call and nothing here disturbs it. This document is input to the V2-rails decision the ADR already anticipated.
- **No engineering work is implied yet.** The adapter protocol fits all four. Writing a second adapter before anyone has said yes is building against a guess.
- **The licence is still the gate**, and it is still the founder's workstream.

---

## 5. Confidence, and what would change this

Every position above is from a published page, read once, in December 2026. Terms change without notice and are routinely contradicted by practice — Flutterwave is reported as a deposit method on Nigerian gambling platforms while formally prohibiting the category, which is either a stale policy page or a gap between policy and operations, and we cannot tell which from outside.

**Treat this as a list of questions to ask, not a set of answers.** The only facts that will settle it are written responses from the firms themselves.

---

**Sources:** LSLGA/FSGRN September 2026 declaration as reported by [InterGame](https://www.intergameonline.com/igaming/news/stake-operating-illegally-nigeria-regulators-declare), [TechEconomy](https://techeconomy.ng/lagos-gaming-regulator-declares-stakecom-an-illegal-operator) and [Dyutam](https://dyutam.com/news/stake-nigeria-ban/) · [Flutterwave prohibited businesses](https://flutterwave.com/ng/support/my-account/businesses-and-services-prohibited-by-flutterwave) and [terms](https://flutterwave.com/ng/terms) · [Monnify terms](https://monnify.com/terms) · [Squad terms](https://squadco.com/terms/) · Paystack merchant terms as recorded in `bee.md` §3.1
