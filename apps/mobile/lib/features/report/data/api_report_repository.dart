import 'dart:io';

import 'package:dio/dio.dart';

import '../../../core/errors/app_exception.dart';
import '../../../core/network/dio_error_mapper.dart';
import '../domain/report_models.dart';
import '../domain/report_repository.dart';

class ApiReportRepository implements ReportRepository {
  ApiReportRepository(this._dio);

  static const String _analyzePath = '/analyze';
  static const String _reportsPath = '/reports';
  static const String _imageFieldName = 'image';

  final Dio _dio;

  @override
  Future<AnalysisResult> analyze(File image) {
    return _guard(() async {
      final form = FormData.fromMap({
        _imageFieldName: await MultipartFile.fromFile(
          image.path,
          filename: image.uri.pathSegments.last,
        ),
      });
      final response = await _dio.post<Map<String, dynamic>>(
        _analyzePath,
        data: form,
      );
      return AnalysisResult.fromJson(_readBody(response));
    });
  }

  @override
  Future<SubmittedReport> submit(ReportSubmission submission) {
    return _guard(() async {
      final response = await _dio.post<Map<String, dynamic>>(
        _reportsPath,
        data: submission.toJson(),
      );
      return SubmittedReport.fromJson(_readBody(response));
    });
  }

  Map<String, dynamic> _readBody(Response<Map<String, dynamic>> response) {
    final body = response.data;
    if (body == null) throw const FormatException('Empty response body');
    return body;
  }

  Future<T> _guard<T>(Future<T> Function() request) async {
    try {
      return await request();
    } on DioException catch (exception) {
      throw mapDioException(exception);
    } on FormatException {
      throw const AppException(AppErrorKind.invalidResponse);
    } on TypeError {
      throw const AppException(AppErrorKind.invalidResponse);
    }
  }
}