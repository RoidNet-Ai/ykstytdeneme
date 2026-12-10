import 'dart:convert';

import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../config/app_config.dart';
import '../l10n/strings.dart';
import '../models/question.dart';

/// One finished mini deneme.
class DenemeResult {
  const DenemeResult({
    required this.date,
    required this.correct,
    required this.wrong,
    required this.blank,
    this.bySubject = const {},
  });

  factory DenemeResult.fromJson(Map<String, dynamic> j) => DenemeResult(
        date: DateTime.parse(j['date'] as String),
        correct: j['d'] as int,
        wrong: j['y'] as int,
        blank: j['b'] as int,
        bySubject: {
          for (final e in ((j['s'] as Map?) ?? const {}).entries)
            e.key as String: List<int>.from(e.value as List),
        },
      );

  final DateTime date;
  final int correct;
  final int wrong;
  final int blank;

  /// Per subject key: [correct, wrong, blank].
  final Map<String, List<int>> bySubject;

  /// TYT net: four wrong answers cancel one correct answer.
  double get net => correct - wrong / 4;

  Map<String, dynamic> toJson() => {
        'date': date.toIso8601String(),
        'd': correct,
        'y': wrong,
        'b': blank,
        's': bySubject,
      };
}

/// Local progress: everything stays on the device.
class ProgressStore extends ChangeNotifier {
  ProgressStore(this._prefs, {DateTime Function()? clock})
      : _clock = clock ?? DateTime.now {
    _load();
  }

  static const _key = 'progress_v1';
  static const _onboardedKey = 'onboarded';

  /// First-launch intro pages and the paywall step are done.
  static const _langKey = 'app_lang';

  /// The language the interface is drawn in. Turkish until the student picks
  /// another one, and Turkish again if the stored value is not a language this
  /// build knows, so a downgrade can never leave the app with no text.
  AppLang get lang {
    final stored = _prefs.getString(_langKey);
    for (final l in AppLang.values) {
      if (l.name == stored) return l;
    }
    return AppLang.tr;
  }

  Future<void> setLang(AppLang l) async {
    await _prefs.setString(_langKey, l.name);
    notifyListeners();
  }

  bool get onboarded => _prefs.getBool(_onboardedKey) ?? false;

  Future<void> completeOnboarding() async {
    await _prefs.setBool(_onboardedKey, true);
    notifyListeners();
  }
  static const _themeKey = 'theme_mode';
  static const _goalKey = 'daily_goal';
  static const _remOnKey = 'reminder_on';
  static const _remMinKey = 'reminder_min';

  static const _examKey = 'exam_date';
  static const _examYearKey = 'exam_year';

  /// Exam year the student picked, or null (then the next official year).
  int? get examYear => _prefs.getInt(_examYearKey);

  bool get examDateCustom => _prefs.containsKey(_examKey);

  /// The date the countdown uses, or null when there is no valid upcoming
  /// date: a stale date is never shown as current. Order: a hand-entered
  /// date, else the official ÖSYM date of the chosen (or next) year.
  DateTime? get examDate {
    final today = DateTime(_clock().year, _clock().month, _clock().day);
    final raw = _prefs.getString(_examKey);
    final custom = raw == null ? null : DateTime.tryParse(raw);
    DateTime? d = custom;
    if (d == null) {
      final y = examYear;
      if (y != null) {
        d = AppConfig.officialTytDates[y];
      } else {
        final years = AppConfig.officialTytDates.keys.toList()..sort();
        for (final k in years) {
          if (!AppConfig.officialTytDates[k]!.isBefore(today)) {
            d = AppConfig.officialTytDates[k];
            break;
          }
        }
      }
    }
    return (d == null || d.isBefore(today)) ? null : d;
  }

  Future<void> setExamYear(int year) async {
    await _prefs.setInt(_examYearKey, year);
    await _prefs.remove(_examKey);
    notifyListeners();
  }

  /// Hand-entered date (for a year ÖSYM has not announced yet).
  Future<void> setExamDate(DateTime d, {int? year}) async {
    await _prefs.setString(_examKey, dayKey(d));
    await _prefs.setInt(_examYearKey, year ?? d.year);
    notifyListeners();
  }

  Future<void> resetExamDate() async {
    await _prefs.remove(_examKey);
    await _prefs.remove(_examYearKey);
    notifyListeners();
  }

  int get dailyGoal => _prefs.getInt(_goalKey) ?? 20;
  Future<void> setDailyGoal(int v) async {
    await _prefs.setInt(_goalKey, v);
    notifyListeners();
  }

