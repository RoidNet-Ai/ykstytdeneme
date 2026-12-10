/// The UI text table. Turkish is the language the questions are written in and
/// the default; Arabic and English are interface languages only, so the words
/// on screen come from here and the question text never does.
library;

enum AppLang { tr, ar, en }

/// The name of each language, written in that language, for the picker.
const kLangNames = <AppLang, String>{
  AppLang.tr: 'Türkçe',
  AppLang.ar: 'العربية',
  AppLang.en: 'English',
};

/// One Turkish sentence per key. Turkish is the source: every other language is
/// written from it, and a missing translation falls back to it rather than
/// showing a blank line or a raw key.
const kTr = <String, String>{};

/// Arabic text for the keys in [kTr].
const kAr = <String, String>{};

/// English text for the keys in [kTr].
const kEn = <String, String>{};

class S {
  const S(this.lang);

  final AppLang lang;

  /// The text for [key] in this language, or its Turkish text when the
  /// translation is missing, so a half-filled table never shows a blank label.
  String t(String key) {
    switch (lang) {
      case AppLang.ar:
        return kAr[key] ?? kTr[key] ?? key;
      case AppLang.en:
        return kEn[key] ?? kTr[key] ?? key;
      case AppLang.tr:
        return kTr[key] ?? key;
    }
  }
}
