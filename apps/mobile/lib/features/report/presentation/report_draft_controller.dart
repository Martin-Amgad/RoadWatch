import 'dart:io';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart' show ImageSource;

import '../../../app/router.dart' show AppRoutes;
import '../../../core/errors/app_exception.dart'
    show AnalysisExpiredException, AppException;
import '../../../core/services/location_service.dart';
import '../../../providers.dart'
    show imageSourceServiceProvider, locationServiceProvider, reportRepositoryProvider;
import '../domain/report_models.dart';

/// Immutable snapshot of the in-memory report draft.
///
/// Shape matches the final architecture §6:
///  - [image]      local File from image_picker
///  - [location]   sealed LocationResult (never null; starts as pending)
///  - [analysis]   AsyncValue<AnalysisResult> (starts as loading on pick)
///  - [submission] nullable AsyncValue<SubmittedReport> (null until submit)
///  - [notes]      optional user text (trimmed before submit)
///  - [pickerError] surfaced when camera/gallery fails
class ReportDraftState {
  const ReportDraftState({
    this.image,
    this.location = const LocationUnavailable(),
    this.analysis = const AsyncValue<AnalysisResult>.loading(),
    this.submission,
    this.notes,
    this.pickerError,
  });

  final File? image;
  final LocationResult location;
  final AsyncValue<AnalysisResult> analysis;
  final AsyncValue<SubmittedReport>? submission;
  final String? notes;
  final Object? pickerError;

  bool get canSubmit =>
      image != null &&
      location is LocationFound &&
      !analysis.isLoading &&
      !analysis.hasError &&
      (submission?.isLoading ?? false) == false;

  ReportDraftState copyWith({
    File? image,
    LocationResult? location,
    AsyncValue<AnalysisResult>? analysis,
    AsyncValue<SubmittedReport>? submission,
    String? notes,
    Object? pickerError,
    bool clearSubmission = false,
    bool clearPickerError = false,
  }) {
    return ReportDraftState(
      image: image ?? this.image,
      location: location ?? this.location,
      analysis: analysis ?? this.analysis,
      submission: clearSubmission ? null : (submission ?? this.submission),
      notes: notes ?? this.notes,
      pickerError: clearPickerError ? null : (pickerError ?? this.pickerError),
    );
  }
}

/// Owns the in-memory report draft. Coordinates:
///  - image picking
///  - parallel analysis + location lookup
///  - submission with one-shot expired-analysis recovery
///  - navigation to /review and /confirmation
class ReportDraftController extends Notifier<ReportDraftState> {
  @override
  ReportDraftState build() => const ReportDraftState();

  // ─── Public API (called by screens) ──────────────────────────────────

  /// Picks a photo from camera or gallery, resets transient draft state,
  /// keeps prior notes/location, then starts analysis + location in parallel.
  /// Navigates to /review as soon as the image is chosen (architecture §5.3).
  Future<void> pickPhoto({ImageSource? source}) async {
    final src = source ?? ImageSource.camera;
    final picker = ref.read(imageSourceServiceProvider);

    try {
      final file = await picker.pickImage(source: src);
      if (file == null) return; // user cancelled — leave draft untouched

      // Reset analysis + submission but preserve notes and last location.
      state = state.copyWith(
        image: file,
        analysis: const AsyncValue<AnalysisResult>.loading(),
        clearSubmission: true,
        clearPickerError: true,
      );

      // Navigate immediately so the review screen can show loading state.
      _goToReview();

      // Kick off analysis + location in parallel (do not await serially).
      unawaited(_analyze(file));
      unawaited(_lookupLocation());
    } catch (e) {
      state = state.copyWith(pickerError: e);
    }
  }

  /// Re-runs analysis on the current image (State D "Try again").
  Future<void> retryAnalysis() async {
    final image = state.image;
    if (image == null) return;
    state = state.copyWith(
      analysis: const AsyncValue<AnalysisResult>.loading(),
    );
    await _analyze(image);
  }

  /// Re-runs location lookup (State E "Retry").
  Future<void> retryLocation() async {
    state = state.copyWith(location: const LocationPending());
    await _lookupLocation();
  }