  bool get reminderOn => _prefs.getBool(_remOnKey) ?? false;
  int get reminderMinutes => _prefs.getInt(_remMinKey) ?? 20 * 60;
  Future<void> setReminder(bool on, [int? minutes]) async {
    await _prefs.setBool(_remOnKey, on);
    if (minutes != null) await _prefs.setInt(_remMinKey, minutes);
    notifyListeners();
  }

  /// Net per subject over the last [n] denemeler (oldest first). Only
  /// denemeler that stored a per-subject split are included.
  List<double> subjectNets(Subject s, {int n = 6}) {
    final out = <double>[];
    for (final r in _denemeler) {
      final v = r.bySubject[s.key];
      if (v != null) out.add(v[0] - v[1] / 4);
    }
    return out.length > n ? out.sublist(out.length - n) : out;
  }

  final SharedPreferences _prefs;
  final DateTime Function() _clock;

  /// Last result per question id (true = answered correctly).
  final Map<String, bool> _last = {};
  int _answered = 0;
  int _correct = 0;
  final Map<String, int> _daily = {};
  final Map<String, int> _practiceDaily = {};

  /// Spaced review: question id -> [step, dueDayKey]. Wrong answers enter at
  /// step 0 (due tomorrow); each later correct answer moves it to the next
  /// interval (1, 3, 7, 14 days) and the entry leaves after the last one.
  final Map<String, List<Object>> _due = {};
  static const _intervals = [1, 3, 7, 14];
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

  /// Practice answers today (deneme answers are not counted).
  int get practiceToday => _practiceDaily[dayKey(_clock())] ?? 0;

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

  Future<void> record(String id, bool isCorrect, {bool exam = false}) async {
    _last[id] = isCorrect;
    _answered++;
    if (isCorrect) _correct++;
    final k = dayKey(_clock());
    _daily[k] = (_daily[k] ?? 0) + 1;
    if (!exam) _practiceDaily[k] = (_practiceDaily[k] ?? 0) + 1;
    _updateDue(id, isCorrect);
    await _save();
    notifyListeners();
  }

  void _updateDue(String id, bool right) {
    final today = _clock();
    if (!right) {
      _due[id] = [0, dayKey(today.add(const Duration(days: 1)))];
      return;
    }
    final cur = _due[id];
    if (cur == null) return;
    final next = (cur[0] as int) + 1;
    if (next >= _intervals.length) {
      _due.remove(id);
    } else {
      _due[id] = [next, dayKey(today.add(Duration(days: _intervals[next])))];
    }
  }

  /// Question ids whose spaced-review date has arrived (oldest first).
  List<String> dueIds() {
    final today = dayKey(_clock());
    final out = _due.entries.where((e) => (e.value[1] as String).compareTo(today) <= 0).toList()
      ..sort((a, b) => (a.value[1] as String).compareTo(b.value[1] as String));
    return [for (final e in out) e.key];
  }

  // ── Resume: the exact quiz state, so a closed or killed app continues
  // where the user left off.
  static const _sessionKey = 'session_v1';

  Map<String, dynamic>? get session {
    final raw = _prefs.getString(_sessionKey);
    if (raw == null) return null;
    try {
      return jsonDecode(raw) as Map<String, dynamic>;
    } catch (_) {
      return null;
    }
  }

  Future<void> saveSession(Map<String, dynamic> s) async {
    await _prefs.setString(_sessionKey, jsonEncode(s));
    notifyListeners();
  }

  Future<void> clearSession() async {
    if (!_prefs.containsKey(_sessionKey)) return;
    await _prefs.remove(_sessionKey);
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
    _practiceDaily.clear();
    _denemeler.clear();
    _due.clear();
    _answered = 0;
    _correct = 0;
    await _prefs.remove(_key);
    await _prefs.remove(_sessionKey);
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
      _practiceDaily.addAll(
          ((j['practiceDaily'] as Map?) ?? const {}).cast<String, int>());
      for (final e in ((j['due'] as Map?) ?? const {}).entries) {
        final v = e.value as List;
        _due[e.key as String] = [v[0] as int, v[1] as String];
      }
      _denemeler.addAll(
        (j['denemeler'] as List)
            .cast<Map<String, dynamic>>()
            .map(DenemeResult.fromJson),
      );
    } catch (_) {
      // Corrupt data: start clean instead of crashing.
      _last.clear();
      _daily.clear();
      _practiceDaily.clear();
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
          'practiceDaily': _practiceDaily,
          'due': _due,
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
