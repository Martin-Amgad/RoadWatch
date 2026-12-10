import 'dart:async';
import 'dart:developer';
import 'dart:io';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/errors/app_exception.dart';
import '../../../core/services/image_source_service.dart';
import '../../../core/services/location_service.dart';
import '../../../providers.dart';
import '../domain/report_models.dart';
import '../domain/report_repository.dart';

enum AnalysisPhase { idle, loading, success, failure }

const Object _unset = Object();

class ReportDraftState {
  const ReportDraftState({
    this.image,
    this.location = const LocationResult.checking(),
    this.analysisPhase = AnalysisPhase.idle,
    this.analysis,
    this.analysisError,
    this.notes = '',
    this.isSubmitting = false,
    this.submitError,
    this.submitted,
    this.pickerFailed = false,
  });

  final File? image;
  final LocationResult location;
  final AnalysisPhase analysisPhase;
  final AnalysisResult? analysis;
  final AppException? analysisError;
  final String notes;
  final bool isSubmitting;
  final AppException? submitError;
  final SubmittedReport? submitted;
  final bool pickerFailed;

  bool get isAnalyzing =>
      analysisPhase == AnalysisPhase.idle ||
      analysisPhase == AnalysisPhase.loading;

  bool get canSubmit =>
      image != null &&
      analysisPhase == AnalysisPhase.success &&
      analysis != null &&
      location.isFound &&
      !isSubmitting;

  ReportDraftState copyWith({
    LocationResult? location,
    AnalysisPhase? analysisPhase,
    Object? analysis = _unset,
    Object? analysisError = _unset,
    String? notes,
    bool? isSubmitting,
    Object? submitError = _unset,
    Object? submitted = _unset,
    bool? pickerFailed,
  }) {
    return ReportDraftState(
      image: image,
      location: location ?? this.location,
      analysisPhase: analysisPhase ?? this.analysisPhase,
      analysis: identical(analysis, _unset)
          ? this.analysis
          : analysis as AnalysisResult?,
      analysisError: identical(analysisError, _unset)
          ? this.analysisError
          : analysisError as AppException?,
      notes: notes ?? this.notes,
      isSubmitting: isSubmitting ?? this.isSubmitting,
      submitError: identical(submitError, _unset)
          ? this.submitError
          : submitError as AppException?,
      submitted: identical(submitted, _unset)
          ? this.submitted
          : submitted as SubmittedReport?,
      pickerFailed: pickerFailed ?? this.pickerFailed,
    );
  }
}

class ReportDraftController extends Notifier<ReportDraftState> {
  int _imageGeneration = 0;

  @override
  ReportDraftState build() => const ReportDraftState();

  ReportRepository get _repository => ref.read(reportRepositoryProvider);

  Future<bool> pickPhoto(PhotoSource source) async {
    final File? image;
    try {
      image = await ref.read(imageSourceServiceProvider).pick(source);
    } on Exception {
      state = state.copyWith(pickerFailed: true);
      return false;
    }
    if (image == null) return false;

    _imageGeneration++;
    state = ReportDraftState(image: image, notes: state.notes);
    unawaited(analyze());
    unawaited(refreshLocation());
    return true;
  }

  Future<void> analyze() async {
    log('Starting analysis');
    final image = state.image;
    if (image == null) return;
    log('Image selected: ${image.path}');
    final generation = _imageGeneration;
    log('Image generation: $generation, current generation: $_imageGeneration');
    state = state.copyWith(
      analysisPhase: AnalysisPhase.loading,
      analysis: null,
      analysisError: null,
    );
    log(
      'State updated to loading, generation: $generation, current generation: $_imageGeneration',
    );
    try {
      final result = await _repository.analyze(image);
      if (generation != _imageGeneration) return;
      state = state.copyWith(
        analysisPhase: AnalysisPhase.success,
        analysis: result,
      );
    } on AppException catch (error) {
      log('Analysis failed: $error', error: error);
      if (generation != _imageGeneration) return;
      state = state.copyWith(
        analysisPhase: AnalysisPhase.failure,
        analysisError: error,
      );
    }
  }

  Future<void> refreshLocation() async {
    final generation = _imageGeneration;
    state = state.copyWith(location: const LocationResult.checking());
    final result = await ref.read(locationServiceProvider).getCurrentLocation();
    if (generation != _imageGeneration) return;
    state = state.copyWith(location: result);
  }

  Future<void> openLocationSettings() {
    return ref
        .read(locationServiceProvider)
        .openSettings(state.location.status);
  }

  void updateNotes(String value) {
    state = state.copyWith(notes: value);
  }

  Future<void> submit() async {
    if (!state.canSubmit) return;

    state = state.copyWith(isSubmitting: true, submitError: null);
    try {
      final report = await _submitRecoveringFromExpiry();
      state = state.copyWith(isSubmitting: false, submitted: report);
    } on AppException catch (error) {
      state = state.copyWith(isSubmitting: false, submitError: error);
    }
  }

  void reset() {
    _imageGeneration++;
    state = const ReportDraftState();
  }

  Future<SubmittedReport> _submitRecoveringFromExpiry() async {
    try {
      return await _repository.submit(_buildSubmission(state.analysis!));
    } on AppException catch (error) {
      if (error.kind != AppErrorKind.analysisExpired) rethrow;
      final freshAnalysis = await _repository.analyze(state.image!);
      state = state.copyWith(analysis: freshAnalysis);
      return _repository.submit(_buildSubmission(freshAnalysis));
    }
  }

  ReportSubmission _buildSubmission(AnalysisResult analysis) {
    final trimmedNotes = state.notes.trim();
    return ReportSubmission(
      analysisId: analysis.analysisId,
      coordinates: state.location.coordinates!,
      description: trimmedNotes.isEmpty ? null : trimmedNotes,
    );
  }
}

final reportDraftProvider =
    NotifierProvider<ReportDraftController, ReportDraftState>(
      ReportDraftController.new,
    );
