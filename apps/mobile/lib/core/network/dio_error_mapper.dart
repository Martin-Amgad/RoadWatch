import 'package:dio/dio.dart';
import 'package:roadwatch_mobile/core/errors/app_exception.dart';

AppException mapDioException(DioException e) {
  // Avoid mapping an exception that's already mapped.
  if (e.error is AppException) {
    return e.error as AppException;
  }

  return switch (e.type) {
    DioExceptionType.connectionTimeout ||
    DioExceptionType.sendTimeout ||
    DioExceptionType.receiveTimeout => RequestTimeoutException(),

    DioExceptionType.connectionError => NoConnectionException(),

    DioExceptionType.badResponse => _mapBadResponse(e),

    DioExceptionType.badCertificate => UnknownException(),

    DioExceptionType.cancel => UnknownException(),

    DioExceptionType.unknown => UnknownException(),

    DioExceptionType.transformTimeout => UnknownException(),
  };
}

// Fallback for proxy-level rejections that have no JSON body
// (e.g. a reverse proxy returning 413 before the API sees the upload).
const _imageRejectedStatuses = {413, 415};

AppException _mapBadResponse(DioException e) {
  final statusCode = e.response?.statusCode;
  final body = e.response?.data;

  // Contract: { "error": { "code": "...", "message": "..." } }
  final error = body is Map<String, dynamic> ? body['error'] : null;
  final code = error is Map<String, dynamic> ? error['code'] as String? : null;
  final serverMessage = error is Map<String, dynamic>
      ? error['message'] as String?
      : null;

  switch (code) {
    case 'invalid_image_type':
    case 'image_too_large':
    case 'unreadable_image':
      return InvalidImageException(serverMessage: serverMessage);
    case 'invalid_coordinates':
      return const InvalidCoordinatesException();
    case 'description_too_long':
      return const DescriptionTooLongException();
    case 'analysis_not_found': // unknown OR already used
    case 'analysis_expired':
      return const AnalysisExpiredException();
    case 'invalid_request':
    case 'internal_error':
      return ServerException(statusCode: statusCode);
  }

  if (_imageRejectedStatuses.contains(statusCode)) {
    return InvalidImageException(serverMessage: serverMessage);
  }
  return ServerException(statusCode: statusCode);
}
