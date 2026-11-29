/// Fixed user-facing wording from vocabulary.md §9.
/// Do not reword: the app and the dashboard must say the same thing.
class FixedStrings {
  FixedStrings._();

  static const aiDisclaimer =
      'Preliminary, image-based indicator. '
      'Not a professional engineering assessment.';

  static const noDetection = 'No supported road damage detected.';
  static const retake = 'Retake';
  static const submitAnyway = 'Submit anyway';

  static const locationRequired = 'Location is required to submit a report.';
  static const retry = 'Retry';
  static const openSettings = 'Open settings';
}

/// Backend limit (contract.md §2).
const kMaxDescriptionLength = 500;
