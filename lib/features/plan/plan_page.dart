import 'package:material_ui/material_ui.dart';

import '../../core/models/question.dart';
import '../../core/l10n/strings.dart';
import '../../core/store/progress_store.dart';
import '../../core/widgets/common.dart';
import '../mistakes/mistakes_page.dart';
import '../quiz/quiz_page.dart';

/// Automatic study planner. Local rules only, from the exam date, the
/// daily goal and the user's own results: no account, no server.
S _tx(BuildContext c) => S(AppScope.of(c).lang);

class PlanPage extends StatelessWidget {
  const PlanPage({super.key, this.now});
  final DateTime? now;

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context);
    final bank = AppScope.bankOf(context);
    final today = now ?? DateTime.now();
    final exam = store.examDate;
    final days =
        exam?.difference(DateTime(today.year, today.month, today.day)).inDays;
    final fresh = bank.all.where((q) => store.lastResult(q.id) == null).toList();
    final needed = (days ?? 0) > 0 ? (fresh.length / days!).ceil() : fresh.length;
    final goal = store.dailyGoal;
    final weak = weakestTopics(store, bank).take(2).toList();
    final mistakes = store.mistakeIds.length;
    // Rotate the new-topic subject by weekday so every subject gets a turn.
    final subject = Subject.values[today.weekday % Subject.values.length];
    final newQs = fresh.where((q) => q.subject == subject).toList();
    final scheme = Theme.of(context).colorScheme;

    Widget task(IconData icon, String title, String sub, VoidCallback? onTap) =>
        Card(
          child: ListTile(
            contentPadding:
                const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
            leading: CircleAvatar(
              backgroundColor: scheme.primaryContainer,
              child: Icon(icon, color: scheme.onPrimaryContainer),
            ),
            title: Text(title),
            subtitle: Text(sub),
            trailing: const Icon(Icons.chevron_right_rounded),
            onTap: onTap,
          ),
        );

    void open(String title, List<Question> qs) =>
        Navigator.of(context).push(MaterialPageRoute<void>(
          builder: (_) => QuizPage(title: title, questions: qs),
        ));

    return Scaffold(
      appBar: AppBar(title: Text(_tx(context).t('calisma_planin'))),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(days == null
                        ? _tx(context).t('sinav_tarihi_sec_ana')
                        : _tx(context).f('tyt_gun_var', {'d': '$days'}),
                        style: Theme.of(context)
                            .textTheme
                            .titleLarge
                            ?.copyWith(fontWeight: FontWeight.w900)),
                    const SizedBox(height: 6),
                    Text(
                      fresh.isEmpty
                          ? _tx(context).t('plan_hepsi_bitti')
                          : _tx(context).f('plan_kalan', {
                              'n': '${fresh.length}',
                              'need': '$needed',
                              'goal': '$goal',
                            }),
                    ),
                    const SizedBox(height: 12),
                    ProgressBar(
                      value: goal == 0
                          ? 0
                          : (store.todayCount / goal).clamp(0, 1).toDouble(),
                      color: scheme.primary,
                    ),
                    const SizedBox(height: 6),
                    Text(_tx(context).f('bugun_soru', {
                      'd': '${store.todayCount}',
                      'g': '$goal',
                    }),
                        style: Theme.of(context).textTheme.bodySmall),
                  ],
                ),
              ),
            ),
            SectionTitle(_tx(context).t('bugunun_gorevleri')),
            if (weak.isNotEmpty)
              for (final w in weak) ...[
                task(
                  Icons.trending_up_rounded,
                  _tx(context).f('zayif_konu', {'c': w.$2}),
                  _tx(context).f('zayif_oran', {'p': '${(w.$3 * 100).round()}'}),
                  () => open(
                      w.$2,
                      (List<Question>.of(bank.ofTopic(w.$1, w.$2))..shuffle())
                          .take(10)
                          .toList()),
                ),
                const SizedBox(height: 8),
              ]
            else ...[
              task(Icons.trending_up_rounded, _tx(context).t('zayif_konu_bulunamadi'),
                  _tx(context).t('plan_kisisellesir'), null),
              const SizedBox(height: 8),
            ],
            task(
              Icons.explore_rounded,
              _tx(context).f('yeni_konu', {'s': subject.label}),
              newQs.isEmpty
                  ? _tx(context).t('bu_dersin_hepsi_cozuldu')
                  : _tx(context)
                      .f('yeni_sorular', {'n': '${newQs.length < 10 ? newQs.length : 10}'}),
              newQs.isEmpty
                  ? null
                  : () => open(
                      _tx(context).f('yeni_sorular_baslik', {'s': subject.label}),
                      (newQs..shuffle()).take(10).toList()),
            ),
            const SizedBox(height: 8),
            task(
              Icons.replay_rounded,
              _tx(context).t('tekrar_yanlislarim'),
              mistakes == 0
                  ? _tx(context).t('yanlis_yok_kisa')
                  : _tx(context).f('yanlis_bekliyor', {'n': '$mistakes'}),
              mistakes == 0
                  ? null
                  : () => Navigator.of(context).push(MaterialPageRoute<void>(
                        builder: (_) => const MistakesPage(),
                      )),
            ),
            const SizedBox(height: 12),
            Text(
              _tx(context).t('plan_alt_not'),
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ],
        ),
      ),
    );
  }
}

/// Topics (at least two answered, not all correct), lowest rate first.
List<(Subject, String, double)> weakestTopics(
    ProgressStore store, QuestionBank bank) {
  final out = <(Subject, String, double)>[];
  for (final s in Subject.values) {
    for (final t in bank.topics(s)) {
      final answered = bank
          .ofTopic(s, t)
          .where((q) => store.lastResult(q.id) != null)
          .toList();
      if (answered.length < 2) continue;
      final ok = answered.where((q) => store.lastResult(q.id) == true).length;
      final rate = ok / answered.length;
      if (rate < 1) out.add((s, t, rate));
    }
  }
  out.sort((a, b) => a.$3.compareTo(b.$3));
  return out;
}
