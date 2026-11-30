import 'package:material_ui/material_ui.dart';
import 'package:purchases_flutter/purchases_flutter.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../core/config/app_config.dart';
import '../../core/config/iap_config.dart';
import '../../core/services/pro_service.dart';

/// Pro paywall: weekly / monthly / yearly subscriptions plus a one-time
/// one-time support purchase. Prices always come from the store offering;
/// when the store is unreachable (or keys are absent) the plans are hidden
/// instead of showing invented prices.
class PaywallPage extends StatefulWidget {
  const PaywallPage({super.key});

  /// Opens the paywall. Resolves to true when the user ends up with Pro.
  static Future<bool> show(BuildContext context) async {
    await Navigator.of(context, rootNavigator: true).push<void>(
      MaterialPageRoute(
        fullscreenDialog: true,
        builder: (_) => const PaywallPage(),
      ),
    );
    return ProService.isPro;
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
            Icon(Icons.workspace_premium_rounded, size: 56, color: scheme.primary),
            const SizedBox(height: 8),
            Text(
              'YKS TYT Deneme Pro',
              textAlign: TextAlign.center,
              style: Theme.of(context)
                  .textTheme
                  .headlineSmall
                  ?.copyWith(fontWeight: FontWeight.w900),
            ),
            const SizedBox(height: 16),
            for (final t in const [
              'Sınırsız mini deneme (ücretsizde günde 1)',
              'Geliştirmeye destek',
              'Tüm derslerde tüm sorular ve açıklamalar',
            ])
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 4),
                child: Row(children: [
                  Icon(Icons.check_circle_rounded, color: scheme.primary, size: 20),
                  const SizedBox(width: 10),
                  Expanded(child: Text(t)),
                ]),
              ),
            const SizedBox(height: 16),
            if (_loading)
              const Center(child: CircularProgressIndicator())
            else if (plans.isEmpty)
              const Card(
                child: Padding(
                  padding: EdgeInsets.all(16),
                  child: Text(
                    'Planlar şu an yüklenemedi. İnternet bağlantını kontrol edip tekrar dene.',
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
