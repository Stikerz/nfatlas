import 'package:atlas_mobile/design/atlas_theme.dart';
import 'package:atlas_mobile/features/identity/identity_api.dart';
import 'package:atlas_mobile/features/identity/identity_controller.dart';
import 'package:atlas_mobile/features/identity/register_screen.dart';
import 'package:atlas_mobile/features/identity/forgot_password_screen.dart';
import 'package:atlas_mobile/features/identity/sign_in_screen.dart';
import 'package:atlas_mobile/services/session_storage.dart';
import 'package:dio/dio.dart';
import 'package:flutter/services.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

/// Sign in — Screen 1.0, closing FINDING-001.
///
/// The defect these guard against: `identityApi.login` was reachable only
/// as the last step of registration, so a user whose 8-hour session lapsed
/// could never return to their account. The W3 gate missed it because it
/// asserted `session.created` appeared in the audit chain — which
/// registration satisfies — rather than asking whether a human could reach
/// the journey. These tests assert the JOURNEY.
class _FakeIdentityApi extends IdentityApi {
  _FakeIdentityApi({this.fail = false}) : super(Dio());

  final bool fail;
  String? seenEmail;
  String? seenPassword;

  @override
  Future<LoginResult> login({
    required String email,
    required String password,
  }) async {
    seenEmail = email;
    seenPassword = password;
    if (fail) {
      throw IdentityApiError(
        statusCode: 401,
        body: const {
          'detail': {
            'code': 'invalid_credentials',
            'message': 'Email or password is incorrect.',
          },
        },
      );
    }
    return LoginResult(
      accessToken: 'token-abc',
      sessionId: 'session-1',
      userId: 'user-1',
      expiresAt: DateTime.utc(2026, 12, 1),
    );
  }
}

Widget _host(IdentityApi api, {Widget? home}) {
  return ProviderScope(
    overrides: [
      identityControllerProvider.overrideWith(
        (ref) => IdentityController(api, SessionStorage()),
      ),
    ],
    child: MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: atlasTheme(),
      home: home ?? const SignInScreen(),
    ),
  );
}

void main() {
  // flutter_secure_storage has no platform channel under flutter_test, so
  // `_storage.writeToken` throws on the success path. Serve it from memory.
  setUp(() {
    final store = <String, String>{};
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(
      const MethodChannel('plugins.it_nomads.com/flutter_secure_storage'),
      (call) async {
        switch (call.method) {
          case 'write':
            store[call.arguments['key'] as String] =
                call.arguments['value'] as String;
            return null;
          case 'read':
            return store[call.arguments['key'] as String];
          case 'deleteAll':
            store.clear();
            return null;
          default:
            return null;
        }
      },
    );
  });

  testWidgets('the button stays disabled until both fields are usable',
      (tester) async {
    final api = _FakeIdentityApi();
    await tester.pumpWidget(_host(api));
    await tester.pumpAndSettle();

    Future<bool> enabled() async {
      final b = tester.widget<InkWell>(
        find
            .ancestor(of: find.text('Sign in'), matching: find.byType(InkWell))
            .first,
      );
      return b.onTap != null;
    }

    expect(await enabled(), isFalse, reason: 'empty form');

    await tester.enterText(find.byType(EditableText).at(0), 'not-an-email');
    await tester.enterText(find.byType(EditableText).at(1), 'hunter2');
    await tester.pumpAndSettle();
    expect(await enabled(), isFalse, reason: 'malformed email');

    await tester.enterText(find.byType(EditableText).at(0), 'kemi@example.com');
    await tester.pumpAndSettle();
    expect(await enabled(), isTrue);
  });

  testWidgets('signing in reaches the account', (tester) async {
    final api = _FakeIdentityApi();
    await tester.pumpWidget(_host(api));
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(EditableText).at(0), 'kemi@example.com');
    await tester.enterText(
      find.byType(EditableText).at(1),
      'correct horse battery staple',
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Sign in'));
    await tester.pumpAndSettle();

    expect(api.seenEmail, 'kemi@example.com');
    expect(api.seenPassword, 'correct horse battery staple');
    // Left the sign-in screen rather than silently doing nothing.
    expect(find.byType(SignInScreen), findsNothing);
  });

  testWidgets('bad credentials surface the server message and stay put',
      (tester) async {
    await tester.pumpWidget(_host(_FakeIdentityApi(fail: true)));
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(EditableText).at(0), 'kemi@example.com');
    await tester.enterText(find.byType(EditableText).at(1), 'wrong');
    await tester.pumpAndSettle();
    await tester.tap(find.text('Sign in'));
    await tester.pumpAndSettle();

    expect(find.textContaining('incorrect'), findsOneWidget);
    expect(find.byType(SignInScreen), findsOneWidget);
  });

  testWidgets('a returning user is NOT dead-ended on register', (tester) async {
    // The FINDING-001 scenario. Registration's "Already have an account?
    // Sign in" had no tap handler, so a user whose session lapsed landed on
    // Create an account with no way out. This asserts the route exists.
    await tester.pumpWidget(
      _host(_FakeIdentityApi(), home: const RegisterScreen()),
    );
    await tester.pumpAndSettle();

    final link = find
        .ancestor(
          of: find.textContaining('Already have an account'),
          matching: find.byType(GestureDetector),
        )
        .first;
    // The link sits below the fold on the default test viewport; a user on
    // a real device scrolls to it, so the test does too.
    await tester.ensureVisible(link);
    await tester.pumpAndSettle();
    await tester.tap(link);
    await tester.pumpAndSettle();

    expect(find.byType(SignInScreen), findsOneWidget);
  });

  testWidgets('the password reset it offers actually goes somewhere',
      (tester) async {
    // Inverted 2026-12-08, when reset shipped (FINDING-001 §5.2). This
    // test previously asserted the ABSENCE of a "Forgot password?" link,
    // because offering one that went nowhere would have repeated the
    // class of defect this screen was built to fix. Both halves still
    // matter, so both are asserted: the link exists, AND it lands on a
    // real screen rather than a dead end.
    await tester.pumpWidget(_host(_FakeIdentityApi()));
    await tester.pumpAndSettle();

    expect(
      find.textContaining('cannot reset it'),
      findsNothing,
      reason: 'the apology for a missing feature must go when it arrives',
    );

    final link = find.text('Forgotten your password?');
    expect(link, findsOneWidget);

    await tester.ensureVisible(link);
    await tester.pumpAndSettle();
    await tester.tap(link);
    await tester.pumpAndSettle();

    expect(find.byType(ForgotPasswordScreen), findsOneWidget);
    expect(find.text('Reset your password'), findsOneWidget);
  });

  testWidgets('carries the typed email into the reset flow', (tester) async {
    // A user who typed their address, failed to sign in, and then asked
    // for a reset should not type it a second time.
    await tester.pumpWidget(_host(_FakeIdentityApi()));
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField).first, 'ngozi@example.com');
    await tester.pumpAndSettle();

    final link = find.text('Forgotten your password?');
    await tester.ensureVisible(link);
    await tester.pumpAndSettle();
    await tester.tap(link);
    await tester.pumpAndSettle();

    expect(find.text('ngozi@example.com'), findsOneWidget);
  });
}
