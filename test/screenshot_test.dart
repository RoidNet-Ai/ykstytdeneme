@Tags(['screenshots'])
library;

import 'dart:convert';
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:yks_tyt_deneme/app.dart';
import 'package:yks_tyt_deneme/features/plan/plan_page.dart';
import 'package:yks_tyt_deneme/core/models/question.dart';
import 'package:yks_tyt_deneme/core/store/progress_store.dart';
import 'package:yks_tyt_deneme/core/theme/app_theme.dart';
import 'package:yks_tyt_deneme/features/quiz/quiz_page.dart';
import 'package:yks_tyt_deneme/features/quiz/results_page.dart';

/// Real app screens rendered with the real widgets and fonts.
/// Run: flutter test --tags screenshots   (writes to /tmp/yks_shots)

/// The pass draws the language in SHOT_LANG (default tr) and writes to
/// `test/screenshots/<lang>/`, which is committed. The app reads its language from app_lang, so the
/// seed carries it: without that key every pass draws the default language.
const shotLang = String.fromEnvironment('SHOT_LANG', defaultValue: 'tr');
const _knownLangs = ['tr', 'ar', 'en'];

class _FileBundle extends CachingAssetBundle {
  @override
  Future<ByteData> load(String key) async =>
      ByteData.sublistView(await File(key).readAsBytes());
}

Future<void> _loadFonts() async {
  final inter = await File('test/fonts/InterVariable.ttf').readAsBytes();
  await (FontLoader('Roboto')..addFont(Future.value(ByteData.sublistView(inter))))
      .load();
  Future<ByteData> fb(String p) async => ByteData.sublistView(await File(p).readAsBytes());
  await (FontLoader('PT Sans')
        ..addFont(fb('assets/fonts/ptsans/PTSans-Regular.ttf'))
        ..addFont(fb('assets/fonts/ptsans/PTSans-Bold.ttf')))
      .load();
  await (FontLoader('Almarai')
        ..addFont(fb('assets/fonts/almarai/Almarai-Regular.ttf'))
        ..addFont(fb('assets/fonts/almarai/Almarai-Bold.ttf')))
      .load();
  final icons = await File('test/fonts/MaterialIcons-Regular.otf').readAsBytes();
  await (FontLoader('MaterialIcons')
        ..addFont(Future.value(ByteData.sublistView(icons))))
      .load();
}

Map<String, Object> _seed(QuestionBank bank, String lang) {
  final now = DateTime.utc(2026, 12, 21, 9, 30);
  final last = <String, bool>{};
  var i = 0;
  for (final q in bank.all) {
    if (i % 3 != 2 && i < 40) last[q.id] = i % 7 != 0;
    i++;
  }
  final daily = <String, int>{};
  const counts = [12, 18, 0, 25, 14, 9, 21];
  for (var d = 0; d < 7; d++) {
    final day = DateTime(now.year, now.month, now.day - d);
    if (counts[d] > 0) daily[ProgressStore.dayKey(day)] = counts[d];
  }
  return {
    'onboarded': true,
    'app_lang': lang,
    'progress_v1': jsonEncode({
      'last': last,
      'answered': 99,
      'correct': 76,
      'daily': daily,
      'denemeler': [
        {'date': now.subtract(const Duration(days: 3)).toIso8601String(), 'd': 11, 'y': 6, 'b': 3, 's': {'turkce': [6, 3, 1], 'sosyal': [3, 1, 1], 'matematik': [4, 5, 1], 'fen': [2, 2, 1]}},
        {'date': now.subtract(const Duration(days: 1)).toIso8601String(), 'd': 14, 'y': 4, 'b': 2, 's': {'turkce': [7, 2, 1], 'sosyal': [3, 1, 1], 'matematik': [5, 3, 2], 'fen': [3, 1, 1]}},
      ],
    }),
  };
}

/// Frames this run wrote. Printed at the end, so a run that drew one language
/// or stopped halfway cannot read as a complete set.
var _frames = 0;

Future<void> _shot(WidgetTester tester, GlobalKey key, String name) async {
_frames++;
  await tester.runAsync(() => Future.delayed(const Duration(milliseconds: 200)));
  await tester.pump();
  final boundary =
      key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
  await tester.runAsync(() async {
    final image = await boundary.toImage(pixelRatio: 3);
    final data = await image.toByteData(format: ui.ImageByteFormat.png);
    // Tracked, not build/: the store art is composed from these frames, and
    // art whose inputs are untracked cannot be regenerated from the commit
    // that produced it.
    final dir = Directory('test/screenshots/$shotLang')
      ..createSync(recursive: true);
    await File('${dir.path}/$name.png').writeAsBytes(data!.buffer.asUint8List());
  });
}

final _arabic = RegExp(r'[\u0600-\u06FF]');

/// A pass that asked for a language and drew another one has failed.
void expectShotLanguage(WidgetTester tester, String lang) {
  final onScreen = find
      .byType(Text)
      .evaluate()
      .map((e) => (e.widget as Text).data ?? '')
      .join(' ');
  if (lang == 'ar') {
    expect(_arabic.hasMatch(onScreen), isTrue,
        reason: 'SHOT_LANG=ar but nothing Arabic is on screen');
  } else {
    expect(_arabic.hasMatch(onScreen), isFalse,
        reason: 'SHOT_LANG=$lang but Arabic is on screen');
  }
}

