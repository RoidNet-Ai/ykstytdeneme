import 'package:in_app_review/in_app_review.dart';
import 'package:material_ui/material_ui.dart';
import 'package:package_info_plus/package_info_plus.dart';
import 'package:share_plus/share_plus.dart';
import 'package:url_launcher/url_launcher.dart';

import 'exam_date_flow.dart';
import '../../core/config/app_config.dart';
import '../../core/store/progress_store.dart';
import '../../core/widgets/common.dart';
import '../../core/services/ad_service.dart';
import '../../core/services/pro_service.dart';
import '../paywall/paywall_page.dart';
import '../../core/services/reminder_service.dart';

class SettingsPage extends StatelessWidget {
  const SettingsPage({super.key});

  Future<void> _open(String url) =>
      launchUrl(Uri.parse(url), mode: LaunchMode.externalApplication);

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context);
    return SafeArea(
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
        children: [
          Text(
            'Ayarlar',
            style: Theme.of(context)
                .textTheme
                .headlineSmall
                ?.copyWith(fontWeight: FontWeight.w900),
          ),
          ValueListenableBuilder<bool>(
            valueListenable: ProService.proNotifier,
            builder: (context, pro, _) => Card(
              child: ListTile(
                leading: const Icon(Icons.workspace_premium_rounded),
                title: Text(pro ? 'Pro aktif' : 'Pro\'ya geç'),
                subtitle: Text(pro
                    ? 'Sınırsız deneme ve Pro özellikleri; geliştirmeye destek olur'
                    : 'Sınırsız deneme ve Pro özellikleri; geliştirmeye destek olur'),
                trailing: const Icon(Icons.chevron_right_rounded),
                onTap: () => PaywallPage.show(context),
              ),
            ),
          ),
          FutureBuilder<bool>(
            future: AdService.isConsentPrivacySettingsRequired,
            builder: (context, snap) => snap.data == true
                ? Card(
                    child: ListTile(
                      leading: const Icon(Icons.privacy_tip_outlined),
                      title: const Text('Reklam gizlilik seçenekleri'),
                      onTap: () => AdService.showConsentRevocationForm(context),
                    ),
                  )
                : const SizedBox.shrink(),
          ),
          const SectionTitle('Çalışma planı'),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Günlük soru hedefi'),
                  const SizedBox(height: 8),
                  SegmentedButton<int>(
                    showSelectedIcon: false,
                    segments: const [
                      ButtonSegment(value: 10, label: Text('10')),
                      ButtonSegment(value: 20, label: Text('20')),
                      ButtonSegment(value: 30, label: Text('30')),
                      ButtonSegment(value: 50, label: Text('50')),
                    ],
                    selected: {store.dailyGoal},
                    onSelectionChanged: (v) async {
                      await store.setDailyGoal(v.first);
                      if (store.reminderOn) {
                        await ReminderService.instance
                            .scheduleDaily(store.reminderMinutes, v.first);
                      }
                    },
                  ),
                ],
              ),
            ),
          ),
          Card(
            child: ListTile(
              leading: const Icon(Icons.event_rounded),
              title: const Text('Sınav tarihi'),
              subtitle: Text(store.examDate == null
                  ? 'Seçilmedi, dokun ve yılını seç'
                  : '${formatDate(store.examDate!)}'
                      '${store.examDateCustom ? ', senin girdiğin tarih' : ', ÖSYM takvimi'}'),
              trailing: store.examYear != null
                  ? TextButton(
                      onPressed: store.resetExamDate,
                      child: const Text('Sıfırla'),
                    )
                  : null,
              onTap: () => pickExamDate(context, store),
            ),
          ),
          Card(
            child: Column(
              children: [
                SwitchListTile(
                  secondary: const Icon(Icons.notifications_active_outlined),
                  title: const Text('Günlük hatırlatıcı'),
                  subtitle: Text(
                      'Her gün ${(store.reminderMinutes ~/ 60).toString().padLeft(2, '0')}:${(store.reminderMinutes % 60).toString().padLeft(2, '0')}'),
                  value: store.reminderOn,
                  onChanged: (on) async {
                    if (on) {
                      final ok = await ReminderService.instance.requestPermission();
                      if (!ok) return;
                      await store.setReminder(true);
                      await ReminderService.instance
                          .scheduleDaily(store.reminderMinutes, store.dailyGoal);
                    } else {
                      await store.setReminder(false);
                      await ReminderService.instance.cancel();
                    }
                  },
                ),
                if (store.reminderOn)
                  ListTile(
                    leading: const Icon(Icons.schedule_rounded),
                    title: const Text('Saati değiştir'),
                    onTap: () async {
                      final t = await showTimePicker(
                        context: context,
                        initialTime: TimeOfDay(
                            hour: store.reminderMinutes ~/ 60,
                            minute: store.reminderMinutes % 60),
                      );
                      if (t == null) return;
                      final m = t.hour * 60 + t.minute;
                      await store.setReminder(true, m);
                      await ReminderService.instance
                          .scheduleDaily(m, store.dailyGoal);
                    },
                  ),
              ],
            ),
          ),
          const SectionTitle('Görünüm'),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: SegmentedButton<ThemeMode>(
                showSelectedIcon: false,
                segments: const [
                  ButtonSegment(value: ThemeMode.system, label: Text('Sistem')),
                  ButtonSegment(value: ThemeMode.light, label: Text('Açık')),
                  ButtonSegment(value: ThemeMode.dark, label: Text('Koyu')),
                ],
                selected: {store.themeMode},
                onSelectionChanged: (v) => store.setThemeMode(v.first),
              ),
            ),
          ),
          const SectionTitle('Uygulama'),
          Card(
            child: Column(
              children: [
                ListTile(
                  leading: const Icon(Icons.star_rate_rounded),
                  title: const Text('Uygulamayı puanla'),
                  onTap: () async {
                    final r = InAppReview.instance;
                    if (await r.isAvailable()) {
                      await r.requestReview();
                    } else {
                      await _open(AppConfig.playStoreUrl);
                    }
                  },
                ),
                ListTile(
                  leading: const Icon(Icons.share_rounded),
                  title: const Text('Arkadaşlarınla paylaş'),
                  onTap: () => SharePlus.instance.share(ShareParams(
                    text: '${AppConfig.appName}: TYT Türkçe, Matematik, Sosyal ve Fen '
                        'soruları, açıklamalı çözümler ve deneme. '
                        '${AppConfig.playStoreUrl}',
                  )),
                ),
                ListTile(
                  leading: const Icon(Icons.apps_rounded),
                  title: const Text('Diğer uygulamalarımız'),
                  onTap: () => _open(AppConfig.ourAppsUrl),
                ),
                ListTile(
                  leading: const Icon(Icons.mail_outline_rounded),
                  title: const Text('Bize yaz'),
                  subtitle: const Text(AppConfig.supportEmail),
                  onTap: () => _open('mailto:${AppConfig.supportEmail}'),
                ),
              ],
            ),
          ),
          const SectionTitle('Gizlilik ve koşullar'),
          Card(
            child: Column(
              children: [
                ListTile(
                  leading: const Icon(Icons.privacy_tip_outlined),
                  title: const Text('Gizlilik politikası'),
                  onTap: () => _open(AppConfig.privacyPolicyUrl),
                ),
                ListTile(
                  leading: const Icon(Icons.description_outlined),
                  title: const Text('Kullanım koşulları'),
                  onTap: () => _open(AppConfig.termsOfUseUrl),
                ),
              ],
            ),
          ),
          const SectionTitle('Veriler'),
          Card(
            child: ListTile(
              leading: Icon(Icons.delete_outline_rounded,
                  color: Theme.of(context).colorScheme.error),
              title: const Text('İlerlemeyi sıfırla'),
              subtitle: const Text('Tüm istatistikler bu cihazdan silinir'),
              onTap: () async {
                final ok = await showDialog<bool>(
                  context: context,
                  builder: (c) => AlertDialog(
                    title: const Text('İlerleme sıfırlansın mı?'),
                    content: const Text('Bu işlem geri alınamaz.'),
                    actions: [
                      TextButton(
                        onPressed: () => Navigator.pop(c, false),
                        child: const Text('Vazgeç'),
                      ),
                      TextButton(
                        onPressed: () => Navigator.pop(c, true),
                        child: const Text('Sıfırla'),
                      ),
                    ],
                  ),
                );
                if (ok == true) await store.reset();
              },
            ),
          ),
          const SectionTitle('Hakkında'),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  FutureBuilder<PackageInfo>(
                    future: PackageInfo.fromPlatform(),
                    builder: (c, s) => Text(
                      s.hasData
                          ? '${AppConfig.appName} ${s.data!.version}'
                          : AppConfig.appName,
                      style: Theme.of(context).textTheme.titleSmall,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    'Sorular ve açıklamalar bu uygulama için özgün olarak hazırlanmıştır. '
                    'Sınav yapısı ve tarihler ÖSYM açıklamalarına dayanır. '
                    'Bu uygulama ÖSYM veya MEB ile bağlantılı değildir. '
                    'Resmî duyurular için ${AppConfig.osymUrl} adresine bak.',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
