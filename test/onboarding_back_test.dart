import 'package:shared_preferences/shared_preferences.dart';
import 'package:yks_tyt_deneme/core/models/question.dart';
import 'package:yks_tyt_deneme/core/store/progress_store.dart';
import 'package:yks_tyt_deneme/core/theme/app_theme.dart';
import 'package:yks_tyt_deneme/features/onboarding/onboarding_page.dart';
import 'package:yks_tyt_deneme/widgets/back_scope.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

void main() {
  late int exits;
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    exits = 0;
    BackScope.exit = () => exits++;
  });

  Future<void> pumpOnboarding(WidgetTester t) async {
    t.view.physicalSize = const Size(1170, 2532);
    t.view.devicePixelRatio = 3.0;
    addTearDown(t.view.reset);
    final prefs = await SharedPreferences.getInstance();
    await t.pumpWidget(
      AppScope(
        store: ProgressStore(prefs),
        bank: QuestionBank(const []),
        child: MaterialApp(
          theme: AppTheme.build(Brightness.light),
          home: OnboardingPage(onDone: () {}),
        ),
      ),
    );
    await t.pumpAndSettle();
  }

  Future<void> back(WidgetTester t) async {
    await t.binding.handlePopRoute();
    await t.pumpAndSettle();
  }

  const snack = 'Çıkmak için tekrar geri bas';

  testWidgets('back goes one screen, then asks, then exits', (t) async {
    await pumpOnboarding(t);
    await t.tap(find.text('İleri'));
    await t.pumpAndSettle();
    await t.tap(find.text('İleri'));
    await t.pumpAndSettle();
    expect(find.text('Başla'), findsOneWidget);
    await back(t);
    expect(find.text('Başla'), findsNothing);
    expect(find.text(snack), findsNothing);
    await back(t);
    expect(find.text(snack), findsNothing);
    expect(exits, 0);
    await back(t);
    expect(find.text(snack), findsOneWidget);
    expect(exits, 0);
    await back(t);
    expect(exits, 1);
  });

  testWidgets('a slow second back only asks again', (t) async {
    await pumpOnboarding(t);
    await back(t);
    await t.pump(const Duration(seconds: 3));
    await back(t);
    expect(exits, 0);
    await t.pump(const Duration(seconds: 3));
  });
}
