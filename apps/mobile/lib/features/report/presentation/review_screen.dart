import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_tokens.dart';
import '../../../core/widgets/ai_result_card.dart';
import '../../../core/widgets/app_header.dart';
import '../../../core/widgets/inline_error_banner.dart';
import '../../../core/widgets/location_row.dart';
import '../../../core/widgets/photo_preview.dart';
import '../../../core/widgets/severity_chip.dart';
import '../../../core/widgets/sticky_action_bar.dart';
import '../../../providers.dart';
import '../presentation/report_draft_controller.dart';

/// Review screen — one widget, six visual states driven by
/// [ReportDraftState]. Global block authority: no footer bar,
/// one full-width primary button at the bottom.
class ReviewScreen extends ConsumerStatefulWidget {
  const ReviewScreen({super.key});

  static const path = '/review';

  @override
  ConsumerState<ReviewScreen> createState() => _ReviewScreenState();
}

class _ReviewScreenState extends ConsumerState<ReviewScreen> {
  late final TextEditingController _noteCtrl;

  @override
  void initState() {
    super.initState();
    // Seed the field with the current draft notes.
    // TODO(api): replace `notes` with the real field name from ReportDraftState.
    final notes = ref.read(reportDraftProvider).notes ?? '';
    _noteCtrl = TextEditingController(text: notes);
  }

  @override
  void dispose() {
    _noteCtrl.dispose();
    super.dispose();
  }

  // ─── Actions ───────────────────────────────────────────────────────────

  void _onRetake() {
    // TODO(api): call controller's retake / pickPhoto again.
    // e.g. ref.read(reportDraftProvider.notifier).retake();
  }

  void _onRetryAnalysis() {
    // TODO(api): ref.read(reportDraftProvider.notifier).retryAnalysis();
  }

  void _onChooseAnother() {
    // TODO(api): open gallery picker again — controller method.
  }

  void _onRetryLocation() {
    // TODO(api): ref.read(reportDraftProvider.notifier).retryLocation();
  }

  void _onOpenSettings() {
    // TODO(api): ref.read(reportDraftProvider.notifier).openLocationSettings();
    // Or Geolocator.openAppSettings() / openLocationSettings().
  }

  void _onSubmit() {
    final notes = _noteCtrl.text.trim();
    // TODO(api): replace with real method signature.
    // e.g. ref.read(reportDraftProvider.notifier)
    //        .submit(notes: notes.isEmpty ? null : notes);
    // NOTE: we do NOT navigate here — router guard + controller handle it.
  }

  // ─── Build ─────────────────────────────────────────────────────────────

