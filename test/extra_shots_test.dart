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
import 'package:yks_tyt_deneme/core/models/question.dart';
import 'package:yks_tyt_deneme/core/store/progress_store.dart';
import 'package:yks_tyt_deneme/core/theme/app_theme.dart';
import 'package:yks_tyt_deneme/features/mistakes/mistakes_page.dart';
import 'package:yks_tyt_deneme/features/settings/settings_page.dart';

/// Extra real screens for the Apple screenshot set (settings + mistakes),
/// same seed/fonts/viewport as test/screenshot_test.dart.
/// Run: flutter test test/extra_shots_test.dart --dart-define=SHOT_LANG=tr
const shotLang = String.fromEnvironment('SHOT_LANG', defaultValue: 'tr');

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

void main() {
  setUpAll(() async => initializeDateFormatting('en'));
  testWidgets('extra store screenshots', (tester) async {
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
        'version': '1.0.3',
        'buildNumber': '4',
      },
    );
    final key = GlobalKey();
    Future<void> show(Widget home) async {
      await tester.pumpWidget(RepaintBoundary(
        key: key,
        child: AppScope(
          store: store,
          bank: bank,
          child: MaterialApp(
            debugShowCheckedModeBanner: false,
            theme: AppTheme.build(Brightness.light),
            home: home,
          ),
        ),
      ));
      await tester.pumpAndSettle();
    }

    Future<void> shot(String name) async {
      await tester.runAsync(() => Future.delayed(const Duration(milliseconds: 200)));
      await tester.pump();
      final boundary =
          key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
      await tester.runAsync(() async {
        final image = await boundary.toImage(pixelRatio: 3);
        final data = await image.toByteData(format: ui.ImageByteFormat.png);
        final dir = Directory('test/screenshots/$shotLang')
          ..createSync(recursive: true);
        await File('${dir.path}/$name.png').writeAsBytes(data!.buffer.asUint8List());
      });
    }

    await show(const Scaffold(body: SettingsPage()));
    await shot('11_settings');
    await show(const MistakesPage());
    await shot('12_mistakes');
    // ignore: avoid_print
    print('extra shots: lang=$shotLang frames=2');
  });
}
