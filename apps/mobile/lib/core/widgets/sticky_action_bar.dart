import 'package:material_ui/material_ui.dart';

import '../theme/app_tokens.dart';

class StickyActionBar extends StatelessWidget {
  const StickyActionBar({super.key, required this.child, this.helperText});

  final Widget child;
  final String? helperText;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.fromLTRB(
        AppSpacing.md,
        AppSpacing.sm,
        AppSpacing.md,
        AppSpacing.md,
      ),
      decoration: const BoxDecoration(
        color: AppColors.surface,
        boxShadow: [
          BoxShadow(
            color: Color(0x0F000000),
            blurRadius: 16,
            offset: Offset(0, -4),
          ),
        ],
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (helperText != null) ...[
            Text(
              helperText!,
              textAlign: TextAlign.center,
              style: AppTextStyles.bodySm,
            ),
            const SizedBox(height: AppSpacing.sm),
          ],
          child,
        ],
      ),
    );
  }
}