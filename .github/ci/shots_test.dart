import 'dart:convert';
import 'dart:io';
import 'package:shared_preferences/shared_preferences.dart';
// The app builds its widgets from package:material_ui, a re-hosted copy of the
// Material library. Its InkWell, FilledButton, NavigationBar and Scaffold are
// different classes from package:flutter/material.dart's even though they have
// the same names, so a find.byType against the flutter copy matches nothing and
// the finder falls back to pixels without saying so. The capture imports the
// library the app itself imports, so a type finder matches the widgets on screen.
import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:yks_tyt_deneme/core/models/question.dart';
import 'package:yks_tyt_deneme/features/quiz/option_tile.dart';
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

String pageSig(WidgetTester t) {
  final parts = <String>[];
  for (final e in find.byType(Text).evaluate().take(40)) {
    final w = e.widget as Text;
    final s = (w.data ?? w.textSpan?.toPlainText() ?? '').trim();
    if (s.isNotEmpty) parts.add(s);
  }
  return parts.join('|');
}

List<Offset> bottomIcons(WidgetTester t) {
  final size = t.view.physicalSize / t.view.devicePixelRatio;
  // On a tablet the bar sits lower and the content above it reaches into the
  // band a phone uses, so a phone-sized band picked up icons that are not tabs
  // and the walk tapped into a question instead of switching tabs.
  final band = size.shortestSide >= 600 ? size.height - 100 : size.height * 0.86;
  final res = <Offset>[];
  for (final e in find.byType(Icon).evaluate()) {
    try {
      final c = t.getCenter(find.byElementPredicate((x) => x == e));
      if (c.dy > band && c.dy < size.height - 4) res.add(c);
    } catch (_) {}
  }
  res.sort((a, b) => a.dx.compareTo(b.dx));
  final out = <Offset>[];
  for (final o in res) {
    if (out.isEmpty || (o.dx - out.last.dx).abs() > 20) out.add(o);
  }
  return out;
}

// The app stops serving questions once the day's cookie time is used up and
// puts a limit dialog on top. A frame of that dialog is never a store frame,
// and it must not end the pass either: dismiss it and keep walking.
const _limitWords = [
  '\u00e7erez s\u00fcresi bitti', 'cerez suresi bitti', 's\u00fcren doldu', 'suren doldu',
  'daily limit', 'cookie limit', 'out of cookies',
];

bool limitDialogUp(WidgetTester t) {
  for (final e in find.byType(Text).evaluate().take(60)) {
    final w = e.widget as Text;
    final s = (w.data ?? w.textSpan?.toPlainText() ?? '').toLowerCase();
    if (s.isEmpty) continue;
    if (_limitWords.any((k) => s.contains(k))) return true;
  }
  return false;
}

Future<void> clearLimit(WidgetTester t) async {
  for (var i = 0; i < 4 && limitDialogUp(t); i++) {
    debugPrint('LIMIT dialog up: dismissing (try ${i + 1})');
    await t.binding.handlePopRoute();
    await pumpFor(t, 1200);
  }
}

// The shell's own tab bar, found by widget type: a card chevron sitting in the
// same bottom strip is never mistaken for a tab. Falls back to the pixel
// heuristic when an app builds its bar some other way.
// Destination order in the widget tree is the logical order: index 0 is home
// in every locale. This used to sort the centres by dx and call the leftmost
// tab home. In an RTL shell the leftmost destination is the LAST one, usually
// settings, so the reset tap and the home scroll photographed settings and
// called it home.
List<Offset> navTargets(WidgetTester t) {
  final res = <Offset>[];
  for (final bar in find.byType(NavigationBar).evaluate()) {
    for (final e in find.descendant(of: find.byElementPredicate((x) => x == bar), matching: find.byType(NavigationDestination)).evaluate()) {
      try { res.add(t.getCenter(find.byElementPredicate((x) => x == e))); } catch (_) {}
    }
  }
  if (res.length >= 2) return _homeFirst(t, res);
  final fb = bottomIcons(t);
  // The pixel fallback is ordered left to right, which in RTL is the reverse of
  // the logical order, so flip it back.
  return _homeFirst(t, _rtlShell(t) ? fb.reversed.toList() : fb);
}

// Home is the first destination in this fleet's shells, and its icon is the same
// in every language. If the list does not start at the home icon but ends at it,
// the order came from pixels in a right-to-left shell and is reversed; the ar
// pass opened settings and called it tab1 for exactly that reason. The icon is
// used to check the order, not to build a second list.
List<Offset> _homeFirst(WidgetTester t, List<Offset> tabs) {
  final home = _homeIconOffset(t);
  if (home == null || tabs.length < 2) return tabs;
  bool at(Offset o) => (o.dx - home.dx).abs() < 24 && (o.dy - home.dy).abs() < 48;
  if (at(tabs.first)) return tabs;
  if (at(tabs.last)) return tabs.reversed.toList();
  return tabs;
}

Offset? _homeIconOffset(WidgetTester t) {
  final size = t.view.physicalSize / t.view.devicePixelRatio;
  final band = size.shortestSide >= 600 ? size.height - 100 : size.height * 0.86;
  for (final e in find.byType(Icon).evaluate()) {
    final w = e.widget as Icon;
    if (w.icon != Icons.home_outlined && w.icon != Icons.home_rounded) continue;
    try {
      final c = t.getCenter(find.byElementPredicate((x) => x == e));
      if (c.dy > band && c.dy < size.height - 4) return c;
    } catch (_) {}
  }
  return null;
}

