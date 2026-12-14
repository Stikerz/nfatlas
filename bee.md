# Atlas go-live — what we must sign up for, pay for, or be approved for

**For:** Bee, taking ownership of everything Atlas has to arrange before it can launch.
**Written:** 2026-12-01
**Written by:** 🛡️ Tobi (security & infrastructure), 📋 John (product scope), ⚖️ Adaeze (regulatory)

**How to read this.** No technical background is assumed. Every technical term is explained where it appears, and there is a plain-English glossary at the end (§11). Where a decision was already made and written down by the team, the reference looks like *(ADR-008)* — an **ADR** is simply the project's numbered log of settled technical decisions, so anyone can go and check the original. You can ignore those references on a first read.

---

## The short version

Atlas is a prize-draw business. People pay to enter a draw, and someone wins a prize.

**Almost everything on your list is waiting on one thing: a Nigerian gaming licence that Atlas does not yet have.** Not "would be nice to have" — four of the biggest items will each ask to see it before they will deal with us:

- the company that takes customers' card payments,
- the Apple App Store,
- the Google Play Store,
- and any money spent on advertising.

So the first job is not buying anything. It is hiring a Nigerian lawyer who specialises in gaming law, and finding out what licence we actually need and what it costs. **Nothing else should be paid for until that answer comes back.**

The second thing worth knowing up front: running the software costs roughly **$2,500–6,000 a year**. The licence is reported to cost somewhere in the region of **₦250–400 million in the first year**. Those two numbers are not in the same conversation. The licence is the business decision; the rest is rounding.

---

## 1. Why the licence governs everything

In November 2024 Nigeria's Supreme Court struck down the national lottery law. Licensing lotteries and gaming became a matter for **each individual State**, not the federal government. Atlas is launching in Lagos, so the law that applies is the **Lagos State Lotteries and Gaming Authority Law 2021**.

That law defines "gaming" very broadly: any scheme that hands out prizes by chance. Note what is *missing* from that definition — it does not require that anyone paid to enter. It also names promotional competitions specifically as a kind of lottery.

Atlas used to have two features that were meant to keep it outside that definition:

- a **free entry route** (you could enter without paying), and
- a **skill question** (you had to answer a question to enter).

Both were removed in late November 2026, because on close reading of the Lagos law neither one made any difference. The business is now, plainly, **a paid prize draw that needs a licence to operate**.

> ⚠️ **This document is not legal advice.** The figures and conclusions here come from a single round of desk research done by the team, not from a lawyer. A real legal opinion may change the order of this entire document. That is exactly why hiring counsel is item 1.

**One practical warning.** Advertising or promoting an unlicensed scheme may itself be an offence under the Lagos rules. That is stricter than the usual "don't launch early" — it means **do not spend money on marketing before the licence is in hand**, not even on a teaser campaign.

---

## 2. Blocking — nothing can ship until these four are done

| # | What | Who provides it | Cost | How long it takes |
|---|---|---|---|---|
| 1 | **Hire Nigerian gaming lawyers** | A Lagos law firm. The team's shortlist: Banwo & Ighodalo, Aluko & Oyebode, Templars, Olaniwun Ajayi | A fixed or capped fee — needs quoting | 4–6 weeks for the full written opinion |
| 2 | **The gaming licence itself** (or a smaller permit, if one exists) | Lagos State Lotteries and Gaming Authority | **Unconfirmed: roughly ₦250–400m in year one** — see the breakdown below | 3–6 months at best |
| 3 | **A Nigerian company and a Nigerian business bank account** | CAC (the national companies register) and a Nigerian bank | Standard incorporation fees | Weeks |
| 4 | **Data-protection registration and a named Data Protection Officer** | NDPC (Nigeria Data Protection Commission) | Modest | Weeks |

