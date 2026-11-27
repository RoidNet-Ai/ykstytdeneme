# Store notes

- Listing text: `fastlane/metadata/android/tr` (Google Play) and `fastlane/metadata/tr` (App Store), Turkish only.
- Screenshots: `flutter test --tags screenshots` writes real app renders to /tmp/yks_shots; framed copies are in `store/screenshots`.
- Content: `assets/data/questions.json`, built from `tools/content_tr.py`, `tools/content_math.py` with `tools/build_questions.py` (asserts every numeric answer).
- Facts used: YKS 2027 on 19-20 June 2027 (https://www.osym.gov.tr/yks-19-20-haziran-2027de-yapilacak); TYT has 40 Turkce, 40 Temel Matematik, 20 Sosyal, 20 Fen questions; four wrong answers cancel one correct.
- Not done yet: AdMob ids and RevenueCat (owner), Firebase files (registration workflow), Play/App Store assets upload.
