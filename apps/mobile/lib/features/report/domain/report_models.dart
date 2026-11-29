enum Severity {
  none,
  low,
  medium,
  high;

  static Severity fromApi(String? value) {
    for (final s in Severity.values) {
      if (s.name == value?.toLowerCase()) return s;
    }
    throw FormatException('Unknown severity: $value');
  }
}

class Detection {
  const Detection({required this.classId, required this.confidence, this.bbox});

  /// Raw API identifier, e.g. "longitudinal_crack".
  final String classId;
  final double confidence;

  /// [x_min, y_min, x_max, y_max] in pixels (not displayed yet).
  final List<double>? bbox;

  /// Display label, e.g. "Longitudinal crack".
  String get category {
    final spaced = classId.replaceAll('_', ' ');
    return spaced.isEmpty
        ? spaced
        : spaced[0].toUpperCase() + spaced.substring(1);
  }

  factory Detection.fromJson(Map<String, dynamic> json) => Detection(
    classId: json['class_name'] as String, // ASSUMPTION
    confidence: (json['confidence'] as num).toDouble(),
    bbox: (json['bbox'] as List?)?.map((e) => (e as num).toDouble()).toList(),
  );
}

class AnalysisResult {
  const AnalysisResult({
    required this.analysisId,
    required this.detections,
    required this.severity,
    this.severityScore,
  });

  final String analysisId;
  final List<Detection> detections;
  final Severity severity;
  final double? severityScore;

  bool get hasDetections => detections.isNotEmpty;

  factory AnalysisResult.fromJson(Map<String, dynamic> json) => AnalysisResult(
    analysisId: json['analysis_id'] as String, // ASSUMPTION
    detections: (json['detections'] as List)
        .map((e) => Detection.fromJson(e as Map<String, dynamic>))
        .toList(),
    severity: Severity.fromApi(json['severity_label'] as String?),
    severityScore: (json['severity_score'] as num?)?.toDouble(),
  );
}

class ReportSubmission {
  const ReportSubmission({
    required this.analysisId,
    required this.latitude,
    required this.longitude,
    this.notes,
  });

  final String analysisId; // replaces the File image
  final double latitude;
  final double longitude;
  final String? notes;
}

class SubmittedReport {
  const SubmittedReport({required this.reportId, this.severity});

  final String reportId;
  final Severity? severity;

  factory SubmittedReport.fromJson(Map<String, dynamic> json) =>
      SubmittedReport(
        reportId: json['report_id'] as String, // ASSUMPTION
        severity: json['severity_label'] == null
            ? null
            : Severity.fromApi(json['severity_label'] as String),
      );
}
