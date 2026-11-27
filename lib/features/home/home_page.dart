import 'package:material_ui/material_ui.dart';

import '../../core/models/question.dart';
import '../../core/store/progress_store.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/common.dart';
import '../mistakes/mistakes_page.dart';
import '../plan/plan_page.dart';
import '../quiz/quiz_page.dart';
import '../settings/exam_date_flow.dart';
import '../topics/topic_list_page.dart';

class HomePage extends StatelessWidget {
  const HomePage({super.key, required this.onOpenTab, this.now});

  final void Function(int tab) onOpenTab;

  /// Injectable clock for stable screenshots and tests.
  final DateTime? now;

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context);
    final bank = AppScope.bankOf(context);
    final today = now ?? DateTime.now();
    final exam = store.examDate;
    final days =
        exam?.difference(DateTime(today.year, today.month, today.day)).inDays;
    final scheme = Theme.of(context).colorScheme;
    final mistakes = store.mistakeIds.length;
    return SafeArea(
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 12, 16, 24),
        children: [
          Text(
            'YKS TYT Deneme',
            style: Theme.of(context)
                .textTheme
                .headlineSmall
                ?.copyWith(fontWeight: FontWeight.w900),
          ),
          const SizedBox(height: 12),
          _Countdown(store: store, days: days),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: StatTile(
                  value: '${store.streak}',
                  label: 'gün seri',
                  icon: Icons.local_fire_department_rounded,
                  color: AppColors.amber,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: StatTile(
                  value: '${store.todayCount}',
                  label: 'bugün çözülen',
                  icon: Icons.today_rounded,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: StatTile(
                  value: store.answered == 0
                      ? '–'
                      : '%${(store.accuracy * 100).round()}',
                  label: 'doğru oranı',
                  icon: Icons.track_changes_rounded,
                  color: AppColors.success(context),
                ),
              ),
            ],
          ),
          const SectionTitle('Derse göre çalış'),
          for (final s in Subject.values) ...[
            _SubjectCard(subject: s),
            const SizedBox(height: 10),
          ],
          const SectionTitle('Hızlı başla'),
          Card(
            child: ListTile(
              contentPadding:
                  const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
              leading: CircleAvatar(
                backgroundColor: scheme.secondaryContainer,
                child: Icon(Icons.event_note_rounded, color: scheme.onSecondaryContainer),
              ),
              title: const Text('Bugünün planı'),
              subtitle: Text('${store.todayCount} / ${store.dailyGoal} soru, sınav tarihine göre otomatik'),
              trailing: const Icon(Icons.chevron_right_rounded),
              onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(
                builder: (_) => const PlanPage(),
              )),
            ),
          ),
          const SizedBox(height: 10),
          _ResumeCard(store: store, bank: bank),
          Card(
            child: ListTile(
              contentPadding:
                  const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
              leading: CircleAvatar(
                backgroundColor: scheme.primaryContainer,
                child: Icon(Icons.timer_rounded, color: scheme.onPrimaryContainer),
              ),
              title: const Text('Mini deneme'),
              subtitle: const Text('30 soru, 35 dakika, net hesabı'),
              trailing: const Icon(Icons.chevron_right_rounded),
              onTap: () => onOpenTab(2),
            ),
          ),
          const SizedBox(height: 10),
          Card(
            child: ListTile(
              contentPadding:
                  const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
              leading: CircleAvatar(
                backgroundColor: scheme.errorContainer,
                child: Icon(Icons.replay_rounded, color: scheme.onErrorContainer),
              ),
              title: const Text('Yanlışlarım'),
              subtitle: Text(
                mistakes == 0
                    ? 'Şu an yanlış sorun yok'
                    : '$mistakes soruyu tekrar çöz',
              ),
              trailing: const Icon(Icons.chevron_right_rounded),
              onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(
                builder: (_) => const MistakesPage(),
              )),
            ),
          ),
          const SizedBox(height: 10),
          _WeakTopicCard(store: store, bank: bank),
          const SizedBox(height: 10),
          _DueCard(store: store, bank: bank),

          FilledButton.icon(
            onPressed: () {
              final qs = List<Question>.of(bank.all)
                ..shuffle();
              Navigator.of(context).push(MaterialPageRoute<void>(
                builder: (_) => QuizPage(
                  title: 'Karışık sorular',
                  questions: qs.take(10).toList(),
                ),
              ));
            },
            icon: const Icon(Icons.play_arrow_rounded),
            label: const Text('10 karışık soru çöz'),
          ),
        ],
      ),
    );
  }
}

