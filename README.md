# YKS TYT Deneme

Turkish-only Flutter app: TYT Turkce and Matematik practice with explained answers, mini deneme with net, mistakes review and stats. Package: `com.roidnet.ykstytdeneme`.

Content is original (not OSYM/MEB questions). See `store/README.md`.

## RevenueCat keys
Public RevenueCat SDK keys (not secrets) are in `revenuecat.dart_defines.json`. Build with `flutter build ... --dart-define-from-file=revenuecat.dart_defines.json`; the code reads `RC_IOS_KEY` / `RC_ANDROID_KEY` via `String.fromEnvironment`. For CI, pass the same two values as dart-defines.
