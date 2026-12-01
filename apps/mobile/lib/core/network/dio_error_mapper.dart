import 'dart:io';

import 'package:dio/dio.dart';

import '../errors/app_exception.dart';

const int _httpPayloadTooLarge = 413;
const int _httpUnsupportedMediaType = 415;

AppException mapDioException(DioException exception) {
  switch (exception.type) {
    case DioExceptionType.connectionTimeout:
    case DioExceptionType.sendTimeout:
    case DioExceptionType.receiveTimeout:
      return const AppException(AppErrorKind.timeout);
    case DioExceptionType.connectionError:
      return const AppException(AppErrorKind.noConnection);
    case DioExceptionType.badResponse:
      return _mapErrorResponse(exception.response);
    case DioExceptionType.cancel:
    case DioExceptionType.badCertificate:
    case DioExceptionType.unknown:
      return exception.error is SocketException
          ? const AppException(AppErrorKind.noConnection)
          : const AppException(AppErrorKind.server);

    case DioExceptionType.transformTimeout:
      return const AppException(AppErrorKind.server);
  }
}

AppException _mapErrorResponse(Response<dynamic>? response) {
  switch (_readErrorCode(response?.data)) {
    case 'invalid_image_type':
    case 'unreadable_image':
      return const AppException(AppErrorKind.invalidImage);
    case 'image_too_large':
      return const AppException(AppErrorKind.imageTooLarge);
    case 'invalid_coordinates':
      return const AppException(AppErrorKind.invalidCoordinates);
    case 'description_too_long':
      return const AppException(AppErrorKind.descriptionTooLong);
    case 'analysis_not_found':
    case 'analysis_expired':
      return const AppException(AppErrorKind.analysisExpired);
  }

  return switch (response?.statusCode) {
    _httpPayloadTooLarge => const AppException(AppErrorKind.imageTooLarge),
    _httpUnsupportedMediaType => const AppException(AppErrorKind.invalidImage),
    _ => const AppException(AppErrorKind.server),
  };
}

String? _readErrorCode(Object? body) {
  if (body is! Map<String, dynamic>) return null;
  final error = body['error'];
  if (error is! Map<String, dynamic>) return null;
  final code = error['code'];
  return code is String ? code : null;
}
