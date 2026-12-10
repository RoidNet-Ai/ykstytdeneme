# qa-guards

The checks every RoidNet app's test suite runs, in one place so two apps cannot
drift apart.

`lib/turkish_text.dart` holds what counts as Turkish text: the letters only
Turkish uses, and the Turkish chrome words spelled without any of them.

Apps import it from their own test suite:

```yaml
dev_dependencies:
  roidnet_qa_guards:
    path: tool/qa_guards          # the app that hosts this copy
    # or, from another repo:
    # git:
    #   url: https://github.com/RoidNet-Ai/ykstytdeneme.git
    #   ref: main
    #   path: tool/qa_guards
```

`lib/string_table.dart` holds the completeness guard: `missingKeysByLocale`
reports every locale that is short of the reference locale's keys, and
`blankValuesByLocale` reports empty values. An app's test suite asserts both are
empty:

```dart
import 'package:roidnet_qa_guards/string_table.dart';

test('every locale carries every key', () {
  final tables = {'en': kEn, 'ar': kAr, 'tr': kTr};
  final missing = missingKeysByLocale(tables);
  expect(missing, isEmpty, reason: describeGaps(missing));
  final blank = blankValuesByLocale(tables);
  expect(blank, isEmpty, reason: describeGaps(blank));
});
```

Pass `reference:` when the app's source language is not `en` (an app written in
Turkish first uses `reference: 'tr'`).
