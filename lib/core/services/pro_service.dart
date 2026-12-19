import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:purchases_flutter/purchases_flutter.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../config/iap_config.dart';
import 'ad_service.dart';

/// Pro (subscription) and ad-removal state from RevenueCat. Everything
/// degrades to "not pro" when keys are absent, on web and in tests.
/// A screenshot capture build opens the whole app, so the store images show the
/// real lessons, question banks and answered states instead of rows with a lock
/// on them. Only the capture workflow passes this define; a release build never
/// sets it, so shipped users are gated exactly as before.
const bool captureUnlocked =
    bool.fromEnvironment('SHOTS_UNLOCKED') && !kReleaseMode;

class ProService {
  ProService._();

  static bool _initialized = false;

  static final ValueNotifier<bool> proNotifier = ValueNotifier(false);
  static final ValueNotifier<bool> noAdsNotifier = ValueNotifier(false);

  static bool get isPro => captureUnlocked || proNotifier.value;

  /// Ads are off for Pro and for ad-removal buyers.
  static bool get adsRemoved => proNotifier.value || noAdsNotifier.value;

  static bool get _supported =>
      !kIsWeb &&
      (defaultTargetPlatform == TargetPlatform.android ||
          defaultTargetPlatform == TargetPlatform.iOS);

  /// Local only: reads the entitlement this device last saw and returns. It is
  /// safe to await before the first frame because it touches nothing but
  /// SharedPreferences; the store is asked afterwards, in [refresh], which
  /// startup never waits for.
  static Future<void> init() async {
    if (_initialized) return;
    _initialized = true;
    try {
      final prefs = await SharedPreferences.getInstance();
      proNotifier.value = prefs.getBool(IAPConfig.premiumStatusKey) ?? false;
      noAdsNotifier.value = prefs.getBool(IAPConfig.noAdsStatusKey) ?? false;
      AdService.setPremiumCached(adsRemoved);
    } catch (_) {}
    unawaited(refresh());
  }

  /// The store's own answer, asked for in the background and bounded by
  /// [timeout]: a dead connection leaves the cached entitlement standing
  /// instead of holding a splash screen. Nothing awaits this at startup.
  static Future<void> refresh({
    Duration timeout = const Duration(seconds: 5),
  }) async {
    if (!_supported || AdService.isTestEnv) return;
    if (!IAPConfig.isConfigured) return;
    try {
      await _ensureConfigured();
      await _update(await Purchases.getCustomerInfo().timeout(timeout));
    } catch (_) {
      // Offline, slow store, or no key: the cached value stands.
    }
  }

  /// Configure RevenueCat once, whoever asks first. The paywall and a restore
  /// wait on this, so a user who opens the paywall before the background
  /// refresh has finished still gets real offerings.
  static Future<void> _ensureConfigured() {
    return _configured ??= () async {
      final key = defaultTargetPlatform == TargetPlatform.iOS
          ? IAPConfig.rcIosKey
          : IAPConfig.rcAndroidKey;
      if (key.isEmpty) return;
      await Purchases.configure(PurchasesConfiguration(key));
      Purchases.addCustomerInfoUpdateListener((i) => unawaited(_update(i)));
    }();
  }

  static Future<void>? _configured;

  static Future<void> _update(CustomerInfo info) async {
    proNotifier.value =
        info.entitlements.all[IAPConfig.entitlementPro]?.isActive ?? false;
    noAdsNotifier.value =
        info.entitlements.all[IAPConfig.entitlementNoAds]?.isActive ?? false;
    AdService.setPremiumCached(adsRemoved);
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setBool(IAPConfig.premiumStatusKey, proNotifier.value);
      await prefs.setBool(IAPConfig.noAdsStatusKey, noAdsNotifier.value);
    } catch (_) {}
  }

  /// Test hook: replaces the store call, including for the timeout test.
  @visibleForTesting
  static Future<Offering?> Function()? offeringOverride;

  /// Never waits on the store forever: a stalled RevenueCat call gives up
  /// after this, so onboarding and the paywall can carry on.
  static const Duration storeTimeout = Duration(seconds: 5);

  static Future<Offering?> offering(String id) async {
    final override = offeringOverride;
    if (override != null) {
      try {
        return await override().timeout(storeTimeout);
      } catch (_) {
        return null;
      }
    }
    if (!_supported || !IAPConfig.isConfigured) return null;
    try {
      await _ensureConfigured();
      final o = await Purchases.getOfferings().timeout(storeTimeout);
      return id == IAPConfig.offeringDefault ? o.current : o.all[id];
    } catch (_) {
      return null;
    }
  }

  /// Returns true when the purchase left the user with Pro or no-ads.
  static Future<bool> purchase(Package package) async {
    try {
      await _ensureConfigured();
      final r = await Purchases.purchase(PurchaseParams.package(package));
      await _update(r.customerInfo);
    } catch (_) {}
    return adsRemoved;
  }

  static Future<bool> restore() async {
    if (!_supported || !IAPConfig.isConfigured) return adsRemoved;
    try {
      await _ensureConfigured();
      await _update(await Purchases.restorePurchases());
    } catch (_) {}
    return adsRemoved;
  }
}
