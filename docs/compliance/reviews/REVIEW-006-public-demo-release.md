# REVIEW-006 — Public demo release of the Atlas mobile app

**Reviewer:** ⚖️ Adaeze (Compliance & Risk)
**Date:** 2026-12-02
**Subject:** GitHub release `demo-2026-12-01` — a publicly downloadable Android build of the consumer app, published 2026-12-01T11:17Z from a public repository. Merged to `main` as PR #30.
**Trigger:** Not requested. Ad-hoc review per `docs/risk-register.md §10` — *"any new information … triggers a targeted review of the affected risks within one week."* A public distribution of the consumer product is new information.

---

## 1. Verdict

**Approved with conditions.** Four conditions in §7, none of which require pulling the release.

The founder decided on 2026-12-01 to publish from the public repository, stating the repository will be made private before production. That is a Tier 3 decision and I am not re-opening it. My job is to record what became publicly true that afternoon, and to name the four things that are cheap to fix now and expensive to fix after someone finds them.

The build itself is the most careful consumer artefact this project has produced. §6 says why, and I would rather it be read than my objections.

---

## 2. The promotion question — R-REG-11's second mitigation

R-REG-11's mitigation (2) reads: *"extended by AMEND-001 §2.2 to bar public marketing spend, since advertising an unlicensed scheme may itself be an offence."*

**That mitigation is written in terms of spend. The release did not spend anything, and is public.** I record that as a gap in my own drafting, not as a circumvention by anyone: whoever read that line before publishing would have found it satisfied.

The question it should have asked is whether a freely downloadable application showing prize draws, naira entry prices and a *"Pay ₦5000 and enter"* button constitutes **promoting a scheme remotely** under the Lagos State Lotteries and Gaming Authority Law 2021. On the 2026-11-23 research, that Law prohibits operating **or promoting** such a scheme remotely without a licence, and defines the perimeter by chance and a prize with no payment element required.

I am not asserting that it does constitute promotion. I am asserting that **nobody has asked**, that the question is live, and that it is squarely within counsel Q7's existing scope, so it costs nothing to add.

What materially reduces the exposure, and why I am not asking for the release to be pulled:

- **Payment is refused, in the product, in words.** Tapping *Pay* returns *"Payments are turned off in this demo build. Nothing is charged and no checkout opens."* No one can transact.
- **Registration is refused.** There is no way to acquire an account.
- **An undismissable DEMO ribbon is on every screen**, and survives a forwarded screenshot.
- **The prizes are not real and no prize has been bought.** There is no scheme to enter, only a depiction of one.
- The artefact is a `.apk` on a release page of a source repository, not an app-store listing or an advertisement placed before a consumer audience.

A depiction that cannot be entered is a weaker thing than an offering. But it is a depiction **of Atlas**, published by Atlas, reachable by any member of the public in Lagos with the link. That is the distinction counsel should draw, not me.

> **Nothing here asks the founder to do anything about the licence.** That workstream is his. This is one additional question for a brief that is already written and still unsent.

---

## 3. No eligibility statement reaches the person who downloads it

`register_screen.dart` carries a real age check — `IdentityController.isAtLeast18` — and REVIEW-002 Addendum A.3 corrected the claim that age was verified "at every purchase".

**In the published build, that check is unreachable.** Registration is disabled by design, so the only path through the age gate is switched off. The result is an artefact where:

- anyone of any age can download the file from a public URL;
- they land signed-in-ready on a screen showing a Toyota Corolla, two million naira and an iPhone as prizes;
- nothing in the app, the release page or the download states an age restriction.

No one is harmed by this — there is nothing to enter and no money to lose. It is still the first Atlas consumer artefact to reach the public with **no eligibility statement anywhere on it**, and the fix is one sentence. Condition 1.

---

## 4. Published copy that points at a resource the reader cannot reach

`self_exclusion_screen.dart` refers a user **twice** to *"our Responsible play page"* — once in the pre-closure warning, once on the confirmation screen, both at the moment a person is acting on gambling-related harm.

