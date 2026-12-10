import 'dart:developer';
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
    log('Analyzing image: ${image.path}', name: 'ApiReportRepository.analyze');
    return _guard(() async {
      log('Preparing FormData for image upload');
      final form = FormData.fromMap({
        _imageFieldName: await MultipartFile.fromFile(
          image.path,
          filename: image.uri.pathSegments.last,
        ),
      });
      log('Sending POST request to $_analyzePath with image: ${image.path}');
      final response = await _dio.post<Map<String, dynamic>>(
        _analyzePath,
        data: form,
      );
      log(
        'POST ${response.requestOptions.uri} returned ${response.statusCode}',
        name: 'ApiReportRepository.analyze',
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
      log('Making request to API', name: 'ApiReportRepository._guard');
      return await request();
    } on DioException catch (exception, stackTrace) {
      log(
        'Dio request failed: type=${exception.type}, '
        'statusCode=${exception.response?.statusCode}, '
        'message=${exception.message}, '
        'responseBody=${exception.response?.data}',
        name: 'ApiReportRepository._guard',
        error: exception,
        stackTrace: stackTrace,
      );
      throw mapDioException(exception);
    } on FormatException {
      throw const AppException(AppErrorKind.invalidResponse);
    } on TypeError {
      throw const AppException(AppErrorKind.invalidResponse);
    }
  }
}
