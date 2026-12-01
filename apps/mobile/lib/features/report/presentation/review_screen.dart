import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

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
import '../../../core/widgets/photo_preview.dart';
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

  @override
  Widget build(BuildContext context) {
    final draft = ref.watch(reportDraftProvider);
    final strings = ref.watch(stringsProvider);
    final controller = ref.read(reportDraftProvider.notifier);
    final image = draft.image;
    final submitError = draft.submitError;
    final hasNoDetections = draft.analysis?.hasDetections == false;

    return Scaffold(
      appBar: AppBar(title: const Text('Review report')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            if (draft.image != null)
              ClipRRect(
                borderRadius: BorderRadius.circular(12),
                child: Image.file(
                  draft.image!,
                  height: 240,
                  width: double.infinity,
                  fit: BoxFit.cover,
                ),
              ),
            const SizedBox(height: 16),
            _AnalysisSection(draft: draft, controller: controller),
            const SizedBox(height: 16),
            _LocationTile(draft: draft, controller: controller, ref: ref),
            const SizedBox(height: 16),
            TextFormField(
              initialValue: draft.notes,
              onChanged: controller.setNotes,
              maxLines: 3,
              maxLength: 500,
              decoration: const InputDecoration(labelText: 'Notes (optional)'),
            ),
            const SizedBox(height: 16),
            FilledButton(
              onPressed: draft.canSubmit ? controller.submit : null,
              child: submitting
                  ? const SizedBox(
                      height: 20,
                      width: 20,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Text('Submit report'),
            ),
            if (!draft.canSubmit && draft.submission == null)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(
                  !draft.hasLocation
                      ? 'A location is required to submit.'
                      : 'Waiting for the AI analysis.',
                  textAlign: TextAlign.center,
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _AnalysisSection extends StatelessWidget {
  final ReportDraftState draft;
  final ReportDraftController controller;

  const _AnalysisSection({required this.draft, required this.controller});

  @override
  Widget build(BuildContext context) {
    final analysis = draft.analysis;

    if (analysis == null || analysis.isLoading) {
      return const Card(
        child: Padding(
          padding: EdgeInsets.all(16),
          child: Row(
            children: [
              const Icon(
                Icons.edit_note,
                size: 18,
                color: AppColors.secondary,
              ),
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