**On item 1.** A detailed brief for the lawyers is already written and sitting in the project (`legal/counsel-engagement-brief.md`). **It has not been sent to anyone.** Sending it is the single most useful thing that can happen this month. Ask the firm for a quick preliminary note on two questions ahead of the full opinion, because those two questions are holding up engineering decisions as well as yours:

- *Which State's rules actually govern us?*
- *Do we need a licence, and what does it cost?*

**On item 2.** The ₦250–400m figure is built from unverified numbers: around ₦100m a year per category of game, around ₦150m up front, ₦100m of share capital the company must hold, and a ₦100m bank guarantee. **Treat it as an order of magnitude, not a price.** One of the questions for the lawyers asks whether a cheaper, more proportionate *promotional competition* permit exists instead. That answer is the highest-leverage unknown in the whole project — it is the difference between a large but survivable cost and a business-ending one.

**On item 4.** Atlas will hold customers' identity documents and bank verification numbers. Under Nigeria's data protection law that makes us legally responsible for them, and we have to register and name an officer before we start collecting any. The identity-checking companies in §5 will also ask whether we have done this.

> **Do not pay for anything in §3 or §4 until item 1 has reported back.**

---

## 3. Gated on the licence — sign up only once we hold it

Each of these will ask for proof of licensing. Applying before we have it risks a refusal recorded permanently against our account, which is worse than not having applied.

### 3.1 Taking card payments — Paystack

Paystack is Nigeria's main payment processor; it is how customers' money reaches us.

**The problem.** Paystack's own merchant rules prohibit, without their prior approval, *"any other activity with an entry fee and a prize … games of skill (whether or not it is legally defined as a lottery) and sweepstakes."* The phrase in brackets is there deliberately — it catches Atlas no matter how the legal classification lands.

**Why this is serious.** The first version of Atlas is built to use Paystack and nothing else *(ADR-008)*. If Paystack says no, there is no way to take money at all.

**What to do, and it is free.** Talk to Paystack's compliance team *now*, before the licence is bought, and ask two things: will you onboard this kind of business at all, and what evidence do you need? That conversation costs nothing. Finding out the answer after spending ₦250m would cost a great deal.

**What we will eventually need from them:** a live account, the keys that let our software talk to theirs, a shared secret that lets us prove a payment notification genuinely came from Paystack and not from a fraudster, and a bank account for them to settle money into.

**Backup worth scoping now:** Monnify (Moniepoint) is the strongest second candidate; Flutterwave and Squad are also reviewed. The software was deliberately built so swapping in a second payment company is a change, not a rebuild — but somebody still has to do it, and it is better to know in advance whether we will need to.

> **Do not read this as a way around the licence.** In September 2026 the Lagos regulator and the Federation of State Gaming Regulators, covering 24 States, told *"banks, payment service providers, fintech companies, media organisations and digital advertising platforms"* to stop handling unlicensed gaming — and said they would pursue the operator, **its directors**, and any payment or advertising firm helping it. Three of the four candidates allow this category *with prior approval*, and approval means showing the licence. A processor with looser written terms is simply one with more to lose. Full comparison: [`research/payment-rail-options-2026-12-14.md`](_bmad-output/planning-artifacts/research/payment-rail-options-2026-12-14.md).

**Ask all of them at once, now, before any licence money is spent.** The conversation is free. Discovering that no payment company will take this business is worth far more before ₦250m than after.

### 3.2 Apple App Store

- Apple's rule **5.3.4** requires apps involving real-money gaming or lotteries to hold *"necessary licensing and permissions in the locations where the App is used."*
- Apple's rule **5.3.1** requires the competition to be run by whoever owns the app account — so the **Atlas company**, not an individual, must hold the developer account.
- Expect Apple's review team to require three things: evidence of the licence, the app **locked to the countries we are licensed in**, and the app itself offered as a **free download**.
- **Cost:** Apple Developer Program, $99 a year.

### 3.3 Google Play Store

