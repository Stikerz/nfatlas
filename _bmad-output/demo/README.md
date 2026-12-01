# Demo capture artefacts

Screens from the **demo build** of the Atlas mobile app, captured on an
iPhone 17 Pro simulator on 2026-12-01 while
`mobile/integration_test/demo_walkthrough_test.dart` drove it.

Not hand-posed. The test signs in, browses, taps and asserts; these are
frames from that run. If a screen here is wrong, the test fails.

| File | Screen |
|---|---|
| `01-sign-in.png` | Sign in — demo note, credentials pre-filled, DEMO ribbon |
| `02-draws-carousel.png` | Draws — three concurrent draws, closing soonest first |
| `03-tickets.png` | Tickets the demo account already holds |
| `04-payment-disabled.png` | The deliberate dead end at payment |

`atlas-demo-walkthrough.mp4` is the full screen recording of the same run.
It is **not committed** (`.gitignore`) — 7.6MB, and it regenerates.

## Regenerating

```
cd mobile
flutter drive --driver=test_driver/integration_test.dart \
  --target=integration_test/demo_walkthrough_test.dart \
  --dart-define=ATLAS_DEMO_MODE=true -d <simulator-id>
```

The `--dart-define` is not optional. Without it the app tries to reach a
real backend and the run dies on the first screen.

Screenshots are captured host-side, with `xcrun simctl io … screenshot` on
a one-second loop and `… recordVideo` for the film, because Flutter
3.47.1's `integrationDriver` exposes no `onScreenshot` hook. The `beat()`
pauses in the test are sized for that, and for being watchable.

Installing and reading the build: [`docs/DEMO-BUILD.md`](../../docs/DEMO-BUILD.md).
