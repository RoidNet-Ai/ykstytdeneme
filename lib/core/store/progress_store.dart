import 'dart:convert';

import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../models/question.dart';

/// One finished mini deneme.
class DenemeResult {
  const DenemeResult({
    required this.date,
    required this.correct,
    required this.wrong,
    required this.blank,
  });

  factory DenemeResult.fromJson(Map<String, dynamic> j) => DenemeResult(
        date: DateTime.parse(j['date'] as String),
        correct: j['d'] as int,
        wrong: j['y'] as int,
        blank: j['b'] as int,
      );

  final DateTime date;
  final int correct;
  final int wrong;
  final int blank;

  /// TYT net: four wrong answers cancel one correct answer.
  double get net => correct - wrong / 4;

  Map<String, dynamic> toJson() => {
        'date': date.toIso8601String(),
        'd': correct,
        'y': wrong,
        'b': blank,
      };
}

/// Local progress: everything stays on the device.
class ProgressStore extends ChangeNotifier {
  ProgressStore(this._prefs, {DateTime Function()? clock})
      : _clock = clock ?? DateTime.now {
    _load();
  }

  static const _key = 'progress_v1';
  static const _themeKey = 'theme_mode';

  final SharedPreferences _prefs;
  final DateTime Function() _clock;

  /// Last result per question id (true = answered correctly).
  final Map<String, bool> _last = {};
  int _answered = 0;
  int _correct = 0;
  final Map<String, int> _daily = {};
  final List<DenemeResult> _denemeler = [];

  int get answered => _answered;
  int get correct => _correct;
  double get accuracy => _answered == 0 ? 0 : _correct / _answered;
  List<DenemeResult> get denemeler => List.unmodifiable(_denemeler);

  /// Ids of questions whose last answer was wrong.
  Set<String> get mistakeIds =>
      {for (final e in _last.entries) if (!e.value) e.key};

  /// Number of distinct questions answered correctly last time.
  int get masteredCount => _last.values.where((v) => v).length;

  bool? lastResult(String id) => _last[id];

  ThemeMode get themeMode {
    switch (_prefs.getString(_themeKey)) {
      case 'light':
        return ThemeMode.light;
      case 'dark':
        return ThemeMode.dark;
      default:
        return ThemeMode.system;
    }
  }

  Future<void> setThemeMode(ThemeMode mode) async {
    await _prefs.setString(_themeKey, mode.name);
    notifyListeners();
  }

  static String dayKey(DateTime d) =>
      '${d.year.toString().padLeft(4, '0')}-'
      '${d.month.toString().padLeft(2, '0')}-'
      '${d.day.toString().padLeft(2, '0')}';

  int get todayCount => _daily[dayKey(_clock())] ?? 0;

  /// Consecutive days with activity, ending today or yesterday.
  int get streak {
    var day = DateTime(_clock().year, _clock().month, _clock().day);
    if ((_daily[dayKey(day)] ?? 0) == 0) {
      day = day.subtract(const Duration(days: 1));
    }
    var n = 0;
    while ((_daily[dayKey(day)] ?? 0) > 0) {
      n++;
      day = DateTime(day.year, day.month, day.day - 1);
    }
    return n;
  }

  /// Last seven days, oldest first: (weekday, answered count).
  List<(int, int)> get lastSevenDays {
    final now = _clock();
    return [
      for (var i = 6; i >= 0; i--)
        () {
          final d = DateTime(now.year, now.month, now.day - i);
          return (d.weekday, _daily[dayKey(d)] ?? 0);
        }(),
    ];
  }

  Future<void> record(String id, bool isCorrect) async {
    _last[id] = isCorrect;
    _answered++;
    if (isCorrect) _correct++;
    final k = dayKey(_clock());
    _daily[k] = (_daily[k] ?? 0) + 1;
    await _save();
    notifyListeners();
  }

  Future<void> addDeneme(DenemeResult r) async {
    _denemeler.add(r);
    await _save();
    notifyListeners();
  }

  Future<void> reset() async {
    _last.clear();
    _daily.clear();
    _denemeler.clear();
    _answered = 0;
    _correct = 0;
    await _prefs.remove(_key);
    notifyListeners();
  }

  void _load() {
    final raw = _prefs.getString(_key);
    if (raw == null) return;
    try {
      final j = jsonDecode(raw) as Map<String, dynamic>;
      _last.addAll((j['last'] as Map).cast<String, bool>());
      _answered = j['answered'] as int;
      _correct = j['correct'] as int;
      _daily.addAll((j['daily'] as Map).cast<String, int>());
      _denemeler.addAll(
        (j['denemeler'] as List)
            .cast<Map<String, dynamic>>()
            .map(DenemeResult.fromJson),
      );
    } catch (_) {
      // Corrupt data: start clean instead of crashing.
      _last.clear();
      _daily.clear();
      _denemeler.clear();
      _answered = 0;
      _correct = 0;
    }
  }

  Future<void> _save() => _prefs.setString(
        _key,
        jsonEncode({
          'last': _last,
          'answered': _answered,
          'correct': _correct,
          'daily': _daily,
          'denemeler': _denemeler.map((e) => e.toJson()).toList(),
        }),
      );
}

/// Gives the widget tree access to the store and the question bank.
class AppScope extends InheritedNotifier<ProgressStore> {
  const AppScope({
    super.key,
    required ProgressStore store,
    required this.bank,
    required super.child,
  }) : super(notifier: store);

  final QuestionBank bank;

  static ProgressStore of(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<AppScope>()!.notifier!;

  static QuestionBank bankOf(BuildContext context) =>
      context.getInheritedWidgetOfExactType<AppScope>()!.bank;
}
