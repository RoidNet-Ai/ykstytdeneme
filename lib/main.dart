import 'package:flutter/foundation.dart' show kDebugMode;
import 'package:material_ui/material_ui.dart';
import 'package:in_app_review/in_app_review.dart';
import 'package:shared_preferences/shared_preferences.dart';


import 'app.dart';
import 'core/services/pro_service.dart';
import 'core/models/question.dart';
import 'core/store/progress_store.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  // Independent startup work runs concurrently to keep cold start short.
  final prefsFuture = SharedPreferences.getInstance();
  final bankFuture = QuestionBank.load();
  await ProService.init();
  final prefs = await prefsFuture;
  final bank = await bankFuture;
  final store = ProgressStore(prefs);

  // Smart review prompt on the third launch.
  final opens = (prefs.getInt('open_count') ?? 0) + 1;
  await prefs.setInt('open_count', opens);
  if (opens == 3) {
    Future.delayed(const Duration(seconds: 4), () async {
      final review = InAppReview.instance;
      if (await review.isAvailable()) await review.requestReview();
    });
  }

  // A build error is a bug report for us, not a screen for a student: the
  // diagnostic card (exception text, stack, file paths) is for debug builds
  // only. A shipped build shows the app's own colours and nothing else.
  ErrorWidget.builder = (details) =>
      kDebugMode ? _BuildErrorCard(details) : const _BuildErrorSilent();
  runApp(YksApp(store: store, bank: bank));
}

/// What a shipped build shows when a widget fails to build: the app's own
/// surface, no exception text, no stack, no file paths. The student sees a
/// blank panel instead of a grey box or a crash report they cannot act on.
class _BuildErrorSilent extends StatelessWidget {
  const _BuildErrorSilent();

  @override
  Widget build(BuildContext context) {
    return const Directionality(
      textDirection: TextDirection.ltr,
      child: ColoredBox(color: Color(0xFFFBF8FF)),
    );
  }
}

/// Debug-only: replaces Flutter's grey box with the cause and the first frames
/// of the stack, so the next grey screen in development is a report. Never
/// compiled into a release build's error path.
class _BuildErrorCard extends StatelessWidget {
  const _BuildErrorCard(this.details);
  final FlutterErrorDetails details;

  @override
  Widget build(BuildContext context) {
    final stack = details.stack?.toString().split('\n').take(6).join('\n') ?? '';
    return Directionality(
      textDirection: TextDirection.ltr,
      child: Container(
        color: const Color(0xFFFDF3E7),
        alignment: Alignment.topLeft,
        padding: const EdgeInsets.fromLTRB(14, 40, 14, 14),
        child: SingleChildScrollView(
          child: Text(
            'Build error\n\n${details.exceptionAsString()}\n\n$stack',
            style: const TextStyle(
              fontSize: 12,
              height: 1.35,
              color: Color(0xFF7A1F1F),
            ),
          ),
        ),
      ),
    );
  }
}
