import 'ad_config.dart';
import 'iap_config.dart';

/// Unified app configuration. App metadata and external links live here.
class AppConfig {
  AppConfig._();

  static const String appName = 'YKS TYT Deneme';
  static const String packageName = 'com.roidnet.ykstytdeneme';

  static String get packageSuffix =>
      packageName.replaceFirst('com.roidnet.', '');

  /// Free tier: the first 35% of every topic stays free (rounded, capped at
  /// 100 questions, no minimum; the whole topic when it is smaller). Pro opens
  /// the full bank with no daily limit.
  static const int freeQuestionsPerTopic = 100;

  /// Questions a free user may open in a topic of [n] questions: 35% of the
  /// topic, rounded to the nearest question and capped at
  /// [freeQuestionsPerTopic]. Integer arithmetic on purpose: (n * 0.35).round()
  /// turns 10 into 3, because 0.35 is stored as 0.34999... and 3.5 rounds down.
  static int freeCountForTopic(int n) {
    if (n <= 0) return 0;
    final c = (n * 35 + 50) ~/ 100;
    return c < freeQuestionsPerTopic ? c : freeQuestionsPerTopic;
  }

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

  // Standard RoidNet settings/contact config (skills: roidnet-standards)
  static const bool isReligiousApp = false;
  static const String feedbackCollection = 'feedback';
  static String get iqraUrl =>
      'https://roidnet.com/links/iqra.html?utm_source=$packageSuffix';
  static String get whatsappChannelUrl =>
      'https://roidnet.com/l/wa-channel/?utm_source=$packageSuffix';
  static const String roidnetUrl = 'https://roidnet.com/';
  static const String whatsappNumber = '+963933025098';
  static const String contactPhone = '+963 933 025 098';
  static String getWhatsappUrl(String languageCode) {
    final isArabic = languageCode == 'ar';
    final waName = appName;
    final message = isArabic
        ? 'السلام عليكم، أنا قادم من تطبيق ($waName) وأرغب في الاستفسار عن خدمات تطوير تطبيقات مخصصة.'
        : 'Hello, I am coming from ($waName) app and I want to inquire about custom app development services.';
    return 'https://wa.me/${whatsappNumber.replaceAll('+', '').replaceAll(' ', '')}?text=${Uri.encodeComponent(message)}';
  }
}
