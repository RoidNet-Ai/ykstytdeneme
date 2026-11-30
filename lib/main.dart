import 'package:material_ui/material_ui.dart';
import 'package:in_app_review/in_app_review.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_crashlytics/firebase_crashlytics.dart';
import 'package:flutter/foundation.dart';

import 'app.dart';
import 'core/config/app_config.dart';
import 'core/services/pro_service.dart';
import 'core/models/question.dart';
import 'core/store/progress_store.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  // Independent startup work runs concurrently to keep cold start short.
  final prefsFuture = SharedPreferences.getInstance();
  final bankFuture = QuestionBank.load();
  await Future.wait([_initFirebase(), ProService.init()]);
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

  runApp(YksApp(store: store, bank: bank));
}

/// Firebase is optional: it only starts when built with
/// --dart-define=FIREBASE_ENABLED=true and the owner's config files exist.
/// Any failure leaves the app running without it.
Future<void> _initFirebase() async {
  if (!AppConfig.firebaseEnabled || kIsWeb) return;
  try {
    await Firebase.initializeApp();
    FlutterError.onError = FirebaseCrashlytics.instance.recordFlutterFatalError;
  } catch (e) {
    debugPrint('Firebase disabled: $e');
  }
}
