import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:yks_tyt_deneme/app.dart';
import 'package:yks_tyt_deneme/core/models/question.dart';
import 'package:yks_tyt_deneme/core/store/progress_store.dart';
import 'package:yks_tyt_deneme/features/plan/plan_page.dart';
import 'package:yks_tyt_deneme/features/quiz/option_tile.dart';
import 'package:yks_tyt_deneme/features/quiz/quiz_page.dart';

Future<(ProgressStore, QuestionBank)> boot() async {
  // Pro here: this test is about the answer flow, not the free tier. The tier
  // boundary has its own tests, so the practice screen opens without a gate.
  SharedPreferences.setMockInitialValues(
      {'onboarded': true, 'is_premium': true});
  final prefs = await SharedPreferences.getInstance();
  final bank = await QuestionBank.load(_FileBundle());
  return (ProgressStore(prefs), bank);
}

class _FileBundle extends CachingAssetBundle {
  @override
  Future<ByteData> load(String key) async {
    final bytes = await File(key).readAsBytes();
    return ByteData.sublistView(bytes);
  }
}

void main() {
  testWidgets('home shows countdown and subjects', (tester) async {
    final (store, bank) = (await tester.runAsync(boot))!;
    await tester.pumpWidget(YksApp(store: store, bank: bank));
    await tester.pump();
    expect(find.text('YKS TYT Deneme'), findsOneWidget);
    expect(find.text('Türkçe'), findsOneWidget);
    expect(find.text('Matematik', skipOffstage: false), findsWidgets);
  });

  testWidgets('practice: wrong answer reveals explanation and is recorded',
      (tester) async {
    final (store, bank) = (await tester.runAsync(boot))!;
    // The free-tier boundary now gates the topic list, and this test is about
    // recording an answer and revealing the explanation, so the quiz is driven
    // directly instead of walking a list that may be locked.
    await tester.pumpWidget(AppScope(
      store: store,
      bank: bank,
      child: MaterialApp(
        home: QuizPage(title: 'Trafik', questions: bank.all.take(5).toList()),
      ),
    ));
    await tester.pump();
    await tester.tap(find.byType(OptionTile).first);
    await tester.pump(const Duration(milliseconds: 300));
    expect(store.answered, 1);
    expect(find.textContaining('Sonraki soru'), findsOneWidget);
  });

  testWidgets('plan page shows days left, goal and today tasks', (tester) async {
    final (store, bank) = (await tester.runAsync(boot))!;
    await tester.pumpWidget(AppScope(
      store: store,
      bank: bank,
      child: MaterialApp(home: PlanPage(now: DateTime(2027, 6, 9))),
    ));
    await tester.pump();
    expect(find.text("TYT'ye 10 gün var"), findsOneWidget);
    expect(find.textContaining('Bugünün görevleri'), findsOneWidget);
    expect(find.textContaining('Yeni konu'), findsOneWidget);
  });
}
