import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/strings/fixed_strings.dart';
import '../providers.dart';
import 'router.dart';
import 'theme.dart';

class RoadWatchApp extends ConsumerWidget {
  const RoadWatchApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final language = ref.watch(languageProvider);
    final textDirection =
        language == AppLanguage.ar ? TextDirection.rtl : TextDirection.ltr;

    return MaterialApp.router(
      title: 'RoadWatch',
      debugShowCheckedModeBanner: false,
      theme: buildAppTheme(),
      routerConfig: ref.watch(routerProvider),
      builder: (context, child) => Directionality(
        textDirection: textDirection,
        child: child ?? const SizedBox.shrink(),
      ),
    );
  }
}