bool _rtlShell(WidgetTester t) {
  final els = find.byType(Scaffold).evaluate().toList();
  if (els.isEmpty) return false;
  return Directionality.of(els.first) == TextDirection.rtl;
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

// A frame is a screen of this app, never whatever iOS puts on top of it: a share
// sheet a row opened was photographed as a store frame. iOS takes the app out of
// the resumed state while a system sheet is up, so this is visible before the
// shot. The test cannot dismiss that sheet, so the capture fails and names the
// screen rather than shipping the sheet as a store image.
Future<void> requireForeground(WidgetTester t, String label) async {
  for (var i = 0; i < 5; i++) {
    final state = WidgetsBinding.instance.lifecycleState;
    if (state == null || state == AppLifecycleState.resumed) return;
    await pumpFor(t, 400);
  }
  final state = WidgetsBinding.instance.lifecycleState;
  throw StateError('$label: the app is $state, so a system dialog is on top of it; '
      'that frame is not a screen of this app and must not be shipped');
}

// A control of the app's own, found by the words it shows. Used where the label
// is the only stable thing about it.
Offset? labelTap(WidgetTester t, List<String> labels) {
  final size = t.view.physicalSize / t.view.devicePixelRatio;
  for (final e in find.byType(Text).evaluate()) {
    final w = e.widget as Text;
    final s = (w.data ?? w.textSpan?.toPlainText() ?? '').trim().toLowerCase();
    // The whole label, never a substring: the quiz's own button says "See the
    // result", so a substring search found a control that was not the one asked
    // for and named a question as the result page. Where two controls can share
    // a word, the label given here has to be the full one.
    if (s.isEmpty || !labels.any((k) => s == k)) continue;
    try {
      final c = t.getCenter(find.byElementPredicate((x) => x == e));
      if (c.dy < size.height * 0.1 || c.dy > size.height * 0.92) continue;
      return c;
    } catch (_) {}
  }
  return null;
}

// An answer option of the quiz: each one is an InkWell inside an OptionTile, so
// the topmost one below the question is the first option.
Offset? firstOption(WidgetTester t) {
  final size = t.view.physicalSize / t.view.devicePixelRatio;
  Offset? best;
  for (final e in find.byType(InkWell).evaluate()) {
    try {
      final f = find.byElementPredicate((x) => x == e);
      final c = t.getCenter(f);
      // By the tile's own height, not a fraction of the screen: an option sits
      // wherever the question ends, and a fixed fraction missed every option on
      // the phone passes.
      final box = t.getSize(f);
      if (box.height < 44 || box.height > 200) continue;
      if (c.dy < size.height * 0.06 || c.dy > size.height * 0.96) continue;
      if (best == null || c.dy < best.dy) best = c;
    } catch (_) {}
  }
  return best;
}

// The option the question itself marks correct, found through the app's own
// bank. The walker used to tap the first option, so whether the answer frame said
// "Correct!" or "Wrong" was luck: the phone pass photographed a green correct
// answer and the pad pass a red "Wrong. Correct answer: B" on the same step, and
// the result page read 4/10. A store frame that says Wrong is the app advertising
// a failed quiz. The options on screen are matched to the bank by their text, so
// the answer comes from the app's data rather than from a guess.
// The option the question itself marks correct, as a finder, so the caller can
// scroll it into view before tapping. The walker used to tap the first option, so
// whether the answer frame said "Correct!" or "Wrong" was luck: the phone pass
// photographed a green correct answer and the pad pass a red "Wrong. Correct
// answer: B" on the same step, and the result page read 4/10. A store frame that
// says Wrong is the app advertising a failed quiz.
//
// The stem identifies the question and is always on screen; the option list is
// lazy, so a five-option question whose last option is below the fold has four
// tiles in the tree and matches nothing by its options.
class OptionPick {
  OptionPick(this.finder, this.tapped, this.correct);
  final Finder finder;
  final int tapped;
  final int correct;
}

Future<OptionPick?> optionFinder(WidgetTester t, QuestionBank bank,
    {required bool right}) async {
  final onScreen = <String>{};
  for (final e in find.byType(Text).evaluate()) {
    final w = e.widget as Text;
    final s = (w.data ?? w.textSpan?.toPlainText() ?? '').trim();
    if (s.isNotEmpty) onScreen.add(s);
  }
  // Whitespace and case are the renderer's business, not the question's, and a
  // long stem can be wrapped or elided on screen. Compare normalized text, and
  // fall back to a long shared prefix rather than declaring the question unknown
  // and tapping an option at random.
  String norm(String v) => v.replaceAll(RegExp(r'\s+'), ' ').trim().toLowerCase();
  final normed = onScreen.map(norm).toList();
  Question? match;
  for (final q in bank.all) {
    if (normed.contains(norm(q.text))) { match = q; break; }
  }
  if (match == null) {
    var bestLen = 0;
    for (final q in bank.all) {
      final stem = norm(q.text);
      if (stem.length < 40) continue;
      for (final st in normed) {
        var i = 0;
        while (i < stem.length && i < st.length && stem[i] == st[i]) {
          i++;
        }
        if (i >= 40 && i > bestLen) { bestLen = i; match = q; }
      }
    }
  }
  // Resolve the tile by its widget at tap time, never by an Element captured
  // before a scroll. The option list is lazy and the tiles carry no keys, so
  // Flutter reuses an element for whichever option now sits in that slot: a
  // captured element followed a scroll straight onto option A, and the run that
  // was meant to answer 8 of 10 answered question 7 with A and finished 7/10.
  // The letter is the only stable handle on a tile, so the finder is rebuilt from
  // it and evaluated when the tap happens.
  Finder tileFor(String l) => find.byWidgetPredicate(
        (w) => w is OptionTile && w.letter == l,
        description: 'option tile $l');
  var tiles = find.byType(OptionTile).evaluate().toList();
  if (tiles.isEmpty) return null;
  final firstLetter = (tiles.first.widget as OptionTile).letter;
  if (match == null) {
    debugPrint('NOTE option: no bank question matches the stem on screen');
    return OptionPick(tileFor(firstLetter), Question.letters.indexOf(firstLetter), -1);
  }
  final correct = match.answer;
  final idx = right ? correct : (correct + 1) % Question.letters.length;
  final letter = Question.letters[idx];
  for (var look = 0; look < 3; look++) {
    final f = tileFor(letter);
    if (f.evaluate().isNotEmpty) {
      return OptionPick(f, Question.letters.indexOf(letter), correct);
    }
    // The tile is not built yet because it sits below the fold. Scroll the quiz
    // and look again rather than tapping an option that is not the one meant.
    final sc = find.byType(Scrollable);
    if (sc.evaluate().isEmpty) break;
    await t.drag(sc.last, const Offset(0, -260));
    await pumpFor(t, 800);
  }
  debugPrint('NOTE option: the $letter tile of ${match.id} is not on screen');
  return OptionPick(tileFor(firstLetter), Question.letters.indexOf(firstLetter), correct);
}

// The quiz's Next button: a FilledButton in the bottom bar, so the lowest one.
Offset? bottomButton(WidgetTester t) {
  Offset? best;
  for (final e in find.byType(FilledButton).evaluate()) {
    try {
      final c = t.getCenter(find.byElementPredicate((x) => x == e));
      if (best == null || c.dy > best.dy) best = c;
    } catch (_) {}
  }
  return best;
}

// The result page carries its own title, so the walker looks for that word
// instead of for a layout.
// The result page carries its own title, so the walker looks for that word
// instead of for a layout. The word is the app's, so it is given in every
// language the capture runs in: Turkish only meant the walker never saw the
// result page in English or Arabic, and threw on a round that had finished.
const _resultTitles = ['sonu\u00e7', 'result', '\u0627\u0644\u0646\u062a\u064a\u062c\u0629'];

bool resultsShown(WidgetTester t) {
  for (final e in find.byType(Text).evaluate()) {
    final w = e.widget as Text;
    final s = (w.data ?? w.textSpan?.toPlainText() ?? '').trim().toLowerCase();
    for (final k in _resultTitles) {
      // The whole text, not a substring: the quiz's own button says "See the
      // result" and "عرض النتيجة", so a contains() test called the last question
      // the result page and the set shipped a question under the result's name.
      // The result page's title is the bare word, so the word is what is matched.
      if (s == k) return true;
    }
  }
  return false;
}

// Where the navigation stack stands: how many routes are stacked, and which one is
// on top. Both, because neither alone is arrival. Depth alone misses a replace, which
// keeps the depth and swaps the screen. canPop alone is wrong at depth two: standing
// on a pushed screen, every push is canPop-true before and after the tap, so a correct
// tap read as no navigation.
//
// This walker names no screen from a tap, so it uses neither; the predicate lives here
// because test/walker_stack_test.dart holds the shared arrival rule to its cases
// against whichever walker the repo carries.
class StackTop {
  const StackTop(this.depth, this.top);
  final int depth;
  final String top;
  @override
  String toString() => 'depth $depth, top $top';
}

// The pages-based navigator's stack, or null when this navigator does not use the
// pages API. Null is not "no navigation": it means arrival cannot be judged here.
// A stack top, from whichever navigator this app uses.
//
// The pages API is the clean read where it exists, but it is empty on a Navigator
// 1.0 app even while routes are pushed, and null here means "unmeasured", which the
// tap steps record as a gap. That is how one capture lost cta and detail with the
// taps having worked: the walker could not see the stack, so it blamed the app.
//
// When pages is empty the stack is read from the routes themselves. A route is on
// the stack while it is active, and the one on top is the current one, so counting
// the active routes is the depth and naming the current route is the top.
/// Which screen the frame just taken is on: the current route, and the first
/// real title drawn near the top of it.
///
/// The verifier refuses a manifest that names two ids without saying which
/// screen each one is, because two ids on one screen is padding and filenames
/// cannot tell that apart from two screens. So the walker states it from the
/// tree it is standing on rather than from the label it chose.
String screenMarker(WidgetTester t) {
  final top = stackTop(t)?.top ?? '';
  final route = top.replaceFirst(RegExp(r'#[^#]*$'), '');
  final size = t.view.physicalSize / t.view.devicePixelRatio;
  final cutoff = size.height * 0.22;
  final looksNumeric = RegExp(r'^[0-9:.,/ %+-]+$');
  var title = '';
  var bestY = double.infinity;
  for (final e in find.byType(Text).evaluate().take(40)) {
    final w = e.widget as Text;
    final s = (w.data ?? w.textSpan?.toPlainText() ?? '').trim();
    if (s.length < 4 || looksNumeric.hasMatch(s)) continue;
    final ro = e.renderObject;
    if (ro is! RenderBox || !ro.hasSize) continue;
    final y = ro.localToGlobal(Offset.zero).dy;
    if (y > cutoff || y >= bestY) continue;
    bestY = y;
    title = s.length > 48 ? s.substring(0, 48) : s;
  }
  if (title.isEmpty) return route;
  return route.isEmpty ? title : '$route :: $title';
}

StackTop? stackTop(WidgetTester t) {
  final f = find.byType(Navigator);
  if (f.evaluate().isEmpty) return null;
  try {
    final pages = t.state<NavigatorState>(f.first).widget.pages;
    if (pages.isNotEmpty) {
      final last = pages.last;
      final name = last.name == null ? '' : ':${last.name}';
      final key = last.key == null ? '' : '#${last.key}';
      return StackTop(pages.length, '${last.runtimeType}$name$key');
    }
  } catch (_) {
    // A navigator that cannot be read here is not the end of it: the routes below
    // may still be visible.
  }
  try {
    final active = <Route<dynamic>>{};
    Route<dynamic>? current;
    for (final e in t.allElements) {
      // ModalRoute.of registers the element as a dependent of that route, and a
      // deactivated element is not a descendant of it any more: asking about one is
      // what made the canary throw a framework assertion during the next rebuild.
      if (!e.mounted) continue;
      Route<dynamic>? r;
      try {
        r = ModalRoute.of(e);
      } catch (_) {
        r = null;
      }
      if (r == null || !r.isActive) continue;
      active.add(r);
      if (r.isCurrent) current = r;
    }
    if (active.isEmpty || current == null) return null;
    // The route's own identity, not only its type and name: two pushes of the same
    // route type with no name are two different screens, and comparing type and name
    // alone reads the second one as no navigation at all - which is the defect this
    // fallback exists to fix, one level down.
    final name = current.settings.name == null ? '' : ':${current.settings.name}';
    return StackTop(active.length, '${current.runtimeType}$name#${current.hashCode}');
  } catch (_) {
    return null;
  }
}

// Which arrival fact fired, or null when neither did. Pure, so the test suite can
// hold the cases.
String? arrivalReason(StackTop? before, StackTop? after) {
  if (before == null || after == null) return null;
  if (after.depth > before.depth) return 'depth ${before.depth} -> ${after.depth}';
  if (after.top != before.top) return 'the top of the stack changed to ${after.top}';
  return null;
}

void main() {
  final b = IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets('store shots', (t) async {
    const dirPath = String.fromEnvironment('SHOT_DIR', defaultValue: '/tmp/shots/x');
    Directory(dirPath).createSync(recursive: true);
    // flutter_test checks that the test left ErrorWidget.builder alone, and the
    // app sets it in main(). Save it here and put it back when the test ends.
    final savedErrorBuilder = ErrorWidget.builder;
    addTearDown(() => ErrorWidget.builder = savedErrorBuilder);
    // A retried run writes into the same directory; start from an empty manifest
    // so no screen id is recorded twice.
    // Which device kind this set was drawn on. The verifier matches a set to a
    // table row by this line, and without it the whole set is unmeasurable: a
    // complete capture that nothing can compare, which is what happened on the
    // first dispatch. The workflow declares the kind because it booted the
    // simulator and cannot be wrong about it, and there is deliberately no
    // default here - a run that forgot to say which device writes no line at
    // all, and the verifier keeps refusing that set rather than filing it under
    // a guess.
    const shotKind = String.fromEnvironment('SHOT_KIND');
    File('$dirPath/manifest.txt')
        .writeAsStringSync(shotKind.isEmpty ? '' : '# kind: $shotKind\n');
    // package_info_plus has no host implementation inside `flutter test`, and the
    // settings screen asks it for the version. On a device the plugin answers; in
    // the dry walk the future never settles, lands as an unhandled
    // MissingPluginException, and fails the test after every frame was written.
    // Stub the channel so a local dry walk reports the walk, not the host's gap.
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(
      const MethodChannel('dev.fluttercommunity.plus/package_info'),
      (call) async => <String, dynamic>{
        'appName': 'YKS TYT Deneme',
        'packageName': 'com.roidnet.yks',
        'version': '1.0.0',
        'buildNumber': '1',
      },
    );
    var n = 0;
    // Frames already captured in this pass, by their bytes. Two shots that
    // produce the same image are the same screen however the widget tree got
    // there, so the second is dropped instead of being written under a new id.
    final capturedBytes = <List<int>>[];
    var shotCalls = 0;
    bool sameAsEarlier(List<int> bytes) {
      for (final prev in capturedBytes) {
        if (prev.length != bytes.length) continue;
        var same = true;
        for (var i = 0; i < bytes.length; i++) {
          if (prev[i] != bytes[i]) { same = false; break; }
        }
        if (same) return true;
      }
      return false;
    }

    Future<bool> shot(String label, {String? note}) async {
      // A screenshot taken too early can return the previous surface, so an
      // image that repeats an earlier frame is retried before it is dropped.
      for (var attempt = 0; attempt < 3; attempt++) {
        await requireForeground(t, label);
        if (limitDialogUp(t)) {
          await clearLimit(t);
          await pumpFor(t, 800);
          if (limitDialogUp(t)) {
            debugPrint('SKIP $label: the daily limit dialog is on screen');
            continue;
          }
        }
        await b.convertFlutterSurfaceToImage();
        await t.pump();
        final bytes = await b.takeScreenshot('s${shotCalls++}');
        // The sheet can come up between the check and the shot, so the frame
        // that was just taken is thrown away rather than written.
        await requireForeground(t, label);
        if (sameAsEarlier(bytes)) {
          debugPrint('SKIP $label: identical to an earlier frame (try ${attempt + 1})');
          await pumpFor(t, 800);
          continue;
        }
        capturedBytes.add(bytes);
        final p = '$dirPath/${(++n).toString().padLeft(2, '0')}.png';
        File(p).writeAsBytesSync(bytes);
        // The guard reads this: which screen each file is. The marker is the
        // screen's own title or route, read from the widget tree at the moment
        // the frame was taken, because a set that names two ids on one screen
        // cannot be told from two screens by its filenames alone.
        final mk = screenMarker(t);
        File('$dirPath/manifest.txt').writeAsStringSync(
            '$p $label#$n${mk.isEmpty ? '' : ' marker=$mk'}'
            '${note == null ? '' : ' $note'}\n',
            mode: FileMode.append);
        debugPrint('SHOT $n $label');
        return true;
      }
      return false;
    }

    // Fixture: a plausible used device, for screenshots only. Never runs in a real install.
    final now = DateTime.now();
    String dayBefore(int ago) {
      final x = now.subtract(Duration(days: ago));
      return '${x.year.toString().padLeft(4, '0')}-${x.month.toString().padLeft(2, '0')}-${x.day.toString().padLeft(2, '0')}';
    }
    // Screens already photographed. A screen captured under one id is never
    // photographed again under another, so a tap that lands in a nested flow
    // cannot fill the set with the same screen under different names.
    // The screen's text signature is a hint, not the decision: a screen whose
    // texts repeat is still photographed, and the image comparison above drops
    // it only when the pixels really are the same. Deciding on the text alone
    // skipped real screens and missed repeats at the same time.
    final seen = <String>{};
    // The answer frame's numbers, filled in by the walker before it taps. Written
    // into the manifest so the verdict is a comparison of two integers rather than
    // a reading of pixels: index the walker tapped, index the question's own bank
    // marks correct. Equal is a correct answer; not equal is a deliberate wrong one.
    var answerNote = '';
    Future<bool> shotScreen(String label, {String? note}) async {
      if (!seen.add(pageSig(t))) {
        debugPrint('NOTE $label: same text signature as an earlier screen');
      }
      return shot(label, note: note);
    }
    final sp = await SharedPreferences.getInstance();
    await sp.setBool('onboarded', true);
    // The language this run asks for. The capture used to ignore SHOT_LANG, so
    // every set came out with Turkish chrome under English or Arabic captions.
    const shotLang = String.fromEnvironment('SHOT_LANG', defaultValue: 'tr');
    await sp.setString('app_lang',
        shotLang == 'ar' || shotLang == 'en' ? shotLang : 'tr');
    await sp.setInt('daily_goal', 30);
    await sp.setString('exam_date', dayBefore(-21));
    await sp.setString('progress_v1', jsonEncode({
      'last': {'tr001': true, 'tr002': true, 'tr003': true, 'tr004': true, 'tr005': true, 'tr006': true, 'tr007': true, 'tr008': true, 'tr009': true, 'tr010': true, 'tr011': true, 'tr012': true, 'tr013': true, 'tr014': true, 'tr015': true, 'tr016': true, 'tr017': true, 'tr018': true, 'tr019': true, 'tr020': true, 'tr021': true, 'tr022': true, 'tr023': true, 'tr024': true, 'tr025': true, 'tr026': true, 'tr027': true, 'tr028': true, 'tr029': true, 'tr030': true, 'tr031': true, 'tr032': true, 'tr033': true, 'tr034': true, 'tr035': true, 'tr036': true, 'tr037': true, 'tr038': true, 'tr039': true, 'tr040': true, 'tr041': true, 'tr042': true, 'tr043': true, 'tr044': true, 'tr045': true, 'tr046': true, 'tr047': true, 'tr048': true, 'tr049': true, 'tr050': true, 'tr051': true, 'tr052': true, 'tr053': true, 'tr054': true, 'tr055': true, 'tr056': true, 'tr057': true, 'tr058': true, 'tr059': true, 'tr060': true, 'tr061': true, 'tr062': true, 'tr063': true, 'tr064': true, 'tr065': true, 'tr066': true, 'tr067': true, 'tr068': true, 'tr069': true, 'tr070': true, 'tr071': true, 'tr072': true, 'tr073': true, 'tr074': true, 'tr075': true, 'tr076': true, 'tr077': true, 'tr078': true, 'tr079': true, 'tr080': true, 'tr081': true, 'tr082': true, 'tr083': false, 'tr084': false, 'tr085': false, 'tr086': false, 'tr087': false, 'tr088': false, 'tr089': false, 'tr090': false, 'tr091': false, 'tr092': false, 'tr093': false, 'tr094': false, 'tr095': false, 'tr096': false, 'tr097': false, 'tr098': false, 'tr099': false, 'tr100': false, 'tr101': true, 'tr102': true, 'tr103': true, 'tr104': true, 'tr105': true, 'tr106': true, 'tr107': true, 'tr108': true, 'tr109': true, 'tr110': true, 'tr111': true, 'tr112': true, 'tr113': true, 'tr114': true, 'tr115': true, 'tr116': true, 'tr117': true, 'tr118': true, 'tr119': true, 'tr120': true, 'tr121': true, 'tr122': true, 'tr123': true, 'tr124': true, 'tr125': true, 'tr126': true, 'tr127': true, 'tr128': true, 'tr129': true, 'tr130': true, 'tr131': true, 'tr132': true, 'tr133': true, 'tr134': true, 'tr135': true, 'tr136': true, 'tr137': true, 'tr138': true, 'tr139': true, 'tr140': true, 'tr141': true, 'tr142': true, 'tr143': true, 'tr144': true, 'tr145': true, 'tr146': true, 'tr147': true, 'tr148': true, 'tr149': true, 'tr150': true, 'tr151': true, 'tr152': true, 'tr153': true, 'tr154': true, 'tr155': true, 'tr156': true, 'tr157': true, 'tr158': true, 'tr159': true, 'tr160': true, 'tr161': true, 'tr162': true, 'tr163': true, 'tr164': true, 'tr165': true, 'tr166': true, 'tr167': true, 'tr168': true, 'tr169': true, 'tr170': true, 'tr171': true, 'tr172': true, 'tr173': true, 'tr174': true, 'tr175': true, 'tr176': true, 'tr177': true, 'tr178': true, 'tr179': true, 'tr180': true, 'tr181': true, 'tr182': true, 'tr183': false, 'tr184': false, 'tr185': false, 'tr186': false, 'tr187': false, 'tr188': false, 'tr189': false, 'tr190': false, 'tr191': false, 'tr192': false, 'tr193': false, 'tr194': false, 'tr195': false, 'tr196': false, 'tr197': false, 'tr198': false, 'tr199': false, 'tr200': false, 'tr201': true, 'tr202': true, 'tr203': true, 'tr204': true, 'tr205': true, 'tr206': true, 'tr207': true, 'tr208': true, 'tr209': true, 'tr210': true, 'tr211': true, 'tr212': true, 'tr213': true, 'tr214': true, 'tr215': true, 'tr216': true, 'tr217': true, 'tr218': true, 'tr219': true, 'tr220': true, 'tr221': true, 'tr222': true, 'tr223': true, 'tr224': true, 'tr225': true, 'tr226': true, 'tr227': true, 'tr228': true, 'tr229': true, 'tr230': true, 'tr231': true, 'tr232': true, 'tr233': true, 'tr234': true, 'tr235': true, 'tr236': true, 'tr237': true, 'tr238': true, 'tr239': true, 'tr240': true, 'tr241': true, 'tr242': true, 'tr243': true, 'tr244': true, 'tr245': true, 'tr246': true, 'tr247': true, 'tr248': true, 'tr249': true, 'tr250': true, 'tr251': true, 'tr252': true, 'tr253': true, 'tr254': true, 'tr255': true, 'tr256': true, 'tr257': true, 'tr258': true, 'tr259': true, 'tr260': true, 'tr261': true, 'tr262': true, 'tr263': true, 'tr264': true, 'tr265': true, 'tr266': true, 'tr267': true, 'tr268': true, 'tr269': true, 'tr270': true, 'tr271': true, 'tr272': true, 'tr273': true, 'tr274': true, 'tr275': true, 'tr276': true, 'tr277': true, 'tr278': true, 'tr279': true, 'tr280': true, 'tr281': true, 'tr282': true, 'tr283': false, 'tr284': false, 'tr285': false, 'tr286': false, 'tr287': false, 'tr288': false, 'tr289': false, 'tr290': false, 'tr291': false, 'tr292': false, 'tr293': false, 'tr294': false, 'tr295': false, 'tr296': false, 'tr297': false, 'tr298': false, 'tr299': false, 'tr300': false, 'tr301': true, 'tr302': true, 'tr303': true, 'tr304': true, 'tr305': true, 'tr306': true, 'tr307': true, 'tr308': true, 'tr309': true, 'tr310': true, 'tr311': true, 'tr312': true, 'tr313': true, 'tr314': true, 'tr315': true, 'tr316': true, 'tr317': true, 'tr318': true, 'tr319': true, 'tr320': true, 'tr321': true, 'tr322': true, 'tr323': true, 'tr324': true, 'tr325': true, 'tr326': true, 'tr327': true, 'tr328': true, 'tr329': true, 'tr330': true, 'tr331': true, 'tr332': true, 'tr333': true, 'tr334': true, 'tr335': true, 'tr336': true, 'tr337': true, 'tr338': true, 'tr339': true, 'tr340': true, 'tr341': true, 'tr342': true, 'tr343': true, 'tr344': true, 'tr345': true, 'tr346': true, 'tr347': true, 'tr348': true, 'tr349': true, 'tr350': true, 'tr351': true, 'tr352': true, 'tr353': true, 'tr354': true, 'tr355': true, 'tr356': true, 'tr357': true, 'tr358': true, 'tr359': true, 'tr360': true, 'tr361': true, 'tr362': true, 'tr363': true, 'tr364': true, 'tr365': true, 'tr366': true, 'tr367': true, 'tr368': true, 'tr369': true, 'tr370': true, 'tr371': true, 'tr372': true, 'tr373': true, 'tr374': true, 'tr375': true, 'tr376': true, 'tr377': true, 'tr378': true, 'tr379': true, 'tr380': true, 'tr381': true, 'tr382': true, 'tr383': false, 'tr384': false, 'tr385': false, 'tr386': false, 'tr387': false, 'tr388': false, 'tr389': false, 'tr390': false, 'tr391': false, 'tr392': false, 'tr393': false, 'tr394': false, 'tr395': false, 'tr396': false, 'tr397': false, 'tr398': false, 'tr399': false, 'tr400': false, 'tr401': true, 'tr402': true, 'tr403': true, 'tr404': true, 'tr405': true, 'tr406': true, 'tr407': true, 'tr408': true, 'tr409': true, 'tr410': true, 'tr411': true, 'tr412': true, 'tr413': true, 'tr414': true, 'tr415': true, 'tr416': true, 'tr417': true, 'tr418': true, 'tr419': true, 'tr420': true, 'tr421': true, 'tr422': true, 'tr423': true, 'tr424': true, 'tr425': true, 'tr426': true, 'tr427': true, 'tr428': true, 'tr429': true, 'tr430': true, 'tr431': true, 'tr432': true, 'tr433': true, 'tr434': true, 'tr435': true, 'tr436': true, 'tr437': true, 'tr438': true, 'tr439': true, 'tr440': true, 'tr441': true, 'tr442': true, 'tr443': true, 'tr444': true, 'tr445': true, 'tr446': true, 'tr447': true, 'tr448': true, 'tr449': true, 'tr450': true, 'tr451': true, 'tr452': true, 'tr453': true, 'tr454': true, 'tr455': true, 'tr456': true, 'tr457': true, 'tr458': true, 'tr459': true, 'tr460': true, 'tr461': true, 'tr462': true, 'tr463': true, 'tr464': true, 'tr465': true, 'tr466': true, 'tr467': true, 'tr468': true, 'tr469': true, 'tr470': true, 'tr471': true, 'tr472': true, 'tr473': true, 'tr474': true, 'tr475': true, 'tr476': true, 'tr477': true, 'tr478': true, 'tr479': true, 'tr480': true, 'tr481': true, 'tr482': true, 'tr483': false, 'tr484': false, 'tr485': false, 'tr486': false, 'tr487': false, 'tr488': false, 'tr489': false, 'tr490': false, 'tr491': false, 'tr492': false, 'tr493': false, 'tr494': false, 'tr495': false, 'tr496': false, 'tr497': false, 'tr498': false, 'tr499': false, 'tr500': false, 'tr501': true, 'tr502': true, 'tr503': true, 'tr504': true, 'tr505': true, 'tr506': true, 'tr507': true, 'tr508': true, 'tr509': true, 'tr510': true, 'tr511': true, 'tr512': true, 'tr513': true, 'tr514': true, 'tr515': true, 'tr516': true, 'tr517': true, 'tr518': true, 'tr519': true, 'tr520': true, 'tr521': true, 'tr522': true, 'tr523': true, 'tr524': true, 'tr525': true, 'tr526': true, 'tr527': true, 'tr528': true, 'tr529': true, 'tr530': true, 'tr531': true, 'tr532': true, 'tr533': true, 'tr534': true, 'tr535': true, 'tr536': true, 'tr537': true, 'tr538': true, 'tr539': true, 'tr540': true, 'tr541': true, 'tr542': true, 'tr543': true, 'tr544': true, 'tr545': true, 'tr546': true, 'tr547': true, 'tr548': true, 'tr549': true, 'tr550': true, 'tr551': true, 'tr552': true, 'tr553': true, 'tr554': true, 'tr555': true, 'tr556': true, 'tr557': true, 'tr558': true, 'tr559': true, 'tr560': true, 'tr561': true, 'tr562': true, 'tr563': true, 'tr564': true, 'tr565': true, 'tr566': true, 'tr567': true, 'tr568': true, 'tr569': true, 'tr570': true, 'tr571': true, 'tr572': true, 'tr573': true, 'tr574': true, 'tr575': true, 'tr576': true, 'tr577': true, 'tr578': true, 'tr579': true, 'tr580': true, 'tr581': true, 'tr582': true, 'tr583': false, 'tr584': false, 'tr585': false, 'tr586': false, 'tr587': false, 'tr588': false, 'tr589': false, 'tr590': false, 'tr591': false, 'tr592': false, 'tr593': false, 'tr594': false, 'tr595': false, 'tr596': false, 'tr597': false, 'tr598': false, 'tr599': false, 'tr600': false, 'tr601': true, 'tr602': true, 'tr603': true, 'tr604': true, 'tr605': true, 'tr606': true, 'tr607': true, 'tr608': true, 'tr609': true, 'tr610': true, 'tr611': true, 'tr612': true, 'tr613': true, 'tr614': true, 'tr615': true, 'tr616': true, 'tr617': true, 'tr618': true, 'tr619': true, 'tr620': true, 'tr621': true, 'tr622': true, 'tr623': true, 'tr624': true, 'tr625': true, 'tr626': true, 'tr627': true, 'tr628': true, 'tr629': true, 'tr630': true, 'tr631': true, 'tr632': true, 'tr633': true, 'tr634': true, 'tr635': true, 'tr636': true, 'tr637': true, 'tr638': true, 'tr639': true, 'tr640': true, 'tr641': true, 'tr642': true, 'tr643': true, 'tr644': true, 'tr645': true, 'tr646': true, 'tr647': true, 'tr648': true, 'tr649': true, 'tr650': true, 'tr651': true, 'tr652': true, 'tr653': true, 'tr654': true, 'tr655': true, 'tr656': true, 'tr657': true, 'tr658': true, 'tr659': true, 'tr660': true, 'tr661': true, 'tr662': true, 'tr663': true, 'tr664': true, 'tr665': true, 'tr666': true, 'tr667': true, 'tr668': true, 'tr669': true, 'tr670': true, 'tr671': true, 'tr672': true, 'tr673': true, 'tr674': true, 'tr675': true, 'tr676': true, 'tr677': true, 'tr678': true, 'tr679': true, 'tr680': true, 'tr681': true, 'tr682': true, 'tr683': false, 'tr684': false, 'tr685': false, 'tr686': false, 'tr687': false, 'tr688': false, 'tr689': false, 'tr690': false, 'tr691': false, 'tr692': false, 'tr693': false, 'tr694': false, 'tr695': false, 'tr696': false, 'tr697': false, 'tr698': false, 'tr699': false, 'tr700': false, 'tr701': true, 'tr702': true, 'tr703': true, 'tr704': true, 'tr705': true, 'tr706': true, 'tr707': true, 'tr708': true, 'tr709': true, 'tr710': true, 'tr711': true, 'tr712': true, 'tr713': true, 'tr714': true, 'tr715': true, 'tr716': true, 'tr717': true, 'tr718': true, 'tr719': true, 'tr720': true, 'tr721': true, 'tr722': true, 'tr723': true, 'tr724': true, 'tr725': true, 'tr726': true, 'tr727': true, 'tr728': true, 'tr729': true, 'tr730': true, 'tr731': true, 'tr732': true, 'tr733': true, 'tr734': true, 'tr735': true, 'tr736': true, 'tr737': true, 'tr738': true, 'tr739': true, 'tr740': true, 'tr741': true, 'tr742': true, 'tr743': true, 'tr744': true, 'tr745': true, 'tr746': true, 'tr747': true, 'tr748': true, 'tr749': true, 'tr750': true, 'tr751': true, 'tr752': true, 'tr753': true, 'tr754': true, 'tr755': true, 'tr756': true, 'tr757': true, 'tr758': true, 'tr759': true, 'tr760': true, 'tr761': true, 'tr762': true, 'tr763': true, 'tr764': true, 'tr765': true, 'tr766': true, 'tr767': true, 'tr768': true, 'tr769': true, 'tr770': true, 'tr771': true, 'tr772': true, 'tr773': true, 'tr774': true, 'tr775': true, 'tr776': true, 'tr777': true, 'tr778': true, 'tr779': true, 'tr780': true, 'tr781': true, 'tr782': true, 'tr783': false, 'tr784': false, 'tr785': false, 'tr786': false, 'tr787': false, 'tr788': false, 'tr789': false, 'tr790': false, 'tr791': false, 'tr792': false, 'tr793': false, 'tr794': false, 'tr795': false, 'tr796': false, 'tr797': false, 'tr798': false, 'tr799': false, 'tr800': false, 'tr801': true, 'tr802': true, 'tr803': true, 'tr804': true, 'tr805': true, 'tr806': true, 'tr807': true, 'tr808': true, 'tr809': true, 'tr810': true, 'tr811': true, 'tr812': true, 'tr813': true, 'tr814': true, 'tr815': true, 'tr816': true, 'tr817': true, 'tr818': true, 'tr819': true, 'tr820': true, 'tr821': true, 'tr822': true, 'tr823': true, 'tr824': true, 'tr825': true, 'tr826': true, 'tr827': true, 'tr828': true, 'tr829': true, 'tr830': true, 'tr831': true, 'tr832': true, 'tr833': true, 'tr834': true, 'tr835': true, 'tr836': true, 'tr837': true, 'tr838': true, 'tr839': true, 'tr840': true, 'tr841': true, 'tr842': true, 'tr843': true, 'tr844': true, 'tr845': true, 'tr846': true, 'tr847': true, 'tr848': true, 'tr849': true, 'tr850': true, 'tr851': true, 'tr852': true, 'tr853': true, 'tr854': true, 'tr855': true, 'tr856': true, 'tr857': true, 'tr858': true, 'tr859': true, 'tr860': true, 'tr861': true, 'tr862': true, 'tr863': true, 'tr864': true, 'tr865': true, 'tr866': true, 'tr867': true, 'tr868': true, 'tr869': true, 'tr870': true, 'tr871': true, 'tr872': true, 'tr873': true, 'tr874': true, 'tr875': true, 'tr876': true, 'tr877': true, 'tr878': true, 'tr879': true, 'tr880': true, 'tr881': true, 'tr882': true, 'tr883': false, 'tr884': false, 'tr885': false, 'tr886': false, 'tr887': false, 'tr888': false, 'tr889': false, 'tr890': false, 'tr891': false, 'tr892': false, 'tr893': false, 'tr894': false, 'tr895': false, 'tr896': false, 'tr897': false, 'tr898': false, 'tr899': false, 'tr900': false, 'tr901': true, 'tr902': true, 'tr903': true, 'tr904': true, 'tr905': true, 'tr906': true, 'tr907': true, 'tr908': true, 'tr909': true, 'tr910': true, 'tr911': true, 'tr912': true, 'tr913': true, 'tr914': true, 'tr915': true, 'tr916': true, 'tr917': true, 'tr918': true, 'tr919': true, 'tr920': true, 'tr921': true, 'tr922': true, 'tr923': true, 'tr924': true, 'tr925': true, 'tr926': true, 'tr927': true, 'tr928': true, 'tr929': true, 'tr930': true, 'tr931': true, 'tr932': true, 'tr933': true, 'tr934': true, 'tr935': true, 'tr936': true, 'tr937': true, 'tr938': true, 'tr939': true, 'tr940': true, 'tr941': true, 'tr942': true, 'tr943': true, 'tr944': true, 'tr945': true, 'tr946': true, 'tr947': true, 'tr948': true, 'tr949': true, 'tr950': true, 'tr951': true, 'tr952': true, 'tr953': true, 'tr954': true, 'tr955': true, 'tr956': true, 'tr957': true, 'tr958': true, 'tr959': true, 'tr960': true, 'tr961': true, 'tr962': true, 'tr963': true, 'tr964': true, 'tr965': true, 'tr966': true, 'tr967': true, 'tr968': true, 'tr969': true, 'tr970': true, 'tr971': true, 'tr972': true, 'tr973': true, 'tr974': true, 'tr975': true, 'tr976': true, 'tr977': true, 'tr978': true, 'tr979': true, 'tr980': true, 'tr981': true, 'tr982': true, 'tr983': false, 'tr984': false, 'tr985': false, 'tr986': false, 'tr987': false, 'tr988': false, 'tr989': false, 'tr990': false, 'tr991': false, 'tr992': false, 'tr993': false, 'tr994': false, 'tr995': false, 'tr996': false, 'tr997': false, 'tr998': false, 'tr999': false, 'tr1000': false, 'tr1001': true, 'tr1002': true, 'tr1003': true, 'tr1004': true, 'tr1005': true, 'tr1006': true, 'tr1007': true, 'tr1008': true, 'tr1009': true, 'tr1010': true, 'tr1011': true, 'tr1012': true, 'tr1013': true, 'tr1014': true, 'tr1015': true, 'tr1016': true, 'tr1017': true, 'tr1018': true, 'tr1019': true, 'tr1020': true, 'tr1021': true, 'tr1022': true, 'tr1023': true, 'tr1024': true, 'tr1025': true, 'tr1026': true, 'tr1027': true, 'tr1028': true, 'tr1029': true, 'tr1030': true, 'tr1031': true, 'tr1032': true, 'tr1033': true, 'tr1034': true, 'tr1035': true, 'tr1036': true, 'tr1037': true, 'tr1038': true, 'tr1039': true, 'tr1040': true, 'tr1041': true, 'tr1042': true, 'tr1043': true, 'tr1044': true, 'tr1045': true, 'tr1046': true, 'tr1047': true, 'tr1048': true, 'tr1049': true, 'tr1050': true, 'tr1051': true, 'tr1052': true, 'tr1053': true, 'tr1054': true, 'tr1055': true, 'tr1056': true, 'tr1057': true, 'tr1058': true, 'tr1059': true, 'tr1060': true, 'tr1061': true, 'tr1062': true, 'tr1063': true, 'tr1064': true, 'tr1065': true, 'tr1066': true, 'tr1067': true, 'tr1068': true, 'tr1069': true, 'tr1070': true, 'tr1071': true, 'tr1072': true, 'tr1073': true, 'tr1074': true, 'tr1075': true, 'tr1076': true, 'tr1077': true, 'tr1078': true, 'tr1079': true, 'tr1080': true, 'tr1081': true, 'tr1082': true, 'tr1083': false, 'tr1084': false, 'tr1085': false, 'tr1086': false, 'tr1087': false, 'tr1088': false, 'tr1089': false, 'tr1090': false, 'tr1091': false, 'tr1092': false, 'tr1093': false, 'tr1094': false, 'tr1095': false, 'tr1096': false, 'tr1097': false, 'tr1098': false, 'tr1099': false, 'tr1100': false, 'tr1101': true, 'tr1102': true, 'tr1103': true, 'tr1104': true, 'tr1105': true, 'tr1106': true, 'tr1107': true, 'tr1108': true, 'tr1109': true, 'tr1110': true, 'tr1111': true, 'tr1112': true, 'tr1113': true, 'tr1114': true, 'tr1115': true, 'tr1116': true, 'tr1117': true, 'tr1118': true, 'tr1119': true, 'tr1120': true, 'tr1121': true, 'tr1122': true, 'tr1123': true, 'tr1124': true, 'tr1125': true, 'tr1126': true, 'tr1127': true, 'tr1128': true, 'tr1129': true, 'tr1130': true, 'tr1131': true, 'tr1132': true, 'tr1133': true, 'tr1134': true, 'tr1135': true, 'tr1136': true, 'tr1137': true, 'tr1138': true, 'tr1139': true, 'tr1140': true, 'tr1141': true, 'tr1142': true, 'tr1143': true, 'tr1144': true, 'tr1145': true, 'tr1146': true, 'tr1147': true, 'tr1148': true, 'tr1149': true, 'tr1150': true, 'tr1151': true, 'tr1152': true, 'tr1153': true, 'tr1154': true, 'tr1155': true, 'tr1156': true, 'tr1157': true, 'tr1158': true, 'tr1159': true, 'tr1160': true, 'tr1161': true, 'tr1162': true, 'tr1163': true, 'tr1164': true, 'tr1165': true, 'tr1166': true, 'tr1167': true, 'tr1168': true, 'tr1169': true, 'tr1170': true, 'tr1171': true, 'tr1172': true, 'tr1173': true, 'tr1174': true, 'tr1175': true, 'tr1176': true, 'tr1177': true, 'tr1178': true, 'tr1179': true, 'tr1180': true, 'tr1181': true, 'tr1182': true, 'tr1183': false, 'tr1184': false, 'tr1185': false, 'tr1186': false, 'tr1187': false, 'tr1188': false, 'tr1189': false, 'tr1190': false, 'tr1191': false, 'tr1192': false, 'tr1193': false, 'tr1194': false, 'tr1195': false, 'tr1196': false, 'tr1197': false, 'tr1198': false, 'tr1199': false, 'tr1200': false, 'tr1201': true, 'tr1202': true, 'tr1203': true, 'tr1204': true, 'tr1205': true, 'tr1206': true, 'tr1207': true, 'tr1208': true, 'tr1209': true, 'tr1210': true, 'tr1211': true, 'tr1212': true, 'tr1213': true, 'tr1214': true, 'tr1215': true, 'tr1216': true, 'tr1217': true, 'tr1218': true, 'tr1219': true, 'tr1220': true, 'tr1221': true, 'tr1222': true, 'tr1223': true, 'tr1224': true, 'tr1225': true, 'tr1226': true, 'tr1227': true, 'tr1228': true, 'tr1229': true, 'tr1230': true, 'tr1231': true, 'tr1232': true, 'tr1233': true, 'tr1234': true, 'tr1235': true, 'tr1236': true, 'tr1237': true, 'tr1238': true, 'tr1239': true, 'tr1240': true, 'tr1241': true, 'tr1242': true, 'tr1243': true, 'tr1244': true, 'tr1245': true, 'tr1246': true, 'tr1247': true, 'tr1248': true, 'tr1249': true, 'tr1250': true, 'tr1251': true, 'tr1252': true, 'tr1253': true, 'tr1254': true, 'tr1255': true, 'tr1256': true, 'tr1257': true, 'tr1258': true, 'tr1259': true, 'tr1260': true, 'tr1261': true, 'tr1262': true, 'tr1263': true, 'tr1264': true, 'tr1265': true, 'tr1266': true, 'tr1267': true, 'tr1268': true, 'tr1269': true, 'tr1270': true, 'tr1271': true, 'tr1272': true, 'tr1273': true, 'tr1274': true, 'tr1275': true, 'tr1276': true, 'tr1277': true, 'tr1278': true, 'tr1279': true, 'tr1280': true, 'tr1281': true, 'tr1282': true, 'tr1283': false, 'tr1284': false, 'tr1285': false, 'tr1286': false, 'tr1287': false, 'tr1288': false, 'tr1289': false, 'tr1290': false, 'tr1291': false, 'tr1292': false, 'tr1293': false, 'tr1294': false, 'tr1295': false, 'tr1296': false, 'tr1297': false, 'tr1298': false, 'tr1299': false, 'tr1300': false, 'tr1301': true, 'tr1302': true, 'tr1303': true, 'tr1304': true, 'tr1305': true, 'tr1306': true, 'tr1307': true, 'tr1308': true, 'tr1309': true, 'tr1310': true, 'tr1311': true, 'tr1312': true, 'tr1313': true, 'tr1314': true, 'tr1315': true, 'tr1316': true, 'tr1317': true, 'tr1318': true, 'tr1319': true, 'tr1320': true, 'tr1321': true, 'tr1322': true, 'tr1323': true, 'tr1324': true, 'tr1325': true, 'tr1326': true, 'tr1327': true, 'tr1328': true, 'tr1329': true, 'tr1330': true, 'tr1331': true, 'tr1332': true, 'tr1333': true, 'tr1334': true, 'tr1335': true, 'tr1336': true, 'tr1337': true, 'tr1338': true, 'tr1339': true, 'tr1340': true, 'tr1341': true, 'tr1342': true, 'tr1343': true, 'tr1344': true, 'tr1345': true, 'tr1346': true, 'tr1347': true, 'tr1348': true, 'tr1349': true, 'tr1350': true, 'tr1351': true, 'tr1352': true, 'tr1353': true, 'tr1354': true, 'tr1355': true, 'tr1356': true, 'tr1357': true, 'tr1358': true, 'tr1359': true, 'tr1360': true, 'tr1361': true, 'tr1362': true, 'tr1363': true, 'tr1364': true, 'tr1365': true, 'tr1366': true, 'tr1367': true, 'tr1368': true, 'tr1369': true, 'tr1370': true, 'tr1371': true, 'tr1372': true, 'tr1373': true, 'tr1374': true, 'tr1375': true, 'tr1376': true, 'tr1377': true, 'tr1378': true, 'tr1379': true, 'tr1380': true, 'tr1381': true, 'tr1382': true, 'tr1383': false, 'tr1384': false, 'tr1385': false, 'tr1386': false, 'tr1387': false, 'tr1388': false, 'tr1389': false, 'tr1390': false, 'tr1391': false, 'tr1392': false, 'tr1393': false, 'tr1394': false, 'tr1395': false, 'tr1396': false, 'tr1397': false, 'tr1398': false, 'tr1399': false, 'tr1400': false, 'tr1401': true, 'tr1402': true, 'tr1403': true, 'tr1404': true, 'tr1405': true, 'tr1406': true, 'tr1407': true, 'tr1408': true, 'tr1409': true, 'tr1410': true, 'tr1411': true, 'tr1412': true, 'tr1413': true, 'tr1414': true, 'tr1415': true, 'tr1416': true, 'tr1417': true, 'tr1418': true, 'tr1419': true, 'tr1420': true, 'tr1421': true, 'tr1422': true, 'tr1423': true, 'tr1424': true, 'tr1425': true, 'tr1426': true, 'tr1427': true, 'tr1428': true, 'tr1429': true, 'tr1430': true, 'tr1431': true, 'tr1432': true, 'tr1433': true, 'tr1434': true, 'tr1435': true, 'tr1436': true, 'tr1437': true, 'tr1438': true, 'tr1439': true, 'tr1440': true, 'tr1441': true, 'tr1442': true, 'tr1443': true, 'tr1444': true, 'tr1445': true, 'tr1446': true, 'tr1447': true, 'tr1448': true, 'tr1449': true, 'tr1450': true, 'tr1451': true, 'tr1452': true, 'tr1453': true, 'tr1454': true, 'tr1455': true, 'tr1456': true, 'tr1457': true, 'tr1458': true, 'tr1459': true, 'tr1460': true, 'tr1461': true, 'tr1462': true, 'tr1463': true, 'tr1464': true, 'tr1465': true, 'tr1466': true, 'tr1467': true, 'tr1468': true, 'tr1469': true, 'tr1470': true, 'tr1471': true, 'tr1472': true, 'tr1473': true, 'tr1474': true, 'tr1475': true, 'tr1476': true, 'tr1477': true, 'tr1478': true, 'tr1479': true, 'tr1480': true, 'tr1481': true, 'tr1482': true, 'tr1483': false, 'tr1484': false, 'tr1485': false, 'tr1486': false, 'tr1487': false, 'tr1488': false, 'tr1489': false, 'tr1490': false, 'tr1491': false, 'tr1492': false, 'tr1493': false, 'tr1494': false, 'tr1495': false, 'tr1496': false, 'tr1497': false, 'tr1498': false, 'tr1499': false, 'tr1500': false, 'tr1501': true, 'tr1502': true, 'tr1503': true, 'tr1504': true, 'tr1505': true, 'tr1506': true, 'tr1507': true, 'tr1508': true, 'tr1509': true, 'tr1510': true, 'tr1511': true, 'tr1512': true, 'tr1513': true, 'tr1514': true, 'tr1515': true, 'tr1516': true, 'tr1517': true, 'tr1518': true, 'tr1519': true, 'tr1520': true, 'tr1521': true, 'tr1522': true, 'tr1523': true, 'tr1524': true, 'tr1525': true, 'mt001': true, 'mt002': true, 'mt003': true, 'mt004': true, 'mt005': true, 'mt006': true, 'mt007': true, 'mt008': true, 'mt009': true, 'mt010': true, 'mt011': true, 'mt012': true, 'mt013': true, 'mt014': true, 'mt015': true, 'mt016': true, 'mt017': true, 'mt018': true, 'mt019': true, 'mt020': true, 'mt021': true, 'mt022': true, 'mt023': true, 'mt024': true, 'mt025': true, 'mt026': true, 'mt027': true, 'mt028': true, 'mt029': true, 'mt030': true, 'mt031': true, 'mt032': true, 'mt033': true, 'mt034': true, 'mt035': true, 'mt036': true, 'mt037': true, 'mt038': true, 'mt039': true, 'mt040': true, 'mt041': true, 'mt042': true, 'mt043': true, 'mt044': true, 'mt045': true, 'mt046': true, 'mt047': true, 'mt048': true, 'mt049': true, 'mt050': true, 'mt051': true, 'mt052': true, 'mt053': true, 'mt054': true, 'mt055': true, 'mt056': true, 'mt057': true, 'mt058': false, 'mt059': false, 'mt060': false, 'mt061': false, 'mt062': false, 'mt063': false, 'mt064': false, 'mt065': false, 'mt066': false, 'mt067': false, 'mt068': false, 'mt069': false, 'mt070': false, 'mt071': false, 'mt072': false, 'mt073': false, 'mt074': false, 'mt075': false, 'mt076': true, 'mt077': true, 'mt078': true, 'mt079': true, 'mt080': true, 'mt081': true, 'mt082': true, 'mt083': true, 'mt084': true, 'mt085': true, 'mt086': true, 'mt087': true, 'mt088': true, 'mt089': true, 'mt090': true, 'mt091': true, 'mt092': true, 'mt093': true, 'mt094': true, 'mt095': true, 'mt096': true, 'mt097': true, 'mt098': true, 'mt099': true, 'mt100': true, 'mt101': true, 'mt102': true, 'mt103': true, 'mt104': true, 'mt105': true, 'mt106': true, 'mt107': true, 'mt108': true, 'mt109': true, 'mt110': true, 'mt111': true, 'mt112': true, 'mt113': true, 'mt114': true, 'mt115': true, 'mt116': true, 'mt117': true, 'mt118': true, 'mt119': true, 'mt120': true, 'mt121': true, 'mt122': true, 'mt123': true, 'mt124': true, 'mt125': true, 'mt126': true, 'mt127': true, 'mt128': true, 'mt129': true, 'mt130': true, 'mt131': true, 'mt132': true, 'mt133': true, 'mt134': true, 'mt135': true, 'mt136': true, 'mt137': true, 'mt138': true, 'mt139': true, 'mt140': true, 'mt141': true, 'mt142': true, 'mt143': true, 'mt144': true, 'mt145': true, 'mt146': true, 'mt147': true, 'mt148': true, 'mt149': true, 'mt150': true, 'mt151': true, 'mt152': true, 'mt153': true, 'mt154': true, 'mt155': true, 'mt156': true, 'mt157': true, 'mt158': false, 'mt159': false, 'mt160': false, 'mt161': false, 'mt162': false, 'mt163': false, 'mt164': false, 'mt165': false, 'mt166': false, 'mt167': false, 'mt168': false, 'mt169': false, 'mt170': false, 'mt171': false, 'mt172': false, 'mt173': false, 'mt174': false, 'mt175': false, 'mt176': true, 'mt177': true, 'mt178': true, 'mt179': true, 'mt180': true, 'mt181': true, 'mt182': true, 'mt183': true, 'mt184': true, 'mt185': true, 'mt186': true, 'mt187': true, 'mt188': true, 'mt189': true, 'mt190': true, 'mt191': true, 'mt192': true, 'mt193': true, 'mt194': true, 'mt195': true, 'mt196': true, 'mt197': true, 'mt198': true, 'mt199': true, 'mt200': true, 'mt201': true, 'mt202': true, 'mt203': true, 'mt204': true, 'mt205': true, 'mt206': true, 'mt207': true, 'mt208': true, 'mt209': true, 'mt210': true, 'mt211': true, 'mt212': true, 'mt213': true, 'mt214': true, 'mt215': true, 'mt216': true, 'mt217': true, 'mt218': true, 'mt219': true, 'mt220': true, 'mt221': true, 'mt222': true, 'mt223': true, 'mt224': true, 'mt225': true, 'mt226': true, 'mt227': true, 'mt228': true, 'mt229': true, 'mt230': true, 'mt231': true, 'mt232': true, 'mt233': true, 'mt234': true, 'mt235': true, 'mt236': true, 'mt237': true, 'mt238': true, 'mt239': true, 'mt240': true, 'mt241': true, 'mt242': true, 'mt243': true, 'mt244': true, 'mt245': true, 'mt246': true, 'mt247': true, 'mt248': true, 'mt249': true, 'mt250': true, 'mt251': true, 'mt252': true, 'mt253': true, 'mt254': true, 'mt255': true, 'mt256': true, 'mt257': true, 'mt258': false, 'mt259': false, 'mt260': false, 'mt261': false, 'mt262': false, 'mt263': false, 'mt264': false, 'mt265': false, 'mt266': false, 'mt267': false, 'mt268': false, 'mt269': false, 'mt270': false, 'mt271': false, 'mt272': false, 'mt273': false, 'mt274': false, 'mt275': false, 'mt276': true, 'mt277': true, 'mt278': true, 'mt279': true, 'mt280': true, 'mt281': true, 'mt282': true, 'mt283': true, 'mt284': true, 'mt285': true, 'mt286': true, 'mt287': true, 'mt288': true, 'mt289': true, 'mt290': true, 'mt291': true, 'mt292': true, 'mt293': true, 'mt294': true, 'mt295': true, 'mt296': true, 'mt297': true, 'mt298': true, 'mt299': true, 'mt300': true, 'mt301': true, 'mt302': true, 'mt303': true, 'mt304': true, 'mt305': true, 'mt306': true, 'mt307': true, 'mt308': true, 'mt309': true, 'mt310': true, 'mt311': true, 'mt312': true, 'mt313': true, 'mt314': true, 'mt315': true, 'mt316': true, 'mt317': true, 'mt318': true, 'mt319': true, 'mt320': true, 'mt321': true, 'mt322': true, 'mt323': true, 'mt324': true, 'mt325': true, 'mt326': true, 'mt327': true, 'mt328': true, 'mt329': true, 'mt330': true, 'mt331': true, 'mt332': true, 'mt333': true, 'mt334': true, 'mt335': true, 'mt336': true, 'mt337': true, 'mt338': true, 'mt339': true, 'mt340': true, 'mt341': true, 'mt342': true, 'mt343': true, 'mt344': true, 'mt345': true, 'mt346': true, 'mt347': true, 'mt348': true, 'mt349': true, 'mt350': true, 'mt351': true, 'mt352': true, 'mt353': true, 'mt354': true, 'mt355': true, 'mt356': true, 'mt357': true, 'mt358': false, 'mt359': false, 'mt360': false, 'mt361': false, 'mt362': false, 'mt363': false, 'mt364': false, 'mt365': false, 'mt366': false, 'mt367': false, 'mt368': false, 'mt369': false, 'mt370': false, 'mt371': false, 'mt372': false, 'mt373': false, 'mt374': false, 'mt375': false, 'mt376': true, 'mt377': true, 'mt378': true, 'mt379': true, 'mt380': true, 'mt381': true, 'mt382': true, 'mt383': true, 'mt384': true, 'mt385': true, 'mt386': true, 'mt387': true, 'mt388': true, 'mt389': true, 'mt390': true, 'mt391': true, 'mt392': true, 'mt393': true, 'mt394': true, 'mt395': true, 'mt396': true, 'mt397': true, 'mt398': true, 'mt399': true, 'mt400': true, 'mt401': true, 'mt402': true, 'mt403': true, 'mt404': true, 'mt405': true, 'mt406': true, 'mt407': true, 'mt408': true, 'mt409': true, 'mt410': true, 'mt411': true, 'mt412': true, 'mt413': true, 'mt414': true, 'mt415': true, 'mt416': true, 'mt417': true, 'mt418': true, 'mt419': true, 'mt420': true, 'mt421': true, 'mt422': true, 'mt423': true, 'mt424': true, 'mt425': true, 'mt426': true, 'mt427': true, 'mt428': true, 'mt429': true, 'mt430': true, 'mt431': true, 'mt432': true, 'mt433': true, 'mt434': true, 'mt435': true, 'mt436': true, 'mt437': true, 'mt438': true, 'mt439': true, 'mt440': true, 'mt441': true, 'mt442': true, 'mt443': true, 'mt444': true, 'mt445': true, 'mt446': true, 'mt447': true, 'mt448': true, 'mt449': true, 'mt450': true, 'mt451': true, 'mt452': true, 'mt453': true, 'mt454': true, 'mt455': true, 'mt456': true, 'mt457': true, 'mt458': false, 'mt459': false, 'mt460': false, 'mt461': false, 'mt462': false, 'mt463': false, 'mt464': false, 'mt465': false, 'mt466': false, 'mt467': false, 'mt468': false, 'mt469': false, 'mt470': false, 'mt471': false, 'mt472': false, 'mt473': false, 'mt474': false, 'mt475': false, 'mt476': true, 'mt477': true, 'mt478': true, 'mt479': true, 'mt480': true, 'mt481': true, 'mt482': true, 'mt483': true, 'mt484': true, 'mt485': true, 'mt486': true, 'mt487': true, 'mt488': true, 'mt489': true, 'mt490': true, 'mt491': true, 'mt492': true, 'mt493': true, 'mt494': true, 'mt495': true, 'mt496': true, 'mt497': true, 'mt498': true, 'mt499': true, 'mt500': true, 'mt501': true, 'mt502': true, 'mt503': true, 'mt504': true, 'mt505': true, 'mt506': true, 'mt507': true, 'mt508': true, 'mt509': true, 'mt510': true, 'mt511': true, 'mt512': true, 'mt513': true, 'mt514': true, 'mt515': true, 'mt516': true, 'mt517': true, 'mt518': true, 'mt519': true, 'mt520': true, 'mt521': true, 'mt522': true, 'mt523': true, 'mt524': true, 'mt525': true, 'mt526': true, 'mt527': true, 'mt528': true, 'mt529': true, 'mt530': true, 'mt531': true, 'mt532': true, 'mt533': true, 'mt534': true, 'mt535': true, 'mt536': true, 'mt537': true, 'mt538': true, 'mt539': true, 'mt540': true, 'mt541': true, 'mt542': true, 'mt543': true, 'mt544': true, 'mt545': true, 'mt546': true, 'mt547': true, 'mt548': true, 'mt549': true, 'mt550': true, 'mt551': true, 'mt552': true, 'mt553': true, 'mt554': true, 'mt555': true, 'mt556': true, 'mt557': true, 'mt558': false, 'mt559': false, 'mt560': false, 'mt561': false, 'mt562': false, 'mt563': false, 'mt564': false, 'mt565': false, 'mt566': false, 'mt567': false, 'mt568': false, 'mt569': false, 'mt570': false, 'mt571': false, 'mt572': false, 'mt573': false, 'mt574': false, 'mt575': false, 'mt576': true, 'mt577': true, 'mt578': true, 'mt579': true, 'mt580': true, 'mt581': true, 'mt582': true, 'mt583': true, 'mt584': true, 'mt585': true, 'mt586': true, 'mt587': true, 'mt588': true, 'mt589': true, 'mt590': true, 'mt591': true, 'mt592': true, 'mt593': true, 'mt594': true, 'mt595': true, 'mt596': true, 'mt597': true, 'mt598': true, 'mt599': true, 'mt600': true, 'mt601': true, 'mt602': true, 'mt603': true, 'mt604': true, 'mt605': true, 'mt606': true, 'mt607': true, 'mt608': true, 'mt609': true, 'mt610': true, 'mt611': true, 'mt612': true, 'mt613': true, 'mt614': true, 'mt615': true, 'mt616': true, 'mt617': true, 'mt618': true, 'mt619': true, 'mt620': true, 'mt621': true, 'mt622': true, 'mt623': true, 'mt624': true, 'mt625': true, 'mt626': true, 'mt627': true, 'mt628': true, 'mt629': true, 'mt630': true, 'mt631': true, 'mt632': true, 'mt633': true, 'mt634': true, 'mt635': true, 'mt636': true, 'mt637': true, 'mt638': true, 'mt639': true, 'mt640': true, 'mt641': true, 'mt642': true, 'mt643': true, 'mt644': true, 'mt645': true, 'mt646': true, 'mt647': true, 'mt648': true, 'mt649': true, 'mt650': true, 'mt651': true, 'mt652': true, 'mt653': true, 'mt654': true, 'mt655': true, 'mt656': true, 'mt657': true, 'mt658': false, 'mt659': false, 'mt660': false, 'mt661': false, 'mt662': false, 'mt663': false, 'mt664': false, 'mt665': false, 'mt666': false, 'mt667': false, 'mt668': false, 'mt669': false, 'mt670': false, 'mt671': false, 'mt672': false, 'mt673': false, 'mt674': false, 'mt675': false, 'mt676': true, 'mt677': true, 'mt678': true, 'mt679': true, 'mt680': true, 'mt681': true, 'mt682': true, 'mt683': true, 'mt684': true, 'mt685': true, 'mt686': true, 'mt687': true, 'mt688': true, 'mt689': true, 'mt690': true, 'mt691': true, 'mt692': true, 'mt693': true, 'mt694': true, 'mt695': true, 'mt696': true, 'mt697': true, 'mt698': true, 'mt699': true, 'mt700': true, 'mt701': true, 'mt702': true, 'mt703': true, 'mt704': true, 'mt705': true, 'mt706': true, 'mt707': true, 'mt708': true, 'mt709': true, 'mt710': true, 'mt711': true, 'mt712': true, 'mt713': true, 'mt714': true, 'mt715': true, 'mt716': true, 'mt717': true, 'mt718': true, 'mt719': true, 'mt720': true, 'mt721': true, 'mt722': true, 'mt723': true, 'mt724': true, 'mt725': true, 'mt726': true, 'mt727': true, 'mt728': true, 'mt729': true, 'mt730': true, 'mt731': true, 'mt732': true, 'mt733': true, 'mt734': true, 'mt735': true, 'mt736': true, 'mt737': true, 'mt738': true, 'mt739': true, 'mt740': true, 'mt741': true, 'mt742': true, 'mt743': true, 'mt744': true, 'mt745': true, 'mt746': true, 'mt747': true, 'mt748': true, 'mt749': true, 'mt750': true, 'mt751': true, 'mt752': true, 'mt753': true, 'mt754': true, 'mt755': true, 'mt756': true, 'mt757': true, 'mt758': false, 'mt759': false, 'mt760': false, 'mt761': false, 'mt762': false, 'mt763': false, 'mt764': false, 'mt765': false, 'mt766': false, 'mt767': false, 'mt768': false, 'mt769': false, 'mt770': false, 'mt771': false, 'mt772': false, 'mt773': false, 'mt774': false, 'mt775': false, 'mt776': true, 'mt777': true, 'mt778': true, 'mt779': true, 'mt780': true, 'mt781': true, 'mt782': true, 'mt783': true, 'mt784': true, 'mt785': true, 'mt786': true, 'mt787': true, 'mt788': true, 'mt789': true, 'mt790': true, 'mt791': true, 'mt792': true, 'mt793': true, 'mt794': true, 'mt795': true, 'mt796': true, 'mt797': true, 'mt798': true, 'mt799': true, 'sb001': true, 'sb002': true, 'sb003': true, 'sb004': true, 'sb005': true, 'sb006': true, 'sb007': true, 'sb008': true, 'sb009': true, 'sb010': true, 'sb011': true, 'sb012': true, 'sb013': true, 'sb014': true, 'sb015': true, 'sb016': true, 'sb017': true, 'sb018': true, 'sb019': true, 'sb020': true, 'sb021': true, 'sb022': true, 'sb023': true, 'sb024': true, 'sb025': true, 'sb026': true, 'sb027': true, 'sb028': true, 'sb029': true, 'sb030': true, 'sb031': true, 'sb032': true, 'sb033': true, 'sb034': true, 'sb035': true, 'sb036': true, 'sb037': true, 'sb038': true, 'sb039': true, 'sb040': true, 'sb041': true, 'sb042': true, 'sb043': true, 'sb044': true, 'sb045': true, 'sb046': true, 'sb047': true, 'sb048': true, 'sb049': true, 'sb050': true, 'sb051': true, 'sb052': true, 'sb053': true, 'sb054': true, 'sb055': true, 'sb056': true, 'sb057': true, 'sb058': true, 'sb059': false, 'sb060': false, 'sb061': false, 'sb062': false, 'sb063': false, 'sb064': false, 'sb065': false, 'sb066': false, 'sb067': false, 'sb068': false, 'sb069': false, 'sb070': false, 'sb071': false, 'sb072': false, 'sb073': false, 'sb074': false, 'sb075': false, 'sb076': false, 'sb077': true, 'sb078': true, 'sb079': true, 'sb080': true, 'sb081': true, 'sb082': true, 'sb083': true, 'sb084': true, 'sb085': true, 'sb086': true, 'sb087': true, 'sb088': true, 'sb089': true, 'sb090': true, 'sb091': true, 'sb092': true, 'sb093': true, 'sb094': true, 'sb095': true, 'sb096': true, 'sb097': true, 'sb098': true, 'sb099': true, 'sb100': true, 'sb101': true, 'sb102': true, 'sb103': true, 'sb104': true, 'sb105': true, 'sb106': true, 'sb107': true, 'sb108': true, 'sb109': true, 'sb110': true, 'sb111': true, 'sb112': true, 'sb113': true, 'sb114': true, 'sb115': true, 'sb116': true, 'sb117': true, 'sb118': true, 'sb119': true, 'sb120': true, 'sb121': true, 'sb122': true, 'sb123': true, 'sb124': true, 'sb125': true, 'sb126': true, 'sb127': true, 'sb128': true, 'sb129': true, 'sb130': true, 'sb131': true, 'sb132': true, 'sb133': true, 'sb134': true, 'sb135': true, 'sb136': true, 'sb137': true, 'sb138': true, 'sb139': true, 'sb140': true, 'sb141': true, 'sb142': true, 'sb143': true, 'sb144': true, 'sb145': true, 'sb146': true, 'sb147': true, 'sb148': true, 'sb149': true, 'sb150': true, 'sb151': true, 'sb152': true, 'sb153': true, 'sb154': true, 'sb155': true, 'sb156': true, 'sb157': true, 'sb158': true, 'sb159': false, 'sb160': false, 'sb161': false, 'sb162': false, 'sb163': false, 'sb164': false, 'sb165': false, 'sb166': false, 'sb167': false, 'sb168': false, 'sb169': false, 'sb170': false, 'sb171': false, 'sb172': false, 'sb173': false, 'sb174': false, 'sb175': false, 'sb176': false, 'sb177': true, 'sb178': true, 'sb179': true, 'sb180': true, 'sb181': true, 'sb182': true, 'sb183': true, 'sb184': true, 'sb185': true, 'sb186': true, 'sb187': true, 'sb188': true, 'sb189': true, 'sb190': true, 'sb191': true, 'sb192': true, 'sb193': true, 'sb194': true, 'sb195': true, 'sb196': true, 'sb197': true, 'sb198': true, 'sb199': true, 'sb200': true, 'sb201': true, 'sb202': true, 'sb203': true, 'sb204': true, 'sb205': true, 'sb206': true, 'sb207': true, 'sb208': true, 'sb209': true, 'sb210': true, 'sb211': true, 'sb212': true, 'sb213': true, 'sb214': true, 'sb215': true, 'sb216': true, 'sb217': true, 'sb218': true, 'sb219': true, 'sb220': true, 'sb221': true, 'sb222': true, 'sb223': true, 'sb224': true, 'sb225': true, 'sb226': true, 'sb227': true, 'sb228': true, 'sb229': true, 'sb230': true, 'sb231': true, 'sb232': true, 'sb233': true, 'sb234': true, 'sb235': true, 'sb236': true, 'sb237': true, 'sb238': true, 'sb239': true, 'sb240': true, 'sb241': true, 'sb242': true, 'sb243': true, 'sb244': true, 'sb245': true, 'sb246': true, 'sb247': true, 'sb248': true, 'sb249': true, 'sb250': true, 'sb251': true, 'sb252': true, 'sb253': true, 'sb254': true, 'sb255': true, 'sb256': true, 'sb257': true, 'sb258': true, 'sb259': false, 'sb260': false, 'sb261': false, 'sb262': false, 'sb263': false, 'sb264': false, 'sb265': false, 'sb266': false, 'sb267': false, 'sb268': false, 'sb269': false, 'sb270': false, 'sb271': false, 'sb272': false, 'sb273': false, 'sb274': false, 'sb275': false, 'sb276': false, 'sb277': true, 'sb278': true, 'sb279': true, 'sb280': true, 'sb281': true, 'sb282': true, 'sb283': true, 'sb284': true, 'sb285': true, 'sb286': true, 'sb287': true, 'sb288': true, 'sb289': true, 'sb290': true, 'sb291': true, 'sb292': true, 'sb293': true, 'sb294': true, 'sb295': true, 'sb296': true, 'sb297': true, 'sb298': true, 'sb299': true, 'sb300': true, 'sb301': true, 'sb302': true, 'sb303': true, 'sb304': true, 'sb305': true, 'sb306': true, 'sb307': true, 'sb308': true, 'sb309': true, 'sb310': true, 'sb311': true, 'sb312': true, 'sb313': true, 'sb314': true, 'sb315': true, 'sb316': true, 'sb317': true, 'sb318': true, 'sb319': true, 'sb320': true, 'sb321': true, 'sb322': true, 'sb323': true, 'sb324': true, 'sb325': true, 'sb326': true, 'sb327': true, 'sb328': true, 'sb329': true, 'sb330': true, 'sb331': true, 'sb332': true, 'sb333': true, 'sb334': true, 'sb335': true, 'sb336': true, 'sb337': true, 'sb338': true, 'sb339': true, 'sb340': true, 'sb341': true, 'sb342': true, 'sb343': true, 'sb344': true, 'sb345': true, 'sb346': true, 'sb347': true, 'sb348': true, 'sb349': true, 'sb350': true, 'sb351': true, 'sb352': true, 'sb353': true, 'sb354': true, 'sb355': true, 'sb356': true, 'sb357': true, 'sb358': true, 'sb359': false, 'sb360': false, 'sb361': false, 'sb362': false, 'sb363': false, 'sb364': false, 'sb365': false, 'sb366': false, 'sb367': false, 'sb368': false, 'sb369': false, 'sb370': false, 'sb371': false, 'sb372': false, 'sb373': false, 'sb374': false, 'sb375': false, 'sb376': false, 'sb377': true, 'sb378': true, 'sb379': true, 'sb380': true, 'sb381': true, 'sb382': true, 'sb383': true, 'sb384': true, 'sb385': true, 'sb386': true, 'sb387': true, 'sb388': true, 'sb389': true, 'sb390': true, 'sb391': true, 'sb392': true, 'sb393': true, 'sb394': true, 'sb395': true, 'sb396': true, 'sb397': true, 'sb398': true, 'sb399': true, 'sb400': true, 'sb401': true, 'sb402': true, 'sb403': true, 'sb404': true, 'sb405': true, 'sb406': true, 'sb407': true, 'sb408': true, 'sb409': true, 'sb410': true, 'sb411': true, 'sb412': true, 'sb413': true, 'sb414': true, 'sb415': true, 'sb416': true, 'sb417': true, 'sb418': true, 'sb419': true, 'sb420': true, 'sb421': true, 'sb422': true, 'sb423': true, 'sb424': true, 'sb425': true, 'sb426': true, 'sb427': true, 'sb428': true, 'sb429': true, 'sb430': true, 'sb431': true, 'sb432': true, 'sb433': true, 'sb434': true, 'sb435': true, 'sb436': true, 'sb437': true, 'sb438': true, 'sb439': true, 'sb440': true, 'sb441': true, 'sb442': true, 'sb443': true, 'sb444': true, 'sb445': true, 'sb446': true, 'sb447': true, 'sb448': true, 'sb449': true, 'sb450': true, 'sb451': true, 'sb452': true, 'sb453': true, 'sb454': true, 'sb455': true, 'sb456': true, 'sb457': true, 'sb458': true, 'sb459': false, 'sb460': false, 'sb461': false, 'sb462': false, 'sb463': false, 'sb464': false, 'sb465': false, 'sb466': false, 'sb467': false, 'sb468': false, 'sb469': false, 'sb470': false, 'sb471': false, 'sb472': false, 'sb473': false, 'sb474': false, 'sb475': false, 'sb476': false, 'sb477': true, 'sb478': true, 'sb479': true, 'sb480': true, 'sb481': true, 'sb482': true, 'sb483': true, 'sb484': true, 'sb485': true, 'sb486': true, 'sb487': true, 'sb488': true, 'sb489': true, 'sb490': true, 'sb491': true, 'sb492': true, 'sb493': true, 'sb494': true, 'sb495': true, 'sb496': true, 'sb497': true, 'sb498': true, 'sb499': true, 'sb500': true, 'sb501': true, 'sb502': true, 'sb503': true, 'sb504': true, 'sb505': true, 'sb506': true, 'sb507': true, 'sb508': true, 'sb509': true, 'sb510': true, 'sb511': true, 'sb512': true, 'sb513': true, 'sb514': true, 'sb515': true, 'sb516': true, 'sb517': true, 'sb518': true, 'sb519': true, 'sb520': true, 'sb521': true, 'sb522': true, 'sb523': true, 'sb524': true, 'sb525': true, 'sb526': true, 'sb527': true, 'sb528': true, 'sb529': true, 'sb530': true, 'sb531': true, 'sb532': true, 'sb533': true, 'sb534': true, 'sb535': true, 'sb536': true, 'sb537': true, 'sb538': true, 'sb539': true, 'sb540': true, 'sb541': true, 'sb542': true, 'sb543': true, 'sb544': true, 'sb545': true, 'sb546': true, 'sb547': true, 'sb548': true, 'sb549': true, 'sb550': true, 'sb551': true, 'sb552': true, 'sb553': true, 'sb554': true, 'sb555': true, 'sb556': true, 'sb557': true, 'sb558': true, 'sb559': false, 'sb560': false, 'sb561': false, 'sb562': false, 'sb563': false, 'sb564': false, 'sb565': false, 'sb566': false, 'sb567': false, 'sb568': false, 'sb569': false, 'sb570': false, 'sb571': false, 'sb572': false, 'sb573': false, 'sb574': false, 'sb575': false, 'sb576': false, 'sb577': true, 'sb578': true, 'sb579': true, 'sb580': true, 'sb581': true, 'sb582': true, 'sb583': true, 'sb584': true, 'sb585': true, 'sb586': true, 'sb587': true, 'sb588': true, 'sb589': true, 'sb590': true, 'sb591': true, 'sb592': true, 'sb593': true, 'sb594': true, 'sb595': true, 'sb596': true, 'sb597': true, 'sb598': true, 'sb599': true, 'sb600': true, 'sb601': true, 'sb602': true, 'sb603': true, 'sb604': true, 'sb605': true, 'sb606': true, 'sb607': true, 'sb608': true, 'sb609': true, 'sb610': true, 'sb611': true, 'sb612': true, 'sb613': true, 'sb614': true, 'sb615': true, 'sb616': true, 'sb617': true, 'sb618': true, 'sb619': true, 'sb620': true, 'sb621': true, 'sb622': true, 'sb623': true, 'sb624': true, 'sb625': true, 'sb626': true, 'sb627': true, 'sb628': true, 'sb629': true, 'sb630': true, 'sb631': true, 'sb632': true, 'sb633': true, 'sb634': true, 'sb635': true, 'sb636': true, 'sb637': true, 'sb638': true, 'sb639': true, 'sb640': true, 'sb641': true, 'sb642': true, 'sb643': true, 'sb644': true, 'sb645': true, 'sb646': true, 'sb647': true, 'sb648': true, 'sb649': true, 'sb650': true, 'sb651': true, 'sb652': true, 'sb653': true, 'sb654': true, 'sb655': true, 'sb656': true, 'sb657': true, 'sb658': true, 'sb659': false, 'sb660': false, 'sb661': false, 'sb662': false, 'sb663': false, 'sb664': false, 'sb665': false, 'sb666': false, 'sb667': false, 'sb668': false, 'sb669': false, 'sb670': false, 'sb671': false, 'sb672': false, 'sb673': false, 'sb674': false, 'sb675': false, 'sb676': false, 'sb677': true, 'sb678': true, 'sb679': true, 'sb680': true, 'sb681': true, 'sb682': true, 'sb683': true, 'sb684': true, 'sb685': true, 'sb686': true, 'sb687': true, 'sb688': true, 'sb689': true, 'sb690': true, 'sb691': true, 'sb692': true, 'sb693': true, 'sb694': true, 'sb695': true, 'sb696': true, 'sb697': true, 'sb698': true, 'sb699': true, 'sb700': true, 'sb701': true, 'sb702': true, 'sb703': true, 'sb704': true, 'sb705': true, 'sb706': true, 'sb707': true, 'sb708': true, 'sb709': true, 'sb710': true, 'sb711': true, 'sb712': true, 'sb713': true, 'sb714': true, 'sb715': true, 'sb716': true, 'sb717': true, 'sb718': true, 'sb719': true, 'sb720': true, 'sb721': true, 'sb722': true, 'sb723': true, 'sb724': true, 'sb725': true, 'sb726': true, 'sb727': true, 'sb728': true, 'sb729': true, 'sb730': true, 'sb731': true, 'sb732': true, 'sb733': true, 'sb734': true, 'sb735': true, 'sb736': true, 'sb737': true, 'sb738': true, 'sb739': true, 'sb740': true, 'sb741': true, 'sb742': true, 'sb743': true, 'sb744': true, 'sb745': true, 'sb746': true, 'sb747': true, 'sb748': true, 'sb749': true, 'sb750': true, 'sb751': true, 'sb752': true, 'sb753': true, 'sb754': true, 'sb755': true, 'sb756': true, 'sb757': true, 'sb758': true, 'sb759': false, 'sb760': false, 'sb761': false, 'sb762': false, 'sb763': false, 'sb764': false, 'sb765': false, 'sb766': false, 'sb767': false, 'sb768': false, 'sb769': false, 'sb770': false, 'sb771': false, 'sb772': false, 'sb773': false, 'sb774': false, 'sb775': false, 'sb776': false, 'sb777': true, 'sb778': true, 'sb779': true, 'sb780': true, 'sb781': true, 'sb782': true, 'sb783': true, 'sb784': true, 'sb785': true, 'sb786': true, 'sb787': true, 'sb788': true, 'sb789': true, 'sb790': true, 'sb791': true, 'sb792': true, 'sb793': true, 'sb794': true, 'sb795': true, 'sb796': true, 'sb797': true, 'sb798': true, 'sb799': true, 'sb800': true, 'sb801': true, 'sb802': true, 'sb803': true, 'sb804': true, 'sb805': true, 'sb806': true, 'sb807': true, 'sb808': true, 'sb809': true, 'sb810': true, 'sb811': true, 'sb812': true, 'sb813': true, 'sb814': true, 'sb815': true, 'sb816': true, 'sb817': true, 'sb818': true, 'sb819': true, 'sb820': true, 'sb821': true, 'sb822': true, 'sb823': true, 'sb824': true, 'sb825': true, 'sb826': true, 'sb827': true, 'sb828': true, 'sb829': true, 'sb830': true, 'sb831': true, 'sb832': true, 'sb833': true, 'sb834': true, 'sb835': true, 'sb836': true, 'sb837': true, 'sb838': true, 'sb839': true, 'sb840': true, 'sb841': true, 'sb842': true, 'sb843': true, 'sb844': true, 'sb845': true, 'sb846': true, 'sb847': true, 'sb848': true, 'sb849': true, 'sb850': true, 'sb851': true, 'sb852': true, 'sb853': true, 'sb854': true, 'sb855': true, 'sb856': true, 'sb857': true, 'sb858': true, 'sb859': false, 'sb860': false, 'sb861': false, 'sb862': false, 'sb863': false, 'sb864': false, 'sb865': false, 'sb866': false, 'sb867': false, 'sb868': false, 'sb869': false, 'sb870': false, 'sb871': false, 'sb872': false, 'sb873': false, 'sb874': false, 'sb875': false, 'sb876': false, 'sb877': true, 'sb878': true, 'sb879': true, 'sb880': true, 'sb881': true, 'sb882': true, 'sb883': true, 'sb884': true, 'sb885': true, 'sb886': true, 'sb887': true, 'sb888': true, 'sb889': true, 'sb890': true, 'sb891': true, 'sb892': true, 'sb893': true, 'sb894': true, 'sb895': true, 'sb896': true, 'sb897': true, 'sb898': true, 'sb899': true, 'sb900': true, 'sb901': true, 'sb902': true, 'sb903': true, 'sb904': true, 'sb905': true, 'sb906': true, 'sb907': true, 'sb908': true, 'sb909': true, 'sb910': true, 'sb911': true, 'sb912': true, 'sb913': true, 'sb914': true, 'sb915': true, 'sb916': true, 'sb917': true, 'sb918': true, 'sb919': true, 'sb920': true, 'sb921': true, 'sb922': true, 'sb923': true, 'sb924': true, 'sb925': true, 'sb926': true, 'sb927': true, 'sb928': true, 'sb929': true, 'sb930': true, 'sb931': true, 'sb932': true, 'sb933': true, 'sb934': true, 'sb935': true, 'sb936': true, 'sb937': true, 'sb938': true, 'sb939': true, 'sb940': true, 'sb941': true, 'sb942': true, 'sb943': true, 'sb944': true, 'sb945': true, 'sb946': true, 'sb947': true, 'sb948': true, 'sb949': true, 'sb950': true, 'sb951': true, 'sb952': true, 'sb953': true, 'sb954': true, 'sb955': true, 'sb956': true, 'sb957': true, 'sb958': true, 'sb959': false, 'sb960': false, 'sb961': false, 'sb962': false, 'sb963': false, 'sb964': false, 'sb965': false, 'sb966': false, 'sb967': false, 'sb968': false, 'sb969': false, 'sb970': false, 'sb971': false, 'sb972': false, 'sb973': false, 'sb974': false, 'sb975': false, 'sb976': false, 'sb977': true, 'sb978': true, 'sb979': true, 'sb980': true, 'sb981': true, 'sb982': true, 'sb983': true, 'sb984': true, 'sb985': true, 'sb986': true, 'sb987': true, 'sb988': true, 'sb989': true, 'sb990': true, 'sb991': true, 'sb992': true, 'sb993': true, 'sb994': true, 'sb995': true, 'sb996': true, 'sb997': true, 'sb998': true, 'sb999': true, 'sb1000': true, 'sb1001': true, 'sb1002': true, 'sb1003': true, 'sb1004': true, 'sb1005': true, 'sb1006': true, 'sb1007': true, 'sb1008': true, 'sb1009': true, 'sb1010': true, 'sb1011': true, 'sb1012': true, 'sb1013': true, 'sb1014': true, 'sb1015': true, 'sb1016': true, 'sb1017': true, 'sb1018': true, 'sb1019': true, 'sb1020': true, 'sb1021': true, 'sb1022': true, 'sb1023': true, 'sb1024': true, 'sb1025': true, 'sb1026': true, 'sb1027': true, 'sb1028': true, 'sb1029': true, 'sb1030': true, 'sb1031': true, 'sb1032': true, 'sb1033': true, 'sb1034': true, 'sb1035': true, 'sb1036': true, 'sb1037': true, 'sb1038': true, 'sb1039': true, 'sb1040': true, 'sb1041': true, 'sb1042': true, 'sb1043': true, 'sb1044': true, 'sb1045': true, 'sb1046': true, 'sb1047': true, 'sb1048': true, 'sb1049': true, 'sb1050': true, 'sb1051': true, 'sb1052': true, 'sb1053': true, 'sb1054': true, 'sb1055': true, 'sb1056': true, 'sb1057': true, 'sb1058': true, 'sb1059': false, 'sb1060': false, 'sb1061': false, 'sb1062': false, 'sb1063': false, 'sb1064': false, 'sb1065': false, 'sb1066': false, 'sb1067': false, 'sb1068': false, 'sb1069': false, 'sb1070': false, 'sb1071': false, 'sb1072': false, 'sb1073': false, 'sb1074': false, 'sb1075': false, 'sb1076': false, 'sb1077': true, 'sb1078': true, 'sb1079': true, 'sb1080': true, 'sb1081': true, 'sb1082': true, 'sb1083': true, 'sb1084': true, 'sb1085': true, 'sb1086': true, 'sb1087': true, 'sb1088': true, 'sb1089': true, 'sb1090': true, 'sb1091': true, 'sb1092': true, 'sb1093': true, 'sb1094': true, 'sb1095': true, 'sb1096': true, 'sb1097': true, 'sb1098': true, 'sb1099': true, 'sb1100': true, 'sb1101': true, 'sb1102': true, 'sb1103': true, 'sb1104': true, 'sb1105': true, 'sb1106': true, 'sb1107': true, 'sb1108': true, 'sb1109': true, 'sb1110': true, 'sb1111': true, 'sb1112': true, 'sb1113': true, 'sb1114': true, 'sb1115': true, 'sb1116': true, 'sb1117': true, 'sb1118': true, 'sb1119': true, 'sb1120': true, 'sb1121': true, 'sb1122': true, 'sb1123': true, 'sb1124': true, 'sb1125': true, 'sb1126': true, 'sb1127': true, 'sb1128': true, 'sb1129': true, 'sb1130': true, 'sb1131': true, 'sb1132': true, 'sb1133': true, 'sb1134': true, 'sb1135': true, 'sb1136': true, 'sb1137': true, 'sb1138': true, 'sb1139': true, 'sb1140': true, 'sb1141': true, 'sb1142': true, 'sb1143': true, 'sb1144': true, 'sb1145': true, 'sb1146': true, 'sb1147': true, 'sb1148': true, 'sb1149': true, 'sb1150': true, 'sb1151': true, 'sb1152': true, 'sb1153': true, 'sb1154': true, 'sb1155': true, 'sb1156': true, 'sb1157': true, 'sb1158': true, 'sb1159': false, 'sb1160': false, 'sb1161': false, 'sb1162': false, 'sb1163': false, 'sb1164': false, 'sb1165': false, 'sb1166': false, 'sb1167': false, 'sb1168': false, 'sb1169': false, 'sb1170': false, 'sb1171': false, 'sb1172': false, 'sb1173': false, 'sb1174': false, 'sb1175': false, 'sb1176': false, 'sb1177': true, 'sb1178': true, 'sb1179': true, 'sb1180': true, 'sb1181': true, 'sb1182': true, 'sb1183': true, 'sb1184': true, 'sb1185': true, 'sb1186': true, 'sb1187': true, 'sb1188': true, 'sb1189': true, 'sb1190': true, 'sb1191': true, 'sb1192': true, 'sb1193': true, 'sb1194': true, 'sb1195': true, 'sb1196': true, 'sb1197': true, 'sb1198': true, 'sb1199': true, 'sb1200': true, 'sb1201': true, 'sb1202': true, 'sb1203': true, 'sb1204': true, 'sb1205': true, 'sb1206': true, 'sb1207': true, 'sb1208': true, 'sb1209': true, 'sb1210': true, 'sb1211': true, 'sb1212': true, 'sb1213': true, 'sb1214': true, 'sb1215': true, 'sb1216': true, 'sb1217': true, 'sb1218': true, 'sb1219': true, 'sb1220': true, 'sb1221': true, 'sb1222': true, 'sb1223': true, 'sb1224': true, 'sb1225': true, 'sb1226': true, 'sb1227': true, 'sb1228': true, 'sb1229': true, 'sb1230': true, 'sb1231': true, 'sb1232': true, 'sb1233': true, 'sb1234': true, 'sb1235': true, 'sb1236': true, 'sb1237': true, 'sb1238': true, 'sb1239': true, 'sb1240': true, 'sb1241': true, 'sb1242': true, 'sb1243': true, 'sb1244': true, 'sb1245': true, 'sb1246': true, 'sb1247': true, 'sb1248': true, 'sb1249': true, 'sb1250': true, 'sb1251': true, 'sb1252': true, 'sb1253': true, 'sb1254': true, 'sb1255': true, 'sb1256': true, 'sb1257': true, 'sb1258': true, 'sb1259': false, 'sb1260': false, 'sb1261': false, 'sb1262': false, 'sb1263': false, 'sb1264': false, 'sb1265': false, 'sb1266': false, 'sb1267': false, 'sb1268': false, 'sb1269': false, 'sb1270': false, 'sb1271': false, 'sb1272': false, 'sb1273': false, 'sb1274': false, 'sb1275': false, 'sb1276': false, 'sb1277': true, 'sb1278': true, 'sb1279': true, 'sb1280': true, 'sb1281': true, 'sb1282': true, 'sb1283': true, 'sb1284': true, 'sb1285': true, 'sb1286': true, 'sb1287': true, 'sb1288': true, 'sb1289': true, 'sb1290': true, 'sb1291': true, 'sb1292': true, 'sb1293': true, 'sb1294': true, 'sb1295': true, 'sb1296': true, 'sb1297': true, 'sb1298': true, 'sb1299': true, 'sb1300': true, 'sb1301': true, 'sb1302': true, 'sb1303': true, 'sb1304': true, 'sb1305': true, 'sb1306': true, 'sb1307': true, 'sb1308': true, 'sb1309': true, 'sb1310': true, 'sb1311': true, 'sb1312': true, 'sb1313': true, 'sb1314': true, 'sb1315': true, 'sb1316': true, 'sb1317': true, 'sb1318': true, 'sb1319': true, 'sb1320': true, 'sb1321': true, 'sb1322': true, 'sb1323': true, 'sb1324': true, 'sb1325': true, 'sb1326': true, 'sb1327': true, 'sb1328': true, 'sb1329': true, 'sb1330': true, 'sb1331': true, 'sb1332': true, 'sb1333': true, 'sb1334': true, 'sb1335': true, 'sb1336': true, 'sb1337': true, 'sb1338': true, 'sb1339': true, 'sb1340': true, 'sb1341': true, 'sb1342': true, 'sb1343': true, 'sb1344': true, 'sb1345': true, 'sb1346': true, 'sb1347': true, 'sb1348': true, 'sb1349': true, 'sb1350': true, 'sb1351': true, 'sb1352': true, 'sb1353': true, 'sb1354': true, 'sb1355': true, 'sb1356': true, 'sb1357': true, 'sb1358': true, 'sb1359': false, 'sb1360': false, 'sb1361': false, 'sb1362': false, 'sb1363': false, 'sb1364': false, 'sb1365': false, 'sb1366': false, 'sb1367': false, 'sb1368': false, 'sb1369': false, 'sb1370': false, 'sb1371': false, 'sb1372': false, 'sb1373': false, 'sb1374': false, 'sb1375': false, 'sb1376': false, 'sb1377': true, 'sb1378': true, 'sb1379': true, 'sb1380': true, 'sb1381': true, 'sb1382': true, 'sb1383': true, 'sb1384': true, 'sb1385': true, 'sb1386': true, 'sb1387': true, 'sb1388': true, 'sb1389': true, 'sb1390': true, 'sb1391': true, 'sb1392': true, 'sb1393': true, 'sb1394': true, 'sb1395': true, 'sb1396': true, 'sb1397': true, 'sb1398': true, 'sb1399': true, 'sb1400': true, 'sb1401': true, 'sb1402': true, 'sb1403': true, 'sb1404': true, 'sb1405': true, 'sb1406': true, 'sb1407': true, 'sb1408': true, 'sb1409': true, 'sb1410': true, 'sb1411': true, 'sb1412': true, 'sb1413': true, 'sb1414': true, 'sb1415': true, 'sb1416': true, 'sb1417': true, 'sb1418': true, 'sb1419': true, 'sb1420': true, 'sb1421': true, 'sb1422': true, 'sb1423': true, 'sb1424': true, 'sb1425': true, 'sb1426': true, 'sb1427': true, 'sb1428': true, 'sb1429': true, 'sb1430': true, 'sb1431': true, 'sb1432': true, 'sb1433': true, 'sb1434': true, 'sb1435': true, 'sb1436': true, 'sb1437': true, 'sb1438': true, 'sb1439': true, 'sb1440': true, 'sb1441': true, 'sb1442': true, 'sb1443': true, 'sb1444': true, 'sb1445': true, 'sb1446': true, 'sb1447': true, 'sb1448': true, 'sb1449': true, 'sb1450': true, 'sb1451': true, 'sb1452': true, 'sb1453': true, 'sb1454': true, 'sb1455': true, 'sb1456': true, 'sb1457': true, 'sb1458': true, 'sb1459': false, 'sb1460': false, 'sb1461': false, 'sb1462': false, 'sb1463': false, 'sb1464': false, 'sb1465': false, 'sb1466': false, 'sb1467': false, 'sb1468': false, 'sb1469': false, 'sb1470': false, 'sb1471': false, 'sb1472': false, 'sb1473': false, 'sb1474': false, 'sb1475': false, 'sb1476': false, 'sb1477': true, 'sb1478': true, 'sb1479': true, 'sb1480': true, 'sb1481': true, 'sb1482': true, 'sb1483': true, 'sb1484': true, 'sb1485': true, 'sb1486': true, 'sb1487': true, 'sb1488': true, 'sb1489': true, 'sb1490': true, 'sb1491': true, 'sb1492': true, 'sb1493': true, 'sb1494': true, 'sb1495': true, 'sb1496': true, 'sb1497': true, 'sb1498': true, 'sb1499': true, 'sb1500': true, 'sb1501': true, 'sb1502': true, 'sb1503': true, 'sb1504': true, 'sb1505': true, 'sb1506': true, 'sb1507': true, 'sb1508': true, 'sb1509': true, 'sb1510': true, 'sb1511': true, 'sb1512': true, 'sb1513': true, 'sb1514': true, 'sb1515': true, 'sb1516': true, 'sb1517': true, 'sb1518': true, 'sb1519': true, 'sb1520': true, 'sb1521': true, 'sb1522': true, 'sb1523': true, 'sb1524': true, 'sb1525': true, 'sb1526': true, 'sb1527': true, 'sb1528': true, 'sb1529': true, 'sb1530': true, 'sb1531': true, 'sb1532': true, 'sb1533': true, 'sb1534': true, 'sb1535': true, 'sb1536': true, 'sb1537': true, 'sb1538': true, 'sb1539': true, 'sb1540': true, 'sb1541': true, 'sb1542': true, 'sb1543': true, 'sb1544': true, 'sb1545': true, 'sb1546': true, 'sb1547': true, 'sb1548': true, 'sb1549': true, 'sb1550': true, 'sb1551': true, 'sb1552': true, 'sb1553': true, 'sb1554': true, 'sb1555': true, 'sb1556': true, 'sb1557': true, 'sb1558': true, 'sb1559': false, 'sb1560': false, 'sb1561': false, 'sb1562': false, 'sb1563': false, 'sb1564': false, 'sb1565': false, 'sb1566': false, 'sb1567': false, 'sb1568': false, 'sb1569': false, 'sb1570': false, 'sb1571': false, 'sb1572': false, 'sb1573': false, 'sb1574': false, 'sb1575': false, 'sb1576': false, 'sb1577': true, 'sb1578': true, 'sb1579': true, 'sb1580': true, 'sb1581': true, 'sb1582': true, 'sb1583': true, 'sb1584': true, 'sb1585': true, 'sb1586': true, 'sb1587': true, 'sb1588': true, 'sb1589': true, 'sb1590': true, 'sb1591': true, 'sb1592': true, 'sb1593': true, 'sb1594': true, 'sb1595': true, 'sb1596': true, 'sb1597': true, 'sb1598': true, 'sb1599': true, 'sb1600': true, 'sb1601': true, 'sb1602': true, 'sb1603': true, 'sb1604': true, 'sb1605': true, 'sb1606': true, 'sb1607': true, 'sb1608': true, 'sb1609': true, 'sb1610': true, 'sb1611': true, 'sb1612': true, 'sb1613': true, 'sb1614': true, 'sb1615': true, 'sb1616': true, 'sb1617': true, 'sb1618': true, 'sb1619': true, 'sb1620': true, 'sb1621': true, 'sb1622': true, 'sb1623': true, 'sb1624': true, 'sb1625': true, 'sb1626': true, 'sb1627': true, 'sb1628': true, 'sb1629': true, 'sb1630': true, 'sb1631': true, 'sb1632': true, 'sb1633': true, 'sb1634': true, 'sb1635': true, 'sb1636': true, 'sb1637': true, 'sb1638': true, 'sb1639': true, 'sb1640': true, 'sb1641': true, 'sb1642': true, 'sb1643': true, 'sb1644': true, 'sb1645': true, 'sb1646': true, 'sb1647': true, 'sb1648': true, 'sb1649': true, 'sb1650': true, 'sb1651': true, 'sb1652': true, 'sb1653': true, 'sb1654': true, 'sb1655': true, 'sb1656': true, 'sb1657': true, 'sb1658': true, 'sb1659': false, 'sb1660': false, 'sb1661': false, 'sb1662': false, 'fn001': false, 'fn002': false, 'fn003': false, 'fn004': false, 'fn005': false, 'fn006': false, 'fn007': false, 'fn008': false, 'fn009': false, 'fn010': false, 'fn011': false, 'fn012': false, 'fn013': false, 'fn014': false, 'fn015': true, 'fn016': true, 'fn017': true, 'fn018': true, 'fn019': true, 'fn020': true, 'fn021': true, 'fn022': true, 'fn023': true, 'fn024': true, 'fn025': true, 'fn026': true, 'fn027': true, 'fn028': true, 'fn029': true, 'fn030': true, 'fn031': true, 'fn032': true, 'fn033': true, 'fn034': true, 'fn035': true, 'fn036': true, 'fn037': true, 'fn038': true, 'fn039': true, 'fn040': true, 'fn041': true, 'fn042': true, 'fn043': true, 'fn044': true, 'fn045': true, 'fn046': true, 'fn047': true, 'fn048': true, 'fn049': true, 'fn050': true, 'fn051': true, 'fn052': true, 'fn053': true, 'fn054': true, 'fn055': true, 'fn056': true, 'fn057': true, 'fn058': true, 'fn059': true, 'fn060': true, 'fn061': true, 'fn062': true, 'fn063': true, 'fn064': true, 'fn065': true, 'fn066': true, 'fn067': true, 'fn068': true, 'fn069': true, 'fn070': true, 'fn071': true, 'fn072': true, 'fn073': true, 'fn074': true, 'fn075': true, 'fn076': true, 'fn077': true, 'fn078': true, 'fn079': true, 'fn080': true, 'fn081': true, 'fn082': true, 'fn083': true, 'fn084': true, 'fn085': true, 'fn086': true, 'fn087': true, 'fn088': true, 'fn089': true, 'fn090': true, 'fn091': true, 'fn092': true, 'fn093': true, 'fn094': true, 'fn095': true, 'fn096': true, 'fn097': false, 'fn098': false, 'fn099': false, 'fn100': false, 'fn101': false, 'fn102': false, 'fn103': false, 'fn104': false, 'fn105': false, 'fn106': false, 'fn107': false, 'fn108': false, 'fn109': false, 'fn110': false, 'fn111': false, 'fn112': false, 'fn113': false, 'fn114': false, 'fn115': true, 'fn116': true, 'fn117': true, 'fn118': true, 'fn119': true, 'fn120': true, 'fn121': true, 'fn122': true, 'fn123': true, 'fn124': true, 'fn125': true, 'fn126': true, 'fn127': true, 'fn128': true, 'fn129': true, 'fn130': true, 'fn131': true, 'fn132': true, 'fn133': true, 'fn134': true, 'fn135': true, 'fn136': true, 'fn137': true, 'fn138': true, 'fn139': true, 'fn140': true, 'fn141': true, 'fn142': true, 'fn143': true, 'fn144': true, 'fn145': true, 'fn146': true, 'fn147': true, 'fn148': true, 'fn149': true, 'fn150': true, 'fn151': true, 'fn152': true, 'fn153': true, 'fn154': true, 'fn155': true, 'fn156': true, 'fn157': true, 'fn158': true, 'fn159': true, 'fn160': true, 'fn161': true, 'fn162': true, 'fn163': true, 'fn164': true, 'fn165': true, 'fn166': true, 'fn167': true, 'fn168': true, 'fn169': true, 'fn170': true, 'fn171': true, 'fn172': true, 'fn173': true, 'fn174': true, 'fn175': true, 'fn176': true, 'fn177': true, 'fn178': true, 'fn179': true, 'fn180': true, 'fn181': true, 'fn182': true, 'fn183': true, 'fn184': true, 'fn185': true, 'fn186': true, 'fn187': true, 'fn188': true, 'fn189': true, 'fn190': true, 'fn191': true, 'fn192': true, 'fn193': true, 'fn194': true, 'fn195': true, 'fn196': true, 'fn197': false, 'fn198': false, 'fn199': false, 'fn200': false, 'fn201': false, 'fn202': false, 'fn203': false, 'fn204': false, 'fn205': false, 'fn206': false, 'fn207': false, 'fn208': false, 'fn209': false, 'fn210': false, 'fn211': false, 'fn212': false, 'fn213': false, 'fn214': false, 'fn215': true, 'fn216': true, 'fn217': true, 'fn218': true, 'fn219': true, 'fn220': true, 'fn221': true, 'fn222': true, 'fn223': true, 'fn224': true, 'fn225': true, 'fn226': true, 'fn227': true, 'fn228': true, 'fn229': true, 'fn230': true, 'fn231': true, 'fn232': true, 'fn233': true, 'fn234': true, 'fn235': true, 'fn236': true, 'fn237': true, 'fn238': true, 'fn239': true, 'fn240': true, 'fn241': true, 'fn242': true, 'fn243': true, 'fn244': true, 'fn245': true, 'fn246': true, 'fn247': true, 'fn248': true, 'fn249': true, 'fn250': true, 'fn251': true, 'fn252': true, 'fn253': true, 'fn254': true, 'fn255': true, 'fn256': true, 'fn257': true, 'fn258': true, 'fn259': true, 'fn260': true, 'fn261': true, 'fn262': true, 'fn263': true, 'fn264': true, 'fn265': true, 'fn266': true, 'fn267': true, 'fn268': true, 'fn269': true, 'fn270': true, 'fn271': true, 'fn272': true, 'fn273': true, 'fn274': true, 'fn275': true, 'fn276': true, 'fn277': true, 'fn278': true, 'fn279': true, 'fn280': true, 'fn281': true, 'fn282': true, 'fn283': true, 'fn284': true, 'fn285': true, 'fn286': true, 'fn287': true, 'fn288': true, 'fn289': true, 'fn290': true, 'fn291': true, 'fn292': true, 'fn293': true, 'fn294': true, 'fn295': true, 'fn296': true, 'fn297': false, 'fn298': false, 'fn299': false, 'fn300': false, 'fn301': false, 'fn302': false, 'fn303': false, 'fn304': false, 'fn305': false, 'fn306': false, 'fn307': false, 'fn308': false, 'fn309': false, 'fn310': false, 'fn311': false, 'fn312': false, 'fn313': false, 'fn314': false, 'fn315': true, 'fn316': true, 'fn317': true, 'fn318': true, 'fn319': true, 'fn320': true, 'fn321': true, 'fn322': true, 'fn323': true, 'fn324': true, 'fn325': true, 'fn326': true, 'fn327': true, 'fn328': true, 'fn329': true, 'fn330': true, 'fn331': true, 'fn332': true, 'fn333': true, 'fn334': true, 'fn335': true, 'fn336': true, 'fn337': true, 'fn338': true, 'fn339': true, 'fn340': true, 'fn341': true, 'fn342': true, 'fn343': true, 'fn344': true, 'fn345': true, 'fn346': true, 'fn347': true, 'fn348': true, 'fn349': true, 'fn350': true, 'fn351': true, 'fn352': true, 'fn353': true, 'fn354': true, 'fn355': true, 'fn356': true, 'fn357': true, 'fn358': true, 'fn359': true, 'fn360': true, 'fn361': true, 'fn362': true, 'fn363': true, 'fn364': true, 'fn365': true, 'fn366': true, 'fn367': true, 'fn368': true, 'fn369': true, 'fn370': true, 'fn371': true, 'fn372': true, 'fn373': true, 'fn374': true, 'fn375': true, 'fn376': true, 'fn377': true, 'fn378': true, 'fn379': true, 'fn380': true, 'fn381': true, 'fn382': true, 'fn383': true, 'fn384': true, 'fn385': true, 'fn386': true, 'fn387': true, 'fn388': true, 'fn389': true, 'fn390': true, 'fn391': true, 'fn392': true, 'fn393': true, 'fn394': true, 'fn395': true, 'fn396': true, 'fn397': false, 'fn398': false, 'fn399': false, 'fn400': false, 'fn401': false, 'fn402': false, 'fn403': false, 'fn404': false, 'fn405': false, 'fn406': false, 'fn407': false, 'fn408': false, 'fn409': false, 'fn410': false, 'fn411': false, 'fn412': false, 'fn413': false, 'fn414': false, 'fn415': true, 'fn416': true, 'fn417': true, 'fn418': true, 'fn419': true, 'fn420': true, 'fn421': true, 'fn422': true, 'fn423': true, 'fn424': true, 'fn425': true, 'fn426': true, 'fn427': true, 'fn428': true, 'fn429': true, 'fn430': true, 'fn431': true, 'fn432': true, 'fn433': true, 'fn434': true, 'fn435': true, 'fn436': true, 'fn437': true, 'fn438': true, 'fn439': true, 'fn440': true, 'fn441': true, 'fn442': true, 'fn443': true, 'fn444': true, 'fn445': true, 'fn446': true, 'fn447': true, 'fn448': true, 'fn449': true, 'fn450': true, 'fn451': true, 'fn452': true, 'fn453': true, 'fn454': true, 'fn455': true, 'fn456': true, 'fn457': true, 'fn458': true, 'fn459': true, 'fn460': true, 'fn461': true, 'fn462': true, 'fn463': true, 'fn464': true, 'fn465': true, 'fn466': true, 'fn467': true, 'fn468': true, 'fn469': true, 'fn470': true, 'fn471': true, 'fn472': true, 'fn473': true, 'fn474': true, 'fn475': true, 'fn476': true, 'fn477': true, 'fn478': true, 'fn479': true, 'fn480': true, 'fn481': true, 'fn482': true, 'fn483': true, 'fn484': true, 'fn485': true, 'fn486': true, 'fn487': true, 'fn488': true, 'fn489': true, 'fn490': true, 'fn491': true, 'fn492': true, 'fn493': true, 'fn494': true, 'fn495': true, 'fn496': true, 'fn497': false, 'fn498': false, 'fn499': false, 'fn500': false, 'fn501': false, 'fn502': false, 'fn503': false, 'fn504': false, 'fn505': false, 'fn506': false, 'fn507': false, 'fn508': false, 'fn509': false, 'fn510': false, 'fn511': false, 'fn512': false, 'fn513': false, 'fn514': false, 'fn515': true, 'fn516': true, 'fn517': true, 'fn518': true, 'fn519': true, 'fn520': true, 'fn521': true, 'fn522': true, 'fn523': true, 'fn524': true, 'fn525': true, 'fn526': true, 'fn527': true, 'fn528': true, 'fn529': true, 'fn530': true, 'fn531': true, 'fn532': true, 'fn533': true, 'fn534': true, 'fn535': true, 'fn536': true, 'fn537': true, 'fn538': true, 'fn539': true, 'fn540': true, 'fn541': true, 'fn542': true, 'fn543': true, 'fn544': true, 'fn545': true, 'fn546': true, 'fn547': true, 'fn548': true, 'fn549': true, 'fn550': true, 'fn551': true, 'fn552': true, 'fn553': true, 'fn554': true, 'fn555': true, 'fn556': true, 'fn557': true, 'fn558': true, 'fn559': true, 'fn560': true, 'fn561': true, 'fn562': true, 'fn563': true, 'fn564': true, 'fn565': true, 'fn566': true, 'fn567': true, 'fn568': true, 'fn569': true, 'fn570': true, 'fn571': true, 'fn572': true, 'fn573': true, 'fn574': true, 'fn575': true, 'fn576': true, 'fn577': true, 'fn578': true, 'fn579': true, 'fn580': true, 'fn581': true, 'fn582': true, 'fn583': true, 'fn584': true, 'fn585': true, 'fn586': true, 'fn587': true, 'fn588': true, 'fn589': true, 'fn590': true, 'fn591': true, 'fn592': true, 'fn593': true, 'fn594': true, 'fn595': true, 'fn596': true, 'fn597': false, 'fn598': false, 'fn599': false, 'fn600': false, 'fn601': false, 'fn602': false, 'fn603': false, 'fn604': false, 'fn605': false, 'fn606': false, 'fn607': false, 'fn608': false, 'fn609': false, 'fn610': false, 'fn611': false, 'fn612': false, 'fn613': false, 'fn614': false, 'fn615': true, 'fn616': true, 'fn617': true, 'fn618': true, 'fn619': true, 'fn620': true, 'fn621': true, 'fn622': true, 'fn623': true, 'fn624': true, 'fn625': true, 'fn626': true, 'fn627': true, 'fn628': true, 'fn629': true, 'fn630': true, 'fn631': true, 'fn632': true, 'fn633': true, 'fn634': true, 'fn635': true, 'fn636': true, 'fn637': true, 'fn638': true, 'fn639': true, 'fn640': true, 'fn641': true, 'fn642': true, 'fn643': true, 'fn644': true, 'fn645': true, 'fn646': true, 'fn647': true, 'fn648': true, 'fn649': true, 'fn650': true, 'fn651': true, 'fn652': true, 'fn653': true, 'fn654': true, 'fn655': true, 'fn656': true, 'fn657': true, 'fn658': true, 'fn659': true, 'fn660': true, 'fn661': true, 'fn662': true, 'fn663': true, 'fn664': true, 'fn665': true, 'fn666': true, 'fn667': true, 'fn668': true, 'fn669': true, 'fn670': true, 'fn671': true, 'fn672': true, 'fn673': true, 'fn674': true, 'fn675': true, 'fn676': true, 'fn677': true, 'fn678': true, 'fn679': true, 'fn680': true, 'fn681': true, 'fn682': true, 'fn683': true, 'fn684': true, 'fn685': true, 'fn686': true, 'fn687': true, 'fn688': true, 'fn689': true, 'fn690': true, 'fn691': true, 'fn692': true, 'fn693': true, 'fn694': true, 'fn695': true, 'fn696': true, 'fn697': false, 'fn698': false, 'fn699': false, 'fn700': false, 'fn701': false, 'fn702': false, 'fn703': false, 'fn704': false, 'fn705': false, 'fn706': false, 'fn707': false, 'fn708': false, 'fn709': false, 'fn710': false, 'fn711': false, 'fn712': false, 'fn713': false, 'fn714': false, 'fn715': true, 'fn716': true, 'fn717': true, 'fn718': true, 'fn719': true, 'fn720': true, 'fn721': true, 'fn722': true, 'fn723': true, 'fn724': true, 'fn725': true, 'fn726': true, 'fn727': true, 'fn728': true, 'fn729': true, 'fn730': true, 'fn731': true, 'fn732': true, 'fn733': true, 'fn734': true, 'fn735': true, 'fn736': true, 'fn737': true, 'fn738': true, 'fn739': true, 'fn740': true, 'fn741': true, 'fn742': true, 'fn743': true, 'fn744': true, 'fn745': true, 'fn746': true, 'fn747': true, 'fn748': true, 'fn749': true, 'fn750': true, 'fn751': true, 'fn752': true, 'fn753': true, 'fn754': true, 'fn755': true, 'fn756': true, 'fn757': true, 'fn758': true, 'fn759': true, 'fn760': true, 'fn761': true, 'fn762': true, 'fn763': true, 'fn764': true, 'fn765': true, 'fn766': true, 'fn767': true, 'fn768': true, 'fn769': true, 'fn770': true, 'fn771': true, 'fn772': true, 'fn773': true, 'fn774': true, 'fn775': true, 'fn776': true, 'fn777': true, 'fn778': true, 'fn779': true, 'fn780': true, 'fn781': true, 'fn782': true, 'fn783': true, 'fn784': true, 'fn785': true, 'fn786': true, 'fn787': true, 'fn788': true, 'fn789': true, 'fn790': true, 'fn791': true, 'fn792': true, 'fn793': true, 'fn794': true, 'fn795': true, 'fn796': true, 'fn797': false, 'fn798': false, 'fn799': false, 'fn800': false, 'fn801': false, 'fn802': false, 'fn803': false, 'fn804': false, 'fn805': false, 'fn806': false, 'fn807': false, 'fn808': false, 'fn809': false, 'fn810': false, 'fn811': false, 'fn812': false, 'fn813': false, 'fn814': false, 'fn815': true, 'fn816': true, 'fn817': true, 'fn818': true, 'fn819': true, 'fn820': true, 'fn821': true, 'fn822': true, 'fn823': true, 'fn824': true, 'fn825': true, 'fn826': true, 'fn827': true, 'fn828': true, 'fn829': true, 'fn830': true, 'fn831': true, 'fn832': true, 'fn833': true, 'fn834': true, 'fn835': true, 'fn836': true, 'fn837': true, 'fn838': true, 'fn839': true, 'fn840': true, 'fn841': true, 'fn842': true, 'fn843': true, 'fn844': true, 'fn845': true, 'fn846': true, 'fn847': true, 'fn848': true, 'fn849': true, 'fn850': true, 'fn851': true, 'fn852': true, 'fn853': true, 'fn854': true, 'fn855': true, 'fn856': true, 'fn857': true, 'fn858': true, 'fn859': true, 'fn860': true, 'fn861': true, 'fn862': true, 'fn863': true, 'fn864': true, 'fn865': true, 'fn866': true, 'fn867': true, 'fn868': true, 'fn869': true, 'fn870': true, 'fn871': true, 'fn872': true, 'fn873': true, 'fn874': true, 'fn875': true, 'fn876': true, 'fn877': true, 'fn878': true, 'fn879': true, 'fn880': true, 'fn881': true, 'fn882': true, 'fn883': true, 'fn884': true, 'fn885': true, 'fn886': true, 'fn887': true, 'fn888': true, 'fn889': true, 'fn890': true, 'fn891': true, 'fn892': true, 'fn893': true, 'fn894': true, 'fn895': true, 'fn896': true, 'fn897': false, 'fn898': false, 'fn899': false, 'fn900': false, 'fn901': false, 'fn902': false, 'fn903': false, 'fn904': false, 'fn905': false, 'fn906': false, 'fn907': false, 'fn908': false, 'fn909': false, 'fn910': false, 'fn911': false, 'fn912': false, 'fn913': false, 'fn914': false, 'fn915': true, 'fn916': true, 'fn917': true, 'fn918': true, 'fn919': true, 'fn920': true, 'fn921': true, 'fn922': true, 'fn923': true, 'fn924': true, 'fn925': true, 'fn926': true, 'fn927': true, 'fn928': true, 'fn929': true, 'fn930': true, 'fn931': true, 'fn932': true, 'fn933': true, 'fn934': true, 'fn935': true, 'fn936': true, 'fn937': true, 'fn938': true, 'fn939': true, 'fn940': true, 'fn941': true, 'fn942': true, 'fn943': true, 'fn944': true, 'fn945': true, 'fn946': true, 'fn947': true, 'fn948': true, 'fn949': true, 'fn950': true, 'fn951': true, 'fn952': true, 'fn953': true, 'fn954': true, 'fn955': true, 'fn956': true, 'fn957': true, 'fn958': true, 'fn959': true, 'fn960': true, 'fn961': true, 'fn962': true, 'fn963': true, 'fn964': true, 'fn965': true, 'fn966': true, 'fn967': true, 'fn968': true, 'fn969': true, 'fn970': true, 'fn971': true, 'fn972': true, 'fn973': true, 'fn974': true, 'fn975': true, 'fn976': true, 'fn977': true, 'fn978': true, 'fn979': true, 'fn980': true, 'fn981': true, 'fn982': true, 'fn983': true, 'fn984': true, 'fn985': true, 'fn986': true, 'fn987': true, 'fn988': true, 'fn989': true, 'fn990': true, 'fn991': true, 'fn992': true, 'fn993': true, 'fn994': true, 'fn995': true, 'fn996': true, 'fn997': false, 'fn998': false, 'fn999': false, 'fn1000': false, 'fn1001': false, 'fn1002': false, 'fn1003': false, 'fn1004': false, 'fn1005': false, 'fn1006': false, 'fn1007': false, 'fn1008': false, 'fn1009': false, 'fn1010': false, 'fn1011': false, 'fn1012': false, 'fn1013': false, 'fn1014': false, 'fn1015': true, 'fn1016': true, 'fn1017': true, 'fn1018': true, 'fn1019': true, 'fn1020': true, 'fn1021': true, 'fn1022': true, 'fn1023': true, 'fn1024': true, 'fn1025': true, 'fn1026': true, 'fn1027': true, 'fn1028': true, 'fn1029': true, 'fn1030': true, 'fn1031': true, 'fn1032': true, 'fn1033': true, 'fn1034': true, 'fn1035': true, 'fn1036': true, 'fn1037': true, 'fn1038': true, 'fn1039': true, 'fn1040': true, 'fn1041': true, 'fn1042': true, 'fn1043': true, 'fn1044': true, 'fn1045': true, 'fn1046': true, 'fn1047': true, 'fn1048': true, 'fn1049': true, 'fn1050': true, 'fn1051': true, 'fn1052': true, 'fn1053': true, 'fn1054': true, 'fn1055': true, 'fn1056': true, 'fn1057': true, 'fn1058': true, 'fn1059': true, 'fn1060': true, 'fn1061': true, 'fn1062': true, 'fn1063': true, 'fn1064': true, 'fn1065': true, 'fn1066': true, 'fn1067': true, 'fn1068': true, 'fn1069': true, 'fn1070': true, 'fn1071': true, 'fn1072': true, 'fn1073': true, 'fn1074': true, 'fn1075': true, 'fn1076': true, 'fn1077': true, 'fn1078': true, 'fn1079': true, 'fn1080': true, 'fn1081': true, 'fn1082': true, 'fn1083': true, 'fn1084': true, 'fn1085': true, 'fn1086': true, 'fn1087': true, 'fn1088': true, 'fn1089': true, 'fn1090': true, 'fn1091': true, 'fn1092': true, 'fn1093': true, 'fn1094': true, 'fn1095': true, 'fn1096': true, 'fn1097': false, 'fn1098': false, 'fn1099': false, 'fn1100': false, 'fn1101': false, 'fn1102': false, 'fn1103': false, 'fn1104': false, 'fn1105': false, 'fn1106': false, 'fn1107': false, 'fn1108': false, 'fn1109': false, 'fn1110': false, 'fn1111': false, 'fn1112': false, 'fn1113': false, 'fn1114': false, 'fn1115': true, 'fn1116': true, 'fn1117': true, 'fn1118': true, 'fn1119': true, 'fn1120': true, 'fn1121': true, 'fn1122': true, 'fn1123': true, 'fn1124': true, 'fn1125': true, 'fn1126': true, 'fn1127': true, 'fn1128': true, 'fn1129': true, 'fn1130': true, 'fn1131': true, 'fn1132': true, 'fn1133': true, 'fn1134': true, 'fn1135': true, 'fn1136': true, 'fn1137': true, 'fn1138': true, 'fn1139': true, 'fn1140': true, 'fn1141': true, 'fn1142': true, 'fn1143': true, 'fn1144': true, 'fn1145': true, 'fn1146': true, 'fn1147': true, 'fn1148': true, 'fn1149': true, 'fn1150': true, 'fn1151': true, 'fn1152': true, 'fn1153': true, 'fn1154': true, 'fn1155': true, 'fn1156': true, 'fn1157': true, 'fn1158': true, 'fn1159': true, 'fn1160': true, 'fn1161': true, 'fn1162': true, 'fn1163': true, 'fn1164': true, 'fn1165': true, 'fn1166': true, 'fn1167': true, 'fn1168': true, 'fn1169': true, 'fn1170': true, 'fn1171': true, 'fn1172': true, 'fn1173': true, 'fn1174': true, 'fn1175': true, 'fn1176': true, 'fn1177': true, 'fn1178': true, 'fn1179': true, 'fn1180': true, 'fn1181': true, 'fn1182': true, 'fn1183': true, 'fn1184': true, 'fn1185': true, 'fn1186': true, 'fn1187': true, 'fn1188': true, 'fn1189': true, 'fn1190': true, 'fn1191': true, 'fn1192': true, 'fn1193': true, 'fn1194': true, 'fn1195': true, 'fn1196': true, 'fn1197': false, 'fn1198': false, 'fn1199': false, 'fn1200': false, 'fn1201': false, 'fn1202': false, 'fn1203': false, 'fn1204': false, 'fn1205': false, 'fn1206': false, 'fn1207': false, 'fn1208': false, 'fn1209': false, 'fn1210': false, 'fn1211': false, 'fn1212': false, 'fn1213': false, 'fn1214': false, 'fn1215': true, 'fn1216': true, 'fn1217': true, 'fn1218': true, 'fn1219': true, 'fn1220': true, 'fn1221': true, 'fn1222': true, 'fn1223': true, 'fn1224': true, 'fn1225': true, 'fn1226': true, 'fn1227': true, 'fn1228': true, 'fn1229': true, 'fn1230': true, 'fn1231': true, 'fn1232': true, 'fn1233': true, 'fn1234': true, 'fn1235': true, 'fn1236': true, 'fn1237': true, 'fn1238': true, 'fn1239': true, 'fn1240': true, 'fn1241': true, 'fn1242': true, 'fn1243': true, 'fn1244': true, 'fn1245': true, 'fn1246': true, 'fn1247': true, 'fn1248': true, 'fn1249': true, 'fn1250': true, 'fn1251': true, 'fn1252': true, 'fn1253': true, 'fn1254': true, 'fn1255': true, 'fn1256': true, 'fn1257': true, 'fn1258': true, 'fn1259': true, 'fn1260': true, 'fn1261': true, 'fn1262': true, 'fn1263': true, 'fn1264': true, 'fn1265': true, 'fn1266': true, 'fn1267': true, 'fn1268': true, 'fn1269': true, 'fn1270': true, 'fn1271': true, 'fn1272': true, 'fn1273': true, 'fn1274': true, 'fn1275': true, 'fn1276': true, 'fn1277': true, 'fn1278': true, 'fn1279': true, 'fn1280': true, 'fn1281': true, 'fn1282': true, 'fn1283': true, 'fn1284': true, 'fn1285': true, 'fn1286': true, 'fn1287': true, 'fn1288': true, 'fn1289': true, 'fn1290': true, 'fn1291': true, 'fn1292': true, 'fn1293': true, 'fn1294': true, 'fn1295': true, 'fn1296': true, 'fn1297': false, 'fn1298': false, 'fn1299': false, 'fn1300': false, 'fn1301': false, 'fn1302': false, 'fn1303': false, 'fn1304': false, 'fn1305': false, 'fn1306': false, 'fn1307': false, 'fn1308': false, 'fn1309': false, 'fn1310': false, 'fn1311': false, 'fn1312': false, 'fn1313': false, 'fn1314': false, 'fn1315': true, 'fn1316': true, 'fn1317': true, 'fn1318': true, 'fn1319': true, 'fn1320': true, 'fn1321': true, 'fn1322': true, 'fn1323': true, 'fn1324': true, 'fn1325': true, 'fn1326': true, 'fn1327': true, 'fn1328': true, 'fn1329': true, 'fn1330': true, 'fn1331': true, 'fn1332': true, 'fn1333': true, 'fn1334': true, 'fn1335': true, 'fn1336': true, 'fn1337': true, 'fn1338': true, 'fn1339': true, 'fn1340': true, 'fn1341': true, 'fn1342': true, 'fn1343': true, 'fn1344': true, 'fn1345': true, 'fn1346': true, 'fn1347': true, 'fn1348': true, 'fn1349': true, 'fn1350': true, 'fn1351': true, 'fn1352': true, 'fn1353': true, 'fn1354': true, 'fn1355': true, 'fn1356': true, 'fn1357': true, 'fn1358': true, 'fn1359': true, 'fn1360': true, 'fn1361': true, 'fn1362': true, 'fn1363': true, 'fn1364': true, 'fn1365': true, 'fn1366': true, 'fn1367': true, 'fn1368': true, 'fn1369': true, 'fn1370': true, 'fn1371': true, 'fn1372': true, 'fn1373': true, 'fn1374': true, 'fn1375': true, 'fn1376': true, 'fn1377': true, 'fn1378': true, 'fn1379': true, 'fn1380': true, 'fn1381': true, 'fn1382': true, 'fn1383': true, 'fn1384': true, 'fn1385': true, 'fn1386': true, 'fn1387': true, 'fn1388': true, 'fn1389': true, 'fn1390': true, 'fn1391': true, 'fn1392': true, 'fn1393': true, 'fn1394': true, 'fn1395': true, 'fn1396': true, 'fn1397': false, 'fn1398': false, 'fn1399': false, 'fn1400': false, 'fn1401': false, 'fn1402': false, 'fn1403': false, 'fn1404': false, 'fn1405': false, 'fn1406': false, 'fn1407': false, 'fn1408': false, 'fn1409': false, 'fn1410': false, 'fn1411': false, 'fn1412': false, 'fn1413': false, 'fn1414': false, 'fn1415': true, 'fn1416': true, 'fn1417': true, 'fn1418': true, 'fn1419': true, 'fn1420': true, 'fn1421': true, 'fn1422': true, 'fn1423': true, 'fn1424': true, 'fn1425': true, 'fn1426': true, 'fn1427': true, 'fn1428': true, 'fn1429': true, 'fn1430': true, 'fn1431': true, 'fn1432': true, 'fn1433': true, 'fn1434': true, 'fn1435': true, 'fn1436': true, 'fn1437': true, 'fn1438': true, 'fn1439': true, 'fn1440': true, 'fn1441': true, 'fn1442': true, 'fn1443': true, 'fn1444': true, 'fn1445': true, 'fn1446': true, 'fn1447': true, 'fn1448': true, 'fn1449': true, 'fn1450': true, 'fn1451': true, 'fn1452': true, 'fn1453': true, 'fn1454': true, 'fn1455': true, 'fn1456': true, 'fn1457': true, 'fn1458': true, 'fn1459': true, 'fn1460': true, 'fn1461': true, 'fn1462': true, 'fn1463': true, 'fn1464': true, 'fn1465': true, 'fn1466': true, 'fn1467': true, 'fn1468': true, 'fn1469': true, 'fn1470': true, 'fn1471': true, 'fn1472': true, 'fn1473': true, 'fn1474': true, 'fn1475': true, 'fn1476': true, 'fn1477': true, 'fn1478': true, 'fn1479': true, 'fn1480': true, 'fn1481': true, 'fn1482': true, 'fn1483': true, 'fn1484': true, 'fn1485': true, 'fn1486': true, 'fn1487': true, 'fn1488': true, 'fn1489': true, 'fn1490': true, 'fn1491': true, 'fn1492': true, 'fn1493': true, 'fn1494': true, 'fn1495': true, 'fn1496': true, 'fn1497': false, 'fn1498': false, 'fn1499': false, 'fn1500': false, 'fn1501': false, 'fn1502': false, 'fn1503': false, 'fn1504': false, 'fn1505': false, 'fn1506': false, 'fn1507': false, 'fn1508': false, 'fn1509': false, 'fn1510': false, 'fn1511': false, 'fn1512': false, 'fn1513': false, 'fn1514': false, 'fn1515': true, 'fn1516': true, 'fn1517': true, 'fn1518': true, 'fn1519': true, 'fn1520': true, 'fn1521': true, 'fn1522': true, 'fn1523': true, 'fn1524': true, 'fn1525': true, 'fn1526': true, 'fn1527': true, 'fn1528': true, 'fn1529': true, 'fn1530': true, 'fn1531': true, 'fn1532': true, 'fn1533': true, 'fn1534': true, 'fn1535': true, 'fn1536': true, 'fn1537': true, 'fn1538': true, 'fn1539': true, 'fn1540': true, 'fn1541': true, 'fn1542': true, 'fn1543': true, 'fn1544': true, 'fn1545': true, 'fn1546': true, 'fn1547': true, 'fn1548': true, 'fn1549': true, 'fn1550': true, 'fn1551': true, 'fn1552': true, 'fn1553': true, 'fn1554': true, 'fn1555': true, 'fn1556': true, 'fn1557': true, 'fn1558': true, 'fn1559': true, 'fn1560': true, 'fn1561': true, 'fn1562': true, 'fn1563': true, 'fn1564': true, 'fn1565': true, 'fn1566': true, 'fn1567': true, 'fn1568': true, 'fn1569': true, 'fn1570': true, 'fn1571': true, 'fn1572': true, 'fn1573': true, 'fn1574': true, 'fn1575': true, 'fn1576': true, 'fn1577': true, 'fn1578': true, 'fn1579': true, 'fn1580': true, 'fn1581': true, 'fn1582': true, 'fn1583': true, 'fn1584': true, 'fn1585': true, 'fn1586': true, 'fn1587': true, 'fn1588': true, 'fn1589': true, 'fn1590': true, 'fn1591': true, 'fn1592': true, 'fn1593': true, 'fn1594': true, 'fn1595': true, 'fn1596': true, 'fn1597': false, 'fn1598': false, 'fn1599': false, 'fn1600': false, 'fn1601': false, 'fn1602': false, 'fn1603': false, 'fn1604': false, 'fn1605': false, 'fn1606': false, 'fn1607': false, 'fn1608': false, 'fn1609': false, 'fn1610': false, 'fn1611': false, 'fn1612': false, 'fn1613': false, 'fn1614': false, 'fn1615': true, 'fn1616': true, 'fn1617': true, 'fn1618': true, 'fn1619': true, 'fn1620': true, 'fn1621': true, 'fn1622': true, 'fn1623': true, 'fn1624': true, 'fn1625': true, 'fn1626': true, 'fn1627': true, 'fn1628': true, 'fn1629': true, 'fn1630': true, 'fn1631': true, 'fn1632': true, 'fn1633': true, 'fn1634': true, 'fn1635': true, 'fn1636': true, 'fn1637': true, 'fn1638': true, 'fn1639': true, 'fn1640': true, 'fn1641': true, 'fn1642': true, 'fn1643': true, 'fn1644': true, 'fn1645': true, 'fn1646': true, 'fn1647': true, 'fn1648': true, 'fn1649': true, 'fn1650': true, 'fn1651': true, 'fn1652': true, 'fn1653': true, 'fn1654': true, 'fn1655': true, 'fn1656': true, 'fn1657': true, 'fn1658': true, 'fn1659': true, 'fn1660': true, 'fn1661': true, 'fn1662': true, 'fn1663': true, 'fn1664': true, 'fn1665': true, 'fn1666': true, 'fn1667': true, 'fn1668': true, 'fn1669': true, 'fn1670': true, 'fn1671': true, 'fn1672': true, 'fn1673': true, 'fn1674': true, 'fn1675': true, 'fn1676': true, 'fn1677': true, 'fn1678': true, 'fn1679': true, 'fn1680': true, 'fn1681': true, 'fn1682': true, 'fn1683': true, 'fn1684': true, 'fn1685': true, 'fn1686': true, 'fn1687': true, 'fn1688': true, 'fn1689': true, 'fn1690': true, 'fn1691': true, 'fn1692': true, 'fn1693': true, 'fn1694': true, 'fn1695': true, 'fn1696': true, 'fn1697': false, 'fn1698': false, 'fn1699': false, 'fn1700': false, 'fn1701': false, 'fn1702': false, 'fn1703': false, 'fn1704': false, 'fn1705': false, 'fn1706': false, 'fn1707': false, 'fn1708': false, 'fn1709': false, 'fn1710': false, 'fn1711': false, 'fn1712': false, 'fn1713': false, 'fn1714': false, 'fn1715': true, 'fn1716': true, 'fn1717': true, 'fn1718': true, 'fn1719': true, 'fn1720': true, 'fn1721': true, 'fn1722': true, 'fn1723': true, 'fn1724': true, 'fn1725': true, 'fn1726': true, 'fn1727': true, 'fn1728': true, 'fn1729': true, 'fn1730': true, 'fn1731': true, 'fn1732': true, 'fn1733': true, 'fn1734': true, 'fn1735': true, 'fn1736': true, 'fn1737': true, 'fn1738': true, 'fn1739': true, 'fn1740': true, 'fn1741': true, 'fn1742': true, 'fn1743': true, 'fn1744': true, 'fn1745': true, 'fn1746': true, 'fn1747': true, 'fn1748': true, 'fn1749': true, 'fn1750': true, 'fn1751': true, 'fn1752': true, 'fn1753': true, 'fn1754': true, 'fn1755': true, 'fn1756': true, 'fn1757': true, 'fn1758': true, 'fn1759': true, 'fn1760': true, 'fn1761': true, 'fn1762': true, 'fn1763': true, 'fn1764': true, 'fn1765': true, 'fn1766': true, 'fn1767': true, 'fn1768': true, 'fn1769': true, 'fn1770': true, 'fn1771': true, 'fn1772': true, 'fn1773': true, 'fn1774': true, 'fn1775': true, 'fn1776': true, 'fn1777': true, 'fn1778': true, 'fn1779': true, 'fn1780': true, 'fn1781': true, 'fn1782': true, 'fn1783': true, 'fn1784': true, 'fn1785': true, 'fn1786': true, 'fn1787': true, 'fn1788': true, 'fn1789': true, 'fn1790': true, 'fn1791': true, 'fn1792': true, 'fn1793': true, 'fn1794': true, 'fn1795': true, 'fn1796': true, 'fn1797': false, 'fn1798': false, 'fn1799': false, 'fn1800': false, 'fn1801': false, 'fn1802': false, 'fn1803': false, 'fn1804': false, 'fn1805': false, 'fn1806': false, 'fn1807': false, 'fn1808': false, 'fn1809': false, 'fn1810': false, 'fn1811': false, 'fn1812': false, 'fn1813': false, 'fn1814': false, 'fn1815': true, 'fn1816': true, 'fn1817': true, 'fn1818': true, 'fn1819': true, 'fn1820': true, 'fn1821': true, 'fn1822': true, 'fn1823': true, 'fn1824': true, 'fn1825': true, 'fn1826': true, 'fn1827': true, 'fn1828': true, 'fn1829': true, 'fn1830': true, 'fn1831': true, 'fn1832': true, 'fn1833': true, 'fn1834': true, 'fn1835': true, 'fn1836': true, 'fn1837': true, 'fn1838': true, 'fn1839': true, 'fn1840': true, 'fn1841': true, 'fn1842': true, 'fn1843': true, 'fn1844': true, 'fn1845': true, 'fn1846': true, 'fn1847': true, 'fn1848': true, 'fn1849': true, 'fn1850': true, 'fn1851': true, 'fn1852': true, 'fn1853': true, 'fn1854': true, 'fn1855': true, 'fn1856': true, 'fn1857': true, 'fn1858': true, 'fn1859': true, 'fn1860': true, 'fn1861': true, 'fn1862': true, 'fn1863': true, 'fn1864': true, 'fn1865': true, 'fn1866': true, 'fn1867': true, 'fn1868': true, 'fn1869': true, 'fn1870': true, 'fn1871': true, 'fn1872': true, 'fn1873': true, 'fn1874': true, 'fn1875': true, 'fn1876': true, 'fn1877': true, 'fn1878': true, 'fn1879': true, 'fn1880': true, 'fn1881': true, 'fn1882': true, 'fn1883': true, 'fn1884': true, 'fn1885': true, 'fn1886': true, 'fn1887': true, 'fn1888': true, 'fn1889': true, 'fn1890': true, 'fn1891': true, 'fn1892': true, 'fn1893': true, 'fn1894': true, 'fn1895': true, 'fn1896': true, 'fn1897': false, 'fn1898': false, 'fn1899': false, 'fn1900': false, 'fn1901': false, 'fn1902': false, 'fn1903': false, 'fn1904': false, 'fn1905': false, 'fn1906': false, 'fn1907': false, 'fn1908': false, 'fn1909': false, 'fn1910': false, 'fn1911': false, 'fn1912': false, 'fn1913': false, 'fn1914': false, 'fn1915': true, 'fn1916': true, 'fn1917': true, 'fn1918': true, 'fn1919': true, 'fn1920': true, 'fn1921': true, 'fn1922': true, 'fn1923': true, 'fn1924': true, 'fn1925': true, 'fn1926': true, 'fn1927': true, 'fn1928': true, 'fn1929': true, 'fn1930': true, 'fn1931': true, 'fn1932': true, 'fn1933': true, 'fn1934': true, 'fn1935': true, 'fn1936': true, 'fn1937': true, 'fn1938': true, 'fn1939': true, 'fn1940': true, 'fn1941': true, 'fn1942': true, 'fn1943': true, 'fn1944': true, 'fn1945': true, 'fn1946': true, 'fn1947': true, 'fn1948': true, 'fn1949': true, 'fn1950': true, 'fn1951': true, 'fn1952': true, 'fn1953': true, 'fn1954': true, 'fn1955': true, 'fn1956': true, 'fn1957': true, 'fn1958': true, 'fn1959': true, 'fn1960': true, 'fn1961': true, 'fn1962': true, 'fn1963': true, 'fn1964': true, 'fn1965': true, 'fn1966': true, 'fn1967': true, 'fn1968': true, 'fn1969': true, 'fn1970': true, 'fn1971': true, 'fn1972': true, 'fn1973': true, 'fn1974': true, 'fn1975': true, 'fn1976': true, 'fn1977': true, 'fn1978': true, 'fn1979': true, 'fn1980': true, 'fn1981': true, 'fn1982': true, 'fn1983': true, 'fn1984': true, 'fn1985': true, 'fn1986': true, 'fn1987': true, 'fn1988': true, 'fn1989': true, 'fn1990': true, 'fn1991': true, 'fn1992': true, 'fn1993': true, 'fn1994': true, 'fn1995': true, 'fn1996': true, 'fn1997': false, 'fn1998': false, 'fn1999': false, 'fn2000': false, 'fn2001': false, 'fn2002': false, 'fn2003': false, 'fn2004': false, 'fn2005': false, 'fn2006': false, 'fn2007': false, 'fn2008': false, 'fn2009': false, 'fn2010': false, 'fn2011': false, 'fn2012': false},
      'answered': 5998,
      'correct': 4920,
      'daily': {dayBefore(0): 14, dayBefore(1): 38, dayBefore(2): 61, dayBefore(3): 24, dayBefore(4): 45, dayBefore(5): 31, dayBefore(6): 57},
      'practiceDaily': {dayBefore(0): 14, dayBefore(1): 38},
      'due': {'tr083': [0, dayBefore(0)], 'tr084': [0, dayBefore(1)], 'tr085': [0, dayBefore(2)], 'tr086': [0, dayBefore(0)], 'tr087': [0, dayBefore(1)], 'tr088': [0, dayBefore(2)]},
      'denemeler': [
        {'date': '${dayBefore(1)}T19:20:00.000', 'd': 58, 'y': 8, 'b': 0, 's': {'turkce': [14, 2, 0], 'matematik': [14, 2, 0], 'sosyal': [14, 2, 0], 'fen': [14, 2, 0]}, 'm': 4},
        {'date': '${dayBefore(3)}T19:20:00.000', 'd': 51, 'y': 12, 'b': 4, 's': {'turkce': [12, 3, 1], 'matematik': [12, 3, 1], 'sosyal': [12, 3, 1], 'fen': [12, 3, 1]}, 'm': 3},
        {'date': '${dayBefore(6)}T19:20:00.000', 'd': 44, 'y': 16, 'b': 7, 's': {'turkce': [11, 4, 1], 'matematik': [11, 4, 1], 'sosyal': [11, 4, 1], 'fen': [11, 4, 1]}},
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
    await shotScreen('main');
    final tabs = navTargets(t);
    // The tab loop is only meaningful on the home screen. If onboarding never
    // finished, fail here instead of photographing the same screen four times.
    if (tabs.length < 2) {
      throw StateError('home screen not reached: ${tabs.length} tabs after onboarding');
    }
    debugPrint('STEP tabs ${tabs.length}');
    final home = tabs.first;
    var tabNo = 0;
    // The first destination is home, which is the frame 'main' already holds: on
    // the device pass the home tab came back identical to main on all three
    // tries. Walking it again spends a frame on a screen the set already has,
    // and the set is eight, so the tabs start at the second destination.
    for (final p in tabs.skip(1)) {
      if (n >= 9) break;
      // Back to the home tab before every tab shot: a tap that lands in a nested
      // flow would otherwise leave the next tab shot photographing that flow.
      await t.tapAt(home);
      await pumpFor(t, 1500);
      await t.tapAt(p);
      await pumpFor(t, 2500);
      if (navTargets(t).length < 2) {
        // That tap opened a nested flow instead of switching tabs. Back out so
        // the next shot is not taken inside it. Print what is on top, because
        // a pushed page and an overlay both take the shell offstage and the
        // fix is different for each.
        final scaffolds = find.byType(Scaffold).evaluate().length;
        final barriers = find.byType(ModalBarrier).evaluate().length;
        final texts = find.byType(Text).evaluate().take(6).map((e) => (e.widget as Text).data ?? '').where((s) => s.isNotEmpty).join(' | ');
        final line = 'BACK tab${tabNo + 1}: left the shell scaffolds=$scaffolds barriers=$barriers top="$texts"';
        debugPrint(line);
        try {
          File('$dirPath/trace.txt').writeAsStringSync('$line\n', mode: FileMode.append);
        } catch (_) {}
        await t.binding.handlePopRoute();
        await pumpFor(t, 1500);
        continue;
      }
      if (await shotScreen('tab${tabNo + 1}')) tabNo++;
    }
    await t.tapAt(home);
    await pumpFor(t, 2000);
    final sc = find.byType(Scrollable);
    var extent = 0.0;
    var before = 0.0;
    if (sc.evaluate().isNotEmpty) {
      try {
        final st = t.state<ScrollableState>(sc.first);
        extent = st.position.maxScrollExtent;
        before = st.position.pixels;
      } catch (_) {
        extent = -1;
      }
    }
    debugPrint('SCROLL extent=$extent before=$before');
    if (extent == 0) {
      // The content genuinely fits on this device. That is the only honest
      // reason to have no scroll screen, and it is recorded rather than left
      // to look like a walker that stopped walking.
      debugPrint('NA scroll: no scroll extent on this device');
      File('$dirPath/manifest.txt')
          .writeAsStringSync('- scroll#0 not-applicable:no-scroll-extent\n', mode: FileMode.append);
    } else if (extent < 0) {
      throw StateError('the capture could not read the scroll position on this device, so it '
          'cannot say whether this screen scrolls');
    } else if (n < 9) {
      await t.drag(sc.first, const Offset(0, -420));
      await pumpFor(t, 1500);
      var after = before;
      try {
        after = t.state<ScrollableState>(find.byType(Scrollable).first).position.pixels;
      } catch (_) {}
      debugPrint('SCROLL extent=$extent before=$before after=$after');
      if (after == before) {
        throw StateError('the scroll drag did not move the scrollable: extent=$extent '
            'before=$before after=$after; the walker never scrolled, so this is a walker '
            'defect and not a screen this device cannot produce');
      }
      if (!await shotScreen('scroll')) {
        throw StateError('the scrollable moved from $before to $after but the frame is '
            'identical to one already taken; a pinned header or a stuck scrollable');
      }
    }

    // A question answered and the round's result page. The tab loop and the row
    // step never enter the quiz, and these are screens of their own.
    if (n < 9) {
      for (var i = 0; i < 3 && navTargets(t).length < 2; i++) {
        await t.binding.handlePopRoute();
        await pumpFor(t, 1200);
      }
      final nav = navTargets(t);
      if (nav.isNotEmpty) {
        await t.tapAt(nav.first);
        await pumpFor(t, 2000);
      }
      // The label is the app's own words, so it has to be given in every
      // language the capture runs in. Turkish only meant the English and
      // Arabic sets never reached the quiz, so a buyer saw no question and
      // no result page at all.
      // The mixed-question card sits below the fold on a phone, so the walk
      // scrolls the home screen looking for it before giving up. Looking only at
      // what happened to be on screen is what made this finder miss a button that
      // was there all along.
      Offset? start;
      for (var look = 0; look < 4 && start == null; look++) {
        // The control's own label in each language, whole: "10 karışık soru çöz",
        // "Solve 10 mixed questions", "حل 10 أسئلة مختلطة".
        start = labelTap(t, const [
          '10 kar\u0131\u015f\u0131k soru \u00e7\u00f6z',
          'solve 10 mixed questions',
          '\u062d\u0644 10 \u0623\u0633\u0626\u0644\u0629 \u0645\u062e\u062a\u0644\u0637\u0629',
        ]);
        if (start != null) break;
        final sc = find.byType(Scrollable);
        if (sc.evaluate().isEmpty) break;
        await t.drag(sc.first, const Offset(0, -400));
        await pumpFor(t, 1200);
      }
      // A finder that matches nothing used to print a NOTE and skip the screen,
      // which turned a walk that was blind in two languages into a set that was
      // quietly one short. It fails the capture now.
      if (start == null) {
        throw StateError('no mixed-question button found in this pass language: '
            'the quiz screens are missing from the set');
      }
      {
        debugPrint('STEP answer');
        await t.tapAt(start);
        await pumpFor(t, 3000);
        final bank = await QuestionBank.load();
        final opt = await optionFinder(t, bank, right: true);
        if (opt == null) {
          throw StateError('the quiz opened but showed no answer option to tap');
        } else {
          answerNote = 'tapped=${opt.tapped} correct=${opt.correct}';
          await t.ensureVisible(opt.finder);
          await pumpFor(t, 400);
          await t.tap(opt.finder);
          await pumpFor(t, 2000);
          await shotScreen('answer', note: answerNote);
          var done = false;
          final notes = <String>[];
          for (var q = 0; q < 16 && !done; q++) {
            // The first question is already answered for the answer frame. The
            // next seven are answered right and the last two deliberately wrong,
            // so the round ends 8 of 10 and the result page keeps its review
            // list: a perfect score leaves that screen nearly empty, and a bad
            // one sells nothing.
            final o = await optionFinder(t, bank, right: q <= 7);
            if (o == null) {
              notes.add('question $q: no option matched the question on screen');
            }
            if (o != null) {
              await t.ensureVisible(o.finder);
              await pumpFor(t, 300);
              await t.tap(o.finder);
              await pumpFor(t, 1400);
            }
            final next = bottomButton(t);
            if (next == null) {
              // Name the step that was missing instead of breaking silently: on 26
              // December this walk threw 'the round never reached its result page'
              // and nothing said whether the option, the button or the title was
              // the thing not found, so a 45-minute run taught nothing.
              notes.add('question $q: no bottom button on screen');
              break;
            }
            await t.tapAt(next);
            await pumpFor(t, 1300);
            done = resultsShown(t);
          }
          // WHY THIS THROW COSTS TEN MINUTES INSTEAD OF NONE.
          // The process does not exit when this throws: the step sits until its
          // timeout. Two mechanisms fit, and NEITHER IS PROVED - they are recorded
          // here as hypotheses so the next person starts where this left off:
          //   1. IntegrationTestWidgetsFlutterBinding.ensureInitialized() (line 482)
          //      keeps the engine and the driver channel alive past a test failure,
          //      and the process only exits when the runner tells it to.
          //   2. takeScreenshot (line 551) is a platform-channel round trip, so a
          //      response still in flight when this throws leaves the isolate with
          //      work to do and nothing to end it.
          // Ruled out by reading this file: no Timer, no Completer, no
          // StreamSubscription, no addPostFrameCallback.
          // Proving either needs one run with the walk forced to throw, comparing
          // this harness with one that tears the binding down. Until that run
          // happens the Capture step carries a ten-minute timeout, which is a
          // bound and not a fix.
          if (!done) {
            throw StateError(
                'the round never reached its result page after 16 questions'
                "${notes.isEmpty ? '' : '; ' + notes.join('; ')}");
          }
          debugPrint('STEP results');
          await shotScreen('results');
        }
      }
    }

    // Leave the app on its shell, then prove the frames are on disk and exit. The
    // walk ending on a pushed route leaves flutter_test waiting for the app, and on
    // some apps that wait never returns: two passes finished their walk and the job
    // still died at its limit. Every frame is written by then, so the capture ends
    // here, and only after the manifest and the files agree.
    for (var i = 0; i < 4 && navTargets(t).length < 2; i++) {
      await t.binding.handlePopRoute();
      await pumpFor(t, 800);
    }
    final rows = File('$dirPath/manifest.txt')
        .readAsLinesSync()
        .where((l) => l.trim().isNotEmpty && !l.startsWith('-'))
        .toList();
    final missing = rows
        .map((l) => l.split(' ').first)
        .where((p) => !File(p).existsSync() || File(p).lengthSync() == 0)
        .toList();
    if (missing.isNotEmpty || rows.length != n) {
      throw StateError('the capture took $n frames but ${rows.length} manifest rows '
          'name ${missing.length} missing or empty files: ${missing.join(", ")}');
    }
    debugPrint('FLUSH ok frames=$n');
    // No exit here. `exit(0)` inside the body ends the process before the test
    // reporter sees the test finish, and the runner then prints "No tests were
    // found. 0 tests passed" and fails the job even though every frame is on
    // disk. Run 48537418126 finished its body and reported one passing test six
    // seconds later, so the body is allowed to end on its own; the job's alarm
    // still bounds a walk that never returns.
  });
}
