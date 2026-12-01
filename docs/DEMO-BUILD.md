# The Atlas demo app — installing it and what you are looking at

**For:** Bee, and anyone else who needs Atlas on their phone before there is a server to connect it to.
**Written:** 2026-12-01
**Companion to:** [`bee.md`](../bee.md)

No technical background assumed.

---

## What this is

A real build of the Atlas Android app with **sample data baked inside it**. You install one file, open it, and the app works — browsing draws, looking at tickets, signing in and out.

There is **no server behind it**. The draws, the tickets and the wallet balance all live inside the app on your phone. That is deliberate, and it is the only way you can have Atlas on your phone today: Atlas has no live environment yet, and standing one up means choosing and paying a hosting company, which [`bee.md` §2](../bee.md) says should wait until the lawyers have reported.

Every screen carries a **"DEMO" ribbon in the top-right corner**. It cannot be dismissed. If you screenshot the app and send it to someone, the ribbon goes with it — which is the point.

---

## Installing it on Android

You need the file `app-release.apk`, which somebody on the team will send you.

Android does not let apps install from outside the Play Store by default, so there is one permission to grant. This is normal and the phone will walk you through it.

1. Save the `.apk` file to your phone — email it to yourself, put it in Google Drive, or copy it over by cable.
2. Open your **Files** app and tap the `.apk`.
3. Android will say something like *"For your security, your phone is not allowed to install unknown apps from this source."* Tap **Settings**, turn on **Allow from this source**, then press back.
4. Tap **Install**, then **Open**.
5. Android may warn that the app was not scanned or is from an unknown developer. That is because it is not signed with a Play Store identity — Atlas does not have a Play Store account yet, and cannot get one until the licence question is settled ([`bee.md` §3.3](../bee.md)). Choose **Install anyway**.

To remove it later: long-press the Atlas icon → **Uninstall**. Nothing is left behind, and nothing it did touched any real system.

### On iPhone

Not yet. Apple does not allow installing an app from a file the way Android does — it has to go through TestFlight, which needs a paid Apple Developer account in the company's name. That account is on Bee's list but is licence-gated, so iPhone will have to wait.

---

## Signing in

The credentials are **already filled in on the sign-in screen**, and printed there too, so there is nothing to remember:

```
bee@atlas.demo  /  AtlasDemo2026
```

Just press **Sign in**.

These are not really credentials. They unlock sample data held inside the app you are holding. There is no account, no server, and the same two words are inside every copy of the file.

---

## What you can do

| | |
|---|---|
| **Sign in and out** | The real screen, with the real 8-hour session behaviour |
| **Browse three draws** | Swipe sideways through them, or tap the dots. They are ordered with the one closing soonest first |
| **See a draw in detail** | Tap any draw to open the entry screen, with price and terms |
| **Look at your tickets** | The demo account already holds three |
| **See the wallet balance** | The chip at the top right |
| **Look at the account screen** | Including where account closure lives |

## What is deliberately switched off

These are not broken. Each one tells you why when you tap it.

| | Why |
|---|---|
| **Paying for an entry** | Atlas has no Paystack account and may not be able to get one ([`bee.md` §3.1](../bee.md)). A demo that completed a purchase would be asserting the least settled thing about the business |
| **Creating an account** | Needs a code sent by email or text. Neither is connected yet |
| **Closing your account** | In the real app this is permanent and cannot be undone. Not something to discover by accident |

---

## What the demo does **not** tell you

Worth being clear, because a working app on a phone is persuasive out of proportion to what it proves:

- **It does not prove the backend works.** The backend is real, is tested, and is not in this build. The app is talking to itself.
- **It does not prove anything about speed** on a Nigerian connection. Nothing is travelling over a network.
- **It does not prove the app can be published.** Both app stores need a gaming licence first.
- **The prizes are invented.** A Corolla, two million naira and an iPhone, chosen to look plausible. No prize has been bought, and nobody has been made responsible for photographing prizes.
- **The wallet balance is a sample figure**, not money.

---

## For whoever builds it

```
make demo-apk
```

Or directly:

```
cd mobile
flutter build apk --release --dart-define=ATLAS_DEMO_MODE=true
```

The APK lands at `mobile/build/app/outputs/flutter-apk/app-release.apk` (~54MB).

**The flag is compile-time, not runtime.** `kDemoMode` in `mobile/lib/services/demo_backend.dart` is a `bool.fromEnvironment` const, so a build without the `--dart-define` has the fake backend and all its data removed by the tree-shaker rather than merely disabled. Verified by extracting `libapp.so` from both APKs and grepping: the demo strings appear in the demo build and are absent from a normal one. `mobile/test/demo_mode_test.dart` fails if the default is ever flipped or the flag becomes a runtime lookup.

The release build is signed with Flutter's debug key, which is why Android warns about the source. Fine for sideloading; a Play Store upload needs a real signing key, and that is licence-gated anyway.

To re-record the walkthrough in `_bmad-output/demo/`:

```
cd mobile
flutter drive --driver=test_driver/integration_test.dart \
  --target=integration_test/demo_walkthrough_test.dart \
  --dart-define=ATLAS_DEMO_MODE=true -d <simulator-id>
```
