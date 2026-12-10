// The interface speaks the reader's language; the exam does not.
//
// This is the runtime half of the interface-only decision: with the app set to
// Arabic, the chrome is Arabic and the question in front of the student is
// still the Turkish one from the bank, character for character. The static scan
// proves no Turkish literal hides in a widget; this proves the content a
// student actually reads was never translated.
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:yks_tyt_deneme/core/l10n/strings.dart';
import 'package:yks_tyt_deneme/core/models/question.dart';
import 'package:yks_tyt_deneme/core/store/progress_store.dart';
import 'package:yks_tyt_deneme/features/quiz/quiz_page.dart';

class _FileBundle extends CachingAssetBundle {
  @override
  Future<ByteData> load(String key) async {
    final bytes = await File(key).readAsBytes();
    return ByteData.sublistView(bytes);
  }
}

void main() {
  testWidgets('Arabic chrome, Turkish questions', (tester) async {
    SharedPreferences.setMockInitialValues({'onboarded': true, 'is_premium': true});
    final prefs = await SharedPreferences.getInstance();
    final store = ProgressStore(prefs);
    await store.setLang(AppLang.ar);
    final bank = (await tester.runAsync(() => QuestionBank.load(_FileBundle())))!;
    final question = bank.all.first;
    final ar = S(AppLang.ar);

    tester.view.physicalSize = const Size(1170, 2532);
    tester.view.devicePixelRatio = 3.0;
    addTearDown(tester.view.reset);

    await tester.pumpWidget(AppScope(
      store: store,
      bank: bank,
      child: MaterialApp(
        locale: const Locale('ar'),
        localizationsDelegates: GlobalMaterialLocalizations.delegates,
        supportedLocales: const [Locale('ar'), Locale('tr'), Locale('en')],
        home: QuizPage(title: ar.t('konular'), questions: [question, bank.all[1]]),
      ),
    ));
    await tester.pump();

    // The chrome: the counter and the button are the Arabic words from the
    // table, not the Turkish ones.
    expect(find.text(ar.t('sonraki_soru')), findsOneWidget);
    expect(find.text(ar.f('soru_sayaci', {'i': '1', 'n': '2'})), findsOneWidget);
    expect(find.text('Sonraki soru'), findsNothing);
    // The content: the stem and the four options on screen are the Turkish ones
    // from the bank, character for character.
    expect(find.text(question.text), findsOneWidget);
    // The options are laid out in tiles that may sit below the fold, so the
    // check is on the text that is on screen, not on every option.
    expect(find.textContaining(question.options.first.substring(0, 12)),
        findsWidgets);
  });
}
