import 'package:material_ui/material_ui.dart';

import '../../features/report/domain/report_models.dart';
import '../strings/fixed_strings.dart';
import '../theme/app_tokens.dart';

class SeverityChip extends StatelessWidget {
  const SeverityChip({
    super.key,
    required this.severity,
    required this.strings,
  });

  final Severity severity;
  final AppStrings strings;

  @override
  Widget build(BuildContext context) {
    final style = _styleFor(severity);

    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpacing.md - 4,
        vertical: AppSpacing.xs,
      ),
      decoration: BoxDecoration(
        color: style.background,
        borderRadius: BorderRadius.circular(AppRadius.pill),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(style.icon, size: 16, color: style.foreground),
          const SizedBox(width: AppSpacing.xs),
          Text(
            _labelFor(severity),
            style: AppTextStyles.labelMd.copyWith(
              color: style.foreground,
              fontWeight: FontWeight.w700,
            ),
          ),
        ],
      ),
    );
  }

  String _labelFor(Severity severity) => switch (severity) {
        Severity.low => strings.severityLow,
        Severity.medium => strings.severityMedium,
        Severity.high => strings.severityHigh,
        Severity.none => strings.severityNone,
      };

  _ChipStyle _styleFor(Severity severity) => switch (severity) {
        Severity.high => const _ChipStyle(
            AppColors.errorContainer,
            AppColors.onErrorContainer,
            Icons.warning_amber_rounded,
          ),
        Severity.medium => const _ChipStyle(
            AppColors.warningBackground,
            AppColors.warningForeground,
            Icons.error_outline,
          ),
        Severity.low => const _ChipStyle(
            AppColors.successBackground,
            AppColors.successForeground,
            Icons.check_circle_outline,
          ),
        Severity.none => const _ChipStyle(
            AppColors.surfaceHighest,
            AppColors.onSurfaceVariant,
            Icons.remove_circle_outline,
          ),
      };
}

class _ChipStyle {
  const _ChipStyle(this.background, this.foreground, this.icon);

  final Color background;
  final Color foreground;
  final IconData icon;
}