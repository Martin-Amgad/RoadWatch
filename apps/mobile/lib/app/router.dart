import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:roadwatch_mobile/features/splash/splash_screen.dart';

import '../features/onboarding/privacy_screen.dart';
import '../features/report/presentation/confirmation_screen.dart';
import '../features/report/presentation/home_screen.dart';
import '../features/report/presentation/report_draft_controller.dart';
import '../features/report/presentation/review_screen.dart';
import '../providers.dart';

abstract final class AppRoutes {
  static const splash = '/splash';
  static const String privacy = '/privacy';
  static const String home = '/';
  static const String review = '/review';
  static const String confirmation = '/confirmation';
}

final routerProvider = Provider<GoRouter>((ref) {
  final preferences = ref.read(preferencesProvider);

  String? guard(String location) {
    if (location == AppRoutes.splash)
      return null; // Always allow splash screen to be shown
    final isPrivacyAccepted = preferences.isPrivacyAccepted;
    if (!isPrivacyAccepted) {
      return location == AppRoutes.privacy ? null : AppRoutes.privacy;
    }
    final draft = ref.read(reportDraftProvider);
    switch (location) {
      case AppRoutes.privacy:
        return AppRoutes.home;
      case AppRoutes.review:
        return draft.image == null ? AppRoutes.home : null;
      case AppRoutes.confirmation:
        return draft.submitted == null ? AppRoutes.home : null;
      default:
        return null;
    }
  }

  return GoRouter(
    initialLocation: AppRoutes.splash,
    redirect: (context, state) => guard(state.matchedLocation),
    routes: [
      GoRoute(path: AppRoutes.splash, builder: (_, __) => const SplashScreen()),
      GoRoute(
        path: AppRoutes.privacy,
        builder: (context, state) => const PrivacyScreen(),
      ),
      GoRoute(
        path: AppRoutes.home,
        builder: (context, state) => const HomeScreen(),
      ),
      GoRoute(
        path: AppRoutes.review,
        builder: (context, state) => const ReviewScreen(),
      ),
      GoRoute(
        path: AppRoutes.confirmation,
        builder: (context, state) => const ConfirmationScreen(),
      ),
    ],
  );
});