- Google's gambling policy gives *"games that accept money in exchange for an opportunity to win a physical or monetary prize"* as an example of what is **not allowed** without a gambling licence.
- **Google has no category for prize competitions. The only category that exists is "Lottery."** There is a separate application form, and approval is granted country by country.
- **Cost:** Google Play Console, $25 one-off. Must be a company account, with identity verification.

> **A risk worth naming.** Atlas is a **phone app only** — the plan to also have a public website was cut from the first version. If both app stores decline, there is no way for a customer to reach us at all. The fallback would be a website that behaves like an app, and that has not been built.

### 3.4 Marketing

Nothing here is bought until the licence is held — see the warning in §1. That includes influencer agreements, paid social media, and billboards or other outdoor advertising.

---

## 4. Infrastructure — can be chosen now, paid for when funded

This is the plumbing: the computers that run the software and the services that keep it healthy. None of it is expensive, and none of it is controversial.

Atlas is three pieces of software: **the engine** (does the actual work, invisible to customers), **a background helper** (runs scheduled jobs like closing a draw at its deadline), and **a staff web console** (how our own team manages draws). Plus a phone app for customers.

The team has already decided *(ADR-001)* to **rent all of this from a hosting company** rather than run our own servers. Which hosting company has not been decided — that is a decision for Bee and the engineers together, using the criteria in §4.1.

| What | Who could provide it | Cost | What it actually is |
|---|---|---|---|
| **Hosting platform** | Fly.io, Railway, Render, or AWS App Runner | $50–300/month at launch | The computers that run the three pieces of software. **Pick one** — see §4.1 |
| **Database** | Comes with the platform | Included, or $20–100/month | Where accounts, entries and money records are stored. Must support rewind-to-any-minute backups |
| **Short-term memory store** | Comes with the platform | Included, or $10–50/month | Stops a customer being charged twice if they tap Pay twice, and blocks anyone hammering the login page |
| **File storage** | The platform, or Cloudflare R2 / Backblaze B2 | Pennies | Somewhere to keep prize photographs and customers' uploaded ID documents. **Two separate stores, not one — see §4.2** |
| **Domain name + DNS** | Any registrar; Cloudflare for DNS | ~$15/year | **Not yet bought.** Needed for the app, the staff console, and the public pages that prove each draw was fair |
| **Security certificate (HTTPS)** | The platform, or Let's Encrypt | Free | The padlock in the browser |
| **Crash reporting** | Sentry *(ADR-011)* | Free tier, then ~$26/month | Tells us the app broke for a real customer, instead of waiting for them to complain. Set up as three separate projects: engine, phone app, staff console |
| **Out-of-hours alerting** | PagerDuty or similar | ~$20/person/month | Wakes someone up when the site goes down at 2am. The team's own launch checklist requires a named rota before going live |
| **Sending email** | Postmark, Resend, or Amazon SES | ~$15/month | **Currently a local test tool that doesn't send anything to real people.** Real delivery is unbuilt |
| **Sending text messages** | Termii, Twilio, or Africa's Talking | Per message | **This is how customers log in** — we text them a one-time code. Also currently the local test tool. In Nigeria, the sender name that appears on the text has to be registered in advance and that takes time, so **start this early** |
| **WhatsApp for Business** | Meta, via a partner such as Twilio or 360dialog | Per conversation | Planned for customer messages. Meta applies its own policy to prize-draw operators — check before committing |

### 4.1 How to choose the hosting company

They are close enough on price that price should not decide it. These four things should:

1. **Speed from Lagos.** Test it from Lagos, not from a laptop somewhere else. The team committed to a hard limit on how slow the app may be to start up, and a server sitting far from Nigeria will break it.
2. **How well they store secrets.** The app holds passwords and keys that must never leak *(ADR-012)*. One of them is used to scramble customers' bank verification numbers so we never store the real thing — and that particular secret **can never be changed**, because changing it would break the register of people who have asked to be permanently barred from playing. So the quality of the provider's secret storage matters more than usual.
3. **Backups that rewind to any minute**, not just "last night's copy." Atlas keeps money records in a tamper-evident chain, and losing an hour of them is not a tidy problem to fix.
4. **Whether they will host this kind of business at all.** Some hosting companies' terms exclude gambling and anything near it. **Ask before committing** — this is a five-minute question that can waste a month if skipped.