void main() {
  // DateFormat with a named locale needs that locale's data, and a bare test
  // never goes through MaterialApp to load it. Without this the capture throws
  // LocaleDataException from core/l10n/num_format.dart on the first screen that
  // formats a date.
  setUpAll(() async => initializeDateFormatting('en'));

  setUpAll(_loadDeclaredFonts);
  testWidgets('store screenshots', (tester) async {
    if (!_knownLangs.contains(shotLang)) {
      throw ArgumentError('SHOT_LANG=$shotLang is not a language this app '
          'draws; use tr, ar or en');
    }
    tester.view.physicalSize = const Size(1170, 2532);
    tester.view.devicePixelRatio = 3.0;
    addTearDown(tester.view.reset);
    final (store, bank) = (await tester.runAsync(() async {
      await _loadFonts();
      final bank = await QuestionBank.load(_FileBundle());
      SharedPreferences.setMockInitialValues(_seed(bank, shotLang));
      return (ProgressStore(await SharedPreferences.getInstance()), bank);
    }))!;
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      const MethodChannel('dev.fluttercommunity.plus/package_info'),
      (call) async => <String, dynamic>{
        'appName': 'YKS TYT Deneme',
        'packageName': 'com.roidnet.ykstytdeneme',
        'version': '1.0.0',
        'buildNumber': '1',
      },
    );
    final key = GlobalKey();

    Future<void> show(Widget home, {Brightness brightness = Brightness.light}) async {
      await tester.pumpWidget(RepaintBoundary(
        key: key,
        child: AppScope(
          store: store,
          bank: bank,
          child: MaterialApp(
            debugShowCheckedModeBanner: false,
            theme: AppTheme.build(brightness),
            home: home,
          ),
        ),
      ));
      await tester.pumpAndSettle();
    }

    Question qFind(String part) =>
        bank.all.firstWhere((q) => q.text.contains(part));

    // Tabs
    await show(const AppShell());
    await _shot(tester, key, '01_home');
    expectShotLanguage(tester, shotLang);
    await tester.tap(findNav(1));
    await tester.pumpAndSettle();
    await _shot(tester, key, '02_topics');
    await tester.tap(findNav(2));
    await tester.pumpAndSettle();
    await _shot(tester, key, '03_deneme');
    await tester.tap(findNav(3));
    await tester.pumpAndSettle();
    await _shot(tester, key, '04_stats');

    await show(PlanPage(now: DateTime(2026, 11, 28)));
    await _shot(tester, key, '09_plan');
    await show(const AppShell(), brightness: Brightness.dark);
    await _shot(tester, key, '10_dark_home');

    // Quiz states
    final para = qFind('Kitap okuma alışkanlığı');
    await show(QuizPage(title: 'Paragraf', questions: [para]));
    await _shot(tester, key, '05_quiz_question');
    final yazim = qFind('yazım yanlışı vardır');
    await show(QuizPage(title: 'Yazım Kuralları', questions: [yazim]));
    await tester.tap(find.text(yazim.options[(yazim.answer + 1) % 5]));
    await tester.pumpAndSettle();
    await _shot(tester, key, '06_quiz_wrong_explained');

    final math = qFind('2^(x+1)');
    await show(QuizPage(title: 'Üslü Sayılar', questions: [math]));
    await tester.tap(find.text(math.options[math.answer]));
    await tester.pumpAndSettle();
    await _shot(tester, key, '07_quiz_math_correct');

    final mix = [para, math, qFind('ünsüz yumuşaması')];
    await show(ResultsPage(
      title: 'Mini deneme',
      questions: mix,
      chosen: {0: para.answer, 1: (math.answer + 1) % 5},
      exam: true,
    ));
    await _shot(tester, key, '08_results');

    // The capture workflow greps this exact line out of the log, so it stays a
    // print: debugPrint goes through a throttle queue and can reach the log
    // after the step that reads it. The other test files that print carry the
    // same ignore for the same reason.
    // ignore: avoid_print
    print('store shots: lang=$shotLang frames=$_frames dir=test/screenshots/$shotLang');
    // Ten frames a language is the set this app ships. A run that writes fewer
    // has stopped early and must not read as a complete set.
    expect(_frames, 10,
        reason: 'the capture wrote $_frames frames for lang=$shotLang, not 10: '
            'a short run must not read as a complete set');
  });
}

Finder findNav(int i) => find.byType(NavigationDestination).at(i);

/// Register every family the app declares in pubspec.yaml.
///
/// The loader above lists families by hand, so a family the theme names but that
/// list never mentions renders as Ahem in a headless capture: a solid block where
/// the text should be, with nothing failing. This walks pubspec instead, so a
/// family added to the theme is registered the moment it is declared.
Future<void> _loadDeclaredFonts() async {
  final lines = File('pubspec.yaml').readAsLinesSync();
  String? family;
  for (final line in lines) {
    final fam = RegExp(r'^\s*-\s*family:\s*(\S+)').firstMatch(line);
    if (fam != null) {
      family = fam.group(1);
      continue;
    }
    final asset = RegExp(r'^\s*-\s*asset:\s*(\S+)').firstMatch(line);
    if (asset != null && family != null) {
      final loader = FontLoader(family);
      loader.addFont(
        Future.value(
          File(asset.group(1)!).readAsBytesSync().buffer.asByteData(),
        ),
      );
      await loader.load();
    }
  }
}
