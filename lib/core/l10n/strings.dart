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
const kTr = <String, String>{
  'ayarlar': 'Ayarlar',
  'pro_aktif': 'Pro aktif',
  'proya_gec': 'Pro\'ya geç',
  'pro_alt_aktif': 'Sınırsız deneme, yanlışlardan tekrar ve reklam kaldırma açık',
  'pro_alt_gec': 'Sınırsız deneme, yanlışlardan tekrar, tüm reklamlar kalkar',
  'reklam_gizlilik': 'Reklam gizlilik seçenekleri',
  'calisma_plani': 'Çalışma planı',
  'gunluk_soru_hedefi': 'Günlük soru hedefi',
  'sinav_tarihi': 'Sınav tarihi',
  'tarih_sec': 'Seçilmedi, dokun ve yılını seç',
  'tarih_ozel': ', senin girdiğin tarih',
  'tarih_osym': ', ÖSYM takvimi',
  'sifirla': 'Sıfırla',
  'gunluk_hatirlatici': 'Günlük hatırlatıcı',
  'saati_degistir': 'Saati değiştir',
  'gorunum': 'Görünüm',
  'sistem': 'Sistem',
  'acik': 'Açık',
  'koyu': 'Koyu',
  'uygulamayi_puanla': 'Uygulamayı puanla',
  'arkadaslarinla_paylas': 'Arkadaşlarınla paylaş',
  'diger_uygulamalarimiz': 'Diğer uygulamalarımız',
  'gizlilik_kosullar': 'Gizlilik ve koşullar',
  'gizlilik_politikasi': 'Gizlilik politikası',
  'kullanim_kosullari': 'Kullanım koşulları',
  'ilerlemeyi_sifirla': 'İlerlemeyi sıfırla',
  'tum_istatistikler_silinir': 'Tüm istatistikler bu cihazdan silinir',
  'sifirlansin_mi': 'İlerleme sıfırlansın mı?',
  'geri_alinamaz': 'Bu işlem geri alınamaz.',
  'vazgec': 'Vazgeç',
  'hakkinda': 'Hakkında',
  'dil': 'Dil',
};

/// Arabic text for the keys in [kTr].
const kAr = <String, String>{
  'ayarlar': 'الإعدادات',
  'pro_aktif': 'Pro مفعّل',
  'proya_gec': 'الانتقال إلى Pro',
  'pro_alt_aktif': 'اختبارات غير محدودة، وتكرار الأخطاء، وإزالة الإعلانات — كلها مفعّلة',
  'pro_alt_gec': 'اختبارات غير محدودة، وتكرار الأخطاء، وإزالة كل الإعلانات',
  'reklam_gizlilik': 'خيارات خصوصية الإعلانات',
  'calisma_plani': 'خطة الدراسة',
  'gunluk_soru_hedefi': 'هدف الأسئلة اليومي',
  'sinav_tarihi': 'تاريخ الامتحان',
  'tarih_sec': 'غير محدد، اضغط واختر السنة',
  'tarih_ozel': '، تاريخ أدخلته أنت',
  'tarih_osym': '، تقويم ÖSYM',
  'sifirla': 'تصفير',
  'gunluk_hatirlatici': 'تذكير يومي',
  'saati_degistir': 'تغيير الساعة',
  'gorunum': 'المظهر',
  'sistem': 'النظام',
  'acik': 'فاتح',
  'koyu': 'داكن',
  'uygulamayi_puanla': 'قيّم التطبيق',
  'arkadaslarinla_paylas': 'شارك مع أصدقائك',
  'diger_uygulamalarimiz': 'تطبيقاتنا الأخرى',
  'gizlilik_kosullar': 'الخصوصية والشروط',
  'gizlilik_politikasi': 'سياسة الخصوصية',
  'kullanim_kosullari': 'شروط الاستخدام',
  'ilerlemeyi_sifirla': 'تصفير التقدم',
  'tum_istatistikler_silinir': 'ستُحذف كل الإحصاءات من هذا الجهاز',
  'sifirlansin_mi': 'هل تُصفَّر التقدّم؟',
  'geri_alinamaz': 'لا يمكن التراجع عن هذا الإجراء.',
  'vazgec': 'إلغاء',
  'hakkinda': 'حول',
  'dil': 'اللغة',
};