### 4.2 File storage — two separate stores, not one

This one is cheap to get right now and expensive to get wrong later.

| | Customers' ID documents | Prize photographs |
|---|---|---|
| Who should see them | One member of staff, during a check, with a record kept | Anybody, including people not logged in |
| Access | Locked down and time-limited | Public and widely cached |
| Personal data | Yes — a photograph of a face and an ID | None |
| How long we keep them | However long the regulator requires | Delete when the draw is archived |

**Put them in one place with one setting and one of the two will be wrong. The direction that hurts is making customers' ID documents public.** A commercial image service like Cloudinary or imgix on an Atlas-owned account is a perfectly good answer for the prize photographs. ID documents must stay in private storage.

---

## 5. Suppliers needing a commercial decision

| What | Shortlist | Who decides | Notes |
|---|---|---|---|
| **Identity verification** (confirming a customer is who they say, and old enough) | Smile Identity, Dojah, Prembly *(ADR-007)* | Founder + Adaeze | **None of this is built yet.** Compare on how well they cover Nigerian bank verification numbers, how good they are at reading ID documents, speed, and price |
| **Payments** | Paystack first; Flutterwave or Moniepoint as backup | Founder + Finance | See §3.1 — talk to their compliance team early |
| **Prize insurance** | Specialist brokers | Founder | Worth getting a quote. It may be cheaper than building clever "what if we don't sell enough entries" rules into the product, and it lets Atlas say plainly: *this car is going to somebody, whatever happens* |

**Free, and needing no account at all.** The draw's randomness comes from public sources nobody controls — Bitcoin block data, cross-checked against **at least two independent sources** so they have to agree, plus a public random-number beacon run by a consortium *(ADR-006)*. This is what lets us prove a draw was not rigged. No contracts and no fees. The only thing to watch is whether a chosen data source starts charging for the volume we use.

---

## 6. What we do **not** need — so nobody buys it

A reasonable person arriving fresh would assume we need far more infrastructure than we do. Each of these was deliberately ruled out, and the decision is already written down:

- **Kubernetes, or any similar system for running software across many machines.** Atlas is built to run simply, on purpose *(ADR-001)*.
- **Self-hosted monitoring dashboards** (Prometheus, Grafana, Loki and similar). Explicitly cut for version one *(ADR-011)*. Crash reporting plus the hosting platform's built-in charts is enough.
- **HashiCorp Vault**, a specialist secret-storage product. Ruled out in favour of whatever the hosting platform already provides *(ADR-012)*.
- **A content delivery network**, for now. Prize photography isn't built, and the staff console has very few users.
- **Push notification services.** Marketing push and marketing texts were cut from version one — email and WhatsApp only. *(The one-time login codes sent by text are a different thing, and those we do need — see §4.)*
- **Public website hosting.** Cut from version one; phone app only. Revisit only if the app stores turn us down (§3.3).

---

## 7. Rough first-year cost, excluding the licence

| | Per year |
|---|---|
| Hosting, database, storage, domain | ~$1,500–4,500 |
| Crash reporting and out-of-hours alerting | ~$600–1,200 |
| Apple and Google developer accounts | ~$125 |
| Email and text messages | Usage-based; texts scale with how many people sign up |
| Identity verification | Per check, usage-based |
| **Running costs, total** | **~$2,500–6,000** |
| **The licence** | **Order of ₦250–400m — unconfirmed** |
| Lawyers | Fixed or capped fee, to be quoted |

