import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';

/// Compile-time switch for the stakeholder demo build.
///
/// `bool.fromEnvironment` is a **const** read of a `--dart-define`, not a
/// runtime lookup. In a build without `--dart-define=ATLAS_DEMO_MODE=true`
/// this is `false` at compile time, every `if (kDemoMode)` below becomes
/// dead code, and the tree-shaker drops this file's canned data from the
/// binary. That property is the whole safety argument for shipping a fake
/// backend inside the real app, so it must not be weakened into a runtime
/// flag, an env var read, or anything settable after the build.
///
/// Guarded by `mobile/test/demo_mode_test.dart`, which fails if a normal
/// build ever reports demo mode as on.
const bool kDemoMode = bool.fromEnvironment('ATLAS_DEMO_MODE');

/// The one account that exists in a demo build. Printed on the sign-in
/// screen in demo mode, so whoever holds the APK does not need to be told
/// them separately.
///
/// Not a secret and not a credential in any meaningful sense: it unlocks
/// canned data held inside the installed binary, there is no server, and
/// the same strings are compiled into every copy of the APK. Nothing here
/// authenticates against anything real.
const demoEmail = 'bee@atlas.demo';
const demoPassword = 'AtlasDemo2026';

/// A dio [HttpClientAdapter] that answers the app's HTTP calls from canned
/// data instead of reaching the network.
///
/// **Why the seam is here and not higher up.** The obvious alternative was
/// to override `drawsApiProvider`, `identityApiProvider` and friends with
/// fakes. That is less code, but it skips the JSON parsing, the two
/// interceptors, the status-code handling and the error-shape handling —
/// so what the stakeholder sees would be a different app from the one we
/// ship. Faking the wire instead means every line of app code above the
/// socket runs exactly as it does against a real backend. If a response
/// shape here is wrong, the demo breaks in the same way production would.
///
/// What it deliberately does NOT fake:
///
///  - **Payment.** `POST /tickets/purchase` returns 503 with an
///    explanation. Atlas has no Paystack account and may not be able to
///    get one (`bee.md` §3.1), so a demo that completed a purchase would
///    assert the one thing least established about the business.
///  - **Registration and password reset.** Both return 503. Each needs a
///    one-time code delivered by email or SMS, and neither channel is
///    built — transactional messaging is still a local development stub.
///  - **Account closure.** Returns 503, so nobody bricks the demo
///    account with a one-way door that has no undo.
class DemoBackendAdapter implements HttpClientAdapter {
  DemoBackendAdapter() : _now = DateTime.now().toUtc();

  final DateTime _now;

  /// Set by a successful login, cleared by logout. Lets `/sessions/current`
  /// answer honestly, so the splash router's "do I have a live session"
  /// check behaves as it does in production.
  bool _signedIn = false;

  static const _token = 'demo-access-token';
  static const _userId = '01919abc-0d6a-7000-8000-0000000000be';

  // Ordered close-soonest-first, matching draw_service.list_active, because
  // the carousel surfaces that order to the user as "Closing soonest first".
  static const _drawIds = [
    '01919abc-0d6a-7000-8000-00000000d001',
    '01919abc-0d6a-7000-8000-00000000d002',
    '01919abc-0d6a-7000-8000-00000000d003',
  ];

  static const _commitments = [
    'a3f1c89b2e4d7a6f05b8c1d3e9f2a4b6c8d0e2f4a6b8c0d2e4f6a8b0c2d4e6f8',
    'b4e2d90c3f5e8b7a16c9d2e4f0a3b5c7d9e1f3a5b7c9d1e3f5a7b9c1d3e5f7a9',
    'c5f3ea1d406f9c8b27d0e3f5a1b4c6d8e0f2a4b6c8d0e2f4a6b8c0d2e4f6a8b0',
  ];

