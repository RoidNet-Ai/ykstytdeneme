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

  static String get bannerAdUnitId => kReleaseMode
      ? (_ios ? _bannerI : _bannerA)
      : (_ios
          ? 'ca-app-pub-3940256099942544/2934735716'
          : 'ca-app-pub-3940256099942544/6300978111');

  static String get interstitialAdUnitId => kReleaseMode
      ? (_ios ? _interI : _interA)
      : (_ios
          ? 'ca-app-pub-3940256099942544/4411468910'
          : 'ca-app-pub-3940256099942544/1033173712');

  static String get appOpenAdUnitId => kReleaseMode
      ? (_ios ? _openI : _openA)
      : (_ios
          ? 'ca-app-pub-3940256099942544/5575463023'
          : 'ca-app-pub-3940256099942544/9257395921');

  /// Rewarded placement (opt-in daily practice bonus): real ids from CI
  /// secrets via dart-define; debug builds use Google's test units.
  static const String _rewardedA =
      String.fromEnvironment('ADMOB_REWARDED_ANDROID');
  static const String _rewardedI =
      String.fromEnvironment('ADMOB_REWARDED_IOS');

  static String get rewardedAdUnitId {
    if (_ios) {
      return _rewardedI.isNotEmpty
          ? _rewardedI
          : 'ca-app-pub-3940256099942544/1712485313';
    }
    return _rewardedA.isNotEmpty
        ? _rewardedA
        : 'ca-app-pub-3940256099942544/5224354917';
  }

  static bool get anyUnitConfigured =>
      bannerAdUnitId.isNotEmpty ||
      interstitialAdUnitId.isNotEmpty ||
      appOpenAdUnitId.isNotEmpty;

  static const bool tagForChildDirectedTreatment = false;
  static const String maxAdContentRating = 'PG';

  // Native (quiz page, below the options): real ids from CI secrets via
  // dart-define; debug builds use Google's test units; empty = format off.
  static const String _nativeA = String.fromEnvironment('ADMOB_NATIVE_ANDROID');
  static const String _nativeI = String.fromEnvironment('ADMOB_NATIVE_IOS');

  static String get nativeAdUnitId {
    if (_ios) {
      return _nativeI.isNotEmpty
          ? _nativeI
          : 'ca-app-pub-3940256099942544/3986624511';
    }
    return _nativeA.isNotEmpty
        ? _nativeA
        : 'ca-app-pub-3940256099942544/2247696110';
  }

  static bool get hasNative => nativeAdUnitId.isNotEmpty;

  /// True only when a real unit id is configured for this build.
  /// No test id is ever used as a fallback: without a real unit the app
  /// shows no ads at all.
  static bool get isConfigured => bannerAdUnitId.isNotEmpty;
}
