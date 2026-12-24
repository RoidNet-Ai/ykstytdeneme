// Latin digits only, in every language.
//
// The Arabic table carried Arabic-Indic digits in four strings (the numeral ten),
// so one Arabic frame printed its day count and question total in Latin beside a
// ten in Arabic-Indic - the same screen, two numbering systems. In an exam app a
// number is the thing a learner compares, so it reads as carelessness.
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

void main() {
  test('no language table uses Arabic-Indic or Persian digits', () {
    final source = File('lib/core/l10n/strings.dart').readAsStringSync();
    const nonLatin = {
      '\u0660': 'U+0660', '\u0661': 'U+0661', '\u0662': 'U+0662',
      '\u0663': 'U+0663', '\u0664': 'U+0664', '\u0665': 'U+0665',
      '\u0666': 'U+0666', '\u0667': 'U+0667', '\u0668': 'U+0668',
      '\u0669': 'U+0669',
      '\u06F0': 'U+06F0', '\u06F1': 'U+06F1', '\u06F2': 'U+06F2',
      '\u06F3': 'U+06F3', '\u06F4': 'U+06F4', '\u06F5': 'U+06F5',
      '\u06F6': 'U+06F6', '\u06F7': 'U+06F7', '\u06F8': 'U+06F8',
      '\u06F9': 'U+06F9',
    };
    final found = <String>[];
    for (final e in nonLatin.entries) {
      if (source.contains(e.key)) found.add('${e.value} (${e.key})');
    }
    expect(found, isEmpty,
        reason: 'these digits are in the string tables: ${found.join(", ")}. '
            'Every number the app prints is Latin, in every language.');
  });
}
