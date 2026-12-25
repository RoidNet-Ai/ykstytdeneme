import 'package:intl/intl.dart';
import '../format.dart';

/// Numbers follow the reader's language: Turkish and Arabic write a decimal
/// comma, English writes a point. One place, so a score cannot be formatted
/// two ways in the same app.
String _localeOf(String lang) => lang == 'en' ? 'en' : 'tr';

/// A score or an average, with [decimals] places, always showing them:
/// 13 renders as "13,00" in tr and ar, "13.00" in en.
String formatDecimal(String lang, num value, {int decimals = 2}) =>
    NumberFormat.decimalPatternDigits(locale: _localeOf(lang), decimalDigits: decimals)
        .format(value);

/// A whole-number percentage, e.g. "84%" in every language; the digits are the
/// same, only the separator of any decimals would differ.
String formatPercent(String lang, num value) => '${formatDecimal(lang, value, decimals: 0)}%';

/// A day and month in the order the reader's language writes dates: day first
/// in Turkish and Arabic, month first in English.
String formatDayMonth(String lang, DateTime date) {
  final pattern = switch (lang) {
    'en' => 'MM/dd',
    'ar' => 'dd/MM',
    _ => 'dd.MM',
  };
  // The locale is named rather than inherited: without it the digits follow
  // Intl.defaultLocale, which nothing sets, so the day something sets it every
  // date in the app changes digits with no commit that says so.
  // 'en' explicitly: the pattern already carries the language's order, and
  // only a locale whose data is loaded can be named here - a named 'tr' throws
  // UninitializedLocaleData in a test that never calls initializeDateFormatting.
  return formatDate(date, 'en', pattern: pattern);
}
