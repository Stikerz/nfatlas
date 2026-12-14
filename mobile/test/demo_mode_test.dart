import 'package:atlas_mobile/features/draws/draws_api.dart';
import 'package:atlas_mobile/features/identity/identity_api.dart';
import 'package:atlas_mobile/features/tickets/tickets_api.dart';
import 'package:atlas_mobile/features/wallet/wallet_api.dart';
import 'package:atlas_mobile/services/demo_backend.dart';
import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';

/// The demo build ships a fake backend inside the real app. Two things
/// have to hold for that to be safe, and both are asserted here:
///
///  1. A build that does not ask for demo mode never gets it.
///  2. The fake answers in the shapes the real API classes parse — so the
///     demo exercises the production code path rather than a parallel one.
Dio _demoDio() {
  final dio = Dio(
    BaseOptions(
      baseUrl: 'http://demo.invalid',
      contentType: 'application/json',
      responseType: ResponseType.json,
      validateStatus: (code) => code != null && code >= 200 && code < 500,
    ),
  );
  dio.httpClientAdapter = DemoBackendAdapter();
  return dio;
}

void main() {
  // The guard that matters most. `kDemoMode` is a compile-time const read
  // of --dart-define, and `flutter test` passes no such define, so a
  // normal build must report demo mode off. If someone ever changes the
  // default or converts it to a runtime lookup, this fails.
  test('demo mode is off unless the build explicitly asks for it', () {
    expect(kDemoMode, isFalse);
  });

  group('DemoBackendAdapter — identity', () {
    test('the published demo credentials sign in', () async {
      final result = await IdentityApi(_demoDio())
          .login(email: demoEmail, password: demoPassword);

      expect(result.accessToken, isNotEmpty);
      expect(result.expiresAt.isAfter(DateTime.now().toUtc()), isTrue);
    });

    test('any other password is rejected, as a real backend would', () async {
      await expectLater(
        IdentityApi(_demoDio()).login(email: demoEmail, password: 'wrong'),
        throwsA(
          isA<IdentityApiError>()
              .having((e) => e.statusCode, 'statusCode', 401)
              .having((e) => e.code, 'code', 'invalid_credentials'),
        ),
      );
    });

    test('no session exists until a successful login', () async {
      final dio = _demoDio();
      final api = IdentityApi(dio);

      expect(await api.currentSession(), isNull);

      await api.login(email: demoEmail, password: demoPassword);
      expect(await api.currentSession(), isNotNull);

      await api.logout();
      expect(await api.currentSession(), isNull);
    });
  });

  group('DemoBackendAdapter — browsing', () {
    test('serves several concurrent draws, closing soonest first', () async {
      final draws = await DrawsApi(_demoDio()).listActive();

      // More than one, or the carousel the demo exists to show has
      // nothing to swipe between.
      expect(draws.length, greaterThan(1));
      for (var i = 1; i < draws.length; i++) {
        expect(
          draws[i].closeTime.isAfter(draws[i - 1].closeTime),
          isTrue,
          reason: 'draws must arrive ordered by close_time ascending, '
              'because the carousel labels them "Closing soonest first"',
        );
      }
      expect(draws.every((d) => d.state == 'sales_open'), isTrue);
      expect(draws.every((d) => d.commitment.length >= 24), isTrue);
    });

    test('a draw can be fetched by id', () async {
      final api = DrawsApi(_demoDio());
      final first = (await api.listActive()).first;

      expect((await api.get(first.id)).prizeCopy, first.prizeCopy);
    });

    test('tickets and wallet parse', () async {
      final tickets = await TicketsApi(_demoDio()).listMine();
      expect(tickets, isNotEmpty);

      final balance = await WalletApi(_demoDio()).balance();
      expect(balance.currency, 'NGN');
      expect(balance.formatted, startsWith('₦'));
    });
  });

  group('DemoBackendAdapter — what it refuses to fake', () {
    test('buying an entry is refused with a readable reason', () async {
      await expectLater(
        TicketsApi(_demoDio()).purchase(drawId: 'any'),
        throwsA(
          isA<DioException>().having(
            (e) => (e.response?.data as Map)['detail']['message'] as String,
            'message',
            contains('Payments are turned off'),
          ),
        ),
      );
    });

    test('registering is refused with a readable reason', () async {
      await expectLater(
        IdentityApi(_demoDio()).register(
          email: 'someone@example.com',
          phoneE164: '+2348012345678',
          dateOfBirth: DateTime(1990, 1, 1),
          termsAccepted: true,
        ),
        throwsA(
          isA<DioException>().having(
            (e) => (e.response?.data as Map)['detail']['message'] as String,
            'message',
            contains('Creating an account is turned off'),
          ),
        ),
      );
    });

    test('resetting a password is refused with a readable reason', () async {
      // The sign-in screen now offers "Forgotten your password?" to every
      // build, demo included. It must land somewhere that explains
      // itself rather than on the generic "not part of the demo" 404.
      await expectLater(
        IdentityApi(_demoDio()).requestPasswordReset(email: demoEmail),
        throwsA(
          isA<DioException>().having(
            (e) => (e.response?.data as Map)['detail']['message'] as String,
            'message',
            contains('Resetting a password is turned off'),
          ),
        ),
      );
    });

    test('closing the account is refused — a one-way door with no undo',
        () async {
      await expectLater(
        IdentityApi(_demoDio()).selfExclude(otpCode: '000000'),
        throwsA(
          isA<DioException>().having(
            (e) => (e.response?.data as Map)['detail']['message'] as String,
            'message',
            contains('Closing an account is turned off'),
          ),
        ),
      );
    });
  });
}
