import 'package:flutter/material.dart';
import '../theme/app_tokens.dart';

/// Trailing header control that shows the *other* language's name.
/// RTL-safe: layout will mirror automatically via Directionality.
///
/// TODO(l10n): wire to your localeProvider when you add localization.
class LanguageToggle extends StatelessWidget {
  const LanguageToggle({super.key, this.otherLanguageLabel = 'العربية'});

  final String otherLanguageLabel;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      label: 'Switch language to $otherLanguageLabel',
      child: Material(
        color: AppColors.surfaceContainerHigh,
        shape: const StadiumBorder(),
        child: InkWell(
          customBorder: const StadiumBorder(),
          onTap: () {
            // TODO(l10n): toggle locale via a provider.
          },
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: 48, minWidth: 48),
            child: Padding(
              padding: const EdgeInsets.symmetric(
                horizontal: AppSpacing.md,
                vertical: AppSpacing.xs,
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(Icons.language,
                      size: 18, color: AppColors.secondary),
                  const SizedBox(width: 6),
                  Text(otherLanguageLabel,
                      style: AppTextStyles.labelLg
                          .copyWith(fontWeight: FontWeight.w700)),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}