import 'package:material_ui/material_ui.dart';

import '../../core/config/app_config.dart';
import '../../core/models/question.dart';
import '../../core/services/pro_service.dart';
import '../paywall/paywall_page.dart';
import '../../core/store/progress_store.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/common.dart';
import '../quiz/quiz_page.dart';

/// Full-screen topic list of one subject.
class TopicListPage extends StatelessWidget {
  const TopicListPage({super.key, required this.subject});
  final Subject subject;

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: Text(subject.label)),
        body: SafeArea(child: TopicList(subject: subject)),
      );
}

/// Topic rows with per-topic progress. Reused by the Konular tab.
class TopicList extends StatelessWidget {
  const TopicList({super.key, required this.subject});
  final Subject subject;

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context);
    final bank = AppScope.bankOf(context);
    final color = AppColors.subjectColor(context, subject);
    final all = bank.ofSubject(subject);
    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
      children: [
        Card(
          child: ListTile(
            contentPadding:
                const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
            leading: Icon(Icons.shuffle_rounded, color: color),
            title: Text('Tüm ${subject.label} soruları'),
            subtitle: Text(ProService.isPro
                ? '${all.length} soru, karışık sırayla'
                : 'Pro ile ${all.length} soru, karışık sırayla'),
            trailing: Icon(ProService.isPro
                ? Icons.chevron_right_rounded
                : Icons.lock_rounded),
            onTap: () async {
              if (!ProService.isPro &&
                  !await PaywallPage.show(context,
                      source: PaywallSource.locked)) {
                return;
              }
              if (!context.mounted) return;
              _start(context, '${subject.label}: karışık',
                  List<Question>.of(all)..shuffle());
            },
          ),
        ),
        const SectionTitle('Konular'),
        for (final topic in bank.topics(subject)) ...[
          _TopicRow(
            subject: subject,
            topic: topic,
            questions: bank.ofTopic(subject, topic),
            store: store,
            color: color,
          ),
          const SizedBox(height: 10),
        ],
      ],
    );
  }

  static void _start(BuildContext context, String title, List<Question> qs) {
    Navigator.of(context).push(MaterialPageRoute<void>(
      builder: (_) => QuizPage(title: title, questions: qs),
    ));
  }
}

class _TopicRow extends StatelessWidget {
  const _TopicRow({
    required this.subject,
    required this.topic,
    required this.questions,
    required this.store,
    required this.color,
  });

  final Subject subject;
  final String topic;
  final List<Question> questions;
  final ProgressStore store;
  final Color color;

  @override
  Widget build(BuildContext context) {
    final done = questions.where((q) => store.lastResult(q.id) == true).length;
    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(20),
        onTap: () => TopicList._start(
            context,
            topic,
            ProService.isPro
                ? questions
                : questions.take(AppConfig.freeCountForTopic(questions.length)).toList()),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      topic,
                      style: Theme.of(context)
                          .textTheme
                          .titleSmall
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      ProService.isPro
                          ? '$done / ${questions.length} doğru'
                          : '$done / ${questions.length} doğru · ilk ${AppConfig.freeCountForTopic(questions.length)} ücretsiz',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                    const SizedBox(height: 8),
                    ProgressBar(
                      value: questions.isEmpty ? 0 : done / questions.length,
                      color: color,
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              const Icon(Icons.play_circle_outline_rounded),
            ],
          ),
        ),
      ),
    );
  }
}
