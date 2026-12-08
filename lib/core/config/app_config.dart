import 'ad_config.dart';
import 'iap_config.dart';

/// Unified app configuration. App metadata and external links live here.
class AppConfig {
  AppConfig._();

  static const String appName = 'YKS TYT Deneme';
  static const String packageName = 'com.roidnet.ykstytdeneme';

  static String get packageSuffix =>
      packageName.replaceFirst('com.roidnet.', '');

  /// Free tier: a taste of every topic plus a daily practice cap. Pro opens
  /// the full bank with no daily limit.
  static const int freeQuestionsPerTopic = 20;
  static const int freePracticePerDay = 25;

  // Feature flags. Ads and purchases are configured by the owner later.
  // Ads need real units (release) or test units (debug); purchases need
  // RC keys; All guarded at runtime.
  static bool get adsEnabled => AdConfig.anyUnitConfigured;
  static bool get iapEnabled => IAPConfig.isConfigured;

  /// Official first-session (TYT) dates published by ÖSYM, by exam year.
  /// Only years ÖSYM has announced are listed; never guess a year. Add the
  /// next year here when ÖSYM publishes it. Students of any other year enter
  /// their date by hand.
  /// 2027: https://www.osym.gov.tr/yks-19-20-haziran-2027de-yapilacak
  /// (checked 2026-11-27)
  static final Map<int, DateTime> officialTytDates = {
    2027: DateTime(2027, 6, 19),
  };
  static const String officialDatesCheckedOn = '27.11.2026';

  static String get privacyPolicyUrl =>
      'https://roidnet.com/links/app-privacy.html?utm_source=$packageSuffix';
  static String get termsOfUseUrl =>
      'https://roidnet.com/links/app-terms.html?utm_source=$packageSuffix';
  static String get ourAppsUrl =>
      'https://roidnet.com/links/apps.html?utm_source=$packageSuffix';

  static const String supportEmail = 'info@roidnet.com';
  static const String developerName = 'RoidNet';
  static const String osymUrl = 'https://www.osym.gov.tr';

  static String get playStoreUrl =>
      'https://play.google.com/store/apps/details?id=$packageName';
}
