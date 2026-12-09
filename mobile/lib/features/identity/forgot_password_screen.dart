import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../design/components/banner.dart';
import '../../design/components/button.dart';
import '../../design/components/input.dart';
import '../../design/tokens/colours.dart';
import '../../design/tokens/spacing.dart';
import '../../design/tokens/typography.dart';
import 'identity_api.dart';
import 'identity_controller.dart';
import 'reset_password_screen.dart';

/// Screen 1.5 — Forgotten password, step 1 of 2.
///
/// Closes FINDING-001 §5.2. Until this existed, the sign-in screen told a
/// user who had forgotten their password to contact support — and
/// REVIEW-006 §4 established that support has no published address. The
/// only recovery route Atlas offered was a channel that does not exist.
///
/// **The identical outcome is the point, not an oversight.** Whatever is
/// typed — a registered address, an unknown one, a closed account, one
/// with no password set — this screen advances to the next step with the
/// same words. The server is careful never to reveal which case applies
/// (`password_service.request_reset`); a UI that branched on the answer
/// would hand back the membership list the server just refused to give.
class ForgotPasswordScreen extends ConsumerStatefulWidget {
  const ForgotPasswordScreen({super.key, this.initialEmail = ''});

  final String initialEmail;

  @override
  ConsumerState<ForgotPasswordScreen> createState() =>
      _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends ConsumerState<ForgotPasswordScreen> {
  late String _email = widget.initialEmail;
  bool _busy = false;
  String? _error;

  bool get _canSubmit => IdentityController.emailWellFormed(_email);

  Future<void> _submit() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await ref.read(identityApiProvider).requestPasswordReset(email: _email);
    } catch (exc) {
      // Only transport and server faults reach here — never "no such
      // account", which is not an error and is not reported as one.
      if (!mounted) return;
      setState(() {
        _busy = false;
        _error = 'Could not reach Atlas. Check your connection and try again.';
      });
      return;
    }
    if (!mounted) return;
    setState(() => _busy = false);
    await Navigator.of(context).push<void>(
      MaterialPageRoute<void>(
        builder: (_) => ResetPasswordScreen(email: _email),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Forgotten password')),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(AtlasSpace.s600),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Reset your password', style: AtlasType.displaySection),
              const SizedBox(height: AtlasSpace.s300),
              Text(
                'Enter the email on your account. If it has an Atlas '
                'account, we will text a six-digit code to the number on '
                'it.',
                style: AtlasType.bodyDefault
                    .copyWith(color: AtlasColors.textSecondary),
              ),
              const SizedBox(height: AtlasSpace.s600),

              if (_error != null) ...[
                AtlasBanner(
                  variant: AtlasBannerVariant.danger,
                  body: _error!,
                  onDismiss: () => setState(() => _error = null),
                ),
                const SizedBox(height: AtlasSpace.s400),
              ],

              AtlasInput(
                label: 'Email',
                value: _email,
                placeholder: 'you@domain.com',
                autofillHint: AutofillHints.email,
                onChanged: (v) => setState(() => _email = v),
              ),

              const SizedBox(height: AtlasSpace.s600),
              AtlasButton(
                label: _busy ? 'Sending…' : 'Send me a code',
                size: AtlasButtonSize.large,
                width: AtlasButtonWidth.full,
                loading: _busy,
                onPressed: _canSubmit && !_busy ? _submit : null,
              ),

              const SizedBox(height: AtlasSpace.s500),
              Text(
                'We will not say whether that address has an account. '
                'Anyone can type an email here, and your account is not '
                'ours to confirm to them.',
                style: AtlasType.bodySmall
                    .copyWith(color: AtlasColors.textSecondary),
              ),
              const SizedBox(height: AtlasSpace.s800),
            ],
          ),
        ),
      ),
    );
  }
}
