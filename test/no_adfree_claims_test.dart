import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

/// Guard: no ad-free / remove-ads claims in user-facing text.
void main() {
  test('no ad-free claims in listings, README or UI strings', () {
    final bad = RegExp(
      r'reklamsız|reklam yok|reklamları (kaldır|gizle)|reklamsiz|remove ads|'
      r'ad-free|ad free|without ads|no ads|hide (the )?banner|sin anuncios|'
      r'quitar anuncios|بدون إعلانات|إزالة الإعلانات|بلا إعلانات|إخفاء الإعلان',
      caseSensitive: false,
    );
    final files = <File>[
      File('README.md'),
      ...Directory('fastlane').listSync(recursive: true).whereType<File>(),
      ...Directory('lib/features').listSync(recursive: true).whereType<File>(),
    ].where((f) =>
        f.path.endsWith('.txt') ||
        f.path.endsWith('.md') ||
        f.path.endsWith('.dart') ||
        f.path.endsWith('.json'));
    final hits = <String>[];
    for (final f in files) {
      if (!f.existsSync()) continue;
      final text = f.readAsStringSync();
      if (bad.hasMatch(text)) hits.add(f.path);
    }
    expect(hits, isEmpty, reason: 'ad-free claims found in: $hits');
  });
}
