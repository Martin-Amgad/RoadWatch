import 'package:flutter/material.dart';
import '../theme/app_tokens.dart';

/// Fixed disclaimer required on every AI-bearing screen.
class AiDisclaimer extends StatelessWidget {
  const AiDisclaimer({super.key});

  static const String text =
      'Preliminary, image-based indicator. Not a professional engineering assessment.';

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppColors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(AppRadii.md),
        border: const Border(
          left: BorderSide(color: AppColors.secondary, width: 3),
        ),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(Icons.shield_outlined,
              size: 18, color: AppColors.secondary),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              text,
              style: AppTextStyles.bodySm
                  .copyWith(color: AppColors.onSurfaceVariant, height: 1.5),
            ),
          ),
        ],
      ),
    );
  }
}