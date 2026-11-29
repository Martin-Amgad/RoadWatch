import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/services/location_service.dart'
    show
        LocationFound,
        LocationResult;
import '../../../core/theme/app_tokens.dart';
import '../../../core/widgets/ai_result_card.dart';
import '../../../core/widgets/app_header.dart';
import '../../../core/widgets/inline_error_banner.dart';
import '../../../core/widgets/location_row.dart';
import '../../../core/widgets/photo_preview.dart';
import '../../../core/widgets/severity_chip.dart';
import '../../../core/widgets/sticky_action_bar.dart';
import '../../../providers.dart';
import '../domain/report_models.dart' show AnalysisResult, Severity;
import 'report_draft_controller.dart';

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
    ref.read(reportDraftProvider.notifier).pickPhoto();
  }

  void _onRetryAnalysis() {
    ref.read(reportDraftProvider.notifier).retryAnalysis();
  }

  void _onChooseAnother() {
    ref.read(reportDraftProvider.notifier).pickPhoto();
  }

  void _onRetryLocation() {
    ref.read(reportDraftProvider.notifier).retryLocation();
  }

  void _onOpenSettings() {
    ref.read(reportDraftProvider.notifier).openLocationSettings();
  }

  void _onSubmit() {
    final notes = _noteCtrl.text.trim();
    ref
        .read(reportDraftProvider.notifier)
        .setNotes(notes.isEmpty ? null : notes);
    ref.read(reportDraftProvider.notifier).submit();
  }

  // ─── Build ─────────────────────────────────────────────────────────────

  @override
  Widget build(BuildContext context) {
    final draft = ref.watch(reportDraftProvider);

    final analysis = draft.analysis;
    final locationOk = draft.location is LocationFound;
    final locationError = !locationOk &&
        draft.location is! LocationFound;
    final submission = draft.submission;
    final submissionLoading = submission?.isLoading ?? false;
    final submissionError = submission?.hasError ?? false;

    final state = _deriveState(
      analysisLoading: analysis.isLoading,
      analysisError: analysis.hasError,
      analysisValue: analysis.valueOrNull,
      locationOk: locationOk,
      locationError: locationError,
      submissionLoading: submissionLoading,
      submissionError: submissionError,
    );

    return Scaffold(
      backgroundColor: AppColors.surface,
      appBar: AppHeader(
        leading: IconButton(
          onPressed: () => Navigator.maybePop(context),
          icon: const Icon(Icons.arrow_back,
              color: AppColors.onSurface, size: 22),
          tooltip: 'Go back',
        ),
        title: const _ReviewTitle(),
      ),
      body: Column(
        children: [
          Expanded(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(AppSpacing.md),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  if (draft.image != null)
                    PhotoPreview(image: draft.image!, onRetake: _onRetake)
                  else
                    const _PhotoPlaceholder(),
                  const SizedBox(height: AppSpacing.md),
                  _buildAiCard(state, analysis),
                  const SizedBox(height: AppSpacing.md),
                  _buildLocationRow(state, draft.location),
                  const SizedBox(height: AppSpacing.md),
                  _buildNoteField(),
                ],
              ),
            ),
          ),
          if (state == _ReviewState.submissionFailed)
            Padding(
              padding: const EdgeInsets.fromLTRB(
                AppSpacing.md,
                0,
                AppSpacing.md,
                AppSpacing.sm,
              ),
              child: InlineErrorBanner(
                message:
                    'Could not submit. Check your connection and try again.',
                onRetry: _onSubmit,
              ),
            ),
          _buildActionBar(state),
        ],
      ),
    );
  }

  // ─── AI card switch ────────────────────────────────────────────────────

  Widget _buildAiCard(
      _ReviewState state, AsyncValue<AnalysisResult> analysis) {
    switch (state) {
      case _ReviewState.analyzing:
        return AiResultCard.loading();

      case _ReviewState.analysisError:
        return AiResultCard.error(
          message: 'The server took too long to respond. Please try again.',
          onRetry: _onRetryAnalysis,
          onChooseAnother: _onChooseAnother,
        );

      case _ReviewState.detected:
      case _ReviewState.locationBlocked:
      case _ReviewState.submitting:
      case _ReviewState.submissionFailed:
        final result = analysis.valueOrNull;
        final first = (result?.detections.isNotEmpty ?? false)
            ? result!.detections.first
            : null;
        return AiResultCard.detected(
          category: first?.category ?? 'Pothole',
          confidence: first?.confidence ?? 0.0,
          severity: _mapSeverity(result?.severity),
        );

      case _ReviewState.noDetection:
        return AiResultCard.noDetection(onRetake: _onRetake);
    }
  }

  SeverityLevel _mapSeverity(Severity? severity) {
    switch (severity) {
      case Severity.high:
        return SeverityLevel.high;
      case Severity.medium:
        return SeverityLevel.medium;
      case Severity.low:
        return SeverityLevel.low;
      case Severity.none:
      case null:
        return SeverityLevel.none;
    }
  }

  // ─── Location row switch ──────────────────────────────────────────────

  Widget _buildLocationRow(_ReviewState state, LocationResult location) {
    if (location is LocationFound) {
      return LocationRow.ready(
        coordinates:
            '${location.coordinates.latitude.toStringAsFixed(5)}, '
            '${location.coordinates.longitude.toStringAsFixed(5)}',
      );
    }
    return LocationRow.error(
      onRetry: _onRetryLocation,
      onOpenSettings: _onOpenSettings,
    );
  }

  // ─── Note field ───────────────────────────────────────────────────────

  Widget _buildNoteField() {
    return Container(
      padding: const EdgeInsets.all(AppSpacing.md),
      decoration: BoxDecoration(
        color: AppColors.surfaceLowest,
        borderRadius: BorderRadius.circular(AppRadii.lg),
        border: Border.all(color: AppColors.outlineVariant),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.edit_note,
                  size: 18, color: AppColors.secondary),
              const SizedBox(width: 6),
              Expanded(
                child:
                    Text('Add a note (optional)', style: AppTextStyles.labelLg),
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
            onChanged: (value) {
              ref.read(reportDraftProvider.notifier).setNotes(
                    value.trim().isEmpty ? null : value,
                  );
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
    required AnalysisResult? analysisValue,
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
    return (analysisValue?.hasDetections ?? false)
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