**The licence is not one line item among many.** It is roughly a hundred times larger than everything else on this page put together, and it decides whether the business proceeds in its current shape at all. The lawyers are being asked for a figure a firm will stand behind; until then, the number above is a rough order of magnitude and nothing more.

---

## 8. Suggested order of work

1. **Send the brief and hire the lawyers.** Ask for a quick preliminary note on *which State governs us* and *do we need a licence and at what cost*, ahead of the full written opinion.
2. **At the same time, and costing nothing:** ask Paystack's compliance team whether they will take this business; get a prize-insurance quote; test the hosting candidates for speed from Lagos.
3. **Choose the hosting company** on §4.1's criteria and record the decision. Nothing needs to be paid for or set up yet.
4. **Once the lawyers report:** apply for the licence or permit; incorporate the company and open the bank account if not already done; register with the data protection commission.
5. **Once the licence is held:** open the live Paystack account, open the Apple and Google developer accounts and submit the app, and unlock marketing spend.
6. **Then:** set up the hosting, choose the identity-verification supplier, and switch on real email and texts.

---

## 9. Things that are not ready, whatever Bee does

None of this is Bee's workstream, but it will arrive as an unpleasant surprise otherwise. Atlas is further from launch than a procurement list alone would suggest:

> **You can still put Atlas on your Android phone today.** There is a demo build with sample data baked into it — no server needed, nothing to connect to. See [`docs/DEMO-BUILD.md`](docs/DEMO-BUILD.md) for how to install it and, just as importantly, what it does and does not prove.

- **There is no live environment, and no way to deploy to one.** The automated build checks the code and stops there.
- **Identity checking is entirely unbuilt.** The design exists; no code does. One consequence: we can stop someone who has asked to be barred from logging back in, but we cannot yet stop them simply registering again under a new email.
- **There is no password reset.** A customer who forgets their password currently has no way back into their account from inside the app.
- **There is no refund mechanism.** Nothing in the software can give a customer their money back.
- **Prize photography does not exist**, and nobody has been made responsible for photographing prizes. That is an ongoing obligation, for every draw, that has never been costed or assigned.
- **Email and text messages go to a local test tool**, not to real people.

---

## 10. Open questions for Bee to drive

1. **Does Lagos offer a smaller, proportionate permit for promotional competitions, or is it a full gaming licence or nothing?** This is the highest-leverage unknown in the project.
2. Will **Paystack** take this kind of business at all, and what evidence do they want?
3. Is a **staged launch** possible — one State, a capped prize value, invitation only — while a full licence is pursued?
4. What is the **personal legal exposure for the directors** of operating without a licence? The penalties are reported to be criminal, and the founder is currently the sole director.
5. **Who photographs the prizes**, and what does that cost every time?

---

## 11. Glossary

| Term | What it means here |
|---|---|
| **ADR** | Architecture Decision Record — the project's numbered log of settled technical decisions, so anyone can check the original reasoning |
| **BVN** | Bank Verification Number — the unique number every Nigerian bank customer has. Used to confirm identity, and to make sure somebody barred from playing cannot simply return under a new email |
| **CAC** | Corporate Affairs Commission — Nigeria's companies register |
| **Database** | Where all the records live: accounts, entries, payments, winners |
| **DNS** | The system that turns a web address into the computer it points at |
| **DPO** | Data Protection Officer — a named person legally accountable for how we handle customers' personal data |
| **KYC** | "Know Your Customer" — the identity and age checks required before someone can play |
| **NDPC** | Nigeria Data Protection Commission — the regulator we must register with |
| **OTP** | One-time passcode — the short number texted to a customer to log them in |
| **Paystack** | Nigeria's leading payment processor; how customers' card payments reach us |
| **Self-exclusion** | A register of people who have asked to be permanently barred from playing. A gambling-harm protection, and legally significant |
| **Sentry** | A service that reports when the software crashes for a real customer |

---

*Figures marked unconfirmed come from the team's own desk research and have not been checked by a lawyer. Confirm before relying on any of them.*
