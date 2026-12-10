import 'package:material_ui/material_ui.dart';

import '../../core/l10n/strings.dart';
import '../../core/store/progress_store.dart';

import '../../core/models/question.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/common.dart';

List<String> _days(AppLang l) {
  const tr = ['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Paz'];
  const ar = ['الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد'];
  const en = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
  switch (l) {
    case AppLang.tr:
      return tr;
    case AppLang.ar:
      return ar;
    case AppLang.en:
      return en;
  }
}

class StatsPage extends StatelessWidget {
  const StatsPage({super.key});

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context);
    final bank = AppScope.bankOf(context);
    final week = store.lastSevenDays;
    final maxDay = week.map((e) => e.$2).fold<int>(1, (a, b) => b > a ? b : a);
    final scheme = Theme.of(context).colorScheme;
    return SafeArea(
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
        children: [
          Text(
            S(AppScope.of(context).lang).t('istatistik'),
            style: Theme.of(context)
                .textTheme
                .headlineSmall
                ?.copyWith(fontWeight: FontWeight.w900),
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: StatTile(
                  value: '${store.answered}',
                  label: S(AppScope.of(context).lang).t('cozulen_soru'),
                  icon: Icons.edit_note_rounded,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: StatTile(
                  value: store.answered == 0
                      ? '–'
                      : '%${(store.accuracy * 100).round()}',
                  label: S(AppScope.of(context).lang).t('dogru_orani_k'),
                  icon: Icons.check_circle_rounded,
                  color: AppColors.success(context),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: StatTile(
                  value: '${store.streak}',
                  label: S(AppScope.of(context).lang).t('gun_seri_k'),
                  icon: Icons.local_fire_department_rounded,
                  color: AppColors.amber,
                ),
              ),
            ],
          ),
          SectionTitle(S(AppScope.of(context).lang).t('derse_gore_net')),
          for (final sub in Subject.values) ...[
            _NetRow(subject: sub, nets: store.subjectNets(sub)),
            const SizedBox(height: 8),
          ],
          SectionTitle(S(AppScope.of(context).lang).t('son_7_gun')),
          Card(
            child: Padding(
              padding: const EdgeInsets.fromLTRB(16, 20, 16, 12),
              child: SizedBox(
                height: 140,
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    for (final (weekday, count) in week)
                      Expanded(
                        child: Column(
                          mainAxisAlignment: MainAxisAlignment.end,
                          children: [
                            Text('$count',
                                style: Theme.of(context).textTheme.labelSmall),
                            const SizedBox(height: 4),
                            Container(
                              height: 8 + 80 * (count / maxDay),
                              margin: const EdgeInsets.symmetric(horizontal: 6),
                              decoration: BoxDecoration(
                                color: count == 0
                                    ? scheme.surfaceContainerHighest
                                    : scheme.primary,
                                borderRadius: BorderRadius.circular(6),
                              ),
                            ),
                            const SizedBox(height: 6),
                            Text(_days(AppScope.of(context).lang)[weekday - 1],
                                style: Theme.of(context).textTheme.labelSmall),
                          ],
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ),
          for (final s in Subject.values) ...[
            SectionTitle(S(AppScope.of(context).lang).f('konulari', {'s': s.label})),
            for (final topic in bank.topics(s)) ...[
              _TopicStat(
                topic: topic,
                questions: bank.ofTopic(s, topic),
                store: store,
                color: AppColors.subjectColor(context, s),
              ),
              const SizedBox(height: 8),
            ],
          ],
        ],
      ),
    );
  }
}

class _TopicStat extends StatelessWidget {
  const _TopicStat({
    required this.topic,
    required this.questions,
    required this.store,
    required this.color,
  });

  final String topic;
  final List<Question> questions;
  final ProgressStore store;
  final Color color;

  @override
  Widget build(BuildContext context) {
    final seen = questions.where((q) => store.lastResult(q.id) != null).length;
    final right = questions.where((q) => store.lastResult(q.id) == true).length;
    final text = seen == 0
        ? S(AppScope.of(context).lang).t('baslamadin')
        : S(AppScope.of(context).lang)
            .f('konu_dogru_satir', {'d': '$right', 'n': '$seen', 'v': ''});
    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        child: Column(
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(topic,
                      style: Theme.of(context).textTheme.titleSmall),
                ),
                Text(text, style: Theme.of(context).textTheme.bodySmall),
              ],
            ),
            const SizedBox(height: 8),
            ProgressBar(
              value: seen == 0 ? 0 : right / questions.length,
              color: color,
            ),
          ],
        ),
      ),
    );
  }
}

class _NetRow extends StatelessWidget {
  const _NetRow({required this.subject, required this.nets});
  final Subject subject;
  final List<double> nets;

  @override
  Widget build(BuildContext context) {
    final color = AppColors.subjectColor(context, subject);
    final maxNet = switch (subject) {
      Subject.turkce || Subject.matematik => 10.0,
      _ => 5.0,
    };
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(
          children: [
            SizedBox(
              width: 96,
              child: Text(subject.label,
                  style: const TextStyle(fontWeight: FontWeight.w800)),
            ),
            Expanded(
              child: nets.isEmpty
                  ? Text(S(AppScope.of(context).lang).t('henuz_deneme_yok'),
                      style: Theme.of(context).textTheme.bodySmall)
                  : SizedBox(
                      height: 36,
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.end,
                        children: [
                          for (final n in nets)
                            Expanded(
                              child: Container(
                                height: 6 + 30 * (n.clamp(0, maxNet) / maxNet),
                                margin: const EdgeInsets.symmetric(horizontal: 3),
                                decoration: BoxDecoration(
                                  color: color,
                                  borderRadius: BorderRadius.circular(4),
                                ),
                              ),
                            ),
                        ],
                      ),
                    ),
            ),
            const SizedBox(width: 10),
            Text(
              nets.isEmpty ? '' : '${nets.last.toStringAsFixed(1)} net',
              style: const TextStyle(fontWeight: FontWeight.w700),
            ),
          ],
        ),
      ),
    );
  }
}
