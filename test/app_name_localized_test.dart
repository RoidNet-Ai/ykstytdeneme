// The app-name guard. A name a user reads must come from the locale table, not
// from a fixed constant: the defect this locks out shipped once already, with
// the Turkish name in Latin script sitting in the header, the Android
// task-switcher title and the share line whatever language was chosen.
//
// Three rules, all cheap and all hard to break by accident:
//   1. Every locale carries a non-blank app name, and it is not the Turkish one.
//   2. The fixed constant reaches no widget: it is used only where it is defined.
//   3. No file outside the string table and the config types the product name.
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

import 'package:yks_tyt_deneme/core/l10n/strings.dart';

/// Every .dart file under lib/, keyed by path from the package root.
Map<String, String> _libSources() {
  final out = <String, String>{};
  for (final e in Directory('lib').listSync(recursive: true)) {
    if (e is File && e.path.endsWith('.dart')) {
      out[e.path.replaceAll(r'\', '/')] = e.readAsStringSync();
    }
  }
  return out;
}

const _config = 'lib/core/config/app_config.dart';
const _strings = 'lib/core/l10n/strings.dart';

void main() {
  final sources = _libSources();

  test('every locale names the app, and none of them uses the Turkish name', () {
    for (final table in {'tr': kTr, 'ar': kAr, 'en': kEn}.entries) {
      final name = table.value['uygulama_adi'];
      expect(name, isNotNull, reason: '${table.key} has no app name');
      expect(name!.trim(), isNotEmpty, reason: '${table.key} app name is blank');
    }
    expect(kAr['uygulama_adi'], isNot(kTr['uygulama_adi']),
        reason: 'Arabic shows the Turkish app name');
    expect(kEn['uygulama_adi'], isNot(kTr['uygulama_adi']),
        reason: 'English shows the Turkish app name');
  });

  test('the fixed app-name constant reaches no widget', () {
    final offenders = [
      for (final e in sources.entries)
        if (e.key != _config && e.value.contains('AppConfig.appName')) e.key,
    ]..sort();
    expect(offenders, isEmpty,
        reason: 'read the name through S.t(\'uygulama_adi\') instead: '
            '${offenders.join(', ')}');
  });

  test('the product name is typed nowhere but the string table', () {
    final literal = RegExp(r"""['"][^'"\n]*YKS TYT""");
    final offenders = [
      for (final e in sources.entries)
        if (e.key != _strings && e.key != _config && literal.hasMatch(e.value))
          e.key,
    ]..sort();
    expect(offenders, isEmpty,
        reason: 'a literal product name is the defect; add a key instead: '
            '${offenders.join(', ')}');
  });

  test('the header, the task-switcher title and the share line read the key', () {
    for (final path in const [
      'lib/app.dart',
      'lib/features/home/home_page.dart',
      'lib/features/settings/settings_page.dart',
    ]) {
      expect(sources[path], isNotNull, reason: '$path is missing');
      expect(sources[path]!.contains("t('uygulama_adi')"), isTrue,
          reason: '$path does not read the localized app name');
    }
  });
}
