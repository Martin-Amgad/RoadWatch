abstract final class AppConfig {
  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'https://moral-forward-toll-conditioning.trycloudflare.com/',
  );
  static const String apiVersionPath = String.fromEnvironment(
    'API_VERSION_PATH',
    defaultValue: '/api/v1',
  );
  static const bool useMock = bool.fromEnvironment(
    'USE_MOCK',
    defaultValue: false,
  );
  static const String authorityName = String.fromEnvironment(
    'AUTHORITY_NAME',
    defaultValue: 'Municipal Services',
  );

  static const Duration connectTimeout = Duration(seconds: 35);
  static const Duration sendTimeout = Duration(seconds: 35);
  static const Duration receiveTimeout = Duration(seconds: 65);

  static String get apiUrl => '$apiBaseUrl$apiVersionPath';
}
