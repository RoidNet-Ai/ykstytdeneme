import 'package:material_ui/material_ui.dart';

import '../../core/l10n/strings.dart';
import '../../core/l10n/num_format.dart';
import '../../core/store/progress_store.dart';

import '../../core/models/question.dart';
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
            S(AppScope.of(context).lang).t('mizik_deneme'),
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
                      S(AppScope.of(context).lang).f('deneme_kapsam', {'n': '$kDenemeTotal'})),
                  _Rule(Icons.timer_rounded,
                      S(AppScope.of(context).lang).f('deneme_sure', {'m': '$kDenemeMinutes'})),
                  _Rule(Icons.calculate_rounded, S(AppScope.of(context).lang).t('deneme_net_kural')),
                  _Rule(Icons.visibility_off_rounded,
                      S(AppScope.of(context).lang).t('deneme_aciklama_kural')),
                  _Rule(Icons.lock_open_rounded, S(AppScope.of(context).lang).t('deneme_ucretsiz_kural')),
                  const SizedBox(height: 16),
                  FilledButton.icon(
                    onPressed: () async {
                      final n = DateTime.now();
                      final today = store.denemeler.where((r) =>
                          r.date.year == n.year &&
                          r.date.month == n.month &&
                          r.date.day == n.day).length;
                      if (today >= 1 && !ProService.isPro) {
                        if (!await PaywallPage.show(context,
                            source: PaywallSource.limit)) {
                          return;
                        }
                      }
                      if (!context.mounted) return;
                      Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => QuizPage(
                          title: S(AppScope.of(context).lang).t('mizik_deneme'),
                          questions: buildExam(bank),
                          examMinutes: kDenemeMinutes,
                        ),
                      ),
                    );
                    },
                    icon: const Icon(Icons.play_arrow_rounded),
                    label: Text(S(AppScope.of(context).lang).t('denemeyi_baslat')),
                  ),
                ],
              ),
            ),
          ),
          SectionTitle(S(AppScope.of(context).lang).t('son_denemelerin')),
          if (history.isEmpty)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Text(
                  S(AppScope.of(context).lang).t('henuz_deneme_cozmedin'),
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
                      formatDecimal(AppScope.of(context).lang.name, r.net, decimals: 1),
                      style: TextStyle(
                        fontWeight: FontWeight.w800,
                        fontSize: 13,
                        color: scheme.onPrimaryContainer,
                      ),
                    ),
                  ),
                  title: Text('${formatDecimal(AppScope.of(context).lang.name, r.net)} net'),
                  subtitle: Text(
                    S(AppScope.of(context).lang).f('deneme_satir', {'c': '${r.correct}', 'w': '${r.wrong}', 'b': '${r.blank}'}),
                  ),
                  trailing: Text(
                    formatDayMonth(AppScope.of(context).lang.name, r.date),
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