  /// Opens system app settings for the location permission (State E).
  Future<void> openLocationSettings() async {
    await ref.read(locationServiceProvider).openAppSettings();
  }

  /// Persists the optional note in draft state (called on every keystroke).
  void setNotes(String? notes) {
    state = state.copyWith(notes: notes);
  }

  /// Submits the report. Handles one-shot expired-analysis recovery (§5.7).
  /// On success, the router's /confirmation guard sees submission.hasValue.
  Future<void> submit() async {
    final image = state.image;
    final location = state.location;
    if (image == null || location is! LocationFound) return;
    if (state.analysis.valueOrNull == null) return;

    final analysis = state.analysis.valueOrNull!;
    final trimmedNotes = _trimOrNull(state.notes);

    state = state.copyWith(
      submission: const AsyncValue<SubmittedReport>.loading(),
    );

    final repo = ref.read(reportRepositoryProvider);

    try {
      final result = await repo.submit(
        ReportSubmission(
          analysisId: analysis.analysisId,
          latitude: location.coordinates.latitude,
          longitude: location.coordinates.longitude,
          notes: trimmedNotes,
        ),
      );
      state = state.copyWith(submission: AsyncValue.data(result));
      // Router redirect to /confirmation fires because submission.hasValue.
    } on AnalysisExpiredException {
      // One-shot recovery: re-analyze the same image, then retry submission.
      await _reanalyzeAndRetrySubmit(image, trimmedNotes);
    } catch (e, st) {
      state = state.copyWith(submission: AsyncValue.error(e, st));
    }
  }

  /// Clears the draft after "Report another problem".
  void reset() {
    state = const ReportDraftState();
  }

  // ─── Internals ───────────────────────────────────────────────────────

  Future<void> _analyze(File file) async {
    final repo = ref.read(reportRepositoryProvider);
    try {
      final result = await repo.analyze(file);
      if (state.image != file) return; // user re-picked; discard stale result
      state = state.copyWith(analysis: AsyncValue.data(result));
    } catch (e, st) {
      if (state.image != file) return;
      state = state.copyWith(analysis: AsyncValue.error(e, st));
    }
  }

  Future<void> _lookupLocation() async {
    final service = ref.read(locationServiceProvider);
    final result = await service.getCurrentLocation();
    state = state.copyWith(location: result);
  }

  Future<void> _reanalyzeAndRetrySubmit(
    File image,
    String? notes,
  ) async {
    final repo = ref.read(reportRepositoryProvider);
    try {
      // Re-analyze the same image to obtain a fresh analysis_id.
      final freshAnalysis = await repo.analyze(image);
      if (state.image != image) return;

      state = state.copyWith(analysis: AsyncValue.data(freshAnalysis));

      final location = state.location;
      if (location is! LocationFound) {
        state = state.copyWith(
          submission: AsyncValue.error(
            AppException('Location lost during recovery.'),
            StackTrace.current,
          ),
        );
        return;
      }

      final result = await repo.submit(
        ReportSubmission(
          analysisId: freshAnalysis.analysisId,
          latitude: location.coordinates.latitude,
          longitude: location.coordinates.longitude,
          notes: notes,
        ),
      );
      state = state.copyWith(submission: AsyncValue.data(result));
    } catch (e, st) {
      // Second expiry is surfaced as an error; do not loop.
      state = state.copyWith(submission: AsyncValue.error(e, st));
    }
  }

  void _goToReview() {
    final ctx = ref.read(routerProvider).routerDelegate.navigatorKey
        .currentContext;
    if (ctx != null && ctx.mounted) {
      ctx.push(AppRoutes.review);
    }
  }

  String? _trimOrNull(String? s) {
    if (s == null) return null;
    final t = s.trim();
    return t.isEmpty ? null : t;
  }
}

final reportDraftProvider =
    NotifierProvider<ReportDraftController, ReportDraftState>(
  ReportDraftController.new,
);

// Small local helper so we don't import package:async just for this.
void unawaited(Future<void> future) {}