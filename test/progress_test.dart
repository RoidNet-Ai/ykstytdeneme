import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:yks_tyt_deneme/core/models/question.dart';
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

  test('per-subject nets and goal/reminder prefs persist', () async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    final store = ProgressStore(prefs);
    await store.addDeneme(DenemeResult(
      date: DateTime(2026, 11, 28),
      correct: 9,
      wrong: 4,
      blank: 2,
      bySubject: {'turkce': [6, 4, 0], 'fen': [3, 0, 2]},
    ));
    expect(store.subjectNets(Subject.turkce), [5.0]);
    expect(store.subjectNets(Subject.fen), [3.0]);
    expect(store.subjectNets(Subject.sosyal), isEmpty);
    await store.setDailyGoal(30);
    await store.setReminder(true, 19 * 60 + 30);
    final again = ProgressStore(prefs);
    expect(again.dailyGoal, 30);
    expect(again.reminderOn, isTrue);
    expect(again.reminderMinutes, 1170);
    expect(again.denemeler.first.bySubject['turkce'], [6, 4, 0]);
  });

  test('spaced review: miss is due after 1 day, then 3, 7, 14, then leaves', () async {
    final s = await make();
    await s.record('q', false);
    expect(s.dueIds(), isEmpty);
    now = now.add(const Duration(days: 1));
    expect(s.dueIds(), ['q']);
    await s.record('q', true);
    now = now.add(const Duration(days: 2));
    expect(s.dueIds(), isEmpty);
    now = now.add(const Duration(days: 1));
    expect(s.dueIds(), ['q']);
    await s.record('q', true);
    now = now.add(const Duration(days: 7));
    await s.record('q', true);
    now = now.add(const Duration(days: 14));
    expect(s.dueIds(), ['q']);
    await s.record('q', true);
    expect(s.dueIds(), isEmpty);
  });

  test('exam date: official default, hand-entered year, never stale', () async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    final s = ProgressStore(prefs, clock: () => now);
    expect(s.examDateCustom, isFalse);
    expect(s.examDate, DateTime(2027, 6, 19));
    await s.setExamDate(DateTime(2028, 6, 17), year: 2028);
    expect(ProgressStore(prefs, clock: () => now).examDate, DateTime(2028, 6, 17));
    await s.setExamYear(2027);
    expect(s.examDate, DateTime(2027, 6, 19));
    await s.setExamYear(2029);
    expect(s.examDate, isNull);
    await s.resetExamDate();
    now = DateTime(2027, 6, 20);
    expect(s.examDate, isNull);
  });

  test('session resume persists locally', () async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    final s = ProgressStore(prefs, clock: () => now);
    await s.saveSession({'title': 'x', 'ids': ['a', 'b'], 'index': 1, 'chosen': {'0': 2}, 'left': 900, 'exam': 35});
    final again = ProgressStore(prefs, clock: () => now);
    expect(again.session!['index'], 1);
    expect(again.session!['left'], 900);
    await again.clearSession();
    expect(again.session, isNull);
  });
}