  @override
  Widget build(BuildContext context) {
    final draft = ref.watch(reportDraftProvider);

    // Derive the visual state from existing state fields.
    // TODO(api): replace `analysis`, `locationResult`, `submission`
    // with the real field names in ReportDraftState.
    final analysis = draft.analysis;
    final locationOk = draft.locationResult != null;
    final locationError = !locationOk && draft.locationErrorMessage != null;
    final submission = draft.submission;

    final state = _deriveState(
      analysisLoading: analysis.isLoading,
      analysisError: analysis.hasError,
      analysisValue: analysis.valueOrNull,
      locationOk: locationOk,
      locationError: locationError,
      submissionLoading: submission.isLoading,
      submissionError: submission.hasError,
    );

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
              const Icon(Icons.edit_note,
                  size: 18, color: AppColors.secondary),
              const SizedBox(width: 6),
              Expanded(
                child: Text('Add a note (optional)',
                    style: AppTextStyles.labelLg),
              ),
              ValueListenableBuilder<TextEditingValue>(
                valueListenable: _noteCtrl,
                builder: (_, value, __) => Text(
                  '${value.text.length}/500',
                  style: AppTextStyles.labelSm
                      .copyWith(color: AppColors.onSurfaceVariant),
                ),
              ),
            ],
          ),
          const SizedBox(height: AppSpacing.sm),
          TextField(
            controller: _noteCtrl,
            maxLength: 500,
            maxLines: 3,
            minLines: 1,
            decoration: InputDecoration(
              counterText: '',
              hintText: 'Add context (optional)',
              hintStyle: AppTextStyles.bodyMd
                  .copyWith(color: AppColors.outlineVariant),
              filled: true,
              fillColor: AppColors.surfaceContainerLow,
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(AppRadii.md),
                borderSide: BorderSide.none,
              ),
              focusedBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(AppRadii.md),
                borderSide:
                    const BorderSide(color: AppColors.secondary, width: 1.5),
              ),
              contentPadding: const EdgeInsets.all(12),
            ),
            style: AppTextStyles.bodyMd,
            onChanged: (_) {
              // TODO(api): persist notes into draft state as user types.
              // ref.read(reportDraftProvider.notifier).setNotes(value);
            },
          ),
        ],
      ),
    );
  }

  // ─── Action bar switch ─────────────────────────────────────────────────

  Widget _buildActionBar(_ReviewState state) {
    switch (state) {
      case _ReviewState.analyzing:
        return const StickyActionBar(
          label: 'Submit report',
          onPressed: null,
          helper: 'Waiting for the analysis',
        );

      case _ReviewState.analysisError:
        return const StickyActionBar(
          label: 'Submit report',
          onPressed: null,
          helper: 'Waiting for the analysis',
        );

      case _ReviewState.detected:
        return StickyActionBar(
          label: 'Submit report',
          onPressed: _onSubmit,
          icon: Icons.send_outlined,
        );

      case _ReviewState.noDetection:
        return StickyActionBar(
          label: 'Submit anyway',
          onPressed: _onSubmit,
          icon: Icons.send_outlined,
        );

      case _ReviewState.locationBlocked:
        return const StickyActionBar(
          label: 'Submit report',
          onPressed: null,
          helper: 'Location required',
        );

      case _ReviewState.submitting:
        return const StickyActionBar(
          label: 'Submitting report…',
          onPressed: null,
          isLoading: true,
        );

      case _ReviewState.submissionFailed:
        return StickyActionBar(
          label: 'Submit report',
          onPressed: _onSubmit,
          icon: Icons.send_outlined,
        );
    }
  }

  // ─── State derivation ──────────────────────────────────────────────────

  _ReviewState _deriveState({
    required bool analysisLoading,
    required bool analysisError,
    required dynamic analysisValue,
    required bool locationOk,
    required bool locationError,
    required bool submissionLoading,
    required bool submissionError,
  }) {
    if (submissionLoading) return _ReviewState.submitting;
    if (submissionError) return _ReviewState.submissionFailed;
    if (analysisLoading) return _ReviewState.analyzing;
    if (analysisError) return _ReviewState.analysisError;
    if (locationError || !locationOk) return _ReviewState.locationBlocked;
    // TODO(api): use `analysisValue.hasDetections` when the real field exists.
    final hasDetections =
        (analysisValue?.detections?.isNotEmpty ?? false) as bool;
    return hasDetections
        ? _ReviewState.detected
        : _ReviewState.noDetection;
  }
}

enum _ReviewState {
  analyzing,
  detected,
  noDetection,
  analysisError,
  locationBlocked,
  submitting,
  submissionFailed,
}

// ─── Header title + photo placeholder ───────────────────────────────────

class _ReviewTitle extends StatelessWidget {
  const _ReviewTitle();

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 8),
      child: Text(
        'Review report',
        style: AppTextStyles.headlineSm.copyWith(
          color: AppColors.onSurface,
          fontWeight: FontWeight.w600,
        ),
      ),
    );
  }
}

class _PhotoPlaceholder extends StatelessWidget {
  const _PhotoPlaceholder();

  @override
  Widget build(BuildContext context) {
    return AspectRatio(
      aspectRatio: 16 / 10,
      child: Container(
        decoration: BoxDecoration(
          color: AppColors.surfaceContainerHigh,
          borderRadius: BorderRadius.circular(AppRadii.xl),
        ),
        child: const Center(
          child: Icon(Icons.image_outlined,
              size: 32, color: AppColors.onSurfaceVariant),
        ),
      ),
    );
  }
}