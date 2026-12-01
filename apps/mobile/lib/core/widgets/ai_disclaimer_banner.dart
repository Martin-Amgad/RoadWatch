import 'package:material_ui/material_ui.dart';

import '../theme/app_tokens.dart';

class AiDisclaimerBanner extends StatelessWidget {
  const AiDisclaimerBanner({super.key, required this.text});

  final String text;

  static const double _accentWidth = 3;

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(AppRadius.small),
      child: Container(
        color: AppColors.surfaceLow,
        child: IntrinsicHeight(
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Container(width: _accentWidth, color: AppColors.secondary),
              Expanded(
                child: Padding(
                  padding: const EdgeInsets.all(AppSpacing.sm + 4),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Icon(
                        Icons.verified_user_outlined,
                        size: 18,
                        color: AppColors.secondary,
                      ),
                      const SizedBox(width: AppSpacing.sm),
                      Expanded(child: Text(text, style: AppTextStyles.bodySm)),
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}