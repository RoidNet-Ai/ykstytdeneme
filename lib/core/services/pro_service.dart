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
const bool captureUnlocked = bool.fromEnvironment('SHOTS_UNLOCKED');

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

  static Future<void> init() async {
    if (_initialized) return;
    _initialized = true;
    try {
      final prefs = await SharedPreferences.getInstance();
      proNotifier.value = prefs.getBool(IAPConfig.premiumStatusKey) ?? false;
      noAdsNotifier.value = prefs.getBool(IAPConfig.noAdsStatusKey) ?? false;
    } catch (_) {}
    if (!_supported || AdService.isTestEnv) return;
    final key = defaultTargetPlatform == TargetPlatform.iOS
        ? IAPConfig.rcIosKey
        : IAPConfig.rcAndroidKey;
    if (key.isEmpty) return;
    try {
      await Purchases.configure(PurchasesConfiguration(key));
      Purchases.addCustomerInfoUpdateListener((i) => unawaited(_update(i)));
      await _update(await Purchases.getCustomerInfo());
    } catch (_) {
      // Best-effort at boot; the paywall retries on open.
    }
  }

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
      final o = await Purchases.getOfferings().timeout(storeTimeout);
      return id == IAPConfig.offeringDefault ? o.current : o.all[id];
    } catch (_) {
      return null;
    }
  }

  /// Returns true when the purchase left the user with Pro or no-ads.
  static Future<bool> purchase(Package package) async {
    try {
      final r = await Purchases.purchase(PurchaseParams.package(package));
      await _update(r.customerInfo);
    } catch (_) {}
    return adsRemoved;
  }

  static Future<bool> restore() async {
    if (!_supported || !IAPConfig.isConfigured) return adsRemoved;
    try {
      await _update(await Purchases.restorePurchases());
    } catch (_) {}
    return adsRemoved;
  }
}
