import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/storage/preferences.dart'; // existing: prefs key + provider
import '../../core/theme/app_tokens.dart';
import '../../core/widgets/app_header.dart';
import '../../core/widgets/primary_button.dart';

/// First-launch privacy notice.
///
/// Persists `privacy_accepted = true` and navigates to Home.
/// The router (`lib/app/router.dart`) already guards `/` on this flag.
class PrivacyScreen extends ConsumerWidget {
  const PrivacyScreen({super.key});

  static const path = '/privacy';

  Future<void> _onContinue(BuildContext context, WidgetRef ref) async {
    final prefs = ref.read(sharedPreferencesProvider);
    await prefs.setBool(privacyAcceptedKey, true);

    if (!context.mounted) return;

    // Router redirect will allow '/' now that privacyAccepted == true.
    context.go('/');
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Scaffold(
      backgroundColor: AppColors.surface,
      appBar: AppHeader(
        leading: const _BrandLockup(),
      ),
      body: SafeArea(
        top: false,
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.md,
            AppSpacing.lg,
            AppSpacing.md,
            AppSpacing.xl,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const _TrustIllustration(),
              const SizedBox(height: AppSpacing.md),
              const _TitleBlock(),
              const SizedBox(height: AppSpacing.lg),
              const _AssuranceCard(
                icon: Icons.share_location_outlined,
                title: 'Direct Municipal Dispatch',
                body:
                    'Your photo and location are sent directly to the municipal authority.',
              ),
              const SizedBox(height: AppSpacing.sm),
              const _AssuranceCard(
                icon: Icons.person_off_outlined,
                title: 'No Account Needed',
                body:
                    'Report roadway hazards instantly as an engaged civic guest.',
              ),
              const SizedBox(height: AppSpacing.sm),
              const _AssuranceCard(
                icon: Icons.psychology_outlined,
                title: 'Preliminary Insights',
                body:
                    'AI damage detection and severity results are preliminary.',
              ),
              const SizedBox(height: AppSpacing.md),
              const _DisclaimerCallout(),
              const SizedBox(height: AppSpacing.xl),
              PrimaryButton(
                label: 'Continue',
                icon: Icons.arrow_forward_rounded,
                onPressed: () => _onContinue(context, ref),
              ),
              const SizedBox(height: AppSpacing.md),
              const _TrustSealFooter(),
            ],
          ),
        ),
      ),
    );
  }
}

// ───────────────────────── Private sub-widgets ─────────────────────────

class _BrandLockup extends StatelessWidget {
  const _BrandLockup();

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Container(
          width: 40,
          height: 40,
          decoration: BoxDecoration(
            color: AppColors.primaryContainer,
            borderRadius: BorderRadius.circular(AppRadii.md),
          ),
          child: const Icon(Icons.minor_crash_outlined,
              size: 22, color: AppColors.onPrimary),
        ),
        const SizedBox(width: AppSpacing.sm),
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text('RoadWatch',
                style: AppTextStyles.headlineSm
                    .copyWith(fontWeight: FontWeight.w700)),
            Text('Civic Infrastructure',
                style: AppTextStyles.labelSm),
          ],
        ),
      ],
    );
  }
}

class _TrustIllustration extends StatelessWidget {
  const _TrustIllustration();

  @override
  Widget build(BuildContext context) {
    return Center(
      child: SizedBox(
        width: 112,
        height: 112,
        child: Stack(
          alignment: Alignment.center,
          children: [
            Container(
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: AppColors.secondaryContainer.withValues(alpha: 0.4),
              ),
            ),
            Container(
              margin: const EdgeInsets.all(8),
              decoration: const BoxDecoration(
                shape: BoxShape.circle,
                color: AppColors.surfaceContainerHigh,
              ),
            ),
            const Icon(Icons.shield_outlined,
                size: 56, color: AppColors.primary),
          ],
        ),
      ),
    );
  }
}

class _TitleBlock extends StatelessWidget {
  const _TitleBlock();

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Text(
          'Before you start',
          textAlign: TextAlign.center,
          style: AppTextStyles.headlineLgMobile,
        ),
        const SizedBox(height: 6),
        Text(
          'A quick note on how RoadWatch handles your data.',
          textAlign: TextAlign.center,
          style: AppTextStyles.bodyMd
              .copyWith(color: AppColors.onSurfaceVariant),
        ),
      ],
    );
  }
}

class _AssuranceCard extends StatelessWidget {
  const _AssuranceCard({
    required this.icon,
    required this.title,
    required this.body,
  });

  final IconData icon;
  final String title;
  final String body;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(AppSpacing.md),
      decoration: BoxDecoration(
        color: AppColors.surfaceLowest,
        borderRadius: BorderRadius.circular(AppRadii.lg),
        border: Border.all(color: AppColors.outlineVariant, width: 1),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          Container(
            width: 48,
            height: 48,
            decoration: BoxDecoration(
              color: AppColors.secondaryContainer.withValues(alpha: 0.6),
              borderRadius: BorderRadius.circular(AppRadii.lg),
            ),
            child: Icon(icon, size: 24, color: AppColors.primary),
          ),
          const SizedBox(width: AppSpacing.md),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title,
                    style: AppTextStyles.labelLg
                        .copyWith(fontWeight: FontWeight.w600)),
                const SizedBox(height: 2),
                Text(body, style: AppTextStyles.bodySm),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _DisclaimerCallout extends StatelessWidget {
  const _DisclaimerCallout();

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(AppSpacing.md),
      decoration: BoxDecoration(
        color: AppColors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(AppRadii.lg),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: const EdgeInsets.all(4),
            decoration: const BoxDecoration(
              shape: BoxShape.circle,
              color: AppColors.surfaceContainer,
            ),
            child: const Icon(Icons.info_outline,
                size: 16, color: AppColors.onSurfaceVariant),
          ),
          const SizedBox(width: AppSpacing.sm),
          Expanded(
            child: RichText(
              text: TextSpan(
                style: AppTextStyles.bodySm,
                children: const [
                  TextSpan(
                    text: 'Preliminary, image-based indicator: ',
                    style: TextStyle(
                      fontWeight: FontWeight.w600,
                      color: AppColors.onSurface,
                    ),
                  ),
                  TextSpan(
                    text:
                        'Not a certified structural engineering assessment. '
                        'Final field verification remains with certified city inspectors.',
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _TrustSealFooter extends StatelessWidget {
  const _TrustSealFooter();

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        const Icon(Icons.verified_user_outlined,
            size: 14, color: AppColors.onSurfaceVariant),
        const SizedBox(width: 6),
        Flexible(
          child: Text(
            'CITY DEPARTMENT OF TRANSPORTATION • PRIVACY PROTECTED',
            textAlign: TextAlign.center,
            style: AppTextStyles.labelSm.copyWith(
              letterSpacing: 1.2,
              color: AppColors.onSurfaceVariant,
            ),
          ),
        ),
      ],
    );
  }
}