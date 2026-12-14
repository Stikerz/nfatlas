import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../design/components/banner.dart';
import '../../design/components/button.dart';
import '../../design/components/input.dart';
import '../../design/tokens/colours.dart';
import '../../design/tokens/spacing.dart';
import '../../design/tokens/typography.dart';
import '../../services/demo_backend.dart';
import '../home/home_screen.dart';
import 'forgot_password_screen.dart';
import 'identity_controller.dart';
import 'register_screen.dart';

/// Screen 1.0 — Sign in.
///
/// New screen, 2026-11-30, closing FINDING-001. `wireframes/01-register-otp-login.md`
/// has "login" in its filename and references a sign-in screen in its link
/// copy and back-navigation, but its flow diagram only ever drew
/// 1.1 → 1.2 → 1.3 → 1.4. This is the screen that was assumed and never
/// specified; see `wireframes/17-sign-in.md`.
///
/// Why it mattered: `session_ttl_hours = 8`. Without this screen a user who
/// registered, entered a draw and came back the next day landed on *Create
/// an account*, typed the email they had already registered, and got a 409.
/// Their tickets, wallet and winner-claim were unreachable with no recovery
/// path whatsoever.
class SignInScreen extends ConsumerStatefulWidget {
  const SignInScreen({super.key});

  @override
  ConsumerState<SignInScreen> createState() => _SignInScreenState();
}

class _SignInScreenState extends ConsumerState<SignInScreen> {
  // Pre-filled in a demo build so whoever is handed the APK can get in
  // without being sent the credentials separately — and so they are
  // visible on screen rather than remembered. Empty in every other build:
  // `kDemoMode` is a compile-time const.
  String _email = kDemoMode ? demoEmail : '';
  String _password = kDemoMode ? demoPassword : '';

  bool get _canSubmit =>
      IdentityController.emailWellFormed(_email) && _password.isNotEmpty;

  Future<void> _submit() async {
    final ok = await ref
        .read(identityControllerProvider.notifier)
        .submitSignIn(email: _email, password: _password);
    if (!ok || !mounted) return;
    await Navigator.of(context).pushAndRemoveUntil<void>(
      MaterialPageRoute<void>(builder: (_) => const HomeScreen()),
      (_) => false,
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(identityControllerProvider);

    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(AtlasSpace.s600),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const SizedBox(height: AtlasSpace.s600),
              Text('Atlas', style: AtlasType.displayCard),
              const SizedBox(height: AtlasSpace.s600),
              Text('Welcome back', style: AtlasType.displaySection),
              const SizedBox(height: AtlasSpace.s300),
              Text(
                'Sign in to see your tickets and the draws you have entered.',
                style: AtlasType.bodyDefault
                    .copyWith(color: AtlasColors.textSecondary),
              ),
              const SizedBox(height: AtlasSpace.s600),

              if (state.error != null) ...[
                AtlasBanner(
                  variant: AtlasBannerVariant.danger,
                  body: state.error!,
                  onDismiss: () {},
                ),
                const SizedBox(height: AtlasSpace.s400),
              ],

              if (kDemoMode) ...[
                const _DemoCredentialsNote(),
                const SizedBox(height: AtlasSpace.s400),
              ],

              AtlasInput(
                label: 'Email',
                value: _email,
                placeholder: 'you@domain.com',
                autofillHint: AutofillHints.email,
                onChanged: (v) => setState(() => _email = v),
              ),
              const SizedBox(height: AtlasSpace.s400),
              AtlasInput(
                label: 'Password',
                value: _password,
                variant: AtlasInputVariant.password,
                placeholder: 'Your password',
                autofillHint: AutofillHints.password,
                onChanged: (v) => setState(() => _password = v),
              ),

              const SizedBox(height: AtlasSpace.s600),
              AtlasButton(
                label: state.busy ? 'Signing in…' : 'Sign in',
                size: AtlasButtonSize.large,
                width: AtlasButtonWidth.full,
                loading: state.busy,
                onPressed: _canSubmit && !state.busy ? _submit : null,
              ),

              const SizedBox(height: AtlasSpace.s500),
              // Built 2026-12-08, closing FINDING-001 §5.2. This said
              // "contact support" until then — and REVIEW-006 §4 found
              // that support has no published address, so the only
              // recovery Atlas offered was a channel that did not exist.
              //
              // The typed email is carried across so a user who has
              // already filled it in does not type it twice.
              Center(
                child: TextButton(
                  onPressed: () => Navigator.of(context).push<void>(
                    MaterialPageRoute<void>(
                      builder: (_) => ForgotPasswordScreen(initialEmail: _email),
                    ),
                  ),
                  child: Text(
                    'Forgotten your password?',
                    style: AtlasType.bodySmall.copyWith(
                      color: AtlasColors.brandPrimary,
                      decoration: TextDecoration.underline,
                    ),
                  ),
                ),
              ),

              const SizedBox(height: AtlasSpace.s600),
              Center(
                child: GestureDetector(
                  onTap: () =>
                      Navigator.of(context).pushReplacement<void, void>(
                    MaterialPageRoute<void>(
                      builder: (_) => const RegisterScreen(),
                    ),
                  ),
                  child: Text.rich(
                    TextSpan(
                      style: AtlasType.bodySmall
                          .copyWith(color: AtlasColors.textSecondary),
                      children: const [
                        TextSpan(text: 'New to Atlas? '),
                        TextSpan(
                          text: 'Create an account',
                          style: TextStyle(
                            color: AtlasColors.brandPrimary,
                            fontWeight: FontWeight.w500,
                            decoration: TextDecoration.underline,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
              const SizedBox(height: AtlasSpace.s800),
            ],
          ),
        ),
      ),
    );
  }
}

/// Shown only in a demo build. Says what the build is before the reader
/// forms the wrong impression of it — that the data is invented, and that
/// the two things a stakeholder is most likely to try (paying for an
/// entry, creating an account) are deliberately switched off rather than
/// broken.
class _DemoCredentialsNote extends StatelessWidget {
  const _DemoCredentialsNote();

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(AtlasSpace.s400),
      decoration: BoxDecoration(
        color: AtlasColors.brandAccent.withValues(alpha: 0.10),
        borderRadius: BorderRadius.circular(AtlasSpace.s200),
        border: Border.all(color: AtlasColors.dividerHairline),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Demo build', style: AtlasType.bodyEmphasis),
          const SizedBox(height: AtlasSpace.s200),
          Text(
            'Filled in below with the demo account. The draws, tickets and '
            'balance are sample data held inside this app — there is no '
            'server. Paying for an entry and creating an account are '
            'switched off.',
            style: AtlasType.bodySmall
                .copyWith(color: AtlasColors.textSecondary),
          ),
          const SizedBox(height: AtlasSpace.s300),
          Text(
            // REVIEW-006 §3, Condition 1. This build has no reachable age
            // gate — registration is switched off, and that is the only
            // path through `isAtLeast18` — so the eligibility statement
            // has to be carried by copy. It is the first Atlas consumer
            // artefact to reach the public, and nothing else on it says
            // who it is for.
            '18+ · Nigeria · not an offer to enter a draw',
            style: AtlasType.bodySmall.copyWith(
              color: AtlasColors.textSecondary,
            ),
          ),
          const SizedBox(height: AtlasSpace.s200),
          Text(
            '$demoEmail / $demoPassword',
            style: AtlasType.bodyMono.copyWith(
              fontSize: 12,
              color: AtlasColors.textSecondary,
            ),
          ),
        ],
      ),
    );
  }
}
