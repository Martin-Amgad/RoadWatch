enum AppErrorKind {
  timeout,
  noConnection,
  invalidImage,
  imageTooLarge,
  invalidCoordinates,
  descriptionTooLong,
  analysisExpired,
  invalidResponse,
  server,
}

class AppException implements Exception {
  const AppException(this.kind);

  final AppErrorKind kind;

  @override
  String toString() => 'AppException(${kind.name})';
}