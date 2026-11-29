import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router.dart';
import '../../../core/strings/fixed_strings.dart';
import '../../../core/theme/app_tokens.dart';
import '../../../core/widgets/ai_disclaimer_banner.dart';
import '../../../core/widgets/app_card.dart';
import '../../../core/widgets/app_header.dart';
import '../../../core/widgets/copyable_id_chip.dart';
import '../../../core/widgets/primary_button.dart';
import '../../../core/widgets/severity_chip.dart';
import '../../../core/widgets/sticky_action_bar.dart';
import '../../../providers.dart';
import 'report_draft_controller.dart';

class ConfirmationScreen extends ConsumerWidget {
  const ConfirmationScreen({super.key});

  static const int _shortIdLength = 8;

  void _reportAnother(BuildContext context, WidgetRef ref) {
    ref.read(reportDraftProvider.notifier).reset();
    context.go(AppRoutes.home);
  }

  String _shortId(String reportId) => reportId.length > _shortIdLength
      ? reportId.substring(0, _shortIdLength)
      : reportId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final report = ref.watch(reportDraftProvider).submitted;
    final strings = ref.watch(stringsProvider);

    if (report == null) return const Scaffold();

    return Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            const AppHeader(),
            Expanded(
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(AppSpacing.md),
                child: Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(
                      maxWidth: AppSizes.contentMaxWidth,
                    ),
                    child: Column(
                      children: [
                        const SizedBox(height: AppSpacing.md),
                        const _SuccessIcon(),
                        const SizedBox(height: AppSpacing.md),
                        Text(
                          strings.reportSubmitted,
                          textAlign: TextAlign.center,
                          style: AppTextStyles.headlineLg,
                        ),
                        const SizedBox(height: AppSpacing.lg),
                        CopyableIdChip(
                          label: strings.reportId,
                          displayText: _shortId(report.reportId),
                          copyValue: report.reportId,
                          copyLabel: strings.copy,
                          copiedLabel: strings.copied,
                        ),
                        const SizedBox(height: AppSpacing.md),
                        Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Expanded(
                              child: _InfoTile(
                                label: strings.category,
                                child: Text(
                                  strings.categoryName(report.damageCategory),
                                  style: AppTextStyles.labelLg,
                                ),
                              ),
                            ),
                            const SizedBox(width: AppSpacing.sm),
                            Expanded(
                              child: _InfoTile(
                                label: strings.severity,
                                child: SeverityChip(
                                  severity: report.severity,
                                  strings: strings,
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: AppSpacing.md),
                        AiDisclaimerBanner(text: strings.aiDisclaimer),
                      ],
                    ),
                  ),
                ),
              ),
            ),
            StickyActionBar(
              child: PrimaryButton(
                label: strings.reportAnother,
                icon: Icons.add_circle_outline,
                onPressed: () => _reportAnother(context, ref),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _SuccessIcon extends StatelessWidget {
  const _SuccessIcon();

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 80,
      height: 80,
      decoration: BoxDecoration(
        color: AppColors.secondaryContainer.withValues(alpha: 0.6),
        shape: BoxShape.circle,
      ),
      child: Center(
        child: Container(
          width: 64,
          height: 64,
          decoration: const BoxDecoration(
            color: AppColors.primaryContainer,
            shape: BoxShape.circle,
          ),
          child: const Icon(
            Icons.check,
            size: 36,
            color: AppColors.onPrimary,
          ),
        ),
      ),
    );
  }
}

class _InfoTile extends StatelessWidget {
  const _InfoTile({required this.label, required this.child});

  final String label;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return AppCard(
      color: AppColors.surfaceLowest,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: AppTextStyles.bodySm),
          const SizedBox(height: AppSpacing.xs),
          child,
        ],
      ),
    );
  }
}