import '../../core/widgets/native_ad_card.dart';
import 'dart:async';

import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../core/config/app_config.dart';
import '../../core/services/ad_service.dart';
import '../../core/services/pro_service.dart';
import '../paywall/paywall_page.dart';
import '../../core/models/question.dart';
import '../../core/l10n/strings.dart';
import '../../core/store/progress_store.dart';
import '../../core/theme/app_theme.dart';
import 'option_tile.dart';
import 'results_page.dart';

/// Practice (instant feedback) or exam (timed, feedback at the end).
class QuizPage extends StatefulWidget {
  const QuizPage({
    super.key,
    required this.title,
    required this.questions,
    this.examMinutes,
    this.resume,
  });

  final String title;
  final List<Question> questions;

  /// Non-null turns the page into a timed exam.
  final int? examMinutes;

  /// Saved state to continue from (see ProgressStore.session).
  final Map<String, dynamic>? resume;

  @override
  State<QuizPage> createState() => _QuizPageState();
}

class _QuizPageState extends State<QuizPage> {
  int _index = 0;
  int _bonus = 0;
  final Map<int, int> _chosen = {};
  bool _revealed = false;
  Timer? _timer;
  late int _secondsLeft;

  bool get _exam => widget.examMinutes != null;
  Question get _q => widget.questions[_index];

