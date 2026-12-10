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
//  - lib/core/config/app_config.dart holds the app's own name, which is a proper
//    name and the same in every language, and the Arabic message a student sends
//    the developer from the support row. Neither is interface chrome.
//  - assets/data/questions.json is the question bank itself: stems, options and
//    explanations in Turkish, by design under the interface-only decision.
//
// A file that is not named here cannot hold a Turkish literal, and the exempt
// set is pinned: a sixth name cannot appear without someone changing this list
// on purpose.
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:roidnet_qa_guards/turkish_text.dart';

const _exempt = <String>{
  'lib/core/l10n/strings.dart',
  'lib/core/models/question.dart',
  'lib/core/config/app_config.dart',
  'assets/data/questions.json',
};

/// What counts as Turkish lives in one shared place, roidnet_qa_guards, so this
/// guard and kpssales' cannot drift apart on it.

void main() {
  test('the exempt set is exactly the pinned list', () {
    expect(_exempt, hasLength(4));
    expect(
      _exempt,
      equals(<String>{
        'lib/core/l10n/strings.dart',
        'lib/core/models/question.dart',
        'lib/core/config/app_config.dart',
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
      for (final (line, text) in turkishLiteralsIn(File(path).readAsStringSync())) {
        offenders.add('$path:$line: $text');
      }
    }
    expect(offenders, isEmpty,
        reason: 'These Turkish literals belong in the string table:\n'
            '${offenders.join('\n')}');
  });

  test('the scan can see a Turkish literal at all', () {
    // A guard that cannot fail is worse than none: prove both halves match, and
    // that an ordinary English word does not.
    expect(looksTurkish("'Çalışma planı'"), isTrue);
    expect(looksTurkish("'Kaydet'"), isTrue);
    expect(looksTurkish("'sorular'"), isTrue);
    expect(looksTurkish("'Study plan'"), isFalse);
    expect(looksTurkish("'Save the settings'"), isFalse);
    expect(looksTurkish("'test'"), isFalse);
  });
}
