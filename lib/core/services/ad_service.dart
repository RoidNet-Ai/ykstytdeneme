import 'dart:async';
import 'dart:io' show Platform;

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:material_ui/material_ui.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import '../l10n/strings.dart';
import '../store/progress_store.dart';

import 'package:shared_preferences/shared_preferences.dart';

import '../config/ad_config.dart';
import '../config/iap_config.dart';

/// AdMob ad service: UMP consent, app open / interstitial / rewarded
/// preloading with exponential backoff, premium exemption, and concurrent
/// display safety. AdMob only - this app does not support HMS devices
/// (AppConfig.supportsHuawei = false) and uses no native ad format.
///
/// Adapted from the RoidNet flutter skill template (reference/templates/
/// ad_service.dart), trimmed to AdMob-only.
class AdService {
  static bool _initialized = false;
  static bool _premiumOff = false;
  static bool _sdkReady = false;
  static bool _isAdShowing = false;
  static Future<void>? _initFuture;
  static DateTime? _pausedTime;
  static DateTime? _lastFullScreenAdDismissedTime;
  static DateTime? _lastInterstitialShownTime;

  /// Minimum gap between interstitial shows (placement policy).
  static const Duration interstitialMinInterval = Duration(minutes: 3);

  /// Placement-policy daily caps (Play/AdMob frequency guidance).
  static const int interstitialDailyCap = 4;
  static const int appOpenDailyCap = 3;

  /// Minimum gap between app open shows.
  static const Duration appOpenMinInterval = Duration(hours: 4);

  static const _dayKey = 'yk_ad_day';
  static const _interCountKey = 'yk_ad_inter_count';
  static const _appopenCountKey = 'yk_ad_appopen_count';
  static const _lastAppOpenKey = 'yk_ad_last_appopen_ms';

  static String _today() {
    final n = DateTime.now();
    return '${n.year}-${n.month}-${n.day}';
  }

  static Future<bool> _underDailyCap(String countKey, int cap) async {
    final prefs = await SharedPreferences.getInstance();
    if (prefs.getString(_dayKey) != _today()) return true;
    return (prefs.getInt(countKey) ?? 0) < cap;
  }

  static Future<void> _bumpDailyCount(String countKey) async {
    final prefs = await SharedPreferences.getInstance();
    final sameDay = prefs.getString(_dayKey) == _today();
    final n = sameDay ? (prefs.getInt(countKey) ?? 0) : 0;
    await prefs.setString(_dayKey, _today());
    await prefs.setInt(countKey, n + 1);
  }

  static bool _isPremiumCached = false;
  static bool _isPremiumCacheLoaded = false;
  static bool _observerAdded = false;

  static bool get initialized => _initialized;
  static bool get isAdShowing => _isAdShowing;

  static InterstitialAd? _interstitial;
  static RewardedAd? _rewarded;
  static AppOpenAd? _appOpen;

  static bool _isInterstitialLoading = false;
  static bool _isRewardedLoading = false;
  static bool _isAppOpenLoading = false;

  static DateTime? _appOpenLoadTime;

  static int _interstitialRetryDelay = 2;
  static int _rewardedRetryDelay = 2;
  static int _appOpenRetryDelay = 2;

  /// No ads SDK exists under `flutter test` (or on web): every entry
  /// point no-ops there. The UMP plugin reports missing-channel errors as
  /// unhandled zone errors, which a caller-side try/catch cannot hold.
  static final bool isTestEnv =
      kIsWeb || Platform.environment.containsKey('FLUTTER_TEST');

  /// Initialize the ad SDK: premium check, then UMP consent, then
  /// MobileAds initialization (only after consent, per policy).
  static Future<void> init() {
    if (isTestEnv) return Future.value();
    if (_sdkReady || _premiumOff) return Future.value();
    // A failed attempt must not latch: when the SDK did not come up, drop the
    // memoised future so the next call (any widget's initState, a resume, the
    // settings screen) tries again instead of returning the dead one.
    return _initFuture ??= _doInit().whenComplete(() {
      if (!_sdkReady && !_premiumOff) _initFuture = null;
    });
  }