That page exists at `admin/src/app/(public)/responsible-play/page.tsx`. In the published build it is reachable by **no route whatsoever**: the admin console is not deployed, consumer web was cut from V1, and the mobile app offers no link — the text is not even tappable.

And if a reader did reach it, three things are wrong with what they would find:

| | Published state | Why it matters |
|---|---|---|
| Support address | `support@atlas.example` | `.example` is a reserved domain (RFC 2606). Mail to it cannot be delivered, by design |
| Helpline | **GamCare (UK)** | Atlas launches in Nigeria. The Nigerian helpline has been an open question since `week-2-checkpoint.md`, unresolved |
| Balance | *"We hold it and support will arrange payment to you"* | A process commitment, via a support channel with no address, governed by a policy that did not exist until today (§5) |

This is the **fifth** instance in six weeks of the pattern I first catalogued in REVIEW-002 §6: copy that is true on paper and false in the product. The four before it were the free-entry route with no P.O. box, permanent self-exclusion with no registry, age verification that did not run, and a sign-in link with no handler.

It is also the first of them to be **published to a public URL** rather than sitting in a local build. That is what the release changed: the cost of this class of defect is no longer hypothetical.

I want to be exact about severity. The underlying copy is honest and was hard-won — REVIEW-002 and REVIEW-004 rewrote this screen specifically to stop it over-promising, and its *"What this does not do"* section is the best disclosure in the product. **The defect is the referral, not the claim.** A person told that help is on a page they cannot open is worse served than a person told nothing, because they stop looking.

Condition 2.

---

## 5. `docs/compliance/copy/` has never existed

R-REG-05's mitigation column states: *"Copy-ban is codified in `docs/compliance/copy/`; every consumer-facing copy change reviewed by Adaeze."*

**That directory does not exist and never has.** It is listed as a compliance artefact under my ownership in `docs/AINE-AGENTS.md §5`, and I have cited it as an active control.

The control it names is partly real: I have reviewed consumer copy at every review since REVIEW-001, and the shipped copy is clean — I checked the mobile source and the release notes for `lottery`, `raffle`, `sweepstake` and `gambl`, and the only match is `self_exclusion_screen.dart` referring to *"gambling-related harm"*, which is correct usage about the harm and not about Atlas's product. **The codification is fiction.** The ban lives in my head and in review prose, which means it does not survive my absence and cannot be mechanised.

I am recording this against myself. It is the same defect as §4 with the subject changed: a control described as existing, which does not. Condition 3.

---

## 6. What the build got right

I do not want the four findings above to obscure this, because the reasoning in this build is the standard I have been asking for since REVIEW-002 Addendum A.4.

**It refuses to fake the things it cannot honestly show.** Payment, registration and account closure each return an explanation rather than a fabricated success. The reasoning recorded in `demo_backend.dart` is that faking a completed purchase *"would assert the one thing least established about the business"* — Paystack's merchant terms may exclude this category outright. **That is a compliance judgement, made correctly, by engineering, without being asked.** It is the first time in this project that a trust constraint was applied at design time rather than caught by me afterwards.

**Account closure is refused in the demo** specifically because it is a one-way door with no undo. ADR-010's irreversibility was respected in an artefact where nothing is real.

**The DEMO ribbon is undismissable and survives a screenshot.** Someone thought about the forwarded image, not just the viewer.

**`docs/DEMO-BUILD.md` has a section headed "What the demo does not prove"** — that the backend is untested here, that it says nothing about Lagos latency, that the prizes are invented. Voluntary disclosure of the limits of one's own artefact, written for a non-technical reader. I have asked for that posture repeatedly. Nobody asked for it here.

**The compile-time guarantee was verified, not asserted.** The claim that demo data is absent from a normal build was tested by extracting the binary from both APKs and searching in two encodings after the first check gave a false result. A compliance claim that was checked, found insufficiently checked, and re-checked is exactly what REVIEW-005 §7 said this project needed more of.

