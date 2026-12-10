import 'dart:developer';

import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/config.dart';
import '../../../app/router.dart';
import '../../../core/services/image_source_service.dart';
import '../../../core/theme/app_tokens.dart';
import '../../../core/widgets/app_header.dart';
import '../../../core/widgets/primary_button.dart';
import '../../../core/widgets/secondary_button.dart';
import '../../../providers.dart';
import 'report_draft_controller.dart';

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  Future<void> _pickPhoto(
    BuildContext context,
    WidgetRef ref,
    PhotoSource source,
  ) async {
    final controller = ref.read(reportDraftProvider.notifier);
    final picked = await controller.pickPhoto(source);
    if (!context.mounted) return;

    if (picked) {
      await context.push(AppRoutes.review);
      return;
    }
    if (ref.read(reportDraftProvider).pickerFailed) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(ref.read(stringsProvider).photoPickFailed)),
      );
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final strings = ref.watch(stringsProvider);

    return Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            const AppHeader(title: AppConfig.authorityName),
            Expanded(
              child: Center(
                child: SingleChildScrollView(
                  padding: const EdgeInsets.all(AppSpacing.lg),
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 340),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const _FocalIcon(),
                        const SizedBox(height: AppSpacing.lg),
                        Text(
                          strings.homeHeadline,
                          textAlign: TextAlign.center,
                          style: AppTextStyles.headlineLg,
                        ),
                        const SizedBox(height: AppSpacing.xs),
                        Text(
                          strings.homeSubline,
                          style: AppTextStyles.bodyMd.copyWith(
                            color: AppColors.onSurfaceVariant,
                          ),
                        ),
                        const SizedBox(height: AppSpacing.xl),
                        PrimaryButton(
                          label: strings.takePhoto,
                          icon: Icons.photo_camera,
                          onPressed: () =>
                              _pickPhoto(context, ref, PhotoSource.camera),
                        ),
                        const SizedBox(height: AppSpacing.md),
                        SecondaryButton(
                          label: strings.chooseFromGallery,
                          icon: Icons.photo_library,
                          onPressed: () => {
                            log('Gallery button pressed'),
                            _pickPhoto(context, ref, PhotoSource.gallery),
                          },
                        ),
                      ],
                    ),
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

class _FocalIcon extends StatelessWidget {
  const _FocalIcon();

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 80,
      height: 80,
      decoration: BoxDecoration(
        color: AppColors.secondaryContainer.withValues(alpha: 0.5),
        shape: BoxShape.circle,
      ),
      child: const Icon(
        Icons.add_a_photo,
        size: 34,
        color: AppColors.secondary,
      ),
    );
  }
}
