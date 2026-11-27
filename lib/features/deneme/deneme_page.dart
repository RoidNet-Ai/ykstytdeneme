import 'package:material_ui/material_ui.dart';

import '../../core/models/question.dart';
import '../../core/store/progress_store.dart';
import '../../core/widgets/common.dart';
import '../../core/services/pro_service.dart';
import '../paywall/paywall_page.dart';
import '../quiz/quiz_page.dart';

/// Questions per subject in a mini deneme (half-size TYT proportions).
const Map<Subject, int> kDenemeCounts = {
  Subject.turkce: 10,
  Subject.sosyal: 5,
  Subject.matematik: 10,
  Subject.fen: 5,
};
final int kDenemeTotal = kDenemeCounts.values.fold(0, (a, b) => a + b);
const int kDenemeMinutes = 35;

class DenemePage extends StatelessWidget {
  const DenemePage({super.key});

  static List<Question> buildExam(QuestionBank bank, {int? seed}) {
    // Prefer questions not yet answered correctly, fill with the rest.
    final out = <Question>[];
    for (final s in Subject.values) {
      final pool = List<Question>.of(bank.ofSubject(s))..shuffle();
      out.addAll(pool.take(kDenemeCounts[s]!));
    }
    return out;
  }

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context);
    final bank = AppScope.bankOf(context);
    final scheme = Theme.of(context).colorScheme;
    final history = store.denemeler.reversed.take(5).toList();
    return SafeArea(
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
        children: [
          Text(
            'Mini deneme',
            style: Theme.of(context)
                .textTheme
                .headlineSmall
                ?.copyWith(fontWeight: FontWeight.w900),
          ),
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _Rule(Icons.quiz_rounded,
                      '$kDenemeTotal soru: 10 Türkçe, 5 Sosyal, 10 Matematik, 5 Fen'),
                  _Rule(Icons.timer_rounded, '$kDenemeMinutes dakika süre'),
                  _Rule(Icons.calculate_rounded,
                      'Net hesabı: 4 yanlış 1 doğruyu götürür'),
                  _Rule(Icons.visibility_off_rounded,
                      'Cevaplar sınav bitince açıklamalarıyla gösterilir'),
                  _Rule(Icons.lock_open_rounded, 'Ücretsizde günde 1 deneme, Pro ile sınırsız'),
                  const SizedBox(height: 16),
                  FilledButton.icon(
                    onPressed: () async {
                      final n = DateTime.now();
                      final today = store.denemeler.where((r) =>
                          r.date.year == n.year &&
                          r.date.month == n.month &&
                          r.date.day == n.day).length;
                      if (today >= 1 && !ProService.isPro) {
                        final go = await showDialog<bool>(
                          context: context,
                          builder: (c) => AlertDialog(
                            title: const Text('Günlük ücretsiz deneme doldu'),
                            content: const Text(
                                'Ücretsiz sürümde günde 1 mini deneme çözebilirsin. Yarın yeniden çözebilir ya da Pro ile sınırsız deneme yapabilirsin.'),
                            actions: [
                              TextButton(
                                onPressed: () => Navigator.pop(c, false),
                                child: const Text('Yarın devam ederim'),
                              ),
                              FilledButton(
                                onPressed: () => Navigator.pop(c, true),
                                child: const Text('Planları gör'),
                              ),
                            ],
                          ),
                        );
                        if (go != true || !context.mounted) return;
                        if (!await PaywallPage.show(context)) return;
                      }
                      if (!context.mounted) return;
                      Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => QuizPage(
                          title: 'Mini deneme',
                          questions: buildExam(bank),
                          examMinutes: kDenemeMinutes,
                        ),
                      ),
                    );
                    },
                    icon: const Icon(Icons.play_arrow_rounded),
                    label: const Text('Denemeyi başlat'),
                  ),
                ],
              ),
            ),
          ),
          const SectionTitle('Son denemelerin'),
          if (history.isEmpty)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Text(
                  'Henüz deneme çözmedin. İlk denemeni çöz, netlerin burada görünsün.',
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ),
            )
          else
            for (final r in history) ...[
              Card(
                child: ListTile(
                  leading: CircleAvatar(
                    backgroundColor: scheme.primaryContainer,
                    child: Text(
                      r.net.toStringAsFixed(1),
                      style: TextStyle(
                        fontWeight: FontWeight.w800,
                        fontSize: 13,
                        color: scheme.onPrimaryContainer,
                      ),
                    ),
                  ),
                  title: Text('${r.net.toStringAsFixed(2)} net'),
                  subtitle: Text(
                    '${r.correct} doğru, ${r.wrong} yanlış, ${r.blank} boş',
                  ),
                  trailing: Text(
                    '${r.date.day.toString().padLeft(2, '0')}.'
                    '${r.date.month.toString().padLeft(2, '0')}',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ),
              ),
              const SizedBox(height: 8),
            ],
        ],
      ),
    );
  }
}

class _Rule extends StatelessWidget {
  const _Rule(this.icon, this.text);
  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(bottom: 12),
        child: Row(
          children: [
            Icon(icon, size: 22, color: Theme.of(context).colorScheme.primary),
            const SizedBox(width: 12),
            Expanded(child: Text(text)),
          ],
        ),
      );
}
