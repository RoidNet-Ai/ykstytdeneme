import 'dart:convert';
import 'dart:io';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:yks_tyt_deneme/main.dart' as app;

Future<void> pumpFor(WidgetTester t, int ms) async {
  for (var i = 0; i < ms ~/ 100; i++) {
    await t.pump(const Duration(milliseconds: 100));
  }
}

const _go = [
  'next', 'continue', 'start', 'get started', 'begin', 'done', "let's go", 'ok', 'got it', 'accept',
  'ileri', 'i\u0307leri', 'devam', 'ba\u015fla', 'basla', 'bitti', 'tamam', 'kabul',
  '\u0627\u0644\u062a\u0627\u0644\u064a', '\u0645\u062a\u0627\u0628\u0639\u0629', '\u0627\u0628\u062f\u0623', '\u062a\u0645', '\u0645\u0648\u0627\u0641\u0642',
];

List<Offset> bottomIcons(WidgetTester t) {
  final size = t.view.physicalSize / t.view.devicePixelRatio;
  final res = <Offset>[];
  for (final e in find.byType(Icon).evaluate()) {
    try {
      final c = t.getCenter(find.byElementPredicate((x) => x == e));
      if (c.dy > size.height * 0.86 && c.dy < size.height - 4) res.add(c);
    } catch (_) {}
  }
  res.sort((a, b) => a.dx.compareTo(b.dx));
  final out = <Offset>[];
  for (final o in res) {
    if (out.isEmpty || (o.dx - out.last.dx).abs() > 20) out.add(o);
  }
  return out;
}

Offset? goButton(WidgetTester t) {
  Offset? best;
  for (final e in find.byType(Text).evaluate()) {
    final w = e.widget as Text;
    final s = (w.data ?? w.textSpan?.toPlainText() ?? '').trim().toLowerCase();
    if (s.isEmpty) continue;
    if (!(_go.contains(s) || _go.any((k) => k.length > 3 && s.startsWith(k)) || s.startsWith('start ') || s.startsWith('ba\u015fla') || s.startsWith('\u0627\u0628\u062f\u0623'))) continue;
    try {
      final c = t.getCenter(find.byElementPredicate((x) => x == e));
      if (best == null || c.dy > best.dy) best = c;
    } catch (_) {}
  }
  if (best != null) return best;
  final size = t.view.physicalSize / t.view.devicePixelRatio;
  for (final e in find.byType(Text).evaluate()) {
    final w = e.widget as Text;
    final s = (w.data ?? '').trim().toLowerCase();
    if (s.isEmpty || s == 'back' || s == 'skip' || s == 'geri' || s.startsWith('skip')) continue;
    try {
      final c = t.getCenter(find.byElementPredicate((x) => x == e));
      if (c.dy > size.height * 0.85 && c.dy < size.height - 4 && (best == null || c.dx > best.dx)) best = c;
    } catch (_) {}
  }
  return best;
}

Offset? closeIcon(WidgetTester t) {
  final size = t.view.physicalSize / t.view.devicePixelRatio;
  Offset? best;
  for (final e in find.byType(Icon).evaluate()) {
    final w = e.widget as Icon;
    if (w.icon != Icons.close && w.icon != Icons.cancel) continue;
    try {
      final c = t.getCenter(find.byElementPredicate((x) => x == e));
      if (c.dy < size.height * 0.25 && (best == null || c.dy < best.dy)) best = c;
    } catch (_) {}
  }
  return best;
}

Offset? midRow(WidgetTester t) {
  final size = t.view.physicalSize / t.view.devicePixelRatio;
  Offset? best;
  var bestD = 1e9;
  for (final e in find.byType(Text).evaluate()) {
    final w = e.widget as Text;
    final s = (w.data ?? '').trim();
    if (s.length < 4) continue;
    try {
      final c = t.getCenter(find.byElementPredicate((x) => x == e));
      if (c.dy < size.height * 0.22 || c.dy > size.height * 0.85) continue;
      final d = (c.dy - size.height * 0.5).abs();
      if (d < bestD) { bestD = d; best = c; }
    } catch (_) {}
  }
  return best;
}