class _Countdown extends StatelessWidget {
  const _Countdown({required this.days, required this.store});
  final int? days;
  final ProgressStore store;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final d = days;
    final exam = store.examDate;
    final String head;
    final String big;
    final String sub;
    if (d == null || exam == null) {
      head = 'Sınav tarihin';
      big = 'Tarihini seç';
      sub = 'Yıl seç, ÖSYM tarihi varsa otomatik gelir';
    } else {
      head = 'YKS ${exam.year} (TYT) için';
      big = d > 0 ? '$d gün kaldı' : 'Sınav günü';
      sub = store.examDateCustom
          ? '${formatDate(exam)}, senin girdiğin tarih'
          : '${formatDate(exam)}, ÖSYM takvimi';
    }
    return InkWell(
      borderRadius: BorderRadius.circular(24),
      onTap: () => pickExamDate(context, store),
      child: Container(
        padding: const EdgeInsets.all(20),
        decoration: BoxDecoration(
          gradient: LinearGradient(
            colors: [scheme.primary, scheme.primary.withValues(alpha: 0.78)],
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
          ),
          borderRadius: BorderRadius.circular(24),
        ),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(head,
                      style: TextStyle(
                          color: scheme.onPrimary.withValues(alpha: 0.9),
                          fontWeight: FontWeight.w600)),
                  const SizedBox(height: 4),
                  Text(big,
                      style: TextStyle(
                          color: scheme.onPrimary,
                          fontSize: 30,
                          fontWeight: FontWeight.w900)),
                  const SizedBox(height: 4),
                  Text(sub,
                      style: TextStyle(
                          color: scheme.onPrimary.withValues(alpha: 0.85))),
                ],
              ),
            ),
            Icon(Icons.school_rounded,
                size: 54, color: scheme.onPrimary.withValues(alpha: 0.9)),
          ],
        ),
      ),
    );
  }
}

class _SubjectCard extends StatelessWidget {
  const _SubjectCard({required this.subject});
  final Subject subject;

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context);
    final bank = AppScope.bankOf(context);
    final qs = bank.ofSubject(subject);
    final done = qs.where((q) => store.lastResult(q.id) == true).length;
    final color = AppColors.subjectColor(context, subject);
    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(20),
        onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(
          builder: (_) => TopicListPage(subject: subject),
        )),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              CircleAvatar(
                radius: 26,
                backgroundColor: color.withValues(alpha: 0.16),
                child: Icon(
                  switch (subject) {
                    Subject.turkce => Icons.auto_stories_rounded,
                    Subject.matematik => Icons.calculate_rounded,
                    Subject.sosyal => Icons.public_rounded,
                    Subject.fen => Icons.science_rounded,
                  },
                  color: color,
                ),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      subject.label,
                      style: Theme.of(context)
                          .textTheme
                          .titleMedium
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      '$done / ${qs.length} soru doğru çözüldü',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                    const SizedBox(height: 8),
                    ProgressBar(
                      value: qs.isEmpty ? 0 : done / qs.length,
                      color: color,
                    ),
                  ],
                ),
              ),
              const Icon(Icons.chevron_right_rounded),
            ],
          ),
        ),
      ),
    );
  }
}

