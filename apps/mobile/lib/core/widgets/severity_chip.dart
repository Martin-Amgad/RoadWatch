import 'package:flutter/material.dart';
import '../theme/app_tokens.dart';

/// Severity / None chip. Text + leading dot, never color-only (Global rule).
/// Labels fixed: None, Low, Medium, High.
enum SeverityLevel { none, low, medium, high }

class SeverityChip extends StatelessWidget {
  const SeverityChip({super.key, required this.level});

  final SeverityLevel level;

  @override
  Widget build(BuildContext context) {
    final (bg, fg, label) = switch (level) {
      SeverityLevel.none => (
          AppColors.surfaceContainerHighest,
          AppColors.onSurfaceVariant,
          'None',
        ),
      SeverityLevel.low => (
          const Color(0xFFECFDF5),
          const Color(0xFF059669),
          'Low',
        ),
      SeverityLevel.medium => (
          const Color(0xFFFFFBEB),
          const Color(0xFFD97706),
          'Medium',
        ),
      SeverityLevel.high => (
          AppColors.errorContainer,
          AppColors.error,
          'High',
        ),
    };

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(AppRadii.pill),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 6,
            height: 6,
            decoration: BoxDecoration(shape: BoxShape.circle, color: fg),
          ),
          const SizedBox(width: 6),
          Text(
            label,
            style: AppTextStyles.labelSm
                .copyWith(color: fg, fontWeight: FontWeight.w700),
          ),
        ],
      ),
    );
  }
}