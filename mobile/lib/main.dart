import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_fonts/google_fonts.dart';

import 'design/atlas_theme.dart';
import 'design/tokens/colours.dart';
import 'design/tokens/spacing.dart';
import 'design/tokens/typography.dart';
import 'features/home/home_screen.dart';
import 'features/identity/identity_api.dart';
import 'features/identity/sign_in_screen.dart';
import 'services/demo_backend.dart';
import 'services/session_storage.dart';

void main() {
  // The faces are bundled under assets/google_fonts/, so never reach for the
  // network: a cold launch on a slow connection would otherwise paint in a
  // fallback face until the download landed. Also makes the app render
  // correctly offline, and lets widget tests capture real typography.
  GoogleFonts.config.allowRuntimeFetching = false;
  runApp(const ProviderScope(child: AtlasApp()));
}

class AtlasApp extends StatelessWidget {
  const AtlasApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Atlas',
      debugShowCheckedModeBanner: false,
      theme: atlasTheme(),
      // A corner ribbon on every screen of a demo build. Not decoration:
      // the demo answers from canned data held inside the APK, and anyone
      // who is shown it — or shown a screenshot of it — has to be able to
      // tell that apart from the real product without being told. Costs
      // no layout and cannot be dismissed.
      builder: (context, child) {
        if (!kDemoMode || child == null) {
          return child ?? const SizedBox.shrink();
        }
        return Banner(
          message: 'DEMO',
          location: BannerLocation.topEnd,
          color: AtlasColors.brandPrimary,
          child: child,
        );
      },
      home: const _SplashRouter(),
    );
  }
}

/// Boot check: if a session token is present and /sessions/current returns
/// 200, land in Home; otherwise land in Sign in.
class _SplashRouter extends ConsumerStatefulWidget {
  const _SplashRouter();

  @override
  ConsumerState<_SplashRouter> createState() => _SplashRouterState();
}

class _SplashRouterState extends ConsumerState<_SplashRouter> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _resolve());
  }

  Future<void> _resolve() async {
    final storage = ref.read(sessionStorageProvider);
    final token = await storage.readToken();
    if (!mounted) return;

    // FINDING-001: this was RegisterScreen. A user whose 8-hour session
    // had lapsed was shown "Create an account", typed the email they had
    // already registered, and got a 409 — with no way through. Returning
    // users belong on sign-in; first-timers reach register from there.
    Widget destination = const SignInScreen();

    if (token != null) {
      try {
        final api = ref.read(identityApiProvider);
        final current = await api.currentSession();
        if (current != null) {
          destination = const HomeScreen();
        } else {
          await storage.clear();
        }
      } catch (_) {
        // Offline / server down / any error — fail forward into sign-in.
      }
    }

    if (!mounted) return;
    await Navigator.of(context).pushReplacement<void, void>(
      MaterialPageRoute<void>(builder: (_) => destination),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: Padding(
            padding: const EdgeInsets.all(AtlasSpace.s800),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Text(
                  'Atlas',
                  style: AtlasType.displaySection.copyWith(
                    color: AtlasColors.brandPrimary,
                  ),
                ),
                const SizedBox(height: AtlasSpace.s400),
                const CircularProgressIndicator(
                  color: AtlasColors.brandPrimary,
                  strokeWidth: 2,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