  @override
  void initState() {
    AdPracticeBonus.of().then((b) {
      if (mounted) setState(() => _bonus = b);
    });
    super.initState();
    _secondsLeft = (widget.examMinutes ?? 0) * 60;
    final r = widget.resume;
    if (r != null) {
      _index = ((r['index'] as int?) ?? 0).clamp(0, widget.questions.length - 1);
      for (final e in ((r['chosen'] as Map?) ?? const {}).entries) {
        _chosen[int.parse(e.key as String)] = e.value as int;
      }
      _secondsLeft = (r['left'] as int?) ?? _secondsLeft;
      _revealed = !_exam && _chosen.containsKey(_index);
    }
    if (_exam) {
      _timer = Timer.periodic(const Duration(seconds: 1), (_) {
        if (!mounted) return;
        setState(() => _secondsLeft--);
        if (_secondsLeft % 5 == 0) _persist();
        if (_secondsLeft <= 0) _finish(force: true);
      });
    }
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  /// Saves the exact position so the app can resume after a close or kill.
  void _persist() {
    if (!mounted || widget.questions.length < 2 && _chosen.isEmpty) return;
    AppScope.of(context).saveSession({
      'title': widget.title,
      'ids': [for (final q in widget.questions) q.id],
      'index': _index,
      'chosen': {for (final e in _chosen.entries) '${e.key}': e.value},
      'left': _secondsLeft,
      'exam': widget.examMinutes,
    });
  }

  String get _clock {
    final m = (_secondsLeft ~/ 60).toString().padLeft(2, '0');
    final s = (_secondsLeft % 60).toString().padLeft(2, '0');
    return '$m:$s';
  }

  /// The daily free-practice limit is a Pro boundary. The rewarded video now
  /// lives on the topic list, where one video means 10 more questions in that
  /// topic for the day, so a video never means two different things.
  void _offerPro() {
    PaywallPage.show(context, source: PaywallSource.limit);
  }

  /// The daily free-practice limit is a Pro boundary, and the video is the way
  /// past it without Pro: ten more answers today, the same thing the video on the topic list gives, so a video never means two different things.
  Future<void> _offerExtra(int option) async {
    final canAd = await AdPracticeBonus.videosLeft() > 0;
    if (!mounted) return;
    final choice = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(S(AppScope.of(context).lang).t('gunluk_ucretsiz_bitti')),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(S(AppScope.of(context).lang).t('gunluk_ucretsiz_metin')),
            // The ad button used to vanish here, which reads as a broken
            // screen. Say the day's bonus is used up instead.
            if (!canAd)
              Padding(
                padding: const EdgeInsets.only(top: 12),
                child: Text(S(AppScope.of(context).lang).t('soru_bitti')),
              ),
          ],
        ),
        actions: [
          TextButton(
              onPressed: () => Navigator.of(ctx).pop('later'),
              child: Text(S(AppScope.of(context).lang).t('simdi_degil'))),
          TextButton(
              onPressed: () => Navigator.of(ctx).pop('pro'),
              child: Text(S(AppScope.of(context).lang).t('proyu_gor'))),
          if (canAd)
            FilledButton(
                onPressed: () => Navigator.of(ctx).pop('ad'),
                child: Text(S(AppScope.of(context).lang).t('video_izle_10'))),
        ],
      ),
    );
    if (!mounted || choice == null || choice == 'later') return;
    if (choice == 'pro') {
      _offerPro();
      return;
    }
    var earned = false;
    AdService.showRewarded(
      onReward: () => earned = true,
      onClosed: () async {
        if (!earned) {
          if (mounted) {
            ScaffoldMessenger.of(context).showSnackBar(SnackBar(
                content: Text(S(AppScope.of(context).lang).t('soru_acilmadi'))));
          }
          return;
        }
        await AdPracticeBonus.grant(10);
        final b = await AdPracticeBonus.of();
        if (!mounted) return;
        setState(() => _bonus = b);
        _pick(option);
      },
      onFailed: () {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text(S(AppScope.of(context).lang).t('reklam_hazir_degil'))));
      },
    );
  }

  void _pick(int option) {
    if (_exam) {
      setState(() => _chosen[_index] = option);
      _persist();
      return;
    }
    if (_revealed) return;
    final store = AppScope.of(context);
    if (!ProService.isPro &&
        store.practiceToday >= AppConfig.freePracticePerDay + _bonus) {
      _offerExtra(option);
      return;
    }
    setState(() {
      _chosen[_index] = option;
      _revealed = true;
    });
    store.record(_q.id, option == _q.answer);
    _persist();
  }

  void _next() {
    if (_index < widget.questions.length - 1) {
      setState(() {
        _index++;
        _revealed = _chosen.containsKey(_index) && !_exam;
      });
      _persist();
    } else {
      _finish();
    }
  }

  Future<void> _finish({bool force = false}) async {
    final blanks = widget.questions.length - _chosen.length;
    if (_exam && !force && blanks > 0) {
      final ok = await showDialog<bool>(
        context: context,
        builder: (c) => AlertDialog(
          title: Text(S(AppScope.of(context).lang).t('denemeyi_bitir')),
          content: Text(S(AppScope.of(context).lang)
              .f('bos_soru_var', {'n': '$blanks'})),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(c, false),
              child: Text(S(AppScope.of(context).lang).t('devam_et')),
            ),
            FilledButton(
              style: FilledButton.styleFrom(minimumSize: const Size(100, 44)),
              onPressed: () => Navigator.pop(c, true),
              child: Text(S(AppScope.of(context).lang).t('bitir')),
            ),
          ],
        ),
      );
      if (ok != true || !mounted) return;
    }
    _timer?.cancel();
    final store = AppScope.of(context);
    await store.clearSession();
    if (_exam) {
      var d = 0, y = 0;
      final per = <String, List<int>>{};
      for (final q in widget.questions) {
        per.putIfAbsent(q.subject.key, () => [0, 0, 0]);
      }
      for (var i = 0; i < widget.questions.length; i++) {
        final c = _chosen[i];
        final bucket = per[widget.questions[i].subject.key]!;
        if (c == null) {
          bucket[2]++;
          continue;
        }
        final right = c == widget.questions[i].answer;
        right ? d++ : y++;
        right ? bucket[0]++ : bucket[1]++;
        await store.record(widget.questions[i].id, right, exam: true);
      }
      await store.addDeneme(DenemeResult(
        date: DateTime.now(),
        correct: d,
        wrong: y,
        blank: widget.questions.length - d - y,
        bySubject: per,
      ));
    }
    if (!mounted) return;
    Navigator.of(context).pushReplacement(MaterialPageRoute<void>(
      builder: (_) => ResultsPage(
        title: widget.title,
        questions: widget.questions,
        chosen: Map.of(_chosen),
        exam: _exam,
      ),
    ));
  }

  Future<bool> _confirmExit() async {
    if (_chosen.isEmpty) return true;
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: Text(S(AppScope.of(context).lang).t('cikmak_istiyor_musun')),
        content: Text(_exam
            ? S(AppScope.of(context).lang).t('cikis_kaydedildi_exam')
            : S(AppScope.of(context).lang).t('cikis_kaydedildi')),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(c, false),
            child: Text(S(AppScope.of(context).lang).t('kal')),
          ),
          TextButton(
            onPressed: () => Navigator.pop(c, true),
            child: Text(S(AppScope.of(context).lang).t('cik')),
          ),
        ],
      ),
    );
    return ok == true;
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final total = widget.questions.length;
    final chosen = _chosen[_index];
    final last = _index == total - 1;
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, _) async {
        if (didPop) return;
        final nav = Navigator.of(context);
        if (await _confirmExit()) nav.pop();
      },
      child: Scaffold(
        appBar: AppBar(
          title: Text(widget.title),
          actions: [
            if (_exam)
              Padding(
                padding: const EdgeInsets.only(right: 12),
                child: Chip(
                  avatar: const Icon(Icons.timer_outlined, size: 18),
                  label: Text(
                    _clock,
                    style: const TextStyle(
                      fontWeight: FontWeight.w800,
                      fontFeatures: [FontFeature.tabularFigures()],
                    ),
                  ),
                ),
              ),
          ],
          bottom: PreferredSize(
            preferredSize: const Size.fromHeight(28),
            child: Padding(
              padding: const EdgeInsets.fromLTRB(16, 0, 16, 10),
              child: Row(
                children: [
                  Text(
                    S(AppScope.of(context).lang).f('soru_sayaci', {'i': '${_index + 1}', 'n': '$total'}),
                    style: Theme.of(context).textTheme.labelLarge,
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: ProgressLine(value: (_index + 1) / total),
                  ),
                ],
              ),
            ),
          ),
        ),
        body: SafeArea(
          child: Column(
            children: [
              Expanded(
                child: ListView(
                  padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
                  children: [
                    Wrap(
                      spacing: 8,
                      children: [
                        Chip(
                          label: Text(_q.subject.label),
                          visualDensity: VisualDensity.compact,
                          side: BorderSide.none,
                          backgroundColor: scheme.secondaryContainer,
                        ),
                        Chip(
                          label: Text(_q.topic),
                          visualDensity: VisualDensity.compact,
                          side: BorderSide.none,
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    QuestionText(_q.text),
                    const SizedBox(height: 16),
                    for (var o = 0; o < _q.options.length; o++) ...[
                      OptionTile(
                        letter: Question.letters[o],
                        text: _q.options[o],
                        state: _stateOf(o, chosen),
                        onTap: () => _pick(o),
                      ),
                      const SizedBox(height: 10),
                    ],
                    const NativeAdCard(),
                    if (_revealed && !_exam) _Explanation(question: _q, chosen: chosen),
                  ],
                ),
              ),
              _BottomBar(
                exam: _exam,
                canGoBack: _index > 0,
                onBack: () => setState(() => _index--),
                primaryLabel: last
                    ? (_exam
                        ? S(AppScope.of(context).lang).t('denemeyi_bitir')
                        : S(AppScope.of(context).lang).t('sonucu_gor'))
                    : S(AppScope.of(context).lang).t('sonraki_soru'),
                primaryEnabled: _exam || _revealed,
                onPrimary: _next,
                onFinishEarly: _exam && !last ? _finish : null,
              ),
            ],
          ),
        ),
      ),
    );
  }

  OptionState _stateOf(int o, int? chosen) {
    if (_exam) {
      return chosen == o ? OptionState.selected : OptionState.normal;
    }
    if (!_revealed) return OptionState.normal;
    if (o == _q.answer) return OptionState.correct;
    if (o == chosen) return OptionState.wrong;
    return OptionState.dimmed;
  }
}