  List<Map<String, dynamic>> get _draws => [
        _draw(
          0,
          prize: 'Toyota Corolla 2024, delivered to your door',
          priceMinor: 500000,
          closesIn: const Duration(days: 2, hours: 6),
        ),
        _draw(
          1,
          prize: 'Two million naira, paid straight to your bank',
          priceMinor: 250000,
          closesIn: const Duration(days: 5, hours: 3),
        ),
        _draw(
          2,
          prize: 'iPhone 17 Pro Max, 512GB',
          priceMinor: 100000,
          closesIn: const Duration(days: 9, hours: 11),
        ),
      ];

  Map<String, dynamic> _draw(
    int i, {
    required String prize,
    required int priceMinor,
    required Duration closesIn,
  }) {
    final close = _now.add(closesIn);
    return {
      'id': _drawIds[i],
      'prize_copy': prize,
      'ticket_price_minor': priceMinor,
      'currency': 'NGN',
      'close_time': close.toIso8601String(),
      'draw_time': close.add(const Duration(hours: 1)).toIso8601String(),
      'state': 'sales_open',
      'commitment': _commitments[i],
      // entries_cap was removed on 2026-11-23 — you may buy as many
      // entries as you like — so the demo carries no cap either.
      'entries_cap': null,
    };
  }

  List<Map<String, dynamic>> get _tickets => [
        {
          'id': '01919abc-0d6a-7000-8000-00000000t001',
          'draw_id': _drawIds[0],
          'ticket_number': 1042,
          'entry_source': 'paid',
          'issued_at': _now.subtract(const Duration(days: 1)).toIso8601String(),
        },
        {
          'id': '01919abc-0d6a-7000-8000-00000000t002',
          'draw_id': _drawIds[0],
          'ticket_number': 1043,
          'entry_source': 'paid',
          'issued_at': _now.subtract(const Duration(days: 1)).toIso8601String(),
        },
        {
          'id': '01919abc-0d6a-7000-8000-00000000t003',
          'draw_id': _drawIds[2],
          'ticket_number': 311,
          'entry_source': 'paid',
          'issued_at': _now.subtract(const Duration(hours: 5)).toIso8601String(),
        },
      ];

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    // A short pause so loading states, spinners and disabled buttons are
    // actually visible. An instant response would hide the parts of the UI
    // that exist to cover latency, which is half of what a demo is for.
    await Future<void>.delayed(const Duration(milliseconds: 350));

    final method = options.method.toUpperCase();
    final path = options.uri.path;
    final body = _decodeBody(options.data);

    // ---- identity ----------------------------------------------------
    if (method == 'POST' && path == '/api/v1/sessions') {
      final email = (body['email'] as String? ?? '').trim().toLowerCase();
      final password = body['password'] as String? ?? '';
      if (email != demoEmail || password != demoPassword) {
        return _json(401, {
          'detail': {
            'code': 'invalid_credentials',
            'message': 'Email or password is incorrect. This demo build '
                'accepts only the account shown on the sign-in screen.',
          },
        });
      }
      _signedIn = true;
      return _json(201, {
        'access_token': _token,
        'session_id': '01919abc-0d6a-7000-8000-00000000s001',
        'user_id': _userId,
        'expires_at': _now.add(const Duration(hours: 8)).toIso8601String(),
      });
    }

    if (method == 'GET' && path == '/api/v1/sessions/current') {
      if (!_signedIn) {
        return _json(401, {
          'detail': {'code': 'unauthenticated', 'message': 'No session.'},
        });
      }
      return _json(200, {
        'session_id': '01919abc-0d6a-7000-8000-00000000s001',
        'user_id': _userId,
        'expires_at': _now.add(const Duration(hours: 8)).toIso8601String(),
      });
    }

    if (method == 'POST' && path == '/api/v1/sessions/current/logout') {
      _signedIn = false;
      return _json(204, null);
    }

