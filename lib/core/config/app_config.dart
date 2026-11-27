/// Unified app configuration. App metadata and external links live here.
class AppConfig {
  AppConfig._();

  static const String appName = 'YKS TYT Deneme';
  static const String packageName = 'com.roidnet.ykstytdeneme';

  static String get packageSuffix =>
      packageName.replaceFirst('com.roidnet.', '');

  // Feature flags. Ads and purchases are configured by the owner later.
  static const bool adsEnabled = false;
  static const bool iapEnabled = false;
  static const bool firebaseEnabled = false;

  /// YKS 2027 first session (TYT), published by ÖSYM.
  /// https://www.osym.gov.tr/yks-19-20-haziran-2027de-yapilacak
  static final DateTime tytExamDate = DateTime(2027, 6, 19);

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
