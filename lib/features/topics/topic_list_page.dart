import 'package:material_ui/material_ui.dart';

import 'package:shared_preferences/shared_preferences.dart';

import '../../core/l10n/strings.dart';

import '../../core/config/app_config.dart';
import '../../core/models/question.dart';
import '../../core/services/ad_service.dart';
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

/// Questions one completed rewarded video adds to a topic.
const int kAdQuestionsPerVideo = 10;

/// Per-day rewarded unlocks: each completed opt-in rewarded video opens
/// [kAdQuestionsPerVideo] more questions in one topic until local midnight,
/// capped at that topic's paid questions, so the video can never open a
/// whole topic. Same shape as the other question-bank apps.
class AdTopicUnlocks {
  static const _dayKey = 'yk_unlock_topic_day';

  static String _key(String topic) => 'yk_unlock_topic_$topic';

  static String _today() {
    final n = DateTime.now();
    return '${n.year}-${n.month}-${n.day}';
  }

  /// Questions unlocked today in [topic].
  static Future<int> of(String topic) async {
    final prefs = await SharedPreferences.getInstance();
    if (prefs.getString(_dayKey) != _today()) return 0;
    return prefs.getInt(_key(topic)) ?? 0;
  }

  /// The most questions a topic's rewarded videos may open in one day: 40% of
  /// the topic's paid questions, and never the whole topic. Videos stop paying
  /// out at whichever limit is lower.
  static int rewardedLimitFor(int cap) {
    if (cap <= 1) return 0;
    final pct = cap * 40 ~/ 100;
    final allButOne = cap - 1;
    return pct < allButOne ? pct : allButOne;
  }

  /// Videos one topic may reward in one day. Without a ceiling a user could
  /// watch their way through a small topic and never need Pro.
  static const int kAdGrantsPerTopicPerDay = 3;

  static String _videoKey(String topic) => 'yk_unlock_videos_$topic';

  /// Videos still available today for [topic]. The screen asks this before it
  /// offers an ad, so no ad ever plays for zero questions.
  static Future<int> grantsLeft(String topic) async {
    final prefs = await SharedPreferences.getInstance();
    final videos = prefs.getString(_dayKey) == _today()
        ? (prefs.getInt(_videoKey(topic)) ?? 0)
        : 0;
    final left = kAdGrantsPerTopicPerDay - videos;
    return left > 0 ? left : 0;
  }

  /// Paid questions a video can still open in a topic with [cap] paid
  /// questions of which [unlocked] are already open today. Zero means an ad
  /// buys nothing.
  static int roomFor(int cap, int unlocked) {
    final limit = rewardedLimitFor(cap);
    final room = limit - unlocked;
    return room > 0 ? room : 0;
  }

  /// Grants up to [n] unlocks for today. [cap] is the topic's paid questions;
  /// one of them always stays locked, so the topic is never fully open without
  /// Pro, and at most [kAdGrantsPerTopicPerDay] videos count in one topic in
  /// one day.
  static Future<int> grant(String topic, int n, int cap) async {
    if (cap <= 0) return 0;
    final prefs = await SharedPreferences.getInstance();
    final fresh = prefs.getString(_dayKey) == _today();
    final cur = fresh ? (prefs.getInt(_key(topic)) ?? 0) : 0;
    final videos = fresh ? (prefs.getInt(_videoKey(topic)) ?? 0) : 0;
    if (videos >= kAdGrantsPerTopicPerDay) return 0;
    final limit = rewardedLimitFor(cap);
    final room = limit - cur;
    final add = room <= 0 ? 0 : n.clamp(0, room);
    if (add > 0) {
      await prefs.setString(_dayKey, _today());
      await prefs.setInt(_key(topic), cur + add);
      await prefs.setInt(_videoKey(topic), videos + 1);
    }
    return add;
  }
}

