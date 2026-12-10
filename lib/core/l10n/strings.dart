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
  'gun_seri': 'gün seri',
  'bugun_cozulen': 'bugün çözülen',
  'dogru_orani': 'doğru oranı',
  'derse_gore_calis': 'Derse göre çalış',
  'hizli_basla': 'Hızlı başla',
  'bugunun_plani': 'Bugünün planı',
  'yanlislarim': 'Yanlışlarım',
  'yanlis_yok': 'Şu an yanlış sorun yok',
  'karisik_sorular': 'Karışık sorular',
  'on_karisik_coz': '10 karışık soru çöz',
  'sinav_tarihin': 'Sınav tarihin',
  'tarihini_sec': 'Tarihini seç',
  'yil_sec_alt': 'Yıl seç, ÖSYM tarihi varsa otomatik gelir',
  'sinav_gunu': 'Sınav günü',
  'bugunun_tekrari': 'Bugünün tekrarı',
  'devam_et_baslik': 'Kaldığın yerden devam et',
  'en_zayif_konun': 'En zayıf konun',
  'zayif_yok': 'Birkaç soru çözünce zayıf konun burada çıkar',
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
  'gun_seri': 'يوم متتالٍ',
  'bugun_cozulen': 'المحلولة اليوم',
  'dogru_orani': 'نسبة الصواب',
  'derse_gore_calis': 'ادرس حسب المادة',
  'hizli_basla': 'ابدأ سريعًا',
  'bugunun_plani': 'خطة اليوم',
  'yanlislarim': 'أخطائي',
  'yanlis_yok': 'لا أسئلة خاطئة الآن',
  'karisik_sorular': 'أسئلة مختلطة',
  'on_karisik_coz': 'حل 10 أسئلة مختلطة',
  'sinav_tarihin': 'تاريخ امتحانك',
  'tarihini_sec': 'اختر تاريخك',
  'yil_sec_alt': 'اختر السنة؛ ويأتي تاريخ ÖSYM تلقائيًا إن وُجد',
  'sinav_gunu': 'يوم الامتحان',
  'bugunun_tekrari': 'مراجعة اليوم',
  'devam_et_baslik': 'أكمل من حيث توقفت',
  'en_zayif_konun': 'أضعف موضوع لديك',
  'zayif_yok': 'سيظهر أضعف موضوع لديك بعد حل بعض الأسئلة',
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
  'gun_seri': 'day streak',
  'bugun_cozulen': 'solved today',
  'dogru_orani': 'accuracy',
  'derse_gore_calis': 'Study by subject',
  'hizli_basla': 'Quick start',
  'bugunun_plani': 'Today\'s plan',
  'yanlislarim': 'My mistakes',
  'yanlis_yok': 'No wrong answers right now',
  'karisik_sorular': 'Mixed questions',
  'on_karisik_coz': 'Solve 10 mixed questions',
  'sinav_tarihin': 'Your exam date',
  'tarihini_sec': 'Choose your date',
  'yil_sec_alt': 'Pick the year; the ÖSYM date fills in if there is one',
  'sinav_gunu': 'Exam day',
  'bugunun_tekrari': 'Today\'s review',
  'devam_et_baslik': 'Continue where you left off',
  'en_zayif_konun': 'Your weakest topic',
  'zayif_yok': 'Your weakest topic shows up here after a few questions',
};
/// The lines that carry a number or a name: same keys, with {placeholders}.
const kTrFmt = <String, String>{
  'her_gun_saat': 'Her gün {t}',
  'paylas_metni':
      '{app}: TYT Türkçe, Matematik, Sosyal ve Fen soruları, açıklamalı çözümler ve deneme. {url}',
  'hakkinda_metin':
      'Sorular ve açıklamalar bu uygulama için özgün olarak hazırlanmıştır. Sınav yapısı ve tarihler ÖSYM açıklamalarına dayanır. Bu uygulama ÖSYM veya MEB ile bağlantılı değildir. Resmî duyurular için {url} adresine bak.',
  'bugunun_plani_alt': '{d} / {g} soru, sınav tarihine göre otomatik',
  'otuz_soru_alt': '30 soru, 35 dakika, net hesabı',
  'yanlis_coz': '{n} soruyu tekrar çöz',
  'yks_icin': 'YKS {y} (TYT) için',
  'gun_kaldi': '{d} gün kaldı',
  'tarih_ozel_alt': '{d}, senin girdiğin tarih',
  'tarih_osym_alt': '{d}, ÖSYM takvimi',
  'cozulen_dogru': '{d} / {t} soru doğru çözüldü',
  'tekrar_zamani': '{n} soru tekrar zamanı geldi',
  'devam_et_alt': '{t}, soru {i} / {n}',
  'zayif_kalic': '{c} (%{p} doğru), şimdi çalış',
};

const kArFmt = <String, String>{
  'her_gun_saat': 'كل يوم الساعة {t}',
  'paylas_metni':
      '{app}: أسئلة اللغة التركية والرياضيات والاجتماعيات والعلوم لامتحان TYT، مع حلول مشروحة واختبارات تجريبية. {url}',
  'hakkinda_metin':
      'الأسئلة والشروح أُعدّت أصلاً لهذا التطبيق. هيكل الامتحان ومواعيده تستند إلى إعلانات ÖSYM. هذا التطبيق غير مرتبط بـ ÖSYM أو MEB. راجع {url} للإعلانات الرسمية.',
  'bugunun_plani_alt': '{d} / {g} سؤالًا، تلقائيًا حسب تاريخ الامتحان',
  'otuz_soru_alt': '30 سؤالًا، 35 دقيقة، بحساب صافٍ',
  'yanlis_coz': 'أعد حل {n} سؤالًا',
  'yks_icin': 'لامتحان YKS {y} (TYT)',
  'gun_kaldi': 'بقي {d} يومًا',
  'tarih_ozel_alt': '{d}، التاريخ الذي أدخلته',
  'tarih_osym_alt': '{d}، تقويم ÖSYM',
  'cozulen_dogru': '{d} من {t} سؤالًا حُلّت صحيحة',
  'tekrar_zamani': 'حان وقت مراجعة {n} سؤالًا',
  'devam_et_alt': '{t}، السؤال {i} / {n}',
  'zayif_kalic': '{c} ({p}% صواب)، ادرس الآن',
};

const kEnFmt = <String, String>{
  'her_gun_saat': 'Every day at {t}',
  'paylas_metni':
      '{app}: TYT Turkish, Mathematics, Social Sciences and Science questions, explained solutions and mock exams. {url}',
  'hakkinda_metin':
      'The questions and explanations were written originally for this app. The exam structure and dates follow ÖSYM announcements. This app is not affiliated with ÖSYM or MEB. Check {url} for official announcements.',
  'bugunun_plani_alt': '{d} / {g} questions, set from your exam date',
  'otuz_soru_alt': '30 questions, 35 minutes, net scoring',
  'yanlis_coz': 'Redo {n} questions',
  'yks_icin': 'For YKS {y} (TYT)',
  'gun_kaldi': '{d} days left',
  'tarih_ozel_alt': '{d}, the date you entered',
  'tarih_osym_alt': '{d}, ÖSYM\'s calendar',
  'cozulen_dogru': '{d} of {t} questions solved correctly',
  'tekrar_zamani': '{n} questions are due for review',
  'devam_et_alt': '{t}, question {i} / {n}',
  'zayif_kalic': '{c} ({p}% correct), study now',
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