---

## 7. Conditions

**Condition 1 — eligibility statement on the published artefact.** One line in the release notes, and one line visible in the app: 18+, Nigeria, not an offer to participate. The app has no reachable age gate in this build, so the statement has to carry it. *Owner: Engineering. Before the release is shared beyond named stakeholders.*

**Condition 2 — stop referring users to a page they cannot open.** Either make *"Responsible play"* reachable from the mobile app, or change the copy to carry the support resources inline. Whichever is chosen, `support@atlas.example` must not ship to a consumer, and the Nigerian helpline question — open since `week-2-checkpoint.md` — has to close before any build reaches a real user. **I am taking the helpline identification.** *Owner: Adaeze (helpline) + Engineering (route or copy). Before any build reaches a user who is not a named stakeholder.*

**Condition 3 — `docs/compliance/copy/` is created, or R-REG-05 stops claiming it.** I will not leave a register row describing a control that does not exist. *Owner: Adaeze. Within this sprint.*

**Condition 4 — counsel Q7 gains one sub-question**, Q7.8: does a freely downloadable, non-transactional depiction of Atlas's draws constitute promoting a scheme remotely under the Lagos regime? The brief is written and unsent; this costs one paragraph. *Owner: Adaeze to draft, Founder to transmit.*

**Standing condition carried from REVIEW-005, unchanged:** no new `user.status` writer without my review.

---

## 8. Position

Approved with conditions. None blocks the release as it stands for named stakeholders.

Two things I want on the record.

**The first is mine.** R-REG-11's bar on promotion was drafted as a bar on *spend*, and so it did not bind the cheapest form of public exposure available to this project — publishing a file. The person who checked it before releasing would have found it satisfied, correctly. I have rewritten the row (§ risk register, 2026-12-02) to bar public distribution of a consumer build, not public spend. This is the same failure mode as REVIEW-005 §7: a check that was accurate, complete against the question I asked, and asked the wrong question.

**The second is the project's, and it is getting better rather than worse.** §6 lists four compliance judgements made correctly at design time by people who were not asked to make them. For six weeks I have been cataloguing copy that was true on paper and false in the product; this is the first review where the engineering artefact under examination disclosed its own limits before I could find them. The four findings above are all in the **documentation layer** — a register row, a directory that was never made, a referral to an undeployed page, a missing line. None of them is in the build.

That is a different project from the one that shipped a free-entry route with no post box.

— ⚖️ Adaeze

---

## Addendum A — Condition 2 closed (2026-12-02)

Condition 2 asked for the dead referral to stop and named the Nigerian helpline as mine. Both are now done, in the same sitting, because leaving a condition open on a screen a distressed user reads is not a thing to schedule.

**The helpline.** **Gamble Alert** — a Nigerian independent non-profit for gambling-related harm, offering counselling, treatment referral and support for families. 24/7 helpline `+234 916 295 7989`, toll-free `+234 705 889 0073` / `+234 705 889 0074`, `gamblealert.org.ng`.

Verified against the organisation's own site rather than against the secondary reporting that surfaced it. I checked a second candidate, GamblePause, and **did not list it**: it does not disclose who funds or runs it, and I will not send someone in distress to a support service of unknown backing without establishing that first. It stays open in the copy standard §7 — one organisation is a single point of failure for a person seeking help.

**The referral.** The numbers are carried **inline in the app**, not behind a link, because the mobile app can reach no Atlas web page at all — that was the whole defect. The responsible-play page now leads with Gamble Alert; GamCare stays, demoted and honestly labelled as UK online resources rather than as the first thing a Nigerian user is offered.

`support@atlas.example` is gone from the account-closure section. Atlas has no support address — the domain is not yet bought (`bee.md` §4) — so the page says so. A page that admits it has no address is worth more than one offering an address that bounces.

**One new standing obligation: re-verify these numbers quarterly.** A helpline that has stopped answering is worse than no helpline, and nothing in CI can detect it. Recorded in the copy standard §6 against me.