  static Future<void> _doInit() async {
    if (_sdkReady || _premiumOff) return;
    try {
      final premium = await isPremiumUser();
      if (premium) {
        debugPrint('Premium user detected. Disabling all ad loading.');
        _premiumOff = true;
        _initialized = true;
        return;
      }

      final completer = Completer<void>();
      final params = ConsentRequestParameters();
      ConsentInformation.instance.requestConsentInfoUpdate(
        params,
        () {
          _loadAndShowConsentForm(completer);
        },
        (FormError error) async {
          debugPrint(
            'Consent request update failed: ${error.message}. '
            'Initializing anyway.',
          );
          await _initializeAds(0);
          completer.complete();
        },
      );
      await completer.future;
      _initialized = true;
    } catch (e) {
      // Platform channel unavailable (widget tests, desktop). Stay disabled.
      debugPrint('AdService init skipped: $e');
      _initialized = true;
    }
  }

  static void _loadAndShowConsentForm(Completer<void> completer) {
    ConsentForm.loadConsentForm(
      (ConsentForm consentForm) async {
        final status = await ConsentInformation.instance.getConsentStatus();
        if (status == ConsentStatus.required) {
          consentForm.show((FormError? formError) {
            if (formError != null) {
              debugPrint('Consent form error: ${formError.message}');
            }
            _loadAndShowConsentForm(completer);
          });
        } else {
          await _initializeAds(0);
          completer.complete();
        }
      },
      (FormError formError) async {
        debugPrint('Consent form load failed: ${formError.message}');
        await _initializeAds(0);
        completer.complete();
      },
    );
  }

  /// Whether the user must be offered a privacy options entry (settings).
  static Future<bool> get isConsentPrivacySettingsRequired async {
    if (!_initialized) return false;
    try {
      final status = await ConsentInformation.instance
          .getPrivacyOptionsRequirementStatus();
      return status == PrivacyOptionsRequirementStatus.required;
    } catch (_) {
      return false;
    }
  }

