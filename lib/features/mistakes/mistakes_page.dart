import 'package:material_ui/material_ui.dart';

import '../../core/l10n/strings.dart';
import '../../core/store/progress_store.dart';

import '../../core/models/question.dart';
import '../../core/services/pro_service.dart';
import '../paywall/paywall_page.dart';
import '../quiz/quiz_page.dart';

class MistakesPage extends StatelessWidget {
  const MistakesPage({super.key});

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context);
    final bank = AppScope.bankOf(context);
    final ids = store.mistakeIds;
    final qs = <Question>[
      for (final id in ids)
        if (bank.byId(id) != null) bank.byId(id)!,
    ];
    return Scaffold(
      appBar: AppBar(title: Text(S(AppScope.of(context).lang).t('yanlislarim'))),
      body: SafeArea(
        child: qs.isEmpty
            ? Center(
                child: Padding(
                  padding: const EdgeInsets.all(32),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(Icons.check_circle_outline_rounded,
                          size: 64,
                          color: Theme.of(context).colorScheme.primary),
                      const SizedBox(height: 16),
                      Text(
                        S(AppScope.of(context).lang).t('yanlis_sorun_yok'),
                        style: Theme.of(context).textTheme.titleLarge,
                      ),
                      const SizedBox(height: 8),
                      Text(
                        S(AppScope.of(context).lang).t('yanlis_aciklama'),
                        textAlign: TextAlign.center,
                      ),
                    ],
                  ),
                ),
              )
            : ListView(
                padding: const EdgeInsets.all(16),
                children: [
                  Text(S(AppScope.of(context).lang).f('yanlis_bekleyen', {'n': '${qs.length}'}),
                      style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: 12),
                  FilledButton.icon(
                    onPressed: () async {
                      if (!ProService.isPro &&
                          !await PaywallPage.show(context,
                              source: PaywallSource.locked)) {
                        return;
                      }
                      if (!context.mounted) return;
                      Navigator.of(context).pushReplacement(
                        MaterialPageRoute<void>(
                          builder: (_) => QuizPage(
                            title: S(AppScope.of(context).lang).t('yanlislarim'),
                            questions: qs,
                          ),
                        ),
                      );
                    },
                    icon: Icon(ProService.isPro
                        ? Icons.replay_rounded
                        : Icons.lock_rounded),
                    label: Text(ProService.isPro
                        ? S(AppScope.of(context).lang).t('tekrar_coz')
                        : S(AppScope.of(context).lang).t('tekrar_coz_pro')),
                  ),
                  const SizedBox(height: 16),
                  for (final q in qs)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: Card(
                        child: ListTile(
                          title: Text(
                            q.text.split('\n\n').last,
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                          ),
                          subtitle: Text('${q.subject.label} · ${q.topic}'),
                        ),
                      ),
                    ),
                ],
              ),
      ),
    );
  }
}
