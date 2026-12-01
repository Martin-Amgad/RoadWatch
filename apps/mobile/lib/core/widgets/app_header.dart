import 'package:material_ui/material_ui.dart';

import '../theme/app_tokens.dart';
import 'language_toggle.dart';

class AppHeader extends StatelessWidget {
  const AppHeader({
    super.key,
    this.title,
    this.onBack,
    this.showBrand = false,
  });

  final String? title;
  final VoidCallback? onBack;
  final bool showBrand;

  @override
  Widget build(BuildContext context) {
    return Container(
      height: AppSizes.headerHeight,
      padding: const EdgeInsetsDirectional.only(
        start: AppSpacing.sm,
        end: AppSpacing.md,
      ),
      color: AppColors.surface,
      child: Row(
        children: [
          if (onBack != null)
            IconButton(
              onPressed: onBack,
              icon: const BackButtonIcon(),
              color: AppColors.primary,
              iconSize: 24,
              constraints: const BoxConstraints(
                minWidth: AppSizes.minTouchTarget,
                minHeight: AppSizes.minTouchTarget,
              ),
            )
          else
            const SizedBox(width: AppSpacing.sm),
          if (showBrand) const _BrandMark(),
          if (title != null)
            Expanded(
              child: Text(
                title!,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: AppTextStyles.headlineSm.copyWith(
                  color: AppColors.primary,
                ),
              ),
            )
          else
            const Spacer(),
          const LanguageToggle(),
        ],
      ),
    );
  }
}

class _BrandMark extends StatelessWidget {
  const _BrandMark();

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Row(
        children: [
          Container(
            width: 40,
            height: 40,
            decoration: BoxDecoration(
              color: AppColors.primaryContainer,
              borderRadius: BorderRadius.circular(AppRadius.small),
            ),
            child: const Icon(
              Icons.add_road,
              size: 22,
              color: AppColors.onPrimary,
            ),
          ),
          const SizedBox(width: AppSpacing.sm),
          Text(
            'RoadWatch',
            style: AppTextStyles.headlineSm.copyWith(color: AppColors.primary),
          ),
        ],
      ),
    );
  }
}