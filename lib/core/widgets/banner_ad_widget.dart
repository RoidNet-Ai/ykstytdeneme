import 'package:google_mobile_ads/google_mobile_ads.dart';
import 'package:material_ui/material_ui.dart';

import '../config/ad_config.dart';
import '../config/app_config.dart';
import '../services/ad_service.dart';

/// Adaptive AdMob banner. Collapses to zero size while loading, on any
/// failure, for premium users, in tests, and when ads are disabled -
/// no blank space is ever reserved (store design policy).
class BannerAdWidget extends StatefulWidget {
  const BannerAdWidget({super.key});

  @override
  State<BannerAdWidget> createState() => _BannerAdWidgetState();
}

class _BannerAdWidgetState extends State<BannerAdWidget> {
  BannerAd? _banner;
  bool _loaded = false;
  int _retryDelay = 2;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_banner == null && !_loaded) {
      _maybeLoad();
    }
  }

  Future<void> _maybeLoad() async {
    if (!AppConfig.adsEnabled) return;
    // Widget tests have no ad plugin: collapse without touching channels.
    if (AdService.isTestEnv) return;
    final unitId = AdConfig.bannerAdUnitId;
    // Null means this build has no real unit: render nothing, never a test ad.
    if (unitId == null) return;
    // Wait out the consent flow on first launch instead of giving up.
    if (!AdService.initialized) {
      await AdService.init();
    }
    if (await AdService.isPremiumUser()) return;
    if (!mounted) return;

    final width = MediaQuery.sizeOf(context).width.truncate();
    final size = await AdSize.getLargeAnchoredAdaptiveBannerAdSize(width);
    if (!mounted || size == null) return;

    final banner = BannerAd(
      adUnitId: unitId,
      size: size,
      request: const AdRequest(nonPersonalizedAds: true),
      listener: BannerAdListener(
        onAdLoaded: (ad) {
          if (mounted) {
            setState(() {
              _banner = ad as BannerAd;
              _loaded = true;
            });
          }
          _retryDelay = 2;
        },
        onAdFailedToLoad: (ad, error) {
          debugPrint('Banner failed to load: $error');
          ad.dispose();
          Future.delayed(Duration(seconds: _retryDelay), () {
            if (mounted) _maybeLoad();
          });
          _retryDelay = (_retryDelay * 2).clamp(2, 64);
        },
      ),
    );
    _banner = banner;
    banner.load();
  }

  @override
  void dispose() {
    _banner?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!_loaded || _banner == null) {
      return const SizedBox.shrink();
    }
    final ad = _banner!;
    return SizedBox(
      width: ad.size.width.toDouble(),
      height: ad.size.height.toDouble(),
      child: AdWidget(ad: ad),
    );
  }
}