**And one thing the gate taught me.** The banned-terms check refused to let me name *Gamble Alert*, because `gamble` is on the list. That is the ban working exactly as written and producing exactly the wrong outcome — a rule meant to protect users blocking the sentence that helps one. The exception is recorded in the copy standard §5 with its reasoning, and I mutation-tested that it stays narrow: *"Atlas is not gambling"* in product copy still fails, as it must.

The gate also flagged its own correct copy twice before the scrubber was right — once for JSX wrapping a phrase across lines, once for Dart splitting one across adjacent string literals. I am recording that because it is the argument against trusting a checker that has only ever been seen to pass.

— ⚖️ Adaeze


---

## Addendum B — the claim rule is mechanised (2026-12-02)

I have been asking for this since REVIEW-002 Addendum A.4 on 2026-11-24. It exists now: `docs/compliance/claims.toml` and `tools/check_copy_claims.py`, in CI alongside the banned-terms gate.

**What it guards.** The claim rule — *no consumer copy may describe a control unless implementing code exists and a test asserts it* — has the worst record of anything in this project. Five instances in six weeks, none caught by CI, every one found by a human reading prose. A gate that checks words cannot check truth, so this one checks the next best thing: that each registered claim's **copy is still on its surface**, and that the **tests cited as proof still exist**.

Both halves matter, and the second direction is the one nobody watches. A test deleted in a refactor leaves the promise standing in the product with nothing behind it, and no review is scheduled for the day that happens.

**Six claims registered**, including a disclosure of a *limit* — *"it does not currently stop someone opening a new one"* — treated identically to a promise. If Phase B ever lands, that test goes red and the copy must change in the same commit. An out-of-date admission misleads exactly as much as an out-of-date promise.

**One claim is registered as `unbacked`, deliberately.** *"Closing it does not forfeit the balance"* is **true** — ADR-010 Amendment 3 holds the balance — but nothing asserts it, and nothing would fail if a future change swept closed-account balances to revenue. Rather than list it as backed and move on, the registry records it as accepted by me until **2027-03-01**, and CI fails on that date. An accepted gap should expire, not fade.

**The gate's own first version was wrong, and its own mutation test found it.** It accepted any occurrence of a cited test's name in the file. Renaming `test_phase_a_does_not_block_reregistration` left it green — because that name also appears in the module docstring four hundred lines above the test. A checker that passes after the thing it guards has gone is worse than no checker, since it converts an absence of evidence into a green tick. It now requires a definition.

Seven mutations now cover it: a renamed Python test, a renamed Dart test, a deleted test file, softened copy, an expired acceptance, an unbacked claim with nobody accountable, and the clean case.

**What it cannot do**, recorded because every control in this repo should state its limit. It cannot tell you a claim is true. A wrong test satisfies it. Reviewing whether the evidence is any good is still mine — this only stops the decay between my reviews, which is how all five instances got in.

### Condition 2's second half is still open

The copy standard asks for a **second verified support organisation**, because one is a single point of failure for a person seeking help. I spent real effort on it today and am closing nothing.

What I found: the **Africa Responsible Gaming Network** launched a Nigerian chapter with a national toll-free helpline, reported in *ThisDay* with named clinical participation from the Federal Neuro-Psychiatric Hospital, Yaba — a public institution, which is a far stronger provenance signal than an anonymous website. Separately, GamblePause's founder is publicly named in the same report, which partly answers the objection in Addendum A, though its funding is still undisclosed.

**I am still not listing either.** The standard I wrote yesterday says *verified against the organisation's own site, not against secondary reporting*, and I could not locate ARGN's own published number — the domain I tried turned out to be an operator trade association, not the network. The reported number is given in letter form, and I will not publish a guessed numeric expansion of a helpline to someone in distress.

The standard binding its author on the day after it was written is the correct outcome, not an inconvenience. Next step is concrete: obtain ARGN's own published Nigerian number, from ARGN.

— ⚖️ Adaeze
