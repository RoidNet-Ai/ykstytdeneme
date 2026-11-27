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

  /// No rewarded placement in this app.
  static String get rewardedAdUnitId => '';

  static bool get anyUnitConfigured =>
      bannerAdUnitId.isNotEmpty ||
      interstitialAdUnitId.isNotEmpty ||
      appOpenAdUnitId.isNotEmpty;

  static const bool tagForChildDirectedTreatment = false;
  static const String maxAdContentRating = 'PG';
}
