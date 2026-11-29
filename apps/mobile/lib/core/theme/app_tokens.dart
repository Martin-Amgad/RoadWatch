import 'dart:ui';

import 'package:flutter/painting.dart';

abstract final class AppColors {
  static const Color primary = Color(0xFF012D1D);
  static const Color onPrimary = Color(0xFFFFFFFF);
  static const Color primaryContainer = Color(0xFF1B4332);
  static const Color secondary = Color(0xFF2C694E);
  static const Color onSecondary = Color(0xFFFFFFFF);
  static const Color secondaryContainer = Color(0xFFAEEECB);
  static const Color onSecondaryContainer = Color(0xFF316E52);
  static const Color tertiaryFixed = Color(0xFFA1F4C8);

  static const Color surface = Color(0xFFF9F9FF);
  static const Color surfaceLowest = Color(0xFFFFFFFF);
  static const Color surfaceLow = Color(0xFFF1F3FF);
  static const Color surfaceContainer = Color(0xFFE8EEFF);
  static const Color surfaceHigh = Color(0xFFE3E8F9);
  static const Color surfaceHighest = Color(0xFFDDE2F3);

  static const Color onSurface = Color(0xFF161C27);
  static const Color onSurfaceVariant = Color(0xFF414844);
  static const Color outline = Color(0xFF717973);
  static const Color outlineVariant = Color(0xFFC1C8C2);

  static const Color error = Color(0xFFBA1A1A);
  static const Color onError = Color(0xFFFFFFFF);
  static const Color errorContainer = Color(0xFFFFDAD6);
  static const Color onErrorContainer = Color(0xFF93000A);

  static const Color inverseSurface = Color(0xFF2A303D);
  static const Color inverseOnSurface = Color(0xFFECF0FF);

  static const Color warningBackground = Color(0xFFFFFBEB);
  static const Color warningForeground = Color(0xFF92400E);
  static const Color successBackground = Color(0xFFECFDF5);
  static const Color successForeground = Color(0xFF047857);
}

abstract final class AppSpacing {
  static const double xs = 4;
  static const double sm = 8;
  static const double md = 16;
  static const double lg = 24;
  static const double xl = 32;
}

abstract final class AppRadius {
  static const double small = 8;
  static const double card = 12;
  static const double pill = 999;
}

abstract final class AppSizes {
  static const double minTouchTarget = 48;
  static const double buttonHeight = 52;
  static const double headerHeight = 56;
  static const double photoAspectRatio = 16 / 10;
  static const double contentMaxWidth = 420;
}

abstract final class AppTextStyles {
  static const String headingFontFamily = 'PlusJakartaSans';
  static const String bodyFontFamily = 'Inter';

  static const TextStyle headlineLg = TextStyle(
    fontFamily: headingFontFamily,
    fontSize: 24,
    height: 32 / 24,
    fontWeight: FontWeight.w700,
    letterSpacing: -0.24,
    color: AppColors.onSurface,
  );

  static const TextStyle headlineSm = TextStyle(
    fontFamily: headingFontFamily,
    fontSize: 18,
    height: 24 / 18,
    fontWeight: FontWeight.w600,
    color: AppColors.onSurface,
  );

  static const TextStyle bodyLg = TextStyle(
    fontFamily: bodyFontFamily,
    fontSize: 16,
    height: 24 / 16,
    color: AppColors.onSurface,
  );

  static const TextStyle bodyMd = TextStyle(
    fontFamily: bodyFontFamily,
    fontSize: 14,
    height: 20 / 14,
    color: AppColors.onSurface,
  );

  static const TextStyle bodySm = TextStyle(
    fontFamily: bodyFontFamily,
    fontSize: 12,
    height: 16 / 12,
    color: AppColors.onSurfaceVariant,
  );

  static const TextStyle labelLg = TextStyle(
    fontFamily: bodyFontFamily,
    fontSize: 14,
    height: 20 / 14,
    fontWeight: FontWeight.w600,
    letterSpacing: 0.14,
    color: AppColors.onSurface,
  );

  static const TextStyle labelMd = TextStyle(
    fontFamily: bodyFontFamily,
    fontSize: 12,
    height: 16 / 12,
    fontWeight: FontWeight.w600,
    letterSpacing: 0.24,
    color: AppColors.onSurface,
  );

  static const TextStyle dataMono = TextStyle(
    fontFamily: bodyFontFamily,
    fontSize: 13,
    height: 18 / 13,
    fontWeight: FontWeight.w500,
    fontFeatures: [FontFeature.tabularFigures()],
    color: AppColors.onSurfaceVariant,
  );
}