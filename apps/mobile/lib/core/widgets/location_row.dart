import 'dart:ui' show FontFeature;

import 'package:flutter/material.dart';
import '../theme/app_tokens.dart';

/// Two variants: ready (green check + coords) or error (red + Retry / Open settings).
class LocationRow extends StatelessWidget {
  const LocationRow._({
    required this.variant,
    this.coordinates,
    this.onRetry,
    this.onOpenSettings,
  });

  factory LocationRow.ready({
    required String coordinates,
  }) =>
      LocationRow._(variant: _Variant.ready, coordinates: coordinates);

  factory LocationRow.error({
    required VoidCallback onRetry,
    required VoidCallback onOpenSettings,
  }) =>
      LocationRow._(
        variant: _Variant.error,
        onRetry: onRetry,
        onOpenSettings: onOpenSettings,
      );

  final _Variant variant;
  final String? coordinates;
  final VoidCallback? onRetry;
  final VoidCallback? onOpenSettings;

  @override
  Widget build(BuildContext context) {
    final isError = variant == _Variant.error;
    return Container(
      padding: const EdgeInsets.all(AppSpacing.md),
      decoration: BoxDecoration(
        color: isError ? AppColors.errorContainer.withValues(alpha: 0.5)
                       : AppColors.surfaceLowest,
        borderRadius: BorderRadius.circular(AppRadii.lg),
        border: Border.all(
          color: isError ? AppColors.error.withValues(alpha: 0.3)
                         : AppColors.outlineVariant,
        ),
      ),
      child: isError ? _buildError() : _buildReady(),
    );
  }

  Widget _buildReady() {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        Container(
          width: 36,
          height: 36,
          decoration: const BoxDecoration(
            shape: BoxShape.circle,
            color: AppColors.secondaryContainer,
          ),
          child: const Icon(Icons.check_circle,
              size: 20, color: AppColors.onSecondaryContainer),
        ),
        const SizedBox(width: AppSpacing.sm),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Location ready',
                  style: AppTextStyles.labelLg
                      .copyWith(fontWeight: FontWeight.w600)),
              const SizedBox(height: 2),
              Text(
                coordinates ?? '',
                style: AppTextStyles.labelSm.copyWith(
                  color: AppColors.onSurfaceVariant,
                  letterSpacing: 0,
                  fontFeatures: const [FontFeature.tabularFigures()],
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildError() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              width: 36,
              height: 36,
              decoration: const BoxDecoration(
                shape: BoxShape.circle,
                color: AppColors.errorContainer,
              ),
              child: const Icon(Icons.location_off_outlined,
                  size: 20, color: AppColors.error),
            ),
            const SizedBox(width: AppSpacing.sm),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('PERMISSION REQUIRED',
                      style: AppTextStyles.labelSm.copyWith(
                        color: AppColors.error,
                        letterSpacing: 0.8,
                        fontWeight: FontWeight.w700,
                      )),
                  const SizedBox(height: 2),
                  Text(
                    'Location is required to submit a report.',
                    style: AppTextStyles.bodyMd
                        .copyWith(fontWeight: FontWeight.w600),
                  ),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: AppSpacing.sm),
        Row(
          children: [
            TextButton.icon(
              onPressed: onRetry,
              icon: const Icon(Icons.refresh, size: 18),
              label: const Text('Retry'),
              style: TextButton.styleFrom(
                foregroundColor: AppColors.error,
                minimumSize: const Size(0, 44),
              ),
            ),
            const SizedBox(width: AppSpacing.sm),
            TextButton.icon(
              onPressed: onOpenSettings,
              icon: const Icon(Icons.settings_outlined, size: 18),
              label: const Text('Open settings'),
              style: TextButton.styleFrom(
                foregroundColor: AppColors.onSurface,
                minimumSize: const Size(0, 44),
              ),
            ),
          ],
        ),
      ],
    );
  }
}

enum _Variant { ready, error }