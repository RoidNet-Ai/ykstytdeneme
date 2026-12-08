import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:purchases_flutter/purchases_flutter.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../core/config/app_config.dart';
import '../../core/config/iap_config.dart';
import '../../core/services/ad_service.dart';
import '../../core/services/pro_service.dart';

/// Where the paywall was opened from. Only picks the headline.
enum PaywallSource { firstOpen, result, limit, locked, settings }

/// Pro paywall: weekly / monthly / yearly subscriptions plus a one-time
/// one-time support purchase. Prices always come from the store offering;
/// when the store is unreachable (or keys are absent) the plans are hidden
/// instead of showing invented prices.
class PaywallPage extends StatefulWidget {
  const PaywallPage({super.key, this.source = PaywallSource.settings});

  final PaywallSource source;

  /// Opens the paywall. Resolves to true when the user ends up with Pro.
  static Future<bool> show(BuildContext context,
      {PaywallSource source = PaywallSource.settings}) async {
    await Navigator.of(context, rootNavigator: true).push<void>(
      MaterialPageRoute(
        fullscreenDialog: true,
        builder: (_) => PaywallPage(source: source),
      ),
    );
    return ProService.isPro;
  }

  /// Shows the paywall once per [flag] at a good moment (first open, first
  /// result). Skips Pro users, and waits until the store plans can load so
  /// nobody sees an empty paywall.
  static Future<void> showOnce(
    BuildContext context,
    String flag,
    PaywallSource source, {
    Duration delay = Duration.zero,
  }) async {
    if (ProService.isPro || AdService.isTestEnv) return;
    final prefs = await SharedPreferences.getInstance();
    if (prefs.getBool(flag) ?? false) return;
    if (delay > Duration.zero) await Future<void>.delayed(delay);
    if (!context.mounted || ProService.isPro) return;
    final plans = await ProService.offering(IAPConfig.offeringDefault);
    if (!context.mounted || plans == null) return;
    await prefs.setBool(flag, true);
    if (!context.mounted) return;
    await PaywallPage.show(context, source: source);
  }

  @override
  State<PaywallPage> createState() => _PaywallPageState();
}