void main() {
  final b = IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets('store shots', (t) async {
    const dirPath = String.fromEnvironment('SHOT_DIR', defaultValue: '/tmp/shots/x');
    Directory(dirPath).createSync(recursive: true);
    var n = 0;
    Future<void> shot(String label) async {
      await b.convertFlutterSurfaceToImage();
      await t.pump();
      final bytes = await b.takeScreenshot('s$n');
      final p = '$dirPath/${(++n).toString().padLeft(2, '0')}.png';
      File(p).writeAsBytesSync(bytes);
      debugPrint('SHOT $n $label');
    }

    // Fixture: a plausible used device, for screenshots only. Never runs in a real install.
    final _n = DateTime.now();
    String _d(int ago) {
      final x = _n.subtract(Duration(days: ago));
      return '${x.year.toString().padLeft(4, '0')}-${x.month.toString().padLeft(2, '0')}-${x.day.toString().padLeft(2, '0')}';
    }
    await sp.setBool('onboarded', true);
    await sp.setInt('daily_goal', 20);
    await sp.setString('exam_date', _d(-21));
    await sp.setString('progress_v1', jsonEncode({
      'last': {'tr001': true, 'tr002': true, 'tr003': true, 'tr004': true, 'tr005': true, 'tr006': true, 'tr007': true, 'tr008': true, 'tr009': true, 'tr010': true, 'tr011': true, 'tr012': true, 'mt001': true, 'mt002': true, 'mt003': true, 'mt004': true, 'mt005': true, 'mt006': true, 'mt007': true, 'mt008': true, 'mt009': true, 'mt010': true, 'mt011': true, 'mt012': true, 'sb001': true, 'sb002': true, 'sb003': true, 'sb004': true, 'sb005': true, 'sb006': true, 'sb007': true, 'sb008': true, 'sb009': true, 'sb010': true, 'sb011': true, 'sb012': true, 'fn001': false, 'fn002': false, 'fn003': false, 'fn004': false, 'fn005': false, 'fn006': false, 'fn007': false, 'fn008': false},
      'answered': 44,
      'correct': 36,
      'daily': {_d(0): 22, _d(1): 18, _d(2): 27, _d(3): 14, _d(4): 21, _d(5): 16, _d(6): 25},
      'practiceDaily': {_d(0): 22, _d(1): 18},
      'due': {'fn001': [0, _d(0)], 'fn002': [0, _d(1)], 'fn003': [0, _d(2)], 'fn004': [0, _d(0)], 'fn005': [0, _d(1)]},
      'denemeler': [
        {'date': '${_d(1)}T19:20:00.000', 'd': 58, 'y': 8, 'b': 0, 's': {'turkce': [16, 2, 0], 'matematik': [14, 2, 0], 'sosyal': [14, 2, 0], 'fen': [14, 2, 0]}, 'm': 4},
        {'date': '${_d(3)}T19:20:00.000', 'd': 51, 'y': 12, 'b': 4, 's': {'turkce': [15, 3, 1], 'matematik': [12, 3, 1], 'sosyal': [12, 3, 1], 'fen': [12, 3, 1]}, 'm': 3},
        {'date': '${_d(6)}T19:20:00.000', 'd': 44, 'y': 16, 'b': 4, 's': {'turkce': [11, 4, 1], 'matematik': [11, 4, 1], 'sosyal': [11, 4, 1], 'fen': [11, 4, 1]}},
      ],
    }));
    
    await app.main();
    await pumpFor(t, 7000);

    for (var k = 0; k < 3; k++) {
      final c = closeIcon(t);
      if (c == null) break;
      debugPrint('STEP close');
      await t.tapAt(c);
      await pumpFor(t, 2000);
    }

    var steps = 0;
    while (steps < 12 && bottomIcons(t).length < 2) {
      final p = goButton(t);
      if (p == null) break;
      debugPrint('STEP go $steps');
      await t.tapAt(p);
      await pumpFor(t, 2500);
      steps++;
    }
    await shot('main');
    final tabs = bottomIcons(t);
    for (final p in tabs) {
      if (n >= 5) break;
      await t.tapAt(p);
      await pumpFor(t, 2500);
      await shot('tab');
    }
    if (tabs.isNotEmpty) {
      await t.tapAt(tabs.first);
      await pumpFor(t, 2000);
    }
    final sc = find.byType(Scrollable);
    if (sc.evaluate().isNotEmpty && n < 6) {
      await t.drag(sc.first, const Offset(0, -420));
      await pumpFor(t, 1500);
      await shot('scroll');
    }
    if (n < 6) {
      final row = midRow(t);
      if (row != null) {
        debugPrint('STEP row');
        await t.tapAt(row);
        await pumpFor(t, 2500);
        await shot('detail');
      }
    }
  });
}