/// Finds the topic with the lowest share of correct last answers (at least
/// two answered) and offers a focused set of its questions.
/// Spaced review: questions whose review day (1, 3, 7, 14 days after a miss)
/// has come.
class _DueCard extends StatelessWidget {
  const _DueCard({required this.store, required this.bank});
  final ProgressStore store;
  final QuestionBank bank;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final qs = <Question>[
      for (final id in store.dueIds())
        if (bank.byId(id) != null) bank.byId(id)!,
    ];
    if (qs.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Card(
        child: ListTile(
          contentPadding:
              const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
          leading: CircleAvatar(
            backgroundColor: scheme.secondaryContainer,
            child: Icon(Icons.event_repeat_rounded,
                color: scheme.onSecondaryContainer),
          ),
          title: const Text('Bugünün tekrarı'),
          subtitle: Text('${qs.length} soru tekrar zamanı geldi'),
          trailing: const Icon(Icons.chevron_right_rounded),
          onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(
            builder: (_) => QuizPage(
              title: 'Bugünün tekrarı',
              questions: qs.take(15).toList(),
            ),
          )),
        ),
      ),
    );
  }
}

/// Continues the last unfinished quiz or deneme exactly where it stopped.
class _ResumeCard extends StatelessWidget {
  const _ResumeCard({required this.store, required this.bank});
  final ProgressStore store;
  final QuestionBank bank;

  @override
  Widget build(BuildContext context) {
    final sess = store.session;
    if (sess == null) return const SizedBox.shrink();
    final qs = <Question>[
      for (final id in (sess['ids'] as List? ?? const []))
        if (bank.byId(id as String) != null) bank.byId(id)!,
    ];
    if (qs.isEmpty || qs.length != (sess['ids'] as List).length) {
      return const SizedBox.shrink();
    }
    final idx = ((sess['index'] as int?) ?? 0) + 1;
    final scheme = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Card(
        color: scheme.primaryContainer,
        child: ListTile(
          contentPadding:
              const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
          leading: Icon(Icons.play_circle_fill_rounded,
              size: 36, color: scheme.onPrimaryContainer),
          title: Text('Kaldığın yerden devam et',
              style: TextStyle(
                  fontWeight: FontWeight.w800,
                  color: scheme.onPrimaryContainer)),
          subtitle: Text('${sess['title']}, soru $idx / ${qs.length}',
              style: TextStyle(color: scheme.onPrimaryContainer)),
          trailing: const Icon(Icons.chevron_right_rounded),
          onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(
            builder: (_) => QuizPage(
              title: sess['title'] as String,
              questions: qs,
              examMinutes: sess['exam'] as int?,
              resume: sess,
            ),
          )),
        ),
      ),
    );
  }
}

class _WeakTopicCard extends StatelessWidget {
  const _WeakTopicCard({required this.store, required this.bank});
  final ProgressStore store;
  final QuestionBank bank;

  (Subject, String, double)? _weakest() {
    (Subject, String, double)? best;
    for (final s in Subject.values) {
      for (final t in bank.topics(s)) {
        final qs = bank.ofTopic(s, t);
        final answered = qs.where((q) => store.lastResult(q.id) != null).toList();
        if (answered.length < 2) continue;
        final ok = answered.where((q) => store.lastResult(q.id) == true).length;
        final rate = ok / answered.length;
        if (rate < 1 && (best == null || rate < best.$3)) best = (s, t, rate);
      }
    }
    return best;
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final w = _weakest();
    return Card(
      child: ListTile(
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
        leading: CircleAvatar(
          backgroundColor: scheme.tertiaryContainer,
          child: Icon(Icons.trending_up_rounded, color: scheme.onTertiaryContainer),
        ),
        title: const Text('En zayıf konum'),
        subtitle: Text(w == null
            ? 'Birkaç soru çözünce zayıf konun burada çıkar'
            : '${w.$2} (%${(w.$3 * 100).round()} doğru), şimdi çalış'),
        trailing: const Icon(Icons.chevron_right_rounded),
        onTap: w == null
            ? null
            : () => Navigator.of(context).push(MaterialPageRoute<void>(
                  builder: (_) => QuizPage(
                    title: w.$2,
                    questions: (List<Question>.of(bank.ofTopic(w.$1, w.$2))
                          ..shuffle())
                        .take(10)
                        .toList(),
                  ),
                )),
      ),
    );
  }
}