class _PaywallPageState extends State<PaywallPage> {
  Offering? _plans;
  Offering? _adRemoval;
  bool _loading = true;
  bool _busy = false;
  Package? _selected;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final plans = await ProService.offering(IAPConfig.offeringDefault);
    final ads = await ProService.offering(IAPConfig.offeringAdRemoval);
    if (!mounted) return;
    setState(() {
      _plans = plans;
      _adRemoval = ads;
      _selected = plans?.annual ?? plans?.monthly ?? plans?.weekly;
      _loading = false;
    });
  }

  Future<void> _buy(Package? p) async {
    if (p == null || _busy) return;
    setState(() => _busy = true);
    final ok = await ProService.purchase(p);
    if (!mounted) return;
    setState(() => _busy = false);
    if (ok) Navigator.of(context).pop();
  }

  Future<void> _restore() async {
    setState(() => _busy = true);
    final ok = await ProService.restore();
    if (!mounted) return;
    setState(() => _busy = false);
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Text(ok ? 'Satın alımların geri yüklendi' : 'Geri yüklenecek satın alım bulunamadı'),
    ));
    if (ok) Navigator.of(context).pop();
  }

  String _periodNote(Package p) {
    switch (p.packageType) {
      case PackageType.weekly:
        return 'haftada bir yenilenir';
      case PackageType.monthly:
        return 'ayda bir yenilenir';
      case PackageType.annual:
        return 'yılda bir yenilenir';
      case PackageType.lifetime:
        return 'tek seferlik ödeme, yenilenmez';
      default:
        return '';
    }
  }

  String _title(Package p) {
    switch (p.packageType) {
      case PackageType.weekly:
        return 'Haftalık';
      case PackageType.monthly:
        return 'Aylık';
      case PackageType.annual:
        return 'Yıllık';
      case PackageType.lifetime:
        return 'Ömür boyu';
      default:
        return p.storeProduct.title;
    }
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final plans = [
      if (_plans?.weekly != null) _plans!.weekly!,
      if (_plans?.monthly != null) _plans!.monthly!,
      if (_plans?.annual != null) _plans!.annual!,
      if (_plans?.lifetime != null) _plans!.lifetime!,
    ];
    final adPack = _adRemoval?.lifetime ??
        (_adRemoval?.availablePackages.isNotEmpty == true
            ? _adRemoval!.availablePackages.first
            : null);
    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          icon: const Icon(Icons.close_rounded),
          onPressed: () => Navigator.of(context).pop(),
        ),
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 0, 20, 24),
          children: [
            _Hero(source: widget.source),
            const SizedBox(height: 16),
            const _CompareCard(),
            const SizedBox(height: 16),
            if (_loading)
              const Center(child: CircularProgressIndicator())
            else if (plans.isEmpty)
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    children: [
                      const Text(
                        'Planlar şu an yüklenemedi. İnternet bağlantını kontrol edip tekrar dene.',
                      ),
                      const SizedBox(height: 8),
                      OutlinedButton(
                        onPressed: () {
                          setState(() => _loading = true);
                          _load();
                        },
                        child: const Text('Tekrar dene'),
                      ),
                    ],
                  ),
                ),
              )
            else ...[
              for (final p in plans)
                Card(
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(16),
                    side: BorderSide(
                      color: _selected == p ? scheme.primary : scheme.outlineVariant,
                      width: _selected == p ? 2 : 1,
                    ),
                  ),
                  child: ListTile(
                    onTap: () => setState(() => _selected = p),
                    leading: Icon(
                      _selected == p
                          ? Icons.radio_button_checked_rounded
                          : Icons.radio_button_off_rounded,
                      color: scheme.primary,
                    ),
                    title: Text(_title(p),
                        style: const TextStyle(fontWeight: FontWeight.w800)),
                    subtitle: Text(_periodNote(p)),
                    trailing: Text(p.storeProduct.priceString,
                        style: const TextStyle(fontWeight: FontWeight.w800)),
                  ),
                ),
              const SizedBox(height: 8),
              FilledButton(
                onPressed: _busy || _selected == null ? null : () => _buy(_selected),
                style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(52)),
                child: _busy
                    ? const SizedBox(
                        height: 20, width: 20,
                        child: CircularProgressIndicator(strokeWidth: 2))
                    : const Text('Devam et'),
              ),
            ],
            if (adPack != null) ...[
              const SizedBox(height: 12),
              OutlinedButton(
                onPressed: _busy ? null : () => _buy(adPack),
                style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(48)),
                child: Text('Geliştirmeye destek, tek sefer ${adPack.storeProduct.priceString}'),
              ),
            ],
            const SizedBox(height: 12),
            TextButton(
              onPressed: () => Navigator.of(context).pop(),
              child: const Text('Şimdi değil, ücretsiz devam et'),
            ),
            TextButton(
              onPressed: _busy ? null : _restore,
              child: const Text('Satın alımları geri yükle'),
            ),
            const SizedBox(height: 8),
            Text(
              'Abonelik, dönem bitiminden en az 24 saat önce iptal edilmezse '
              'seçtiğin süreyle ve aynı ücretle otomatik yenilenir. Ödeme, satın '
              'alma onayında Apple Kimliği veya Google Play hesabından tahsil edilir. '
              'Aboneliği istediğin zaman mağaza hesabının abonelik ayarlarından '
              '(Google Play: Ödemeler ve abonelikler; App Store: Apple Kimliği, Abonelikler) '
              'iki dokunuşla iptal edebilirsin; iptal edersen dönem sonuna kadar Pro kalır. Geliştirmeye destek paketi tek seferlik '
              'bir satın alımdır ve yenilenmez.',
              style: Theme.of(context).textTheme.bodySmall,
            ),
            const SizedBox(height: 8),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                TextButton(
                  onPressed: () => launchUrl(Uri.parse(AppConfig.termsOfUseUrl),
                      mode: LaunchMode.externalApplication),
                  child: const Text('Kullanım Koşulları'),
                ),
                TextButton(
                  onPressed: () => launchUrl(Uri.parse(AppConfig.privacyPolicyUrl),
                      mode: LaunchMode.externalApplication),
                  child: const Text('Gizlilik Politikası'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}


class _Hero extends StatelessWidget {
  const _Hero({required this.source});
  final PaywallSource source;

  (String, String) get _copy {
    switch (source) {
      case PaywallSource.limit:
        return (
          'Bugünkü ücretsiz denemeni kullandın',
          'Pro ile istediğin kadar mini deneme çöz, netlerini her gün yükselt.'
        );
      case PaywallSource.result:
        return (
          'Bir sonraki denemeye hazır mısın?',
          'Pro ile sınırsız deneme çöz, yanlışlarından antrenman yap.'
        );
      case PaywallSource.locked:
        return (
          'Yanlışlarını Pro ile temizle',
          'Yanlış yaptığın soruları tekrar çöz, zayıf noktalarını kapat.'
        );
      case PaywallSource.firstOpen:
        return (
          'YKS TYT için her şeyin kilidini aç',
          'Ücretsiz sürümde tüm sorular açık. Pro, sınırları ve reklamları kaldırır.'
        );
      case PaywallSource.settings:
        return (
          'YKS TYT Deneme Pro',
          'Sınırsız deneme, yanlışlarından antrenman ve tüm reklamları kaldırma.'
        );
    }
  }

  @override
  Widget build(BuildContext context) {
    final (title, sub) = _copy;
    return Container(
      padding: const EdgeInsets.fromLTRB(20, 24, 20, 24),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(24),
        gradient: const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [Color(0xFF2962FF), Color(0xFF1A237E)],
        ),
      ),
      child: Column(
        children: [
          Container(
            width: 64,
            height: 64,
            decoration: BoxDecoration(
              color: Colors.white.withValues(alpha: 0.18),
              shape: BoxShape.circle,
            ),
            child: const Icon(Icons.workspace_premium_rounded,
                size: 36, color: Color(0xFFFFC857)),
          ),
          const SizedBox(height: 14),
          Text(
            title,
            textAlign: TextAlign.center,
            style: const TextStyle(
                color: Colors.white, fontSize: 22, fontWeight: FontWeight.w900),
          ),
          const SizedBox(height: 6),
          Text(
            sub,
            textAlign: TextAlign.center,
            style: TextStyle(
                color: Colors.white.withValues(alpha: 0.88), fontSize: 14),
          ),
        ],
      ),
    );
  }
}

