/// RevenueCat configuration. Keyless: the public SDK keys come from
/// --dart-define (RC_ANDROID_KEY / RC_IOS_KEY). Empty = purchases disabled.
class IAPConfig {
  IAPConfig._();

  static const String rcAndroidKey =
      String.fromEnvironment('RC_ANDROID_KEY', defaultValue: '');
  static const String rcIosKey =
      String.fromEnvironment('RC_IOS_KEY', defaultValue: '');

  /// Subscriptions (weekly / monthly / yearly) and the lifetime unlock
  /// share this entitlement.
  static const String entitlementPro = 'pro';

  /// One-time support purchase unlocks this entitlement (ads only).
  static const String entitlementNoAds = 'no_ads';

  /// Offering ids (the RevenueCat dashboard owns contents and order).
  static const String offeringDefault = 'default';
  static const String offeringAdRemoval = 'ad_removal';

  /// One-time welcome discount shown when the first-open paywall is closed.
  /// Empty until configured in the RevenueCat dashboard; the app hides the
  /// offer instead of showing a fake price.
  static const String offeringWelcome = 'welcome';

  /// Product ids (prefix is the applicationId).
  static const String productPrefix = 'com.roidnet.ykstytdeneme';
  static const String proWeekly = '$productPrefix.pro_weekly';
  static const String proMonthly = '$productPrefix.pro_monthly';
  static const String proYearly = '$productPrefix.pro_yearly';
  static const String proLifetime = '$productPrefix.pro_lifetime';
  static const String removeAds = '$productPrefix.remove_ads';

  static bool get isConfigured =>
      rcAndroidKey.isNotEmpty || rcIosKey.isNotEmpty;

  static const String premiumStatusKey = 'is_premium';
  static const String noAdsStatusKey = 'no_ads';
}
