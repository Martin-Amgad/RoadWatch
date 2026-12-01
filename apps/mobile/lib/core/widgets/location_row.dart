import 'package:material_ui/material_ui.dart';

import '../services/location_service.dart';
import '../strings/fixed_strings.dart';
import '../theme/app_tokens.dart';
import 'app_card.dart';

class LocationRow extends StatelessWidget {
  const LocationRow({
    super.key,
    required this.location,
    required this.strings,
    required this.onRetry,
    required this.onOpenSettings,
  });

  final LocationResult location;
  final AppStrings strings;
  final VoidCallback onRetry;
  final VoidCallback onOpenSettings;

  @override
  Widget build(BuildContext context) {
    if (location.isChecking) return _buildChecking();
    if (location.isFound) return _buildFound();
    return _buildBlocked();
  }

  Widget _buildChecking() {
    return AppCard(
      child: Row(
        children: [
          const SizedBox(
            width: 24,
            height: 24,
            child: CircularProgressIndicator(strokeWidth: 2.5),
          ),
          const SizedBox(width: AppSpacing.md),
          Expanded(
            child: Text(strings.locationChecking, style: AppTextStyles.labelLg),
          ),
        ],
      ),
    );
  }

  Widget _buildFound() {
    final coordinates = location.coordinates!;
    return AppCard(
      child: Row(
        children: [
          const _LeadingIcon(
            icon: Icons.check_circle,
            background: AppColors.secondaryContainer,
            foreground: AppColors.onSecondaryContainer,
          ),
          const SizedBox(width: AppSpacing.md),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(strings.locationReady, style: AppTextStyles.labelLg),
                Text(
                  coordinates.display,
                  textDirection: TextDirection.ltr,
                  style: AppTextStyles.dataMono,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildBlocked() {
    return AppCard(
      color: AppColors.errorContainer.withValues(alpha: 0.4),
      borderColor: AppColors.error,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const _LeadingIcon(
                icon: Icons.location_off,
                background: AppColors.errorContainer,
                foreground: AppColors.error,
              ),
              const SizedBox(width: AppSpacing.md),
              Expanded(
                child: Padding(
                  padding: const EdgeInsets.only(top: AppSpacing.sm),
                  child: Text(
                    strings.locationRequired,
                    style: AppTextStyles.labelLg,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: AppSpacing.sm),
          Wrap(
            spacing: AppSpacing.sm,
            children: [
              _ActionTextButton(
                label: strings.retry,
                icon: Icons.refresh,
                onPressed: onRetry,
              ),
              _ActionTextButton(
                label: strings.openSettings,
                icon: Icons.settings,
                onPressed: onOpenSettings,
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _LeadingIcon extends StatelessWidget {
  const _LeadingIcon({
    required this.icon,
    required this.background,
    required this.foreground,
  });

  final IconData icon;
  final Color background;
  final Color foreground;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 40,
      height: 40,
      decoration: BoxDecoration(color: background, shape: BoxShape.circle),
      child: Icon(icon, size: 22, color: foreground),
    );
  }
}

class _ActionTextButton extends StatelessWidget {
  const _ActionTextButton({
    required this.label,
    required this.icon,
    required this.onPressed,
  });

  final String label;
  final IconData icon;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    return TextButton.icon(
      onPressed: onPressed,
      style: TextButton.styleFrom(
        minimumSize: const Size(0, AppSizes.minTouchTarget),
        foregroundColor: AppColors.error,
      ),
      icon: Icon(icon, size: 18),
      label: Text(label, style: AppTextStyles.labelLg),
    );
  }
}