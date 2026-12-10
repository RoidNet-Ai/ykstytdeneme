import 'package:material_ui/material_ui.dart';

import '../../core/models/question.dart';
import '../../core/l10n/strings.dart';
import '../../core/l10n/num_format.dart';
import '../../core/store/progress_store.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/common.dart';
import '../../core/services/ad_service.dart';
import '../paywall/paywall_page.dart';

class ResultsPage extends StatelessWidget {
  const ResultsPage({
    super.key,
    required this.title,
    required this.questions,
    required this.chosen,
    required this.exam,
  });

  final String title;
  final List<Question> questions;
  final Map<int, int> chosen;
  final bool exam;

  @override
  Widget build(BuildContext context) {
    var d = 0, y = 0;
    final review = <int>[];
    for (var i = 0; i < questions.length; i++) {
      final c = chosen[i];
      if (c == null) {
        review.add(i);
      } else if (c == questions[i].answer) {
        d++;
      } else {
        y++;
        review.add(i);
      }
    }
    final blank = questions.length - d - y;
    final net = d - y / 4;
    final ratio = questions.isEmpty ? 0.0 : d / questions.length;
    return Scaffold(
      appBar: AppBar(title: Text(S(AppScope.of(context).lang).t('sonuc'))),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            const _ResultPaywallTrigger(),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  children: [
                    Text(title, style: Theme.of(context).textTheme.titleSmall),
                    const SizedBox(height: 8),
                    Text(
                      exam
                          ? formatDecimal(AppScope.of(context).lang.name, net)
                          : '$d / ${questions.length}',
                      style: Theme.of(context)
                          .textTheme
                          .displaySmall
                          ?.copyWith(fontWeight: FontWeight.w900),
                    ),
                    Text(exam
                        ? S(AppScope.of(context).lang).t('net')
                        : S(AppScope.of(context).lang).t('dogru_sade')),
                    const SizedBox(height: 14),
                    ProgressBar(
                      value: ratio,
                      color: AppColors.success(context),
                    ),
                    const SizedBox(height: 14),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                      children: [
                        _Count(S(AppScope.of(context).lang).t('dogru_label'), d,
                            AppColors.success(context)),
                        _Count(S(AppScope.of(context).lang).t('yanlis_label'), y,
                            AppColors.error(context)),
                        _Count(S(AppScope.of(context).lang).t('bos_label'), blank,
                            Theme.of(context).colorScheme.outline),
                      ],
                    ),
                    if (exam) ...[
                      const SizedBox(height: 12),
                      Text(
                        S(AppScope.of(context).lang).t('net_formul'),
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ],
                  ],
                ),
              ),
            ),
            if (review.isNotEmpty) ...[
              SectionTitle(S(AppScope.of(context).lang).t('yanlis_ve_bos')),
              for (final i in review)
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: _ReviewTile(
                    number: i + 1,
                    question: questions[i],
                    chosen: chosen[i],
                  ),
                ),
            ] else
              Padding(
                padding: const EdgeInsets.only(top: 24),
                child: Center(
                    child: Text(S(AppScope.of(context).lang).t('hepsi_dogru'))),
              ),
            const SizedBox(height: 12),
            FilledButton(
              onPressed: () {
                Navigator.of(context).pop();
                if (exam) AdService.showInterstitial();
              },
              child: Text(S(AppScope.of(context).lang).t('tamam')),
            ),
          ],
        ),
      ),
    );
  }
}

class _Count extends StatelessWidget {
  const _Count(this.label, this.value, this.color);
  final String label;
  final int value;
  final Color color;

  @override
  Widget build(BuildContext context) => Column(
        children: [
          Text(
            '$value',
            style: Theme.of(context)
                .textTheme
                .titleLarge
                ?.copyWith(color: color, fontWeight: FontWeight.w800),
          ),
          Text(label, style: Theme.of(context).textTheme.bodySmall),
        ],
      );
}

class _ReviewTile extends StatelessWidget {
  const _ReviewTile({
    required this.number,
    required this.question,
    required this.chosen,
  });

  final int number;
  final Question question;
  final int? chosen;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context).textTheme;
    final stem = question.text.split('\n\n').last;
    return Card(
      child: Theme(
        data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
        child: ExpansionTile(
          tilePadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 2),
          childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
          expandedCrossAxisAlignment: CrossAxisAlignment.start,
          title: Text('$number. $stem', maxLines: 2, overflow: TextOverflow.ellipsis),
          subtitle: Text(
            chosen == null
                ? S(AppScope.of(context).lang).t('bos_birakildi')
                : S(AppScope.of(context).lang).f('senin_cevabin', {'l': Question.letters[chosen!]}),
            style: theme.bodySmall,
          ),
          children: [
            Text(
              S(AppScope.of(context).lang).f('dogru_cevap_satir', {
                'l': Question.letters[question.answer],
                't': question.options[question.answer],
              }),
              style: theme.bodyLarge?.copyWith(
                fontWeight: FontWeight.w700,
                color: AppColors.success(context),
              ),
            ),
            const SizedBox(height: 8),
            Text(question.explanation, style: theme.bodyLarge?.copyWith(height: 1.45)),
          ],
        ),
      ),
    );
  }
}

/// Opens the paywall once, right after the user's first result.
class _ResultPaywallTrigger extends StatefulWidget {
  const _ResultPaywallTrigger();
  @override
  State<_ResultPaywallTrigger> createState() => _ResultPaywallTriggerState();
}

class _ResultPaywallTriggerState extends State<_ResultPaywallTrigger> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      PaywallPage.showOnce(context, 'pw_shown_result', PaywallSource.result,
          delay: const Duration(milliseconds: 1800));
    });
  }

  @override
  Widget build(BuildContext context) => const SizedBox.shrink();
}
