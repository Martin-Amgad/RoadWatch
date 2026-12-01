import 'package:material_ui/material_ui.dart';

import '../../features/report/presentation/report_draft_controller.dart';
import '../errors/error_messages.dart';
import '../strings/fixed_strings.dart';
import '../theme/app_tokens.dart';
import 'ai_disclaimer_banner.dart';
import 'app_card.dart';
import 'primary_button.dart';
import 'secondary_button.dart';
import 'severity_chip.dart';
import '../../features/report/domain/report_models.dart';

class AiResultCard extends StatelessWidget {
  const AiResultCard({
    super.key,
    required this.draft,
    required this.strings,
    required this.onRetryAnalysis,
    required this.onChooseAnotherPhoto,
    required this.onRetake,
  });

  final ReportDraftState draft;
  final AppStrings strings;
  final VoidCallback onRetryAnalysis;
  final VoidCallback onChooseAnotherPhoto;
  final VoidCallback onRetake;

  @override
  Widget build(BuildContext context) {
    final analysis = draft.analysis;

    switch (draft.analysisPhase) {
      case AnalysisPhase.idle:
      case AnalysisPhase.loading:
        return _buildAnalyzing();
      case AnalysisPhase.failure:
        return _buildFailure();
      case AnalysisPhase.success:
        if (analysis == null) return _buildAnalyzing();
        return analysis.hasDetections
            ? _buildDetected(analysis)
            : _buildNoDetection(analysis);
    }
  }

  Widget _buildAnalyzing() {
    return AppCard(
      child: Row(
        children: [
          const SizedBox(
            width: 40,
            height: 40,
            child: CircularProgressIndicator(
              strokeWidth: 3.5,
              color: AppColors.secondary,
            ),
          ),
          const SizedBox(width: AppSpacing.md),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(strings.analyzing, style: AppTextStyles.headlineSm),
                const SizedBox(height: AppSpacing.xs),
                Text(strings.analyzingHint, style: AppTextStyles.bodySm),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildFailure() {
    final error = draft.analysisError;
    final message = error == null
        ? strings.errorServer
        : messageForError(error, strings);

    return AppCard(
      color: AppColors.errorContainer.withValues(alpha: 0.4),
      borderColor: AppColors.error,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(Icons.warning_amber_rounded, color: AppColors.error),
              const SizedBox(width: AppSpacing.sm),
              Expanded(
                child: Text(
                  message,
                  style: AppTextStyles.bodyMd.copyWith(
                    color: AppColors.onErrorContainer,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: AppSpacing.md),
          PrimaryButton(
            label: strings.tryAgain,
            icon: Icons.refresh,
            onPressed: onRetryAnalysis,
          ),
          const SizedBox(height: AppSpacing.sm),
          SecondaryButton(
            label: strings.chooseAnotherPhoto,
            icon: Icons.photo_library,
            onPressed: onChooseAnotherPhoto,
          ),
        ],
      ),
    );
  }

  Widget _buildDetected(AnalysisResult analysis) {
    final confidencePercent = '${(analysis.confidence * 100).round()}%';

    return AppCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      strings.classification,
                      style: AppTextStyles.labelMd.copyWith(
                        color: AppColors.secondary,
                      ),
                    ),
                    Text(
                      strings.categoryName(analysis.damageCategory),
                      style: AppTextStyles.headlineLg,
                    ),
                  ],
                ),
              ),
              SeverityChip(severity: analysis.severity, strings: strings),
            ],
          ),
          const SizedBox(height: AppSpacing.md),
          Container(
            padding: const EdgeInsets.all(AppSpacing.sm + 4),
            decoration: BoxDecoration(
              color: AppColors.surfaceLow,
              borderRadius: BorderRadius.circular(AppRadius.small),
            ),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(strings.confidence, style: AppTextStyles.bodyMd),
                Text(
                  confidencePercent,
                  textDirection: TextDirection.ltr,
                  style: AppTextStyles.headlineSm.copyWith(
                    color: AppColors.secondary,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: AppSpacing.md),
          AiDisclaimerBanner(text: strings.aiDisclaimer),
        ],
      ),
    );
  }

  Widget _buildNoDetection(AnalysisResult analysis) {
    return AppCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  strings.noDamageDetected,
                  style: AppTextStyles.labelLg,
                ),
              ),
              const SizedBox(width: AppSpacing.sm),
              SeverityChip(severity: analysis.severity, strings: strings),
            ],
          ),
          const SizedBox(height: AppSpacing.md),
          SecondaryButton(
            label: strings.retake,
            icon: Icons.photo_camera,
            onPressed: onRetake,
          ),
          const SizedBox(height: AppSpacing.md),
          AiDisclaimerBanner(text: strings.aiDisclaimer),
        ],
      ),
    );
  }
}