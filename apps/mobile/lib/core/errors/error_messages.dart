import '../strings/fixed_strings.dart';
import 'app_exception.dart';

String messageForError(
  AppException error,
  AppStrings strings, {
  bool forSubmit = false,
}) {
  final isGenericFailure = error.kind == AppErrorKind.timeout ||
      error.kind == AppErrorKind.noConnection ||
      error.kind == AppErrorKind.server;
  if (forSubmit && isGenericFailure) {
    return strings.errorSubmitFailed;
  }

  return switch (error.kind) {
    AppErrorKind.timeout => strings.errorTimeout,
    AppErrorKind.noConnection => strings.errorNoConnection,
    AppErrorKind.invalidImage => strings.errorInvalidImage,
    AppErrorKind.imageTooLarge => strings.errorImageTooLarge,
    AppErrorKind.invalidCoordinates => strings.errorInvalidCoordinates,
    AppErrorKind.descriptionTooLong => strings.errorDescriptionTooLong,
    AppErrorKind.analysisExpired => strings.errorAnalysisExpired,
    AppErrorKind.invalidResponse => strings.errorInvalidResponse,
    AppErrorKind.server => strings.errorServer,
  };
}