import 'dart:io';

import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:roadwatch_mobile/core/widgets/detection_image.dart';

import '../../../app/router.dart';
import '../../../core/errors/error_messages.dart';
import '../../../core/services/image_source_service.dart';
import '../../../core/strings/fixed_strings.dart';
import '../../../core/theme/app_tokens.dart';
import '../../../core/widgets/ai_result_card.dart';
import '../../../core/widgets/app_card.dart';
import '../../../core/widgets/app_header.dart';
import '../../../core/widgets/inline_error_banner.dart';
import '../../../core/widgets/location_row.dart';
import '../../../core/widgets/primary_button.dart';
import '../../../core/widgets/sticky_action_bar.dart';
import '../../../providers.dart';
import 'report_draft_controller.dart';

class ReviewScreen extends ConsumerStatefulWidget {
  const ReviewScreen({super.key});

  @override
  ConsumerState<ReviewScreen> createState() => _ReviewScreenState();
}

class _ReviewScreenState extends ConsumerState<ReviewScreen> {
  late final TextEditingController _notesController;

  @override
  void initState() {
    super.initState();
    _notesController = TextEditingController(
      text: ref.read(reportDraftProvider).notes,
    );
  }

  @override
  void dispose() {
    _notesController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final controller = ref.read(reportDraftProvider.notifier);
    await controller.submit();
    if (!mounted) return;
    if (ref.read(reportDraftProvider).submitted != null) {
      context.go(AppRoutes.confirmation);
    }
  }

  String? _resolveHelperText(ReportDraftState draft, AppStrings strings) {
    if (draft.isAnalyzing) return strings.waitingForAnalysis;
    if (draft.analysisPhase == AnalysisPhase.failure) {
      return strings.fixIssueAbove;
    }
    if (draft.location.isChecking) return strings.locationChecking;
    if (!draft.location.isFound) return strings.locationRequiredShort;
    if (draft.analysis?.hasDetections == false) {
      return strings.noDetectionHelper;
    }
    return null;
  }

  List<DetectionBox> _detectionBoxes(ReportDraftState draft) {
    final analysis = draft.analysis;
    final detections = analysis?.detections;
    if (draft.isAnalyzing || analysis == null || detections == null) {
      return const [];
    }

    String tail(Object? o) => o == null ? '' : o.toString().split('.').last;
    String cap(String s) =>
        s.isEmpty ? s : '${s[0].toUpperCase()}${s.substring(1)}';

    final severity = cap(tail(analysis.severity));
    final boxes = <DetectionBox>[];

    for (final d in detections) {
      final bbox = d.bbox;
      if (bbox == null || bbox.length < 4) continue; // skip malformed boxes

      final rawClass = tail(d.classId);
      final className = (rawClass.isEmpty || int.tryParse(rawClass) != null)
          ? tail(analysis.damageCategory)
          : rawClass;

      boxes.add(
        DetectionBox(
          className: className,
          confidence: d.confidence,
          bbox: bbox,
          // Severity belongs to the whole analysis, so only the first box gets
          // a badge. Use `severity` for every box if you'd rather repeat it.
        ),
      );
    }
    return boxes;
  }

  @override
  Widget build(BuildContext context) {
    final draft = ref.watch(reportDraftProvider);
    final strings = ref.watch(stringsProvider);
    final controller = ref.read(reportDraftProvider.notifier);
    final image = draft.image;
    final submitError = draft.submitError;
    final hasNoDetections = draft.analysis?.hasDetections == false;

    return Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            AppHeader(title: strings.reviewTitle, onBack: () => context.pop()),
            Expanded(
              child: ListView(
                padding: const EdgeInsets.all(AppSpacing.md),
                children: [
                  if (image != null)
                    DetectionImage(
                      file: File(image.path),
                      detections: _detectionBoxes(draft),
                      retakeLabel: strings.retake,
                      onRetake: () => controller.pickPhoto(PhotoSource.camera),
                    ),
                  const SizedBox(height: AppSpacing.md),
                  AiResultCard(
                    draft: draft,
                    strings: strings,
                    onRetryAnalysis: controller.analyze,
                    onChooseAnotherPhoto: () =>
                        controller.pickPhoto(PhotoSource.gallery),
                    onRetake: () => controller.pickPhoto(PhotoSource.camera),
                  ),
                  const SizedBox(height: AppSpacing.md),
                  LocationRow(
                    location: draft.location,
                    strings: strings,
                    onRetry: controller.refreshLocation,
                    onOpenSettings: controller.openLocationSettings,
                  ),
                  const SizedBox(height: AppSpacing.md),
                  _NoteField(
                    controller: _notesController,
                    strings: strings,
                    onChanged: controller.updateNotes,
                  ),
                ],
              ),
            ),
            if (submitError != null)
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: AppSpacing.md),
                child: InlineErrorBanner(
                  message: messageForError(
                    submitError,
                    strings,
                    forSubmit: true,
                  ),
                  retryLabel: strings.tryAgain,
                  onRetry: _submit,
                ),
              ),
            StickyActionBar(
              helperText: _resolveHelperText(draft, strings),
              child: PrimaryButton(
                label: draft.isSubmitting
                    ? strings.submittingReport
                    : hasNoDetections
                    ? strings.submitAnyway
                    : strings.submitReport,
                isLoading: draft.isSubmitting,
                onPressed: draft.canSubmit ? _submit : null,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _NoteField extends StatelessWidget {
  const _NoteField({
    required this.controller,
    required this.strings,
    required this.onChanged,
  });

  final TextEditingController controller;
  final AppStrings strings;
  final ValueChanged<String> onChanged;

  @override
  Widget build(BuildContext context) {
    return AppCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.edit_note, size: 18, color: AppColors.secondary),
              const SizedBox(width: AppSpacing.sm),
              Text(strings.noteLabel, style: AppTextStyles.labelLg),
            ],
          ),
          const SizedBox(height: AppSpacing.sm),
          TextField(
            controller: controller,
            onChanged: onChanged,
            maxLength: kMaxDescriptionLength,
            minLines: 2,
            maxLines: 4,
            style: AppTextStyles.bodyMd,
            decoration: InputDecoration(
              hintText: strings.noteHint,
              hintStyle: AppTextStyles.bodyMd.copyWith(
                color: AppColors.outline,
              ),
              counterStyle: AppTextStyles.dataMono,
              filled: true,
              fillColor: AppColors.surfaceLow,
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(AppRadius.small),
                borderSide: BorderSide.none,
              ),
              focusedBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(AppRadius.small),
                borderSide: const BorderSide(
                  color: AppColors.secondary,
                  width: 2,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
