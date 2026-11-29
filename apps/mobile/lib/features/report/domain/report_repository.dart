import 'dart:io';

import 'report_models.dart';

abstract interface class ReportRepository {
  Future<AnalysisResult> analyze(File image);

  Future<SubmittedReport> submit(ReportSubmission submission);
}