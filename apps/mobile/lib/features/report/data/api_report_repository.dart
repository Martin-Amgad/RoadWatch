import 'dart:io';

import 'package:dio/dio.dart';
import 'package:roadwatch_mobile/core/errors/app_exception.dart';
import 'package:roadwatch_mobile/core/network/dio_error_mapper.dart';
import 'package:roadwatch_mobile/features/report/domain/report_models.dart';
import 'package:roadwatch_mobile/features/report/domain/report_repository.dart';

// import your dio_error_mapper.dart here

class ApiReportRepository implements ReportRepository {
  ApiReportRepository(this._dio);

  final Dio _dio;

  @override
  Future<AnalysisResult> analyze(File image) async {
    try {
      final form = FormData.fromMap({
        'image': await MultipartFile.fromFile(
          image.path,
          filename: image.uri.pathSegments.last,
        ), // ASSUMPTION: multipart field name "image"
      });
      final res = await _dio.post<Map<String, dynamic>>('/analyze', data: form);
      return AnalysisResult.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapDioException(e);
    } on FormatException {
      throw const InvalidResponseException();
    } on TypeError {
      throw const InvalidResponseException();
    }
  }

  @override
  Future<SubmittedReport> submit(ReportSubmission s) async {
    try {
      final res = await _dio.post<Map<String, dynamic>>(
        '/reports',
        data: {
          'analysis_id': s.analysisId,
          'latitude': s.latitude,
          'longitude': s.longitude,
          'description': s.notes, // mobile "notes" -> API "description"
        },
      );
      return SubmittedReport.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapDioException(e);
    } on FormatException {
      throw const InvalidResponseException();
    } on TypeError {
      throw const InvalidResponseException();
    }
  }
}
