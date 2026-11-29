enum AppLanguage { en, ar }

const int kMaxDescriptionLength = 500;

class AppStrings {
  const AppStrings(this.language);

  final AppLanguage language;

  bool get isArabic => language == AppLanguage.ar;

  String _t(String english, String arabic) => isArabic ? arabic : english;

  String get languageToggleLabel => _t('العربية', 'English');

  // Privacy
  String get privacyTitle => _t('Before you start', 'قبل أن تبدأ');
  String get privacyShare => _t(
        'Your photo and location are sent to the municipal authority.',
        'يتم إرسال صورتك وموقعك إلى الجهة البلدية.',
      );
  String get privacyNoAccount =>
      _t('No account needed.', 'لا حاجة لإنشاء حساب.');
  String get privacyPreliminary => _t(
        'AI results are preliminary.',
        'نتائج الذكاء الاصطناعي أولية.',
      );
  String get continueLabel => _t('Continue', 'متابعة');

  // Home
  String get homeHeadline =>
      _t('Report a road problem', 'أبلغ عن مشكلة في الطريق');
  String get homeSubline => privacyNoAccount;
  String get takePhoto => _t('Take photo', 'التقاط صورة');
  String get chooseFromGallery =>
      _t('Choose from gallery', 'اختيار من المعرض');
  String get photoPickFailed => _t(
        'Could not open the photo. Try again.',
        'تعذر فتح الصورة. حاول مرة أخرى.',
      );

  // Review
  String get reviewTitle => _t('Review report', 'مراجعة البلاغ');
  String get retake => _t('Retake', 'إعادة التقاط');
  String get analyzing => _t('Analyzing your photo…', 'جارٍ تحليل صورتك…');
  String get analyzingHint => _t(
        'The server may be waking up.',
        'قد يكون الخادم قيد التشغيل.',
      );
  String get classification => _t('Detected damage', 'التلف المكتشف');
  String get confidence => _t('Confidence', 'نسبة الثقة');
  String get noDamageDetected => _t(
        'No supported road damage detected.',
        'لم يتم اكتشاف تلف مدعوم في الطريق.',
      );
  String get noDetectionHelper => _t(
        'You can still submit for manual review.',
        'يمكنك الإرسال للمراجعة اليدوية.',
      );
  String get tryAgain => _t('Try again', 'حاول مرة أخرى');
  String get chooseAnotherPhoto =>
      _t('Choose another photo', 'اختيار صورة أخرى');
  String get aiDisclaimer => _t(
        'Preliminary, image-based indicator. Not a professional engineering assessment.',
        'مؤشر أولي مبني على الصورة. ليس تقييمًا هندسيًا احترافيًا.',
      );

  // Location
  String get locationReady => _t('Location ready', 'الموقع جاهز');
  String get locationChecking =>
      _t('Getting your location…', 'جارٍ تحديد موقعك…');
  String get locationRequired => _t(
        'Location is required to submit a report.',
        'الموقع مطلوب لإرسال البلاغ.',
      );
  String get locationRequiredShort => _t('Location required', 'الموقع مطلوب');
  String get retry => _t('Retry', 'إعادة المحاولة');
  String get openSettings => _t('Open settings', 'فتح الإعدادات');

  // Note and submit
  String get noteLabel => _t('Add a note (optional)', 'أضف ملاحظة (اختياري)');
  String get noteHint => _t(
        'e.g. blocking the right lane, near the bus stop',
        'مثال: تعيق المسار الأيمن، بالقرب من موقف الحافلات',
      );
  String get submitReport => _t('Submit report', 'إرسال البلاغ');
  String get submitAnyway => _t('Submit anyway', 'إرسال على أي حال');
  String get submittingReport =>
      _t('Submitting report…', 'جارٍ إرسال البلاغ…');
  String get waitingForAnalysis =>
      _t('Waiting for the analysis', 'في انتظار التحليل');
  String get fixIssueAbove => _t(
        'Resolve the error above to continue',
        'عالج الخطأ أعلاه للمتابعة',
      );

  // Confirmation
  String get reportSubmitted => _t('Report submitted', 'تم إرسال البلاغ');
  String get reportId => _t('Report ID', 'رقم البلاغ');
  String get category => _t('Category', 'الفئة');
  String get severity => _t('Severity', 'الخطورة');
  String get copy => _t('Copy', 'نسخ');
  String get copied => _t('Copied', 'تم النسخ');
  String get reportAnother =>
      _t('Report another problem', 'الإبلاغ عن مشكلة أخرى');
  String get noAiDetection => _t('No AI detection', 'لا يوجد اكتشاف');

  // Severity labels
  String get severityLow => _t('Low', 'منخفضة');
  String get severityMedium => _t('Medium', 'متوسطة');
  String get severityHigh => _t('High', 'عالية');
  String get severityNone => _t('None', 'لا يوجد');

  // Errors
  String get errorTimeout => _t(
        'The server took too long to respond. Please try again.',
        'استغرق الخادم وقتًا طويلًا للرد. حاول مرة أخرى.',
      );
  String get errorNoConnection => _t(
        'No connection. Check your internet and try again.',
        'لا يوجد اتصال. تحقق من الإنترنت وحاول مرة أخرى.',
      );
  String get errorInvalidImage => _t(
        "This image can't be used. Choose a JPEG or PNG photo.",
        'لا يمكن استخدام هذه الصورة. اختر صورة JPEG أو PNG.',
      );
  String get errorImageTooLarge => _t(
        'The image is too large. Choose a smaller photo.',
        'الصورة كبيرة جدًا. اختر صورة أصغر.',
      );
  String get errorInvalidCoordinates =>
      _t('The location is not valid.', 'إحداثيات الموقع غير صالحة.');
  String get errorDescriptionTooLong =>
      _t('The note is too long.', 'الملاحظة طويلة جدًا.');
  String get errorAnalysisExpired => _t(
        'The analysis expired. Please try again.',
        'انتهت صلاحية التحليل. حاول مرة أخرى.',
      );
  String get errorInvalidResponse => _t(
        'Unexpected response from the server.',
        'استجابة غير متوقعة من الخادم.',
      );
  String get errorServer => _t(
        'Server error. Please try again.',
        'حدث خطأ في الخادم. حاول مرة أخرى.',
      );
  String get errorSubmitFailed => _t(
        'Could not submit. Check your connection and try again.',
        'تعذر إرسال البلاغ. تحقق من اتصالك وحاول مرة أخرى.',
      );

  String categoryName(String? apiCategory) => switch (apiCategory) {
        null => noAiDetection,
        'pothole' => _t('Pothole', 'حفرة'),
        'longitudinal_crack' => _t('Longitudinal crack', 'شرخ طولي'),
        'transverse_crack' => _t('Transverse crack', 'شرخ عرضي'),
        'alligator_crack' => _t('Alligator crack', 'شروخ شبكية'),
        _ => _toTitleCase(apiCategory),
      };

  static String _toTitleCase(String snakeCase) => snakeCase
      .split('_')
      .map((word) =>
          word.isEmpty ? word : word[0].toUpperCase() + word.substring(1))
      .join(' ');
}