class ProgressLine extends StatelessWidget {
  const ProgressLine({super.key, required this.value});
  final double value;

  @override
  Widget build(BuildContext context) => ClipRRect(
        borderRadius: BorderRadius.circular(4),
        child: LinearProgressIndicator(value: value, minHeight: 6),
      );
}

class _Explanation extends StatelessWidget {
  const _Explanation({required this.question, required this.chosen});
  final Question question;
  final int? chosen;

  @override
  Widget build(BuildContext context) {
    final right = chosen == question.answer;
    final color = right ? AppColors.success(context) : AppColors.error(context);
    return Container(
      margin: const EdgeInsets.only(top: 6),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Theme.of(context).colorScheme.surfaceContainerHigh,
        borderRadius: BorderRadius.circular(16),
        border: Border(left: BorderSide(color: color, width: 5)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            right
                ? S(AppScope.of(context).lang).t('dogru_1')
                : S(AppScope.of(context).lang).f('yanlis_dogru_cevap',
                    {'l': Question.letters[question.answer]}),
            style: Theme.of(context)
                .textTheme
                .titleMedium
                ?.copyWith(color: color, fontWeight: FontWeight.w800),
          ),
          const SizedBox(height: 8),
          Text(
            question.explanation,
            style: Theme.of(context).textTheme.bodyLarge?.copyWith(height: 1.45),
          ),
        ],
      ),
    );
  }
}

