import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

// Owner rule (2026-12-29, all apps, no exceptions): Android back on home is
// double-press to exit. First press shows the notice and stays, second press
// within 2 seconds exits, back from another tab returns home first. This
// guard fails CI if the shell PopScope or the exact AR/EN wording is removed.
void main() {
  test('home shell keeps double-press back to exit', () {
    final app = File('lib/app.dart').readAsStringSync();
    expect(app, contains('PopScope('));
    expect(app, contains('canPop: false'));
    expect(app, contains('if (_tab != 0)'));
    expect(app, contains('_goTo(0)'));
    expect(app, contains('Duration(seconds: 2)'));
    expect(app, contains('SystemNavigator.pop()'));
    expect(app, contains("t.t('cikmak_icin_geri')"));
  });

  test('exit notice wording is exact in Arabic and English', () {
    final strings = File('lib/core/l10n/strings.dart').readAsStringSync();
    expect(strings, contains('اضغط مرة ثانية للخروج'));
    expect(strings, contains('Press back again to exit'));
    expect(strings, contains('Çıkmak için tekrar geri bas'));
  });

  test('onboarding back steps back before asking to exit', () {
    final page =
        File('lib/features/onboarding/onboarding_page.dart').readAsStringSync();
    expect(page, contains('BackScope('));
    expect(page, contains('previousPage'));
    final scope = File('lib/widgets/back_scope.dart').readAsStringSync();
    expect(scope, contains('PopScope('));
    expect(scope, contains('Duration(seconds: 2)'));
  });
}
