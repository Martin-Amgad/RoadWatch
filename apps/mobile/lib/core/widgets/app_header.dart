import 'package:flutter/material.dart';
import '../theme/app_tokens.dart';
import 'language_toggle.dart';

/// Shared top bar. Leading + trailing slots are Directionality-aware,
/// so RTL mirrors automatically.
class AppHeader extends StatelessWidget implements PreferredSizeWidget {
  const AppHeader({
    super.key,
    this.leading,
    this.title,
    this.trailing,
    this.showLanguageToggle = true,
  });

  final Widget? leading;
  /// Optional title shown immediately after [leading] (before the Spacer).
  final Widget? title;
  final Widget? trailing;
  final bool showLanguageToggle;

  @override
  Size get preferredSize => const Size.fromHeight(64);

  @override
  Widget build(BuildContext context) {
    return Material(
      color: AppColors.surface.withValues(alpha: 0.85),
      elevation: 0,
      child: SafeArea(
        bottom: false,
        child: SizedBox(
          height: 64,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: AppSpacing.md),
                      child: Row(
            children: [
              if (leading != null) leading!,
              if (title != null) ...[
                const SizedBox(width: AppSpacing.sm),
                Flexible(child: title!),
              ],
              const Spacer(),
                if (trailing != null) ...[
                  trailing!,
                  const SizedBox(width: AppSpacing.sm),
                ],
                if (showLanguageToggle) const LanguageToggle(),
              ],
            ),
          ),
        ),
      ),
    );
  }
}