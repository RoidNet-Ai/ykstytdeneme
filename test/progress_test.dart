import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:yks_tyt_deneme/core/store/progress_store.dart';

void main() {
  late DateTime now;
  Future<ProgressStore> make() async {
    SharedPreferences.setMockInitialValues({});
    return ProgressStore(await SharedPreferences.getInstance(), clock: () => now);
  }

  setUp(() => now = DateTime(2026, 11, 28, 10));

  test('records answers, accuracy and mistakes', () async {
    final s = await make();
    await s.record('a', true);
    await s.record('b', false);
    expect(s.answered, 2);
    expect(s.accuracy, 0.5);
    expect(s.mistakeIds, {'b'});
    await s.record('b', true);
    expect(s.mistakeIds, isEmpty);
    expect(s.masteredCount, 2);
  });

  test('streak counts consecutive days', () async {
    final s = await make();
    await s.record('a', true);
    now = DateTime(2026, 11, 29, 9);
    await s.record('a', true);
    expect(s.streak, 2);
    now = DateTime(2026, 12, 1, 9);
    expect(s.streak, 0);
  });

  test('deneme net: four wrong cancel one correct', () {
    final r = DenemeResult(
      date: DateTime(2026, 11, 28),
      correct: 12,
      wrong: 4,
      blank: 4,
    );
    expect(r.net, 11);
  });

  test('state survives a restart and reset clears it', () async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    final a = ProgressStore(prefs, clock: () => now);
    await a.record('x', false);
    final b = ProgressStore(prefs, clock: () => now);
    expect(b.mistakeIds, {'x'});
    await b.reset();
    expect(ProgressStore(prefs, clock: () => now).answered, 0);
  });
}
