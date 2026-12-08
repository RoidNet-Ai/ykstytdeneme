# YKS TYT Deneme

Turkish-only Flutter app: TYT Turkce, Matematik, Sosyal and Fen practice with explained answers, mini deneme with net, mistakes review and stats. Package: `com.roidnet.ykstytdeneme`.

Content (counted from assets/data/questions.json, 22,043 questions, unique ids): Turkce 5,605, Sosyal 6,106, Matematik 2,937, Fen 7,395. Free tier: 30% of every topic (at least 20 questions) with explanations, 25 practice answers a day, 1 mini deneme per day. Pro (weekly/monthly/yearly/lifetime) removes ads and unlocks unlimited deneme; the one-time remove_ads purchase removes ads only. Same RevenueCat products exist for all five.

Content is original (not OSYM/MEB questions). See `store/README.md`.

## RevenueCat keys
Public RevenueCat SDK keys (not secrets) are in `revenuecat.dart_defines.json`. Build with `flutter build ... --dart-define-from-file=revenuecat.dart_defines.json`; the code reads `RC_IOS_KEY` / `RC_ANDROID_KEY` via `String.fromEnvironment`. For CI, pass the same two values as dart-defines.
