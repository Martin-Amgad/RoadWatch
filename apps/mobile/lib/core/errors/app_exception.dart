/// Base type for every failure the UI needs to distinguish.
///
/// Sealed: all subclasses live in this file, so a `switch` over an
/// [AppException] is exhaustive. Adding a new subclass makes every
/// switch that misses it a compile error, instead of a runtime surprise.
///
/// [message] is for logs and debugging only. The user-facing text is
/// chosen by the UI layer.
sealed class AppException implements Exception {
  final String message;
  const AppException(this.message);

  @override
  String toString() => '$runtimeType: $message';
}

/// The device has no network connection at all.
class NoConnectionException extends AppException {
  const NoConnectionException() : super('No network connection');
}

/// Connect, send or receive timeout (M-7). Not named TimeoutException,
/// to avoid clashing with the one in dart:async.
class RequestTimeoutException extends AppException {
  const RequestTimeoutException() : super('The request timed out');
}

/// The server rejected the image: corrupt, unsupported type or too large (M-7).
class InvalidImageException extends AppException {
  /// Whatever explanation the server sent, if any. The error body format
  /// is not yet agreed with the backend, so this stays a plain string.
  final String? serverMessage;

  const InvalidImageException({this.serverMessage})
    : super('The image was rejected by the server');
}

/// A 5xx or any other unexpected HTTP response.
class ServerException extends AppException {
  final int? statusCode;

  const ServerException({this.statusCode})
    : super('Unexpected server response');
}

/// Latitude/longitude rejected by the server (out of range or malformed).
class InvalidCoordinatesException extends AppException {
  const InvalidCoordinatesException()
    : super('The coordinates were rejected by the server');
}

/// The description (notes) exceeds the server's maximum length.
class DescriptionTooLongException extends AppException {
  const DescriptionTooLongException() : super('The description is too long');
}

/// The analysis_id is unknown or older than the 24h server-side window.
/// Recovery: the user must re-run the analysis (retake / re-pick the photo).
class AnalysisExpiredException extends AppException {
  const AnalysisExpiredException()
    : super('The analysis expired or was not found');
}

/// A 2xx response whose body didn't match the expected shape.
class InvalidResponseException extends AppException {
  const InvalidResponseException()
    : super('The server response could not be parsed');
}

/// Anything not classified above, so nothing escapes as a raw crash.
class UnknownException extends AppException {
  const UnknownException([super.message = 'Unknown error']);
}
