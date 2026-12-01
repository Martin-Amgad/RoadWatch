import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../providers.dart';
import '../theme/app_tokens.dart';

class LanguageToggle extends ConsumerWidget {
  const LanguageToggle({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final strings = ref.watch(stringsProvider);

    return TextButton.icon(
      onPressed: () => ref.read(languageProvider.notifier).toggle(),
      style: TextButton.styleFrom(
        minimumSize: const Size(
          AppSizes.minTouchTarget,
          AppSizes.minTouchTarget,
        ),
        foregroundColor: AppColors.secondary,
        backgroundColor: AppColors.surfaceHigh,
        shape: const StadiumBorder(),
        padding: const EdgeInsets.symmetric(horizontal: AppSpacing.md),
      ),
      icon: const Icon(Icons.language, size: 18),
      label: Text(strings.languageToggleLabel, style: AppTextStyles.labelLg),
    );
  }
}