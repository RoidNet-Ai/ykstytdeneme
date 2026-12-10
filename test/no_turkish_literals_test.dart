// Every word a user reads comes from the string table. This guard keeps it that
// way: it walks lib/ and refuses a Turkish literal in any file that is not on
// the exempt list below.
//
// The exemptions are content, not chrome, and each one says why:
//  - lib/core/l10n/strings.dart holds the Turkish source every other language
//    is written from, so it is Turkish by design.
//  - lib/core/models/question.dart names the four exam subjects (Türkçe,
//    Sosyal, Matematik, Fen). Those are the exam's own names, the questions
//    under them are Turkish, and a candidate sitting YKS reads those words on
//    the paper, so the label must not part company with the thing it labels.
//    Same ruling as the subject and topic names in the other apps.
//  - assets/data/questions.json is the question bank itself: stems, options and
//    explanations in Turkish, by design under the interface-only decision.
//
// A file that is not named here cannot hold a Turkish literal, and the exempt
// set is pinned: a sixth name cannot appear without someone changing this list
// on purpose.
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

const _exempt = <String>{
  'lib/core/l10n/strings.dart',
  'lib/core/models/question.dart',
  'assets/data/questions.json',
};

/// Letters that only Turkish uses among the languages this app ships.
final _turkish = RegExp('[çğıöşüÇĞİÖŞÜ]');

/// A quoted literal, single or double, on one line.
final _literals = [
  RegExp(r"'([^'\\]|\\.)*'"),
  RegExp('"([^"\\\\]|\\\\.)*"'),
];

void main() {
  test('the exempt set is exactly the pinned list', () {
    expect(_exempt, hasLength(3));
    expect(
      _exempt,
      equals(<String>{
        'lib/core/l10n/strings.dart',
        'lib/core/models/question.dart',
        'assets/data/questions.json',
      }),
    );
  });

  test('no Turkish literal outside the exempt files', () {
    final offenders = <String>[];
    final files = Directory('lib')
        .listSync(recursive: true)
        .whereType<File>()
        .where((f) => f.path.endsWith('.dart'))
        .map((f) => f.path)
        .where((p) => !_exempt.contains(p));
    for (final path in files) {
      final lines = File(path).readAsLinesSync();
      for (var i = 0; i < lines.length; i++) {
        final line = lines[i];
        // A comment explains the code; it is not shown to anyone.
        final code = line.trimLeft().startsWith('//') ? '' : line;
        for (final re in _literals) {
          for (final m in re.allMatches(code)) {
            final text = m.group(0)!;
            if (_turkish.hasMatch(text)) {
              offenders.add('$path:${i + 1}: $text');
            }
          }
        }
      }
    }
    expect(offenders, isEmpty,
        reason: 'These Turkish literals belong in the string table:\n'
            '${offenders.join('\n')}');
  });

  test('the scan can see a Turkish literal at all', () {
    // A guard that cannot fail is worse than none: prove the pattern matches.
    expect(_turkish.hasMatch("'Çalışma planı'"), isTrue);
    expect(_turkish.hasMatch("'Study plan'"), isFalse);
  });
}