/// Free vs Pro, so the user sees exactly what the paid plan changes.
class _CompareCard extends StatelessWidget {
  const _CompareCard();

  static const _rows = <(IconData, String, String, String)>[
    (Icons.quiz_rounded, 'Soru çözümü ve açıklamalar', 'Tümü açık', 'Tümü açık'),
    (Icons.timer_rounded, 'Mini deneme', 'Günde 1', 'Sınırsız'),
    (Icons.replay_rounded, 'Yanlışlarımdan tekrar', 'Kilitli', 'Açık'),
    (Icons.block_rounded, 'Reklamlar', 'Var', 'Tüm reklamlar kalkar'),
  ];

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final small = Theme.of(context)
        .textTheme
        .labelMedium
        ?.copyWith(fontWeight: FontWeight.w800);
    return Card(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(14, 14, 14, 6),
        child: Column(
          children: [
            Row(children: [
              const Expanded(flex: 5, child: SizedBox()),
              Expanded(flex: 3, child: Center(child: Text('Ücretsiz', style: small))),
              Expanded(
                flex: 3,
                child: Center(
                  child: Text('Pro',
                      style: small?.copyWith(color: scheme.primary)),
                ),
              ),
            ]),
            const Divider(height: 16),
            for (final r in _rows)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 8),
                child: Row(children: [
                  Expanded(
                    flex: 5,
                    child: Row(children: [
                      Container(
                        width: 32,
                        height: 32,
                        decoration: BoxDecoration(
                          color: scheme.primaryContainer,
                          borderRadius: BorderRadius.circular(10),
                        ),
                        child: Icon(r.$1, size: 18, color: scheme.primary),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(r.$2,
                            style: const TextStyle(fontWeight: FontWeight.w700)),
                      ),
                    ]),
                  ),
                  Expanded(
                    flex: 3,
                    child: Center(
                      child: Text(r.$3,
                          textAlign: TextAlign.center,
                          style: Theme.of(context).textTheme.bodySmall),
                    ),
                  ),
                  Expanded(
                    flex: 3,
                    child: Center(
                      child: Text(r.$4,
                          textAlign: TextAlign.center,
                          style: TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w800,
                              color: scheme.primary)),
                    ),
                  ),
                ]),
              ),
          ],
        ),
      ),
    );
  }
}
