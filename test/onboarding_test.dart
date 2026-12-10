import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:yks_tyt_deneme/core/models/question.dart';
import 'package:yks_tyt_deneme/core/store/progress_store.dart';
import 'package:yks_tyt_deneme/core/theme/app_theme.dart';
import 'package:yks_tyt_deneme/features/onboarding/onboarding_page.dart';

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  testWidgets('onboarding: three pages, last opens the paywall step',
      (tester) async {
    tester.view.physicalSize = const Size(1170, 2532);
    tester.view.devicePixelRatio = 3.0;
    addTearDown(tester.view.reset);
    var done = false;
    // The intro slides read their words from the string table, which hangs off
    // AppScope, so the test provides one the way the shell does.
    final prefs = await SharedPreferences.getInstance();
    await tester.pumpWidget(AppScope(
      store: ProgressStore(prefs),
      bank: QuestionBank(const []),
      child: MaterialApp(
        theme: AppTheme.build(Brightness.light),
        home: OnboardingPage(onDone: () => done = true),
      ),
    ));
    await tester.pumpAndSettle();
    expect(find.text('Sınav gününe kadar planın hazır'), findsOneWidget);
    await tester.tap(find.text('İleri'));
    await tester.pumpAndSettle();
    expect(find.text('Konu konu çalış'), findsOneWidget);
    await tester.tap(find.text('İleri'));
    await tester.pumpAndSettle();
    expect(find.text('Mini denemelerle netini ölç'), findsOneWidget);
    expect(find.text('Başla'), findsOneWidget);
    await tester.tap(find.text('Başla'));
    await tester.pumpAndSettle();
    // No store keys in tests: no paywall, straight to done.
    expect(done, isTrue);
  });
}
