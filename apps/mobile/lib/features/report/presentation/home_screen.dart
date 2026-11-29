import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_tokens.dart';
import '../../../core/widgets/app_header.dart';
import '../../../core/widgets/secondary_button.dart';
import '../../../providers.dart'; // imageSourceServiceProvider, reportDraftProvider
import '../presentation/report_draft_controller.dart';
import '../../report/domain/report_models.dart'; // ImageSource enum (adjust if named differently)

/// Landing screen: authority name + language toggle in the header,
/// big centered "Report a road problem" headline, two photo CTAs.
///
/// Both CTAs go through the existing ReportDraftController.pickPhoto(),
/// which already handles image_picker + analysis + navigation.
class HomeScreen extends ConsumerStatefulWidget {
  const HomeScreen({super.key});

  static const path = '/';

  @override
  ConsumerState<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends ConsumerState<HomeScreen> {
  bool _picking = false;

  Future<void> _pick(ImageSource source) async {
    if (_picking) return;
    setState(() => _picking = true);
    try {
      // Existing controller already: picks image, starts draft, triggers
      // analysis in parallel, and navigates to /review.
      await ref.read(reportDraftProvider.notifier).pickPhoto(source: source);
      if (!mounted) return;
      context.push('/review');
    } finally {
      if (mounted) setState(() => _picking = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.surface,
      appBar: AppHeader(
        // Home has no back button. Leading = brand + authority name.
        leading: const _AuthorityLockup(),
      ),
      body: SafeArea(
        top: false,
        child: Stack(
          children: [
            // Ambient decorative blobs (low-cost, no animation needed)
            Positioned(
              top: -96,
              right: -96,
              child: _Blob(
                size: 320,
                color: const Color(0xFFB1F0CE).withValues(alpha: 0.20),
              ),
            ),
            Positioned(
              bottom: -96,
              left: -96,
              child: _Blob(
                size: 320,
                color: AppColors.surfaceContainerHigh.withValues(alpha: 0.40),
              ),
            ),
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 340),
                child: Padding(
                  padding: const EdgeInsets.symmetric(
                    horizontal: AppSpacing.md,
                    vertical: AppSpacing.xl,
                  ),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      const _FocalIcon(),
                      const SizedBox(height: AppSpacing.lg),
                      Text(
                        'Report a road problem',
                        textAlign: TextAlign.center,
                        style: AppTextStyles.headlineLgMobile.copyWith(
                          color: AppColors.onSurface,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'No account needed.',
                        textAlign: TextAlign.center,
                        style: AppTextStyles.bodyMd.copyWith(
                          color: AppColors.onSurfaceVariant,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                      const SizedBox(height: AppSpacing.xl),
                      _PrimaryCta(
                        label: 'Take photo',
                        icon: Icons.photo_camera_outlined,
                        isLoading: _picking,
                        onPressed: _picking
                            ? null
                            : () => _pick(ImageSource.camera),
                      ),
                      const SizedBox(height: AppSpacing.md),
                      SecondaryButton(
                        label: 'Choose from gallery',
                        icon: Icons.photo_library_outlined,
                        isLoading: false,
                        onPressed: _picking
                            ? null
                            : () => _pick(ImageSource.gallery),
                      ),
                      const SizedBox(height: AppSpacing.lg),
                      const _TrustLine(),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

// ───────────────────────── Private sub-widgets ─────────────────────────

class _AuthorityLockup extends StatelessWidget {
  const _AuthorityLockup();

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text(
              'ROADWATCH',
              style: AppTextStyles.labelSm.copyWith(
                color: AppColors.secondary,
                letterSpacing: 1.4,
                fontWeight: FontWeight.w600,
              ),
            ),
            Text(
              'Municipal Services',
              style: AppTextStyles.headlineSm.copyWith(
                color: AppColors.primary,
                fontWeight: FontWeight.w700,
              ),
            ),
          ],
        ),
      ],
    );
  }
}

class _Blob extends StatelessWidget {
  const _Blob({required this.size, required this.color});
  final double size;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return IgnorePointer(
      child: Container(
        width: size,
        height: size,
        decoration: BoxDecoration(shape: BoxShape.circle, color: color),
      ),
    );
  }
}

class _FocalIcon extends StatelessWidget {
  const _FocalIcon();

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 88,
      height: 88,
      child: Stack(
        children: [
          // Outer card
          Container(
            width: 80,
            height: 80,
            decoration: const BoxDecoration(
              shape: BoxShape.circle,
              color: AppColors.surfaceLowest,
              boxShadow: [
                BoxShadow(
                  color: Color(0x14000000),
                  blurRadius: 8,
                  offset: Offset(0, 2),
                ),
              ],
            ),
            child: Center(
              child: Container(
                width: 56,
                height: 56,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: const Color(0xFFB1F0CE).withValues(alpha: 0.4),
                ),
                child: const Icon(
                  Icons.add_a_photo_outlined,
                  size: 32,
                  color: AppColors.secondary,
                ),
              ),
            ),
          ),
          // Small shield badge (top-right)
          Positioned(
            top: 0,
            right: 0,
            child: Container(
              width: 24,
              height: 24,
              decoration: const BoxDecoration(
                shape: BoxShape.circle,
                color: AppColors.primary,
              ),
              child: const Icon(
                Icons.shield_outlined,
                size: 14,
                color: AppColors.onPrimary,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _PrimaryCta extends StatelessWidget {
  const _PrimaryCta({
    required this.label,
    required this.icon,
    required this.onPressed,
    required this.isLoading,
  });

  final String label;
  final IconData icon;
  final VoidCallback? onPressed;
  final bool isLoading;

  @override
  Widget build(BuildContext context) {
    final disabled = onPressed == null || isLoading;
    return SizedBox(
      width: double.infinity,
      height: 54,
      child: ElevatedButton(
        onPressed: disabled ? null : onPressed,
        style: ElevatedButton.styleFrom(
          backgroundColor: AppColors.primary,
          foregroundColor: AppColors.onPrimary,
          disabledBackgroundColor: AppColors.primary.withValues(alpha: 0.4),
          disabledForegroundColor: AppColors.onPrimary.withValues(alpha: 0.7),
          elevation: 2,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(AppRadii.lg),
          ),
        ),
        child: isLoading
            ? const SizedBox(
                width: 22,
                height: 22,
                child: CircularProgressIndicator(
                  strokeWidth: 2.5,
                  color: AppColors.onPrimary,
                ),
              )
            : Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Icon(icon, size: 24, color: AppColors.onPrimary),
                  const SizedBox(width: AppSpacing.sm),
                  Text(
                    label,
                    style: AppTextStyles.labelLg.copyWith(
                      fontWeight: FontWeight.w600,
                      color: AppColors.onPrimary,
                    ),
                  ),
                ],
              ),
      ),
    );
  }
}

class _TrustLine extends StatelessWidget {
  const _TrustLine();

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        const Icon(
          Icons.verified_outlined,
          size: 16,
          color: AppColors.secondary,
        ),
        const SizedBox(width: AppSpacing.xs),
        Flexible(
          child: Text(
            'DIRECT DISPATCH INTEGRATION',
            textAlign: TextAlign.center,
            style: AppTextStyles.labelSm.copyWith(
              color: AppColors.secondary,
              letterSpacing: 1.0,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
      ],
    );
  }
}
