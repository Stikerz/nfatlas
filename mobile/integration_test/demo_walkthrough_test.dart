import 'package:atlas_mobile/main.dart' as app;
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';

/// Drives the **demo build** end to end on a simulator, the way the
/// stakeholder holding the APK will: land on sign-in, sign in with the
/// published demo account, browse the draws, look at the tickets, and hit
/// the deliberate dead end at payment.
///
/// Screenshots are not taken from inside the test: Flutter 3.47.1's
/// `integrationDriver` has no `onScreenshot` hook, so the run is recorded
/// host-side with `xcrun simctl io … recordVideo` and frames are pulled
/// out of the video afterwards. The `beat()` pauses are sized for that.
///
/// Run it the same way the APK is built, or it will fail at the first
/// screen because the real backend is not there:
///
///     flutter drive \
///       --driver=test_driver/integration_test.dart \
///       --target=integration_test/demo_walkthrough_test.dart \
///       --dart-define=ATLAS_DEMO_MODE=true \
///       -d <simulator-id>
///
/// Replaces `walkthrough_test.dart`, which could no longer run: it
/// expected prize photography (reverted with migration 0014) and a
/// `main.dart` hand-edited to open on `HomeScreen`. Needing the app
/// modified before it could be driven is what let the missing sign-in
/// screen go unnoticed for so long — so this one starts where a user
/// starts, at `main()`, with nothing edited.
void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  // Paced for a screen recording as well as for assertions. The demo
  // adapter adds a deliberate 350ms to every response, so these also
  // cover the real loading states rather than skipping past them.
  Future<void> beat(WidgetTester tester, [int ms = 1200]) async {
    await tester.pumpAndSettle();
    await tester.runAsync(
      () => Future<void>.delayed(Duration(milliseconds: ms)),
    );
    await tester.pumpAndSettle();
  }

  testWidgets('sign in, browse the draws, reach the payment dead end',
      (tester) async {
    app.main();
    await beat(tester, 2500);

    // 1. Sign-in is where an unauthenticated launch lands (FINDING-001).
    expect(find.text('Welcome back'), findsOneWidget);
    expect(
      find.text('Demo build'),
      findsOneWidget,
      reason: 'the demo note must be on screen — a viewer has to be able to '
          'tell canned data from the real product without being told',
    );

    await tester.tap(find.text('Sign in'));
    await beat(tester, 2000);

    // 2. Home — featured draw plus the wallet chip.
    expect(find.text('Atlas'), findsWidgets);
    expect(find.textContaining('₦'), findsWidgets);

    // 3. Draws — the carousel, which is the thing worth demonstrating.
    await tester.tap(find.text('DRAWS'));
    await beat(tester, 1600);
    expect(
      find.text('Closing soonest first'),
      findsOneWidget,
      reason: 'more than one concurrent draw must be on offer',
    );

    await tester.drag(find.byType(PageView), const Offset(-380, 0));
    await beat(tester);

    // Page indicator, not a swipe — the accessibility route in wireframe 16.
    await tester.tap(find.bySemanticsLabel(RegExp('Go to draw 1 of')));
    await beat(tester);

    // 4. Tickets the demo account already holds.
    await tester.tap(find.text('TICKETS'));
    await beat(tester, 1600);
    expect(find.textContaining('Ticket #'), findsWidgets);

    // 5. The deliberate dead end. Atlas has no Paystack account, so the
    // demo refuses the purchase in plain words instead of faking one.
    await tester.tap(find.text('DRAWS'));
    await beat(tester, 1200);
    await tester.tap(find.text('TAP TO ENTER →').first);
    await beat(tester, 1600);
    expect(find.text('Enter this draw'), findsOneWidget);

    await tester.tap(find.textContaining('Pay '));
    await beat(tester, 2000);
    expect(
      find.textContaining('Payments are turned off'),
      findsOneWidget,
      reason: 'the demo must say why it cannot take a payment, not fail '
          'silently and not pretend the payment succeeded',
    );
  });
}
