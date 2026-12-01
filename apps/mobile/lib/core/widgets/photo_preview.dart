import 'dart:io';

import 'package:material_ui/material_ui.dart';

import '../theme/app_tokens.dart';

class PhotoPreview extends StatelessWidget {
  const PhotoPreview({
    super.key,
    required this.image,
    required this.retakeLabel,
    required this.onRetake,
  });

  final File image;
  final String retakeLabel;
  final VoidCallback onRetake;

  @override
  Widget build(BuildContext context) {
    return AspectRatio(
      aspectRatio: AppSizes.photoAspectRatio,
      child: ClipRRect(
        borderRadius: BorderRadius.circular(AppRadius.card),
        child: Stack(
          fit: StackFit.expand,
          children: [
            Image.file(image, fit: BoxFit.cover),
            PositionedDirectional(
              top: AppSpacing.sm,
              end: AppSpacing.sm,
              child: _RetakeButton(label: retakeLabel, onPressed: onRetake),
            ),
          ],
        ),
      ),
    );
  }
}

class _RetakeButton extends StatelessWidget {
  const _RetakeButton({required this.label, required this.onPressed});

  final String label;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: AppColors.inverseSurface.withValues(alpha: 0.8),
      shape: const StadiumBorder(),
      child: InkWell(
        onTap: onPressed,
        customBorder: const StadiumBorder(),
        child: ConstrainedBox(
          constraints: const BoxConstraints(
            minHeight: AppSizes.minTouchTarget,
          ),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: AppSpacing.md),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(
                  Icons.photo_camera,
                  size: 18,
                  color: AppColors.inverseOnSurface,
                ),
                const SizedBox(width: AppSpacing.xs + 2),
                Text(
                  label,
                  style: AppTextStyles.labelMd.copyWith(
                    color: AppColors.inverseOnSurface,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}