import 'dart:io' show Platform;

import 'package:flutter/foundation.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';
import 'package:material_ui/material_ui.dart';

import '../config/ad_config.dart';
import '../services/ad_service.dart';
import '../services/pro_service.dart';

/// Quiz-area native ad, placed below the answer options: clearly labeled
/// "Reklam", in its own block so it can never be mistaken for an answer
/// button, with fixed height so it never shifts the options, hidden for Pro.
class NativeAdCard extends StatefulWidget {
  const NativeAdCard({super.key});

  @override
  State<NativeAdCard> createState() => _NativeAdCardState();
}

class _NativeAdCardState extends State<NativeAdCard> {
  NativeAd? _ad;
  bool _loaded = false;

  static final bool _isTest =
      kIsWeb || Platform.environment.containsKey('FLUTTER_TEST');

  @override
  void initState() {
    super.initState();
    if (_isTest || ProService.isPro || !AdConfig.hasNative) return;
    _prepare();
  }

  /// Wait for SDK init (consent included) before loading: loading a native
  /// ad before MobileAds.initialize is a prime crash source.
  Future<void> _prepare() async {
    await AdService.init();
    if (!mounted || _ad != null) return;
    if (!AdService.initialized || await AdService.isPremiumUser()) return;
    _loadAd();
  }

  void _loadAd() {
    final unitId = AdConfig.nativeAdUnitId;
    if (unitId == null) return;
    _ad = NativeAd(
      adUnitId: unitId,
      listener: NativeAdListener(
        onAdLoaded: (ad) {
          if (mounted) setState(() => _loaded = true);
        },
        onAdFailedToLoad: (ad, error) {
          ad.dispose();
          _ad = null;
        },
      ),
      request: const AdRequest(nonPersonalizedAds: true),
      nativeTemplateStyle: NativeTemplateStyle(
        templateType: TemplateType.small,
      ),
    )..load();
  }

  @override
  void dispose() {
    _ad?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (ProService.isPro) return const SizedBox.shrink();
    final ad = _ad;
    if (!_loaded || ad == null) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Reklam',
            style: Theme.of(context).textTheme.labelSmall?.copyWith(
              color: Theme.of(context).colorScheme.onSurfaceVariant,
            ),
          ),
          const SizedBox(height: 4),
          SizedBox(height: 100, child: AdWidget(ad: ad)),
        ],
      ),
    );
  }
}
