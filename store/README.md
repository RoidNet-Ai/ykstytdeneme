# Store notes

- Listing text: `fastlane/metadata/android/tr` (Google Play) and `fastlane/metadata/tr` (App Store), Turkish only.
- Screenshots: framed in store/screenshots (cream/ink/teal identity, 10 per store size, 7 app screens + 3 fact panels); regenerate raw renders with `flutter test --tags screenshots` when Flutter is available (frames reuse the Nov 30 renders; day counters and the unsolved-question count were retouched to non-expiring text: exam date and 22043).
- Content: `assets/data/questions.json`, built from `tools/content_tr.py`, `tools/content_math.py` with `tools/build_questions.py` (asserts every numeric answer).
- Facts used: YKS 2027 on 19-20 June 2027 (https://www.osym.gov.tr/yks-19-20-haziran-2027de-yapilacak); TYT has 40 Turkce, 40 Temel Matematik, 20 Sosyal, 20 Fen questions; four wrong answers cancel one correct.
- Not done yet: AdMob ids and RevenueCat (owner), Firebase files (registration workflow), Play/App Store assets upload.

## Monetization and Firebase (all keyless)
- RevenueCat: `--dart-define=RC_ANDROID_KEY=... --dart-define=RC_IOS_KEY=...`. Entitlements `pro` (weekly/monthly/yearly subs) and `no_ads` (one-time). Offerings `default` and `ad_removal`. Product ids in lib/core/config/iap_config.dart.
- AdMob units: dart-defines ADMOB_BANNER/INTERSTITIAL/APPOPEN_{ANDROID,IOS}. App ids: gradle property ADMOB_APP_ID_ANDROID, xcconfig ADMOB_APPLICATION_ID (both default to Google test ids).
- Firebase: build with `--dart-define=FIREBASE_ENABLED=true` once the owner adds config files. Init is guarded.
- Free tier: 1 mini deneme per day; Pro unlocks unlimited. Paywall shows renewal disclosure in Turkish.
- Store art: store/screenshots (play_*, ios_6_9_* at 1290x2796, feature_graphic_1024x500.png).
