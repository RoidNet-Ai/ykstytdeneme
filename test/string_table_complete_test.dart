// The completeness guard: every locale must carry every key the source
// language has. Turkish is this app's source language; Arabic and English are
// interface languages, so they must cover the whole Turkish table.
import 'package:flutter_test/flutter_test.dart';
import 'package:roidnet_qa_guards/string_table.dart';

import 'package:yks_tyt_deneme/core/l10n/strings.dart';

void main() {
  final tables = {'tr': kTr, 'ar': kAr, 'en': kEn};

  test('every locale carries every Turkish key', () {
    final missing = missingKeysByLocale(tables, reference: 'tr');
    expect(missing, isEmpty, reason: describeGaps(missing));
  });

  test('no locale holds a blank value', () {
    final blank = blankValuesByLocale(tables);
    expect(blank, isEmpty, reason: describeGaps(blank));
  });

  test('the formatted tables cover the same keys as their plain tables', () {
    final missing = missingKeysByLocale(
      {'tr': kTrFmt, 'ar': kArFmt, 'en': kEnFmt},
      reference: 'tr',
    );
    expect(missing, isEmpty, reason: describeGaps(missing));
  });

  group('the guard itself', () {
    test('names the short locale and the key it is missing', () {
      final gaps = missingKeysByLocale({
        'en': {'a': 'A', 'b': 'B'},
        'ar': {'a': 'A'},
      });
      expect(gaps, {
        'ar': ['b'],
      });
      expect(describeGaps(gaps), contains('ar: 1 (b)'));
    });

    test('a complete set reports nothing', () {
      expect(
        missingKeysByLocale({
          'en': {'a': 'A'},
          'ar': {'a': 'A'},
        }),
        isEmpty,
      );
    });

    test('a blank value is a gap, whitespace included', () {
      expect(blankValuesByLocale({'en': {'a': 'A', 'b': ' '}}), {
        'en': ['b'],
      });
    });

    test('an unknown reference locale is an error, not a pass', () {
      expect(
        () => missingKeysByLocale({'ar': {'a': 'A'}}),
        throwsArgumentError,
      );
    });
  });
}
