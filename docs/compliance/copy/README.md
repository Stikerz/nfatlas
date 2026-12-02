# Regulatory copy standard

**Owner:** ⚖️ Adaeze (Compliance & Risk) · drafts → Legal Counsel approves → 🎨 Sally / 💻 Amelia consume
**Created:** 2026-12-02
**Applies to:** every string a consumer can read — mobile app, public web pages, outbound email and WhatsApp, app-store listings, release notes, marketing.

---

## 0. Why this directory exists

`docs/risk-register.md` R-REG-05 has stated since 2026-07-01 that *"the copy-ban is codified in `docs/compliance/copy/`"*.

**It was not. This directory did not exist until today.** The ban was real — I have reviewed consumer copy at every review since REVIEW-001 and the shipped copy is clean — but it lived in my head and in review prose, which means it did not survive my absence and could not be mechanised. Found and recorded in REVIEW-006 §5.

---

## 1. Banned terms

Never used about Atlas's own product, in any channel, in any language, including in a denial (*"this is not a lottery"* uses the word).

| Banned | Use instead |
|---|---|
| lottery | draw, prize draw, prize competition |
| raffle | draw |
| sweepstake | draw, prize competition |
| gamble, gambling, bet, betting, wager, stake | enter, entry, play |
| jackpot | prize |
| odds | chances |
| ticket *as the thing bought* | **entry.** "Ticket" is permitted for the artefact a user already holds (`Ticket #1042`), which is how the product currently uses it |

**One permitted exception, and only this one:** *gambling* may be used where it names the harm rather than the product — as in `self_exclusion_screen.dart`'s *"If you want help with gambling-related harm"*. Naming the harm accurately is a duty of care; a user looking for help searches for the word they know.

**Why a flat ban rather than case-by-case.** These words carry statutory meaning under the Lagos State Lotteries and Gaming Authority Law 2021. Atlas's classification is unresolved and pending counsel. A single surviving instance — a WhatsApp template, an influencer post, an app-store description — is admissible as Atlas's own characterisation of its model, and no later argument outweighs the operator's own word. The cost of the ban is a thesaurus. The cost of one breach is the argument.

---

## 2. The claim rule

Carried forward from REVIEW-002 Addendum A.4, and the rule with the worst record in this project:

> **No consumer-facing copy may describe a control, protection, guarantee or entry route unless implementing code exists AND a test asserts it.**

Five instances found in six weeks, all pre-existing, none caught by CI:

1. Free-entry route advertised — no P.O. box was ever leased (R-FREE-01)
2. Permanent self-exclusion described — no `self_exclusions` table existed (R-REG-08)
3. Age verification claimed "at every purchase" — no check in the purchase path (R-REG-08)
4. "Sign in" offered — no handler, no screen (FINDING-001)
5. "Our Responsible play page" referred to twice — reachable by no route in the shipped app (REVIEW-006 §4)

A claim about a thing that does not exist is a misstatement to a consumer. It needs no regulator to find it, only a complainant — and unlike the classification question, there is nothing to argue about afterwards.

**Corollary — the referral rule.** Copy that sends a reader somewhere must send them somewhere they can arrive at. A dead referral in responsible-play copy is worse than silence, because the reader stops looking.

---

## 3. Standing requirements

1. **Every consumer-copy diff is reviewed by me.** Two CI gates now carry the parts that can be carried:
   - `tools/check_consumer_copy.py` — §1's banned terms across consumer-facing source.
   - `tools/check_copy_claims.py` — §2's claim rule, against the registry at `docs/compliance/claims.toml`. It asserts that each registered claim's copy is still on its surface **and** that the tests cited as proof still exist.

   **Neither tells you a claim is true.** The second checks that cited evidence exists, not that it is any good — a wrong test passes it. Human review stays the control; the gates stop the silent decay between reviews, which is how all five instances got in.
2. **Influencer and partner contracts carry a copy-restriction clause** with liquidated damages, referencing this file.
3. **Quarterly audit across every live channel**, including ones Atlas does not control — app-store listings, partner posts, press coverage repeating our words back.
4. **Release notes and store listings are consumer copy.** REVIEW-006 found a public release published with no eligibility statement; release pages were not previously treated as in scope. They are now.

---

## 4. Required statements

Wherever a consumer can see a prize or an entry price:

- **18+.** The product has an age check at registration (`IdentityController.isAtLeast18`); copy must not claim verification anywhere it does not run.
- **Nigeria only**, pending counsel Q7.2 on per-State scope.
- Where a build is not a live offering — a demo, a screenshot, a press image — **it says so on the artefact itself**, not only in its accompanying text.

## 5. Permitted exceptions

Two, both mine, both narrow. The CI gate's error message says adding one is a compliance decision; these are the record of the two that were made.

| Phrase | Why |
|---|---|
| `gambling-related harm` | Names the **harm**, never the product. A person looking for help searches for the word they know, and refusing to print it would make the duty-of-care copy unsearchable |
| `gamble alert` | Proper noun of the Nigerian non-profit the self-exclusion screen refers users to. Banning `gamble` would make it impossible to name the organisation we are sending someone to, which inverts the purpose of the ban |

**A caution about the second.** It is a licence to print two specific words in sequence, not a general softening. Mutation-tested: *"Atlas is not gambling"* in product copy still fails the gate, as it must — a denial uses the word.

## 6. Closed

- ~~**Nigerian responsible-play helpline identifier**, open since `week-2-checkpoint.md`.~~ **Closed 2026-12-02.** **Gamble Alert** — Nigerian independent non-profit for gambling-related harm; 24/7 helpline `+234 916 295 7989`, toll-free `+234 705 889 0073` / `+234 705 889 0074`; `gamblealert.org.ng`. Verified against the organisation's own site, not against secondary reporting. Now carried **inline in the mobile app**, because that app can reach no Atlas web page at all. **Re-verify quarterly** — a dead helpline printed to someone in distress is worse than no helpline, and no CI check can tell you a number stopped answering.
- ~~`support@atlas.example` in the responsible-play page.~~ **Removed 2026-12-02.** Atlas has no support address and the domain is not yet bought (`bee.md` §4), so the page now says so rather than offering an undeliverable one.

## 7. Open

- **A second verified Nigerian resource.** One organisation is a single point of failure for a person seeking help. Two candidates examined 2026-12-02, **neither listed**:
  - **Africa Responsible Gaming Network (ARGN)** — launched a Nigerian chapter with a national toll-free helpline, reported in *ThisDay* with named clinical participation from the Federal Neuro-Psychiatric Hospital, Yaba. Strong provenance. Blocked only on §6's own standard: I could not find ARGN's own published number, and the reported one is in letter form. **I will not publish a guessed numeric expansion of a helpline.** Next step: obtain the number from ARGN directly.
  - **GamblePause** — its founder is publicly named in the same report, which answers the anonymity objection, but funding is still undisclosed.

  Mine.
- **A support address for Atlas itself**, once a domain exists.

— ⚖️ Adaeze
