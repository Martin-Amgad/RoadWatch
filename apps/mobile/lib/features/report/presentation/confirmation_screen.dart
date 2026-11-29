import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_tokens.dart';
import '../../../core/widgets/ai_disclaimer.dart';
import '../../../core/widgets/app_header.dart';
import '../../../core/widgets/copyable_id_chip.dart';
import '../../../core/widgets/severity_chip.dart';
import '../../../providers.dart';
import '../presentation/report_draft_controller.dart';

/// Final screen after a successful submission.
///
/// Global block authority:
///  - Header: language toggle only (trailing). No back arrow, no title.
///  - Center: success icon, title, report ID chip, category, severity, disclaimer.
///  - Bottom: one full-width primary "Report another problem" button.
class ConfirmationScreen extends ConsumerWidget {
  const ConfirmationScreen({super.key});

  static const path = '/confirmation';

  void _onReportAnother(BuildContext context, WidgetRef ref) {
    // TODO(api): replace with the real reset method on the controller.
    // e.g. ref.read(reportDraftProvider.notifier).reset();
    ref.invalidate(reportDraftProvider);
    context.go('/');
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final draft = ref.watch(reportDraftProvider);

    // TODO(api): replace with real field names on ReportDraftState.
    // Expecting after a successful submit:
    //   - submission.valueOrNull?.reportId
    //   - submission.valueOrNull?.severity
    //   - analysis.valueOrNull?.detections.first.category
    final submission = draft.submission.valueOrNull;
    final reportId = submission?.reportId ?? '—';
    final severity = submission?.severity ?? draft.analysis.valueOrNull?.severity;
    final category =
        draft.analysis.valueOrNull?.detections?.isNotEmpty == true
            ? draft.analysis.valueOrNull!.detections!.first.category
            : '—';

    return Scaffold(
      backgroundColor: AppColors.surface,
      appBar: const AppHeader(
        // Leading intentionally empty per Global block — trailing toggle only.
        leading: SizedBox(width: 0),
      ),
      body: SafeArea(
        top: false,
        child: Column(
          children: [
            Expanded(
              child: SingleChildScrollView(
                padding: const EdgeInsets.fromLTRB(
                  AppSpacing.md,
                  AppSpacing.lg,
                  AppSpacing.md,
                  AppSpacing.lg,
                ),
                child: Column(
                  children: [
                    const _SuccessEmblem(),
                    const SizedBox(height: AppSpacing.md),
                    Text(
                      'Report submitted',
                      textAlign: TextAlign.center,
                      style: AppTextStyles.headlineLgMobile
                          .copyWith(color: AppColors.onSurface),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'Thank you for helping keep municipal roads safe '
                      'for our entire community.',
                      textAlign: TextAlign.center,
                      style: AppTextStyles.bodyMd
                          .copyWith(color: AppColors.onSurfaceVariant),
                    ),
                    const SizedBox(height: AppSpacing.lg),
                    _ReportSummaryCard(
                      reportId: reportId,
                      category: category,
                      severity: _mapSeverity(severity),
                    ),
                  ],
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(
                AppSpacing.md, AppSpacing.sm, AppSpacing.md, AppSpacing.md,
              ),
              child: SizedBox(
                width: double.infinity,
                height: 52,
                child: ElevatedButton.icon(
                  onPressed: () => _onReportAnother(context, ref),
                  icon: const Icon(Icons.add_circle_outline, size: 20),
                  label: const Text('Report another problem'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppColors.primaryContainer,
                    foregroundColor: AppColors.onPrimary,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(AppRadii.lg),
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  SeverityLevel _mapSeverity(dynamic severity) {
    // TODO(api): map your domain Severity enum → SeverityLevel.
    switch ('$severity'.toLowerCase()) {
      case 'severity.high':
      case 'high':
        return SeverityLevel.high;
      case 'severity.medium':
      case 'medium':
        return SeverityLevel.medium;
      case 'severity.low':
      case 'low':
        return SeverityLevel.low;
      default:
        return SeverityLevel.none;
    }
  }
}

// ───────────────────────── Private sub-widgets ─────────────────────────

class _SuccessEmblem extends StatelessWidget {
  const _SuccessEmblem();

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 80,
      height: 80,
      child: Stack(
        alignment: Alignment.center,
        children: [
          Container(
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: const Color(0xFFB1F0CE).withValues(alpha: 0.4),
            ),
          ),
          Container(
            width: 64,
            height: 64,
            decoration: const BoxDecoration(
              shape: BoxShape.circle,
              color: AppColors.primaryContainer,
            ),
            child: const Icon(Icons.check_circle,
                size: 36, color: AppColors.onPrimary),
          ),
        ],
      ),
    );
  }
}

class _ReportSummaryCard extends StatelessWidget {
  const _ReportSummaryCard({
    required this.reportId,
    required this.category,
    required this.severity,
  });

  final String reportId;
  final String category;
  final SeverityLevel severity;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(AppSpacing.md),
      decoration: BoxDecoration(
        color: AppColors.surfaceLowest,
        borderRadius: BorderRadius.circular(AppRadii.lg),
        border: Border.all(color: AppColors.outlineVariant),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          CopyableIdChip(reportId: reportId),
          const SizedBox(height: AppSpacing.md),
          Row(
            children: [
              Expanded(
                child: _MetaBlock(
                  label: 'CATEGORY',
                  child: Row(
                    children: [
                      const Icon(Icons.warning_amber_outlined,
                          size: 18, color: AppColors.secondary),
                      const SizedBox(width: 6),
                      Flexible(
                        child: Text(category,
                            overflow: TextOverflow.ellipsis,
                            style: AppTextStyles.labelLg),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(width: AppSpacing.sm),
              Expanded(
                child: _MetaBlock(
                  label: 'SEVERITY',
                  child: Align(
                    alignment: Alignment.centerLeft,
                    child: SeverityChip(level: severity),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: AppSpacing.md),
          const AiDisclaimer(),
        ],
      ),
    );
  }
}

class _MetaBlock extends StatelessWidget {
  const _MetaBlock({required this.label, required this.child});

  final String label;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(AppSpacing.sm),
      decoration: BoxDecoration(
        color: AppColors.surfaceContainerLow.withValues(alpha: 0.6),
        borderRadius: BorderRadius.circular(AppRadii.md),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label,
              style: AppTextStyles.labelSm.copyWith(letterSpacing: 1.2)),
          const SizedBox(height: 4),
          child,
        ],
      ),
    );
  }
}