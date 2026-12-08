import 'package:material_ui/material_ui.dart';
import 'package:in_app_review/in_app_review.dart';
import 'package:shared_preferences/shared_preferences.dart';


import 'app.dart';
import 'core/services/ad_service.dart';
import 'core/services/pro_service.dart';
import 'core/models/question.dart';
import 'core/store/progress_store.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  // Independent startup work runs concurrently to keep cold start short.
  final prefsFuture = SharedPreferences.getInstance();
  final bankFuture = QuestionBank.load();
  await ProService.init();
  await AdService.markFirstLaunchSeen();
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
