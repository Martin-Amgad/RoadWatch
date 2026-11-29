import 'dart:async';

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'app/config.dart';
import 'core/network/dio_client.dart';
import 'core/services/geolocator_location_service.dart';
import 'core/services/image_picker_service.dart';
import 'core/services/image_source_service.dart';
import 'core/services/location_service.dart';
import 'core/services/mock_location_service.dart';
import 'core/storage/preferences.dart';
import 'core/strings/fixed_strings.dart';
import 'features/report/data/api_report_repository.dart';
import 'features/report/data/mock_report_repository.dart';
import 'features/report/domain/report_repository.dart';

final sharedPreferencesProvider = Provider<SharedPreferences>(
  (ref) => throw UnimplementedError('sharedPreferencesProvider must be overridden'),
);

final preferencesProvider = Provider<AppPreferences>(
  (ref) => AppPreferences(ref.watch(sharedPreferencesProvider)),
);

class LanguageController extends Notifier<AppLanguage> {
  @override
  AppLanguage build() => ref.read(preferencesProvider).language;

  void toggle() {
    final next =
        state == AppLanguage.en ? AppLanguage.ar : AppLanguage.en;
    state = next;
    unawaited(ref.read(preferencesProvider).saveLanguage(next));
  }
}

final languageProvider =
    NotifierProvider<LanguageController, AppLanguage>(LanguageController.new);

final stringsProvider = Provider<AppStrings>(
  (ref) => AppStrings(ref.watch(languageProvider)),
);

final dioProvider = Provider<Dio>((ref) => createDio());

final reportRepositoryProvider = Provider<ReportRepository>(
  (ref) => AppConfig.useMock
      ? MockReportRepository()
      : ApiReportRepository(ref.watch(dioProvider)),
);

final imageSourceServiceProvider = Provider<ImageSourceService>(
  (ref) => ImagePickerService(),
);

final locationServiceProvider = Provider<LocationService>(
  (ref) => AppConfig.useMock
      ? const MockLocationService()
      : GeolocatorLocationService(),
);