    if (method == 'POST' && path == '/api/v1/users') {
      return _blocked(
        'Creating an account is turned off in this demo build — it needs a '
        'code sent by email or text, and neither is connected yet. Sign in '
        'with the demo account instead.',
      );
    }

    if (method == 'POST' &&
        (path == '/api/v1/password-resets' ||
            path == '/api/v1/password-resets/confirm')) {
      return _blocked(
        'Resetting a password is turned off in this demo build — it needs '
        'a code sent by text, and text messages are not connected yet. '
        'The demo account password is on the sign-in screen.',
      );
    }

    if (method == 'POST' && path == '/api/v1/otps') {
      return _json(201, {'status': 'issued'});
    }

    if (method == 'POST' && path == '/api/v1/users/me/self-exclude') {
      return _blocked(
        'Closing an account is turned off in this demo build. In the real '
        'app this is permanent and cannot be undone, so it is not something '
        'to try out by accident.',
      );
    }

    // ---- draws, tickets, wallet, winners -----------------------------
    if (method == 'GET' && path == '/api/v1/draws') {
      return _json(200, {'items': _draws});
    }

    if (method == 'GET' && _drawDetail(path) != null) {
      final id = _drawDetail(path)!;
      final match = _draws.where((d) => d['id'] == id).toList();
      if (match.isEmpty) {
        return _json(404, {
          'detail': {'code': 'not_found', 'message': 'No such draw.'},
        });
      }
      return _json(200, match.first);
    }

    if (method == 'GET' && _winnersPath(path)) {
      // Every demo draw is still open, so nobody has won one yet. The
      // claim screen showing "no wins" is the correct state, not a gap.
      return _json(200, {'items': <Map<String, dynamic>>[]});
    }

    if (method == 'GET' && path == '/api/v1/tickets/me') {
      return _json(200, {'items': _tickets});
    }

    if (method == 'POST' && path == '/api/v1/tickets/purchase') {
      return _blocked(
        'Payments are turned off in this demo build. Nothing is charged and '
        'no checkout opens. Taking real card payments needs a Paystack '
        'account, which Atlas does not have yet.',
      );
    }

    if (method == 'GET' && path == '/api/v1/users/me/wallet') {
      return _json(200, {
        // Sample figure, not a real balance. A wallet balance in Atlas
        // comes from winnings or refunds; this one exists so the balance
        // chip has something to render.
        'balance_minor': 250000,
        'currency': 'NGN',
        'updated_at': _now.toIso8601String(),
      });
    }

    return _json(404, {
      'detail': {
        'code': 'demo_route_missing',
        'message': 'This screen is not part of the demo build ($method $path).',
      },
    });
  }

  String? _drawDetail(String path) {
    final m = RegExp(r'^/api/v1/draws/([^/]+)$').firstMatch(path);
    return m?.group(1);
  }

  bool _winnersPath(String path) =>
      RegExp(r'^/api/v1/draws/[^/]+/winners$').hasMatch(path);

  /// 503 rather than a 4xx on purpose: dio's `validateStatus` lets
  /// anything under 500 through to the parsing code, which would then
  /// fail on a body that has no fields. 500+ raises a `DioException` that
  /// the screens already catch and render via `detail.message`.
  ResponseBody _blocked(String message) => _json(503, {
        'detail': {'code': 'demo_mode', 'message': message},
      });

  ResponseBody _json(int status, Object? body) {
    return ResponseBody.fromString(
      body == null ? '' : jsonEncode(body),
      status,
      headers: {
        Headers.contentTypeHeader: [Headers.jsonContentType],
      },
    );
  }

  Map<String, dynamic> _decodeBody(Object? data) {
    if (data is Map<String, dynamic>) return data;
    if (data is String && data.isNotEmpty) {
      final decoded = jsonDecode(data);
      if (decoded is Map<String, dynamic>) return decoded;
    }
    return <String, dynamic>{};
  }

  @override
  void close({bool force = false}) {}
}
