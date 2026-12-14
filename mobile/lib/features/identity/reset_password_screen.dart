import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../design/components/banner.dart';
import '../../design/components/button.dart';
import '../../design/components/input.dart';
import '../../design/tokens/colours.dart';
import '../../design/tokens/spacing.dart';
import '../../design/tokens/typography.dart';
import 'identity_api.dart';
import 'sign_in_screen.dart';

/// Screen 1.6 — Forgotten password, step 2 of 2.
///
/// Takes the code and the new password together, so a user who has just
/// read a six-digit code off a text message types it once.
///
/// **One error message for every failure**, matching the server. Wrong
/// code, expired code, unknown address, account closed since the code was
/// issued — all return `password_reset_failed`, and this screen does not
/// try to be more helpful than that. Being more specific here would
/// reconstruct the enumeration oracle the API refuses to be: anyone can
/// reach this screen for any address.
///
/// On success every existing session is revoked server-side, so the user
/// is returned to sign-in rather than dropped into Home. Being asked to
/// sign in with the password you just chose confirms it took.
class ResetPasswordScreen extends ConsumerStatefulWidget {
  const ResetPasswordScreen({super.key, required this.email});

  final String email;

  @override
  ConsumerState<ResetPasswordScreen> createState() =>
      _ResetPasswordScreenState();
}

class _ResetPasswordScreenState extends ConsumerState<ResetPasswordScreen> {
  String _code = '';
  String _password = '';
  bool _busy = false;
  String? _error;

  /// Mirrors the server's `min_length=10`. Checking it here saves a round
  /// trip and a user retyping a code; the server still enforces it.
  static const _minPasswordLength = 10;

  bool get _canSubmit =>
      _code.length == 6 && _password.length >= _minPasswordLength;

  Future<void> _submit() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await ref.read(identityApiProvider).confirmPasswordReset(
            email: widget.email,
            code: _code,
            password: _password,
          );
    } on IdentityApiError catch (_) {
      if (!mounted) return;
      setState(() {
        _busy = false;
        _error = 'That code is not valid. Ask for a new one and try again.';
      });
      return;
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _busy = false;
        _error = 'Could not reach Atlas. Check your connection and try again.';
      });
      return;
    }
    if (!mounted) return;
    await Navigator.of(context).pushAndRemoveUntil<void>(
      MaterialPageRoute<void>(builder: (_) => const SignInScreen()),
      (_) => false,
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Enter your code')),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(AtlasSpace.s600),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Choose a new password', style: AtlasType.displaySection),
              const SizedBox(height: AtlasSpace.s300),
              Text(
                'If ${widget.email} has an Atlas account, a six-digit code '
                'is on its way to the phone number on it.',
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
                label: 'Six-digit code',
                variant: AtlasInputVariant.otp,
                onChanged: (v) => setState(() => _code = v),
              ),
              const SizedBox(height: AtlasSpace.s400),
              AtlasInput(
                label: 'New password',
                variant: AtlasInputVariant.password,
                placeholder: 'At least $_minPasswordLength characters',
                autofillHint: AutofillHints.newPassword,
                onChanged: (v) => setState(() => _password = v),
              ),

              const SizedBox(height: AtlasSpace.s600),
              AtlasButton(
                label: _busy ? 'Setting…' : 'Set new password',
                size: AtlasButtonSize.large,
                width: AtlasButtonWidth.full,
                loading: _busy,
                onPressed: _canSubmit && !_busy ? _submit : null,
              ),

              const SizedBox(height: AtlasSpace.s500),
              Text(
                'Setting a new password signs you out on every device, '
                'including any you do not recognise.',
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
