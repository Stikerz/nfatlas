import 'package:integration_test/integration_test_driver.dart';

/// Driver for `integration_test/*`.
///
/// Deliberately bare. This Flutter (3.47.1) exposes no `onScreenshot` hook
/// on `integrationDriver`, so screenshots are captured host-side with
/// `xcrun simctl io … recordVideo` while the drive runs, rather than from
/// inside the test. See `_bmad-output/demo/README.md`.
Future<void> main() => integrationDriver();
