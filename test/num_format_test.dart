import 'package:flutter_test/flutter_test.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'package:yks_tyt_deneme/core/l10n/num_format.dart';

void main() {
  // A DateFormat built with a named locale needs that locale's data. The app
  // gets it from MaterialApp's localizations; a bare test has to ask for it.
  setUpAll(() async => initializeDateFormatting('en'));

  test('a trailing zero survives, with the language separator', () {
    expect(formatDecimal('tr', 13), '13,00');
    expect(formatDecimal('ar', 13), '13,00');
    expect(formatDecimal('en', 13), '13.00');
  });

  test('a fractional score uses the language separator', () {
    expect(formatDecimal('tr', 0.75), '0,75');
    expect(formatDecimal('ar', 0.75), '0,75');
    expect(formatDecimal('en', 0.75), '0.75');
    expect(formatDecimal('tr', 12.5, decimals: 1), '12,5');
  });

  test('a percentage keeps whole digits and the language separator', () {
    expect(formatPercent('tr', 84), '84%');
    expect(formatPercent('ar', 84), '84%');
    expect(formatPercent('en', 84), '84%');
    expect(formatPercent('tr', 12.5.roundToDouble()), '13%');
  });

  test('the date order follows the language', () {
    final d = DateTime(2026, 3, 7);
    expect(formatDayMonth('tr', d), '07.03');
    expect(formatDayMonth('ar', d), '07/03');
    expect(formatDayMonth('en', d), '03/07');
  });
}
