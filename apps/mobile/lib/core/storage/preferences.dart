import 'package:shared_preferences/shared_preferences.dart';

import '../strings/fixed_strings.dart';

class AppPreferences {
  AppPreferences(this._store);

  static const String _privacyAcceptedKey = 'privacy_accepted';
  static const String _languageKey = 'language_code';

  final SharedPreferences _store;

  bool get isPrivacyAccepted => _store.getBool(_privacyAcceptedKey) ?? false;

  Future<void> acceptPrivacy() => _store.setBool(_privacyAcceptedKey, true);

  AppLanguage get language => _store.getString(_languageKey) == 'ar'
      ? AppLanguage.ar
      : AppLanguage.en;

  Future<void> saveLanguage(AppLanguage language) =>
      _store.setString(_languageKey, language.name);
}