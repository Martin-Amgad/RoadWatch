import 'dart:developer';
import 'dart:io';

import '../../../core/errors/app_exception.dart';
import '../domain/report_models.dart';
import '../domain/report_repository.dart';

enum MockScenario {
  success,
  noDetections,
  analysisTimeout,
  badImage,
  submitFailure,
  analysisExpiredOnce,
}

class MockReportRepository implements ReportRepository {
  MockReportRepository({this.scenario = MockScenario.success});

  static const Duration _latency = Duration(milliseconds: 900);
  static const String _sampleReportId = 'b2c1d4a0-8f55-4a0e-9a63-2f1f4e9d7c10';

  final MockScenario scenario;
  bool _hasRaisedExpiry = false;

  @override
  Future<AnalysisResult> analyze(File image) async {
    log('Analyzing image: ${image.path}', name: 'MockReportRepository.analyze');
    await Future<void>.delayed(_latency);

    switch (scenario) {
      case MockScenario.analysisTimeout:
        throw const AppException(AppErrorKind.timeout);
      case MockScenario.badImage:
        throw const AppException(AppErrorKind.invalidImage);
      case MockScenario.noDetections:
        return const AnalysisResult(
          analysisId: 'mock-analysis-empty',
          damageCategory: null,
          confidence: 0,
          detections: [],
          severity: Severity.none,
          severityScore: 0,
        );
      case MockScenario.success:
      case MockScenario.submitFailure:
      case MockScenario.analysisExpiredOnce:
        return const AnalysisResult(
          analysisId: 'mock-analysis-1',
          damageCategory: 'pothole',
          confidence: 0.82,
          detections: [Detection(classId: 'pothole', confidence: 0.82)],
          severity: Severity.high,
          severityScore: 0.74,
        );
    }
  }

  @override
  Future<SubmittedReport> submit(ReportSubmission submission) async {
    await Future<void>.delayed(_latency);

    if (scenario == MockScenario.submitFailure) {
      throw const AppException(AppErrorKind.noConnection);
    }
    if (scenario == MockScenario.analysisExpiredOnce && !_hasRaisedExpiry) {
      _hasRaisedExpiry = true;
      throw const AppException(AppErrorKind.analysisExpired);
    }

    return const SubmittedReport(
      reportId: _sampleReportId,
      damageCategory: 'pothole',
      severity: Severity.high,
    );
  }
}
