enum Severity {
  none,
  low,
  medium,
  high;

  static Severity fromApi(String label) => switch (label.toLowerCase()) {
        'none' => Severity.none,
        'low' => Severity.low,
        'medium' => Severity.medium,
        'high' => Severity.high,
        _ => throw FormatException('Unknown severity label: $label'),
      };
}

class Coordinates {
  const Coordinates({required this.latitude, required this.longitude});

  static const int _displayDecimals = 5;

  final double latitude;
  final double longitude;

  String get display =>
      '${latitude.toStringAsFixed(_displayDecimals)}, '
      '${longitude.toStringAsFixed(_displayDecimals)}';
}

class Detection {
  const Detection({
    required this.classId,
    required this.confidence,
    this.bbox,
  });

  factory Detection.fromJson(Map<String, dynamic> json) {
    final rawBbox = json['bbox'] as List<dynamic>?;
    return Detection(
      classId: json['class_name'] as String,
      confidence: (json['confidence'] as num).toDouble(),
      bbox: rawBbox?.map((value) => (value as num).toDouble()).toList(),
    );
  }

  final String classId;
  final double confidence;
  final List<double>? bbox;
}

class AnalysisResult {
  const AnalysisResult({
    required this.analysisId,
    required this.damageCategory,
    required this.confidence,
    required this.detections,
    required this.severity,
    required this.severityScore,
  });

  factory AnalysisResult.fromJson(Map<String, dynamic> json) {
    final rawDetections = json['detections'] as List<dynamic>? ?? const [];
    return AnalysisResult(
      analysisId: json['analysis_id'] as String,
      damageCategory: json['damage_category'] as String?,
      confidence: (json['confidence'] as num?)?.toDouble() ?? 0,
      detections: rawDetections
          .map((item) => Detection.fromJson(item as Map<String, dynamic>))
          .toList(),
      severity: Severity.fromApi(json['severity_label'] as String),
      severityScore: (json['severity_score'] as num?)?.toDouble() ?? 0,
    );
  }

  final String analysisId;
  final String? damageCategory;
  final double confidence;
  final List<Detection> detections;
  final Severity severity;
  final double severityScore;

  bool get hasDetections => detections.isNotEmpty;
}

class ReportSubmission {
  const ReportSubmission({
    required this.analysisId,
    required this.coordinates,
    this.description,
  });

  final String analysisId;
  final Coordinates coordinates;
  final String? description;

  Map<String, dynamic> toJson() => {
        'analysis_id': analysisId,
        'latitude': coordinates.latitude,
        'longitude': coordinates.longitude,
        if (description != null) 'description': description,
      };
}

class SubmittedReport {
  const SubmittedReport({
    required this.reportId,
    required this.damageCategory,
    required this.severity,
  });

  factory SubmittedReport.fromJson(Map<String, dynamic> json) {
    return SubmittedReport(
      reportId: json['report_id'] as String,
      damageCategory: json['damage_category'] as String?,
      severity: Severity.fromApi(json['severity_label'] as String),
    );
  }

  final String reportId;
  final String? damageCategory;
  final Severity severity;
}