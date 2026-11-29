import 'package:flutter/material.dart';

/// Static tokens derived from design.md (Civic Infrastructure Assurance).
/// Use these instead of hardcoded hex/px in screens.
class AppColors {
  AppColors._();

  static const primary = Color(0xFF012D1D);
  static const primaryContainer = Color(0xFF1B4332);
  static const onPrimary = Color(0xFFFFFFFF);
  static const secondary = Color(0xFF2C694E);
  static const secondaryContainer = Color(0xFFAEEECB);
  static const onSecondaryContainer = Color(0xFF316E52);

  static const surface = Color(0xFFF9F9FF);
  static const surfaceContainerLow = Color(0xFFF1F3FF);
  static const surfaceContainer = Color(0xFFE8EEFF);
  static const surfaceContainerHigh = Color(0xFFE3E8F9);
  static const surfaceContainerHighest = Color(0xFFDDE2F3);
  static const surfaceLowest = Color(0xFFFFFFFF);

  static const onSurface = Color(0xFF161C27);
  static const onSurfaceVariant = Color(0xFF414844);

  static const error = Color(0xFFBA1A1A);
  static const onError = Color(0xFFFFFFFF);
  static const errorContainer = Color(0xFFFFDAD6);
  static const onErrorContainer = Color(0xFF93000A);

  static const outline = Color(0xFF717973);
  static const outlineVariant = Color(0xFFC1C8C2);
}

class AppRadii {
  AppRadii._();
  static const sm = 4.0;
  static const md = 8.0;   // buttons / inputs
  static const lg = 12.0;  // small cards
  static const xl = 16.0;  // structural cards
  static const pill = 999.0;
}

class AppSpacing {
  AppSpacing._();
  static const xs = 4.0;
  static const sm = 8.0;
  static const md = 16.0;
  static const lg = 24.0;
  static const xl = 32.0;
}

class AppTextStyles {
  AppTextStyles._();

  static const _jakarta = 'PlusJakartaSans';
  static const _inter = 'Inter';

  static const headlineLgMobile = TextStyle(
    fontFamily: _jakarta,
    fontSize: 24,
    height: 32 / 24,
    letterSpacing: -0.24, // -0.01em
    fontWeight: FontWeight.w700,
    color: AppColors.primary,
  );

  static const headlineSm = TextStyle(
    fontFamily: _jakarta,
    fontSize: 18,
    height: 24 / 18,
    letterSpacing: -0.09, // -0.005em
    fontWeight: FontWeight.w600,
    color: AppColors.primary,
  );

  static const labelLg = TextStyle(
    fontFamily: _inter,
    fontSize: 14,
    height: 20 / 14,
    letterSpacing: 0.14,
    fontWeight: FontWeight.w600,
    color: AppColors.onSurface,
  );

  static const labelSm = TextStyle(
    fontFamily: _inter,
    fontSize: 11,
    height: 14 / 11,
    letterSpacing: 0.44,
    fontWeight: FontWeight.w600,
    color: AppColors.onSurfaceVariant,
  );

  static const bodyMd = TextStyle(
    fontFamily: _inter,
    fontSize: 14,
    height: 20 / 14,
    fontWeight: FontWeight.w400,
    color: AppColors.onSurface,
  );

  static const bodySm = TextStyle(
    fontFamily: _inter,
    fontSize: 12,
    height: 16 / 12,
    fontWeight: FontWeight.w400,
    color: AppColors.onSurfaceVariant,
  );
}