class _BottomBar extends StatelessWidget {
  const _BottomBar({
    required this.exam,
    required this.canGoBack,
    required this.onBack,
    required this.primaryLabel,
    required this.primaryEnabled,
    required this.onPrimary,
    required this.onFinishEarly,
  });

  final bool exam;
  final bool canGoBack;
  final VoidCallback onBack;
  final String primaryLabel;
  final bool primaryEnabled;
  final VoidCallback onPrimary;
  final VoidCallback? onFinishEarly;

  @override
  Widget build(BuildContext context) {
    return Material(
      elevation: 8,
      color: Theme.of(context).colorScheme.surface,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 10, 16, 12),
        child: Row(
          children: [
            if (exam && canGoBack) ...[
              IconButton.outlined(
                tooltip: S(AppScope.of(context).lang).t('onceki_soru'),
                onPressed: onBack,
                icon: const Icon(Icons.arrow_back_rounded),
              ),
              const SizedBox(width: 10),
            ],
            Expanded(
              child: FilledButton(
                onPressed: primaryEnabled ? onPrimary : null,
                child: Text(primaryLabel),
              ),
            ),
            if (onFinishEarly != null) ...[
              const SizedBox(width: 10),
              TextButton(
                  onPressed: onFinishEarly, child: Text(S(AppScope.of(context).lang).t('bitir'))),
            ],
          ],
        ),
      ),
    );
  }
}

/// Extra practice bought with a video: ten more answers today, reset daily.
/// Only ever granted on the rewarded SDK's reward callback, never on show.
class AdPracticeBonus {
  static const _dayKey = 'yk_bonus_day';
  static const _countKey = 'yk_bonus';
  static const _videosKey = 'yk_bonus_videos';

  /// Rewarded videos one day may pay out. Without a ceiling the +10 could be
  /// repeated all day and the daily practice limit would never bind.
  static const int kAdBonusVideosPerDay = 3;

  static String _today() {
    final n = DateTime.now();
    return '${n.year}-${n.month}-${n.day}';
  }

  /// Extra answers granted today.
  static Future<int> of() async {
    final p = await SharedPreferences.getInstance();
    if (p.getString(_dayKey) != _today()) return 0;
    return p.getInt(_countKey) ?? 0;
  }

  /// Videos still worth offering today. Zero means an ad buys nothing.
  static Future<int> videosLeft() async {
    final p = await SharedPreferences.getInstance();
    final used = p.getString(_dayKey) == _today()
        ? (p.getInt(_videosKey) ?? 0)
        : 0;
    final left = kAdBonusVideosPerDay - used;
    return left > 0 ? left : 0;
  }

  /// Grants [n] extra answers for today and returns the new total, or the
  /// unchanged total when the day's video ceiling is already reached.
  static Future<int> grant(int n) async {
    final p = await SharedPreferences.getInstance();
    final fresh = p.getString(_dayKey) == _today();
    final cur = fresh ? (p.getInt(_countKey) ?? 0) : 0;
    final v = fresh ? (p.getInt(_videosKey) ?? 0) : 0;
    if (v >= kAdBonusVideosPerDay) return cur;
    final next = cur + n;
    await p.setString(_dayKey, _today());
    await p.setInt(_countKey, next);
    await p.setInt(_videosKey, v + 1);
    return next;
  }
}
