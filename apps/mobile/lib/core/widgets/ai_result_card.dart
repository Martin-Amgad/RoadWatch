import 'dart:ui' show FontFeature;

import 'package:flutter/material.dart';
import '../theme/app_tokens.dart';
import 'ai_disclaimer.dart';
import 'severity_chip.dart';

/// One widget, five variants. Caller decides which factory to use.
class AiResultCard extends StatelessWidget {
  const AiResultCard._({
    required this.child,
    this.accent = AppColors.secondary,
  });

  factory AiResultCard.loading() => AiResultCard._(child: const _LoadingBody());

  factory AiResultCard.detected({
    required String category,
    required double confidence,
    required SeverityLevel severity,
  }) =>
      AiResultCard._(
        child: _DetectedBody(
          category: category,
          confidence: confidence,
          severity: severity,
        ),
      );

  factory AiResultCard.noDetection({
    required VoidCallback onRetake,
  }) =>
      AiResultCard._(child: _NoDetectionBody(onRetake: onRetake));

  factory AiResultCard.error({
    required String message,
    required VoidCallback onRetry,
    required VoidCallback onChooseAnother,
  }) =>
      AiResultCard._(
        accent: AppColors.error,
        child: _ErrorBody(
          message: message,
          onRetry: onRetry,
          onChooseAnother: onChooseAnother,
        ),
      );

  final Widget child;
  final Color accent;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(AppSpacing.md),
      decoration: BoxDecoration(
        color: AppColors.surfaceLowest,
        borderRadius: BorderRadius.circular(AppRadii.lg),
        border: Border.all(color: AppColors.outlineVariant),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 3,
            height: 44,
            decoration: BoxDecoration(
              color: accent,
              borderRadius: BorderRadius.circular(2),
            ),
          ),
          const SizedBox(width: AppSpacing.md),
          Expanded(child: child),
        ],
      ),
    );
  }
}

class _LoadingBody extends StatelessWidget {
  const _LoadingBody();

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: const [
            SizedBox(
              width: 20,
              height: 20,
              child: CircularProgressIndicator(
                strokeWidth: 2.4,
                color: AppColors.secondary,
              ),
            ),
            SizedBox(width: 10),
            Expanded(
              child: Text('Analyzing your photo…',
                  style: TextStyle(
                    fontFamily: 'Inter',
                    fontSize: 16,
                    fontWeight: FontWeight.w600,
                    color: AppColors.onSurface,
                  )),
            ),
          ],
        ),
        const SizedBox(height: 6),
        Text(
          'The server may be waking up.',
          style: AppTextStyles.bodySm
              .copyWith(color: AppColors.onSurfaceVariant),
        ),
      ],
    );
  }
}

class _DetectedBody extends StatelessWidget {
  const _DetectedBody({
    required this.category,
    required this.confidence,
    required this.severity,
  });

  final String category;
  final double confidence;
  final SeverityLevel severity;

  @override
  Widget build(BuildContext context) {
    final pct = (confidence * 100).round();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('CLASSIFICATION',
                      style: AppTextStyles.labelSm
                          .copyWith(letterSpacing: 1.2)),
                  const SizedBox(height: 2),
                  Text(category,
                      style: AppTextStyles.headlineLgMobile
                          .copyWith(color: AppColors.onSurface)),
                ],
              ),
            ),
            SeverityChip(level: severity),
          ],
        ),
        const SizedBox(height: AppSpacing.sm),
        Container(
          padding: const EdgeInsets.symmetric(
              horizontal: AppSpacing.sm, vertical: 6),
          decoration: BoxDecoration(
            color: AppColors.surfaceContainerLow,
            borderRadius: BorderRadius.circular(AppRadii.md),
          ),
          child: Row(
            children: [
              Text('Confidence',
                  style: AppTextStyles.labelSm
                      .copyWith(color: AppColors.onSurfaceVariant)),
              const Spacer(),
              Text('$pct%',
                  style: AppTextStyles.headlineSm.copyWith(
                    color: AppColors.onSurface,
                    fontFeatures: const [FontFeature.tabularFigures()],
                  )),
            ],
          ),
        ),
        const SizedBox(height: AppSpacing.sm),
        const AiDisclaimer(),
      ],
    );
  }
}

class _NoDetectionBody extends StatelessWidget {
  const _NoDetectionBody({required this.onRetake});

  final VoidCallback onRetake;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Expanded(
              child: Text('No supported road damage detected.',
                  style: AppTextStyles.headlineSm
                      .copyWith(color: AppColors.onSurface)),
            ),
            const SeverityChip(level: SeverityLevel.none),
          ],
        ),
        const SizedBox(height: AppSpacing.sm),
        SizedBox(
          width: double.infinity,
          height: 44,
          child: OutlinedButton.icon(
            onPressed: onRetake,
            icon: const Icon(Icons.photo_camera_outlined, size: 18),
            label: const Text('Retake'),
            style: OutlinedButton.styleFrom(
              foregroundColor: AppColors.onSurface,
              side: const BorderSide(color: AppColors.outlineVariant),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(AppRadii.md),
              ),
            ),
          ),
        ),
        const SizedBox(height: AppSpacing.sm),
        const AiDisclaimer(),
      ],
    );
  }
}

class _ErrorBody extends StatelessWidget {
  const _ErrorBody({
    required this.message,
    required this.onRetry,
    required this.onChooseAnother,
  });

  final String message;
  final VoidCallback onRetry;
  final VoidCallback onChooseAnother;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Container(
              width: 32,
              height: 32,
              decoration: const BoxDecoration(
                shape: BoxShape.circle,
                color: AppColors.errorContainer,
              ),
              child: const Icon(Icons.warning_amber_rounded,
                  size: 18, color: AppColors.error),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Text('Analysis failed',
                  style: AppTextStyles.headlineSm.copyWith(
                    color: AppColors.onSurface,
                  )),
            ),
          ],
        ),
        const SizedBox(height: AppSpacing.sm),
        Text(message,
            style: AppTextStyles.bodyMd
                .copyWith(color: AppColors.onSurfaceVariant)),
        const SizedBox(height: AppSpacing.md),
        SizedBox(
          width: double.infinity,
          height: 44,
          child: ElevatedButton.icon(
            onPressed: onRetry,
            icon: const Icon(Icons.refresh, size: 18),
            label: const Text('Try again'),
            style: ElevatedButton.styleFrom(
              backgroundColor: AppColors.primary,
              foregroundColor: AppColors.onPrimary,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(AppRadii.md),
              ),
            ),
          ),
        ),
        const SizedBox(height: AppSpacing.sm),
        SizedBox(
          width: double.infinity,
          height: 44,
          child: OutlinedButton.icon(
            onPressed: onChooseAnother,
            icon: const Icon(Icons.photo_library_outlined, size: 18),
            label: const Text('Choose another photo'),
            style: OutlinedButton.styleFrom(
              foregroundColor: AppColors.onSurface,
              side: const BorderSide(color: AppColors.outlineVariant),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(AppRadii.md),
              ),
            ),
          ),
        ),
      ],
    );
  }
}