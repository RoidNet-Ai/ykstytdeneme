import 'package:in_app_review/in_app_review.dart';
import 'package:material_ui/material_ui.dart';
import 'package:package_info_plus/package_info_plus.dart';
import 'package:share_plus/share_plus.dart';
import 'package:url_launcher/url_launcher.dart';

import 'exam_date_flow.dart';
import '../../core/config/app_config.dart';
import '../../core/l10n/strings.dart';
import '../../core/store/progress_store.dart';
import '../../core/widgets/common.dart';
import '../../core/services/ad_service.dart';
import '../../core/services/pro_service.dart';
import '../paywall/paywall_page.dart';
import '../../core/services/reminder_service.dart';

class SettingsPage extends StatefulWidget {
  const SettingsPage({super.key});

  @override
  State<SettingsPage> createState() => _SettingsPageState();
}

class _SettingsPageState extends State<SettingsPage> {
  final Future<bool> _consentRequired =
      AdService.isConsentPrivacySettingsRequired;
  final Future<PackageInfo> _packageInfo = PackageInfo.fromPlatform();

  Future<void> _open(String url) =>
      launchUrl(Uri.parse(url), mode: LaunchMode.externalApplication);

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context);
    final tx = S(store.lang);
    return SafeArea(
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
        children: [
          Text(
            tx.t('ayarlar'),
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
                title: Text(pro ? tx.t('pro_aktif') : tx.t('proya_gec')),
                subtitle: Text(pro
                    ? tx.t('pro_alt_aktif')
                    : tx.t('pro_alt_gec')),
                trailing: const Icon(Icons.chevron_right_rounded),
                onTap: () => PaywallPage.show(context),
              ),
            ),
          ),
          FutureBuilder<bool>(
            future: _consentRequired,
            builder: (context, snap) => snap.data == true
                ? Card(
                    child: ListTile(
                      leading: const Icon(Icons.privacy_tip_outlined),
                      title: Text(tx.t('reklam_gizlilik')),
                      onTap: () => AdService.showConsentRevocationForm(context),
                    ),
                  )
                : const SizedBox.shrink(),
          ),
          SectionTitle(tx.t('calisma_plani')),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(tx.t('gunluk_soru_hedefi')),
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
                            .scheduleDaily(store.reminderMinutes, v.first,
                                lang: store.lang);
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
              title: Text(tx.t('sinav_tarihi')),
              subtitle: Text(store.examDate == null
                  ? tx.t('tarih_sec')
                  : '${formatDate(store.examDate!)}'
                      '${store.examDateCustom ? tx.t('tarih_ozel') : tx.t('tarih_osym')}'),
              trailing: store.examYear != null
                  ? TextButton(
                      onPressed: store.resetExamDate,
                      child: Text(tx.t('sifirla')),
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
                  title: Text(tx.t('gunluk_hatirlatici')),
                  subtitle: Text(
                      tx.f('her_gun_saat', {
                        't': '${(store.reminderMinutes ~/ 60).toString().padLeft(2, '0')}:'
                            '${(store.reminderMinutes % 60).toString().padLeft(2, '0')}',
                      })),
                  value: store.reminderOn,
                  onChanged: (on) async {
                    if (on) {
                      final ok = await ReminderService.instance.requestPermission();
                      if (!ok) return;
                      await store.setReminder(true);
                      await ReminderService.instance
                          .scheduleDaily(store.reminderMinutes, store.dailyGoal,
                              lang: store.lang);
                    } else {
                      await store.setReminder(false);
                      await ReminderService.instance.cancel();
                    }
                  },
                ),
                if (store.reminderOn)
                  ListTile(
                    leading: const Icon(Icons.schedule_rounded),
                    title: Text(tx.t('saati_degistir')),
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
                          .scheduleDaily(m, store.dailyGoal, lang: store.lang);
                    },
                  ),
              ],
            ),
          ),
          SectionTitle(tx.t('dil')),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: SegmentedButton<AppLang>(
                showSelectedIcon: false,
                segments: [
                  for (final l in AppLang.values)
                    ButtonSegment(value: l, label: Text(kLangNames[l]!)),
                ],
                selected: {store.lang},
                onSelectionChanged: (v) => store.setLang(v.first),
              ),
            ),
          ),
          SectionTitle(tx.t('gorunum')),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: SegmentedButton<ThemeMode>(
                showSelectedIcon: false,
                segments: [
                  ButtonSegment(
                      value: ThemeMode.system, label: Text(tx.t('sistem'))),
                  ButtonSegment(
                      value: ThemeMode.light, label: Text(tx.t('acik'))),
                  ButtonSegment(value: ThemeMode.dark, label: Text(tx.t('koyu'))),
                ],
                selected: {store.themeMode},
                onSelectionChanged: (v) => store.setThemeMode(v.first),
              ),
            ),
          ),
          SectionTitle(tx.t('uygulama')),
          Card(
            child: Column(
              children: [
                ListTile(
                  leading: const Icon(Icons.star_rate_rounded),
                  title: Text(tx.t('uygulamayi_puanla')),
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
                  title: Text(tx.t('arkadaslarinla_paylas')),
                  onTap: () => SharePlus.instance.share(ShareParams(
                    text: tx.f('paylas_metni', {
                      'app': tx.t('uygulama_adi'),
                      'url': AppConfig.playStoreUrl,
                    }),
                  )),
                ),
                ListTile(
                  leading: const Icon(Icons.apps_rounded),
                  title: Text(tx.t('diger_uygulamalarimiz')),
                  onTap: () => _open(AppConfig.ourAppsUrl),
                ),
                ListTile(
                  leading: const Icon(Icons.mail_outline_rounded),
                  title: Text(tx.t('bize_yaz')),
                  subtitle: const Text(AppConfig.supportEmail),
                  onTap: () => _open('mailto:${AppConfig.supportEmail}'),
                ),
              ],
            ),
          ),
          SectionTitle(tx.t('gizlilik_kosullar')),
          Card(
            child: Column(
              children: [
                ListTile(
                  leading: const Icon(Icons.privacy_tip_outlined),
                  title: Text(tx.t('gizlilik_politikasi')),
                  onTap: () => _open(AppConfig.privacyPolicyUrl),
                ),
                ListTile(
                  leading: const Icon(Icons.description_outlined),
                  title: Text(tx.t('kullanim_kosullari')),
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
              title: Text(tx.t('ilerlemeyi_sifirla')),
              subtitle: Text(tx.t('tum_istatistikler_silinir')),
              onTap: () async {
                final ok = await showDialog<bool>(
                  context: context,
                  builder: (c) => AlertDialog(
                    title: Text(tx.t('sifirlansin_mi')),
                    content: Text(tx.t('geri_alinamaz')),
                    actions: [
                      TextButton(
                        onPressed: () => Navigator.pop(c, false),
                        child: Text(tx.t('vazgec')),
                      ),
                      TextButton(
                        onPressed: () => Navigator.pop(c, true),
                        child: Text(tx.t('sifirla')),
                      ),
                    ],
                  ),
                );
                if (ok == true) await store.reset();
              },
            ),
          ),
          SectionTitle(tx.t('hakkinda')),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  FutureBuilder<PackageInfo>(
                    future: _packageInfo,
                    builder: (c, s) => Text(
                      s.hasData
                          ? '${tx.t('uygulama_adi')} ${s.data!.version}'
                          : tx.t('uygulama_adi'),
                      style: Theme.of(context).textTheme.titleSmall,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    tx.f('hakkinda_metin', {'url': AppConfig.osymUrl}),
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