class TopicList extends StatelessWidget {
  const TopicList({super.key, required this.subject});
  final Subject subject;

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context);
    final bank = AppScope.bankOf(context);
    final color = AppColors.subjectColor(context, subject);
    final all = bank.ofSubject(subject);
    final topics = bank.topics(subject);
    final freeTotal = topics.fold<int>(
        0,
        (sum, topic) =>
            sum +
            AppConfig.freeCountForTopic(bank.ofTopic(subject, topic).length));
    final paidTotal = all.length - freeTotal;
    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
      children: [
        if (!ProService.isPro)
          Padding(
            padding: const EdgeInsets.fromLTRB(4, 0, 4, 10),
            child: Row(
              children: [
                Icon(Icons.lock_outline, size: 16, color: color),
                const SizedBox(width: 6),
                Expanded(
                  child: Text(
                    S(AppScope.of(context).lang).f('ucretsiz_pro_soru', {'f': '$freeTotal', 'p': '$paidTotal'}),
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ),
              ],
            ),
          ),
        Card(
          child: ListTile(
            contentPadding:
                const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
            leading: Icon(Icons.shuffle_rounded, color: color),
            title: Text(S(AppScope.of(context).lang).f('tum_sorular_baslik', {'s': subject.label})),
            subtitle: Text(ProService.isPro
                ? S(AppScope.of(context).lang).f('soru_karisik', {'n': '${all.length}'})
                : S(AppScope.of(context).lang).f('pro_ile_soru_karisik', {'n': '${all.length}'})),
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
              _start(context, S(AppScope.of(context).lang).f('karisik_baslik', {'s': subject.label}),
                  List<Question>.of(all)..shuffle());
            },
          ),
        ),
        SectionTitle(
          S(AppScope.of(context).lang).t('konular'),
          pageTitle: S(AppScope.of(context).lang).t('konular'),
        ),
        for (final topic in topics) ...[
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

class _TopicRow extends StatefulWidget {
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
  State<_TopicRow> createState() => _TopicRowState();
}

class _TopicRowState extends State<_TopicRow> {
  int _unlocked = 0;
  int _videosLeft = AdTopicUnlocks.kAdGrantsPerTopicPerDay;

  int get _base => AppConfig.freeCountForTopic(widget.questions.length);

  int get _freeLimit => (_base + _unlocked).clamp(0, widget.questions.length);

  int get _locked => widget.questions.length - _freeLimit;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final u = await AdTopicUnlocks.of(widget.topic);
    final v = await AdTopicUnlocks.grantsLeft(widget.topic);
    if (mounted) {
      setState(() {
        _unlocked = u;
        _videosLeft = v;
      });
    }
  }

  /// Strictly opt-in rewarded ad: the unlock is granted only on the SDK
  /// reward callback, never on show or dismiss.
  void _watchAd() {
    // No ad is shown when the day's bonus is used up or only the last paid
    // question is left: the user would watch an ad and get nothing.
    if (_videosLeft <= 0 ||
        AdTopicUnlocks.roomFor(widget.questions.length - _base, _unlocked) <=
            0) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(
          content: Text(S(AppScope.of(context).lang).t('bonus_bitti_gece'))));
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
        final granted = await AdTopicUnlocks.grant(
            widget.topic, kAdQuestionsPerVideo, widget.questions.length - _base);
        await _load();
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text(granted > 0
                ? S(AppScope.of(context).lang).f('bonus_acildi', {'n': '$granted'})
                : S(AppScope.of(context).lang).t('konu_hepsi_acik'))));
      },
      onFailed: () {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text(S(AppScope.of(context).lang).t('reklam_hazir_degil'))));
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    final done = widget.questions
        .where((q) => widget.store.lastResult(q.id) == true)
        .length;
    final showBoundary = !ProService.isPro && _locked > 0;
    final freeSuffix =
        ProService.isPro
            ? ''
            : S(AppScope.of(context).lang).f('ilk_ucretsiz', {'n': '$_freeLimit'});
    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(20),
        onTap: () => TopicList._start(
            context,
            widget.topic,
            ProService.isPro || _locked <= 0
                ? widget.questions
                : widget.questions.take(_freeLimit).toList()),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      widget.topic,
                      style: Theme.of(context)
                          .textTheme
                          .titleSmall
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      '${S(AppScope.of(context).lang).f('cozulen_dogru', {'d': '$done', 't': '${widget.questions.length}'})}$freeSuffix',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                    const SizedBox(height: 8),
                    ProgressBar(
                      value: widget.questions.isEmpty
                          ? 0
                          : done / widget.questions.length,
                      color: widget.color,
                    ),
                    if (showBoundary) ...[
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          Icon(Icons.lock_outline_rounded,
                              size: 14,
                              color: Theme.of(context)
                                  .colorScheme
                                  .onSurfaceVariant),
                          const SizedBox(width: 4),
                          Expanded(
                            child: Text(
                              S(AppScope.of(context).lang).f('kilitli_soru', {'n': '$_locked'}),
                              style: Theme.of(context)
                                  .textTheme
                                  .bodySmall
                                  ?.copyWith(
                                      color: Theme.of(context)
                                          .colorScheme
                                          .onSurfaceVariant),
                            ),
                          ),
                          if (AdTopicUnlocks.roomFor(
                                      widget.questions.length - _base,
                                      _unlocked) >
                                  0 &&
                              _videosLeft > 0)
                            TextButton.icon(
                              onPressed: _watchAd,
                              icon: const Icon(
                                  Icons.play_circle_outline_rounded,
                                  size: 18),
                              label: Text(S(AppScope.of(context).lang)
                                  .f('soru_ekle', {
                                'n': '$kAdQuestionsPerVideo'
                              })),
                            )
                          // The button used to vanish here, which reads as a
                          // broken screen. Say the day's unlocks are used up.
                          else if (widget.questions.length - _base > 0)
                            Padding(
                              padding: const EdgeInsets.only(top: 4),
                              child: Text(
                                S(AppScope.of(context).lang).t('soru_bitti'),
                                style: Theme.of(context)
                                    .textTheme
                                    .bodySmall
                                    ?.copyWith(
                                        color: Theme.of(context)
                                            .colorScheme
                                            .onSurfaceVariant),
                              ),
                            )
                            else
                              Text(
                                S(AppScope.of(context).lang).t('bonus_bitti'),
                                style: Theme.of(context)
                                    .textTheme
                                    .bodySmall
                                    ?.copyWith(
                                        color: Theme.of(context)
                                            .colorScheme
                                            .onSurfaceVariant),
                              ),
                        ],
                      ),
                    ],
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
