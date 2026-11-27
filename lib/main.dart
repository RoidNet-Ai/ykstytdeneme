import 'package:material_ui/material_ui.dart';
import 'package:in_app_review/in_app_review.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'app.dart';
import 'core/models/question.dart';
import 'core/store/progress_store.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final prefs = await SharedPreferences.getInstance();
  final bank = await QuestionBank.load();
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
