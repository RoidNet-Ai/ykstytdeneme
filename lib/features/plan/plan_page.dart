import 'package:material_ui/material_ui.dart';

import '../../core/models/question.dart';
import '../../core/store/progress_store.dart';
import '../../core/widgets/common.dart';
import '../mistakes/mistakes_page.dart';
import '../quiz/quiz_page.dart';

/// Automatic study planner. Local rules only, from the exam date, the
/// daily goal and the user's own results: no account, no server.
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
      appBar: AppBar(title: const Text('Çalışma planın')),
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
                    Text(days == null ? 'Sınav tarihini ana sayfadan seç' : "TYT'ye $days gün var",
                        style: Theme.of(context)
                            .textTheme
                            .titleLarge
                            ?.copyWith(fontWeight: FontWeight.w900)),
                    const SizedBox(height: 6),
                    Text(
                      fresh.isEmpty
                          ? 'Tüm soruları en az bir kez çözdün. Şimdi yanlışlarına ve zayıf konularına dön.'
                          : 'Henüz çözmediğin ${fresh.length} soru var. Hepsini bitirmek için günde yaklaşık $needed soru yeter. Günlük hedefin: $goal.',
                    ),
                    const SizedBox(height: 12),
                    ProgressBar(
                      value: goal == 0
                          ? 0
                          : (store.todayCount / goal).clamp(0, 1).toDouble(),
                      color: scheme.primary,
                    ),
                    const SizedBox(height: 6),
                    Text('Bugün ${store.todayCount} / $goal soru',
                        style: Theme.of(context).textTheme.bodySmall),
                  ],
                ),
              ),
            ),
            const SectionTitle('Bugünün görevleri'),
            if (weak.isNotEmpty)
              for (final w in weak) ...[
                task(
                  Icons.trending_up_rounded,
                  'Zayıf konu: ${w.$2}',
                  '%${(w.$3 * 100).round()} doğru, 10 soru çöz',
                  () => open(
                      w.$2,
                      (List<Question>.of(bank.ofTopic(w.$1, w.$2))..shuffle())
                          .take(10)
                          .toList()),
                ),
                const SizedBox(height: 8),
              ]
            else ...[
              task(Icons.trending_up_rounded, 'Zayıf konu bulunamadı',
                  'Birkaç soru çözünce planın kişiselleşir', null),
              const SizedBox(height: 8),
            ],
            task(
              Icons.explore_rounded,
              'Yeni konu: ${subject.label}',
              newQs.isEmpty
                  ? 'Bu dersin tüm soruları çözüldü'
                  : '${newQs.length < 10 ? newQs.length : 10} yeni soru',
              newQs.isEmpty
                  ? null
                  : () => open('${subject.label}: yeni sorular',
                      (newQs..shuffle()).take(10).toList()),
            ),
            const SizedBox(height: 8),
            task(
              Icons.replay_rounded,
              'Tekrar: Yanlışlarım',
              mistakes == 0
                  ? 'Şu an yanlış sorun yok'
                  : '$mistakes soru seni bekliyor',
              mistakes == 0
                  ? null
                  : () => Navigator.of(context).push(MaterialPageRoute<void>(
                        builder: (_) => const MistakesPage(),
                      )),
            ),
            const SizedBox(height: 12),
            Text(
              'Plan, çözdüğün sorulardan ve sınav tarihinden cihazında hesaplanır. Hatırlatıcıyı Ayarlar bölümünden açabilirsin.',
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