  /// Re-show the consent form so the user can change their choice.
  static void showConsentRevocationForm(BuildContext context) {
    ConsentForm.loadConsentForm(
      (ConsentForm consentForm) {
        consentForm.show((FormError? formError) {
          if (formError != null) {
            debugPrint('Revocation form show error: ${formError.message}');
          }
        });
      },
      (FormError formError) {
        debugPrint('Revocation form load error: ${formError.message}');
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              S(AppScope.of(context).lang).t('gizlilik_yuklenemedi'),
            ),
          ),
        );
      },
    );
  }

  static Future<bool> isPremiumUser() async {
    if (_isPremiumCacheLoaded) return _isPremiumCached;
    try {
      final prefs = await SharedPreferences.getInstance();
      _isPremiumCached =
          (prefs.getBool(IAPConfig.premiumStatusKey) ?? false) ||
          (prefs.getBool(IAPConfig.noAdsStatusKey) ?? false);
      _isPremiumCacheLoaded = true;
      return _isPremiumCached;
    } catch (e) {
      return _isPremiumCached;
    }
  }

  static void setPremiumCached(bool isPremium) {
    _isPremiumCached = isPremium;
    _isPremiumCacheLoaded = true;
  }

  /// Consent can come back false on the first check (the UMP state is not ready
  /// yet on a cold start) and a failed SDK init is usually transient. Either one
  /// used to end ad loading for the whole session, so re-check canRequestAds()
  /// and retry initialize with backoff; only a successful initialize sets
  /// _sdkReady, so a failed attempt never latches a "done" flag.
  static Future<void> _initializeAds(int attempt) async {
    if (_sdkReady) return;
    var allowed = false;
    try {
      allowed = await ConsentInformation.instance.canRequestAds();
    } catch (e) {
      debugPrint('canRequestAds: $e');
    }
    if (!allowed) {
      if (attempt < 4) {
        await Future<void>.delayed(Duration(seconds: 3 * (attempt + 1)));
        return _initializeAds(attempt + 1);
      }
      debugPrint('Ads: consent not granted after ${attempt + 1} checks');
      return;
    }
    try {
      await _initializeMobileAds();
    } catch (e) {
      debugPrint('MobileAds init failed: $e');
      if (attempt < 4) {
        await Future<void>.delayed(Duration(seconds: 3 * (attempt + 1)));
        return _initializeAds(attempt + 1);
      }
    }
  }

  static Future<void> _initializeMobileAds() async {
    final requestConfig = RequestConfiguration(
      ageRestrictedTreatment: AdConfig.tagForChildDirectedTreatment
          ? AgeRestrictedTreatment.child
          : AgeRestrictedTreatment.unspecified,
      maxAdContentRating: _maxAdContentRating(AdConfig.maxAdContentRating),
    );
    await MobileAds.instance.updateRequestConfiguration(requestConfig);
    await MobileAds.instance.initialize();
    _sdkReady = true;
    _loadAppOpen();
    _loadInterstitial();
    _loadRewarded();

    if (!_observerAdded) {
      WidgetsBinding.instance.addObserver(_AdLifecycleObserver());
      _observerAdded = true;
    }
  }

  static String _maxAdContentRating(String rating) {
    switch (rating.toUpperCase()) {
      case 'G':
        return MaxAdContentRating.g;
      case 'PG':
        return MaxAdContentRating.pg;
      case 'T':
        return MaxAdContentRating.t;
      case 'MA':
        return MaxAdContentRating.ma;
      default:
        return '';
    }
  }

  // ── Loading (with exponential backoff, 2s -> 64s max) ──

  static void _loadInterstitial() async {
    if (await isPremiumUser()) return;
    final unitId = AdConfig.interstitialAdUnitId;
    // Null means this build has no real unit: the placement is off, not a test ad.
    if (unitId == null) return;
    if (_isInterstitialLoading || _interstitial != null) return;
    _isInterstitialLoading = true;
    InterstitialAd.load(
      adUnitId: unitId,
      request: const AdRequest(nonPersonalizedAds: true),
      adLoadCallback: InterstitialAdLoadCallback(
        onAdLoaded: (ad) {
          _interstitial = ad;
          _isInterstitialLoading = false;
          _interstitialRetryDelay = 2;
        },
        onAdFailedToLoad: (error) {
          _isInterstitialLoading = false;
          _interstitial = null;
          debugPrint('Interstitial failed: $error');
          Future.delayed(
            Duration(seconds: _interstitialRetryDelay),
            _loadInterstitial,
          );
          _interstitialRetryDelay = (_interstitialRetryDelay * 2).clamp(2, 64);
        },
      ),
    );
  }

  static void _loadRewarded() async {
    if (await isPremiumUser()) return;
    final unitId = AdConfig.rewardedAdUnitId;
    if (unitId == null) return;
    if (_isRewardedLoading || _rewarded != null) return;
    _isRewardedLoading = true;
    RewardedAd.load(
      adUnitId: unitId,
      request: const AdRequest(nonPersonalizedAds: true),
      rewardedAdLoadCallback: RewardedAdLoadCallback(
        onAdLoaded: (ad) {
          _rewarded = ad;
          _isRewardedLoading = false;
          _rewardedRetryDelay = 2;
        },
        onAdFailedToLoad: (error) {
          _isRewardedLoading = false;
          _rewarded = null;
          debugPrint('Rewarded failed: $error');
          Future.delayed(Duration(seconds: _rewardedRetryDelay), _loadRewarded);
          _rewardedRetryDelay = (_rewardedRetryDelay * 2).clamp(2, 64);
        },
      ),
    );
  }

  static void _loadAppOpen() async {
    if (await isPremiumUser()) return;
    final unitId = AdConfig.appOpenAdUnitId;
    if (unitId == null) return;
    if (_isAppOpenLoading || _appOpen != null) return;
    _isAppOpenLoading = true;
    AppOpenAd.load(
      adUnitId: unitId,
      request: const AdRequest(nonPersonalizedAds: true),
      adLoadCallback: AppOpenAdLoadCallback(
        onAdLoaded: (ad) {
          _appOpen = ad;
          _isAppOpenLoading = false;
          _appOpenLoadTime = DateTime.now();
          _appOpenRetryDelay = 2;
        },
        onAdFailedToLoad: (error) {
          _isAppOpenLoading = false;
          _appOpen = null;
          debugPrint('AppOpen failed: $error');
          Future.delayed(Duration(seconds: _appOpenRetryDelay), _loadAppOpen);
          _appOpenRetryDelay = (_appOpenRetryDelay * 2).clamp(2, 64);
        },
      ),
    );
  }

  // ── Display API ──

  /// Show an app open ad (cold start or resume). Never shows within 30s of
  /// another fullscreen ad closing, per AdMob policy.
  static Future<void> showAppOpenAd() async {
    if (isTestEnv) return;
    if (await isPremiumUser() || _isAdShowing) return;
    if (!await _underDailyCap(_appopenCountKey, appOpenDailyCap)) return;
    final prefs = await SharedPreferences.getInstance();
    final lastMs = prefs.getInt(_lastAppOpenKey) ?? 0;
    if (DateTime.now().millisecondsSinceEpoch - lastMs <
        appOpenMinInterval.inMilliseconds) {
      return;
    }
    if (_lastFullScreenAdDismissedTime != null &&
        DateTime.now().difference(_lastFullScreenAdDismissedTime!) <
            const Duration(seconds: 30)) {
      return;
    }
    final expired =
        _appOpenLoadTime != null &&
        DateTime.now().difference(_appOpenLoadTime!) > const Duration(hours: 4);
    if (_appOpen != null && !expired) {
      _isAdShowing = true;
      _appOpen!.fullScreenContentCallback = FullScreenContentCallback(
        onAdDismissedFullScreenContent: (ad) {
          ad.dispose();
          _appOpen = null;
          _isAdShowing = false;
          _lastFullScreenAdDismissedTime = DateTime.now();
          _loadAppOpen();
        },
        onAdFailedToShowFullScreenContent: (ad, error) {
          ad.dispose();
          _appOpen = null;
          _isAdShowing = false;
          _loadAppOpen();
        },
      );
      _bumpDailyCount(_appopenCountKey);
      prefs.setInt(_lastAppOpenKey, DateTime.now().millisecondsSinceEpoch);
      _appOpen!.show();
    } else {
      _loadAppOpen();
    }
  }

  static void setPausedTime(DateTime? time) {
    _pausedTime = time;
  }

  static void showAppOpenAdOnResume() {
    if (_pausedTime != null) {
      final elapsed = DateTime.now().difference(_pausedTime!);
      if (elapsed.inSeconds > 15) {
        showAppOpenAd();
      }
    } else {
      showAppOpenAd();
    }
  }

  /// Show an interstitial at a natural transition point. Shows at most
  /// once per [interstitialMinInterval]; otherwise calls [onClosed] at once.
  static void showInterstitial({VoidCallback? onClosed}) async {
    if (await isPremiumUser() || _isAdShowing) {
      onClosed?.call();
      return;
    }
    if (_lastInterstitialShownTime != null &&
        DateTime.now().difference(_lastInterstitialShownTime!) <
            interstitialMinInterval) {
      onClosed?.call();
      return;
    }
    if (!await _underDailyCap(_interCountKey, interstitialDailyCap)) {
      onClosed?.call();
      return;
    }
    if (_interstitial != null) {
      _isAdShowing = true;
      final adToShow = _interstitial!;
      _lastInterstitialShownTime = DateTime.now();
      _bumpDailyCount(_interCountKey);
      adToShow.fullScreenContentCallback = FullScreenContentCallback(
        onAdDismissedFullScreenContent: (ad) {
          ad.dispose();
          _interstitial = null;
          _isAdShowing = false;
          _lastFullScreenAdDismissedTime = DateTime.now();
          _loadInterstitial();
          onClosed?.call();
        },
        onAdFailedToShowFullScreenContent: (ad, error) {
          ad.dispose();
          _interstitial = null;
          _isAdShowing = false;
          _loadInterstitial();
          onClosed?.call();
        },
      );
      adToShow.show();
    } else {
      _loadInterstitial();
      onClosed?.call();
    }
  }

  /// Show a rewarded ad. Always ask the user before calling this.
  static void showRewarded({
    required VoidCallback onReward,
    VoidCallback? onFailed,
    VoidCallback? onClosed,
  }) async {
    if (await isPremiumUser() || _isAdShowing) {
      onFailed?.call();
      return;
    }
    if (_rewarded != null) {
      _isAdShowing = true;
      final adToShow = _rewarded!;
      adToShow.fullScreenContentCallback = FullScreenContentCallback(
        onAdDismissedFullScreenContent: (ad) {
          ad.dispose();
          _rewarded = null;
          _isAdShowing = false;
          _lastFullScreenAdDismissedTime = DateTime.now();
          _loadRewarded();
          onClosed?.call();
        },
        onAdFailedToShowFullScreenContent: (ad, error) {
          ad.dispose();
          _rewarded = null;
          _isAdShowing = false;
          _loadRewarded();
          onClosed?.call();
        },
      );
      adToShow.show(
        onUserEarnedReward: (ad, reward) {
          onReward();
        },
      );
    } else {
      _loadRewarded();
      onFailed?.call();
    }
  }

  /// AdMob ad inspector (invoked via the settings version 7-tap).
  static void openAdInspector() {
    try {
      MobileAds.instance.openAdInspector((error) {
        if (error != null) {
          debugPrint('Ad Inspector error: ${error.message}');
        }
      });
    } catch (e) {
      debugPrint('Ad Inspector unavailable: $e');
    }
  }
}

/// Application lifecycle tracker for app open ads on resume.
class _AdLifecycleObserver extends WidgetsBindingObserver {
  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.paused) {
      AdService.setPausedTime(DateTime.now());
    } else if (state == AppLifecycleState.resumed) {
      AdService.showAppOpenAdOnResume();
    }
  }
}
