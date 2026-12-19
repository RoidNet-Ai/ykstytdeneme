import 'package:flutter/foundation.dart';

/// AdMob unit ids. Keyless: nothing real is committed.
///
/// Debug/profile builds use Google's public test units. Release builds read
/// the owner's real units from --dart-define (empty = that format is off):
///   ADMOB_BANNER_ANDROID, ADMOB_INTERSTITIAL_ANDROID, ADMOB_APPOPEN_ANDROID,
///   ADMOB_BANNER_IOS, ADMOB_INTERSTITIAL_IOS, ADMOB_APPOPEN_IOS
/// The AdMob *app* id is injected natively (gradle property
/// ADMOB_APP_ID_ANDROID, xcconfig ADMOB_APPLICATION_ID); both default to
/// Google's test app id.
class AdConfig {
  AdConfig._();

  static const _bannerA = String.fromEnvironment('ADMOB_BANNER_ANDROID');
  static const _interA = String.fromEnvironment('ADMOB_INTERSTITIAL_ANDROID');
  static const _openA = String.fromEnvironment('ADMOB_APPOPEN_ANDROID');
  static const _bannerI = String.fromEnvironment('ADMOB_BANNER_IOS');
  static const _interI = String.fromEnvironment('ADMOB_INTERSTITIAL_IOS');
  static const _openI = String.fromEnvironment('ADMOB_APPOPEN_IOS');

  static bool get _ios => defaultTargetPlatform == TargetPlatform.iOS;

  /// Proof builds (ADMOB_PROOF=true) serve Google's public test units so the ad
  /// path can be proven end to end. A release build cannot take this path: both
  /// values are compile-time constants, so it is compiled out.
  static const bool proofMode =
      bool.fromEnvironment('ADMOB_PROOF') && !kReleaseMode;

  /// A placement's unit id for this build, or null when this build has none.
  ///
  /// Null means the placement is OFF and the caller renders nothing. There is no
  /// fallback to Google's test unit in any build: a shipped build serving a test
  /// creative earns nothing, looks unbranded, and goes unnoticed for months, and a
  /// debug build that silently shows test ads hides a missing define just as well.
  static String? _unit(String real, String proof) {
    if (real.isNotEmpty) return real;
    return proofMode ? proof : null;
  }

  static String? get bannerAdUnitId => _unit(
    _ios ? _bannerI : _bannerA,
    _ios
        ? 'ca-app-pub-3940256099942544/2934735716'
        : 'ca-app-pub-3940256099942544/6300978111',
  );

  static String? get interstitialAdUnitId => _unit(
    _ios ? _interI : _interA,
    _ios
        ? 'ca-app-pub-3940256099942544/4411468910'
        : 'ca-app-pub-3940256099942544/1033173712',
  );

  static String? get appOpenAdUnitId => _unit(
    _ios ? _openI : _openA,
    _ios
        ? 'ca-app-pub-3940256099942544/5575463023'
        : 'ca-app-pub-3940256099942544/9257395921',
  );

  /// Rewarded placement (opt-in daily practice bonus): real id from CI secrets via
  /// dart-define, or off. Test units only in a proof build.
  static const String _rewardedA = String.fromEnvironment(
    'ADMOB_REWARDED_ANDROID',
  );
  static const String _rewardedI = String.fromEnvironment('ADMOB_REWARDED_IOS');

  static String? get rewardedAdUnitId => _unit(
    _ios ? _rewardedI : _rewardedA,
    _ios
        ? 'ca-app-pub-3940256099942544/1712485313'
        : 'ca-app-pub-3940256099942544/5224354917',
  );

  static bool get anyUnitConfigured =>
      bannerAdUnitId != null ||
      interstitialAdUnitId != null ||
      appOpenAdUnitId != null;

  static const bool tagForChildDirectedTreatment = false;
  static const String maxAdContentRating = 'PG';

  // Native (quiz page, below the options): real ids from CI secrets via
  // dart-define; debug builds use Google's test units; empty = format off.
  static const String _nativeA = String.fromEnvironment('ADMOB_NATIVE_ANDROID');
  static const String _nativeI = String.fromEnvironment('ADMOB_NATIVE_IOS');

  static String? get nativeAdUnitId => _unit(
    _ios ? _nativeI : _nativeA,
    _ios
        ? 'ca-app-pub-3940256099942544/3986624511'
        : 'ca-app-pub-3940256099942544/2247696110',
  );

  static bool get hasNative => nativeAdUnitId != null;

  /// True only when a real unit id is configured for this build.
  /// No test id is ever used as a fallback: without a real unit the app
  /// shows no ads at all.
  static bool get isConfigured => bannerAdUnitId != null;
}
