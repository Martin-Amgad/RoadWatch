import 'dart:io';

import 'package:roadwatch_mobile/core/errors/app_exception.dart';
import 'package:roadwatch_mobile/features/report/domain/report_models.dart';
import 'package:roadwatch_mobile/features/report/domain/report_repository.dart';

/// What the mock should simulate. Change [MockReportRepository.scenario]
/// to exercise every UI state (M-7) without a backend.
enum MockScenario {
  success,
  noDetections,
  timeout,
  noConnection,
  badImage,
  serverError,

  /// The first analysis ID is rejected on submit as expired; the controller
  /// should re-analyze and the second submit should succeed.
  analysisExpiredOnce,
}

class MockReportRepository implements ReportRepository {
  MockReportRepository({
    this.scenario = MockScenario.success,
    this.delay = const Duration(milliseconds: 1500),
  });

  final MockScenario scenario;
  final Duration delay;

  /// Counts analyze() calls so every analysis gets a fresh ID, like the server.
  int _analysisCount = 0;

  String get _firstAnalysisId => 'mock-analysis-1';

  @override
  Future<AnalysisResult> analyze(File image) async {
    await Future<void>.delayed(delay);

    final id = 'mock-analysis-${++_analysisCount}';

    switch (scenario) {
      case MockScenario.timeout:
        throw const RequestTimeoutException();
      case MockScenario.noConnection:
        throw const NoConnectionException();
      case MockScenario.badImage:
        throw const InvalidImageException();
      case MockScenario.serverError:
        throw const ServerException(statusCode: 500);
      case MockScenario.noDetections:
        return AnalysisResult(
          analysisId: id,
          detections: const [],
          severity: Severity.none,
          severityScore: 0.0,
        );
      case MockScenario.success:
      case MockScenario.analysisExpiredOnce:
        return AnalysisResult(
          analysisId: id,
          detections: const [
            Detection(classId: 'longitudinal_crack', confidence: 0.91),
            Detection(classId: 'pothole', confidence: 0.78),
          ],
          severity: Severity.high,
          severityScore: 0.74,
        );
    }
  }

  @override
  Future<SubmittedReport> submit(ReportSubmission submission) async {
    await Future<void>.delayed(delay);

    switch (scenario) {
      case MockScenario.timeout:
        throw const RequestTimeoutException();
      case MockScenario.noConnection:
        throw const NoConnectionException();
      case MockScenario.badImage:
        throw const InvalidImageException();
      case MockScenario.serverError:
        throw const ServerException(statusCode: 500);
      case MockScenario.analysisExpiredOnce:
        // Only the very first ID is "expired". Anything fresher succeeds,
        // which proves the controller really sent a new analysis_id.
        if (submission.analysisId == _firstAnalysisId) {
          throw const AnalysisExpiredException();
        }
        return const SubmittedReport(
          reportId: 'MOCK-0003',
          severity: Severity.high,
        );
      case MockScenario.noDetections:
        return const SubmittedReport(
          reportId: 'MOCK-0002',
          severity: Severity.none,
        );
      case MockScenario.success:
        return const SubmittedReport(
          reportId: 'MOCK-0001',
          severity: Severity.high,
        );
    }
  }
}
