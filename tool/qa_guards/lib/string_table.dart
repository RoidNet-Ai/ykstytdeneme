/// Completeness of a locale table: every locale must carry every key the
/// reference locale has, and no locale may hold a blank value. One copy,
/// imported by every app's test suite, so no app can ship a locale that
/// silently falls back to the reference language for a missing key.
///
/// This is the guard that answers "is the table finished?" with a count
/// instead of a claim. A locale that is 128 keys against 181 is a red test,
/// not a review note.
library;

/// The keys in [reference] that [locale] does not have, sorted.
List<String> missingKeys(
  Map<String, String> locale,
  Map<String, String> reference,
) =>
    [for (final k in reference.keys) if (!locale.containsKey(k)) k]..sort();

/// The keys in [locale] whose value is empty or only whitespace, sorted.
List<String> blankKeys(Map<String, String> locale) => [
      for (final e in locale.entries)
        if (e.value.trim().isEmpty) e.key,
    ]..sort();

/// Every locale's gaps against [reference]: locale code to its missing keys.
/// A locale with no gaps is left out, so an empty result means complete.
Map<String, List<String>> missingKeysByLocale(
  Map<String, Map<String, String>> tables, {
  String reference = 'en',
}) {
  final base = tables[reference];
  if (base == null) {
    throw ArgumentError('reference locale "$reference" is not in the tables');
  }
  final out = <String, List<String>>{};
  for (final e in tables.entries) {
    if (e.key == reference) continue;
    final miss = missingKeys(e.value, base);
    if (miss.isNotEmpty) out[e.key] = miss;
  }
  return out;
}

/// Every locale's blank values, keyed by locale code. Empty means no gaps.
Map<String, List<String>> blankValuesByLocale(
  Map<String, Map<String, String>> tables,
) {
  final out = <String, List<String>>{};
  for (final e in tables.entries) {
    final blank = blankKeys(e.value);
    if (blank.isNotEmpty) out[e.key] = blank;
  }
  return out;
}

/// One line per gap, ready to use as a test's `reason`: which locale is short
/// and by how many keys, with the first few names.
String describeGaps(Map<String, List<String>> gaps) {
  if (gaps.isEmpty) return 'no gaps';
  final parts = <String>[];
  for (final e in gaps.entries) {
    final head = e.value.take(8).join(', ');
    final more = e.value.length > 8 ? ' and ${e.value.length - 8} more' : '';
    parts.add('${e.key}: ${e.value.length} ($head$more)');
  }
  return parts.join('; ');
}