/// English text for the keys in [kTr].
const kEn = <String, String>{
  'ayarlar': 'Settings',
  'pro_aktif': 'Pro active',
  'proya_gec': 'Go Pro',
  'pro_alt_aktif': 'Unlimited mock exams, mistakes review and all ads removed',
  'pro_alt_gec': 'Unlimited mock exams, mistakes review, all ads removed',
  'reklam_gizlilik': 'Ad privacy options',
  'calisma_plani': 'Study plan',
  'gunluk_soru_hedefi': 'Daily question goal',
  'sinav_tarihi': 'Exam date',
  'tarih_sec': 'Not set, tap to choose the year',
  'tarih_ozel': ', the date you entered',
  'tarih_osym': ', ÖSYM\'s calendar',
  'sifirla': 'Reset',
  'gunluk_hatirlatici': 'Daily reminder',
  'saati_degistir': 'Change the time',
  'gorunum': 'Appearance',
  'sistem': 'System',
  'acik': 'Light',
  'koyu': 'Dark',
  'uygulamayi_puanla': 'Rate the app',
  'arkadaslarinla_paylas': 'Share with friends',
  'diger_uygulamalarimiz': 'Our other apps',
  'gizlilik_kosullar': 'Privacy and terms',
  'gizlilik_politikasi': 'Privacy policy',
  'kullanim_kosullari': 'Terms of use',
  'ilerlemeyi_sifirla': 'Reset progress',
  'tum_istatistikler_silinir': 'All statistics are deleted from this device',
  'sifirlansin_mi': 'Reset progress?',
  'geri_alinamaz': 'This cannot be undone.',
  'vazgec': 'Cancel',
  'hakkinda': 'About',
  'dil': 'Language',
};
/// The lines that carry a number or a name: same keys, with {placeholders}.
const kTrFmt = <String, String>{
  'her_gun_saat': 'Her gün {t}',
  'paylas_metni':
      '{app}: TYT Türkçe, Matematik, Sosyal ve Fen soruları, açıklamalı çözümler ve deneme. {url}',
  'hakkinda_metin':
      'Sorular ve açıklamalar bu uygulama için özgün olarak hazırlanmıştır. Sınav yapısı ve tarihler ÖSYM açıklamalarına dayanır. Bu uygulama ÖSYM veya MEB ile bağlantılı değildir. Resmî duyurular için {url} adresine bak.',
};

const kArFmt = <String, String>{
  'her_gun_saat': 'كل يوم الساعة {t}',
  'paylas_metni':
      '{app}: أسئلة اللغة التركية والرياضيات والاجتماعيات والعلوم لامتحان TYT، مع حلول مشروحة واختبارات تجريبية. {url}',
  'hakkinda_metin':
      'الأسئلة والشروح أُعدّت أصلاً لهذا التطبيق. هيكل الامتحان ومواعيده تستند إلى إعلانات ÖSYM. هذا التطبيق غير مرتبط بـ ÖSYM أو MEB. راجع {url} للإعلانات الرسمية.',
};

const kEnFmt = <String, String>{
  'her_gun_saat': 'Every day at {t}',
  'paylas_metni':
      '{app}: TYT Turkish, Mathematics, Social Sciences and Science questions, explained solutions and mock exams. {url}',
  'hakkinda_metin':
      'The questions and explanations were written originally for this app. The exam structure and dates follow ÖSYM announcements. This app is not affiliated with ÖSYM or MEB. Check {url} for official announcements.',
};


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

  /// A line with {placeholders} filled from [args]. A missing argument leaves
  /// its placeholder in place rather than dropping the word, so the gap shows
  /// up in a test instead of in a sentence that quietly lost its number.
  String f(String key, Map<String, String> args) {
    final table = switch (lang) {
      AppLang.ar => kArFmt,
      AppLang.en => kEnFmt,
      AppLang.tr => kTrFmt,
    };
    var out = table[key] ?? kTrFmt[key] ?? key;
    for (final e in args.entries) {
      out = out.replaceAll('{${e.key}}', e.value);
    }
    return out;
  }
}
