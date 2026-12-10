/// What counts as Turkish text, for the guard that keeps user-visible words in
/// the string table. One copy, imported by every app's test suite, so the apps
/// cannot drift apart on what they consider Turkish.
library;

/// Letters only Turkish uses among the languages these apps ship.
const kTurkishLetters = 'çğıöşüÇĞİÖŞÜ';

final kTurkishLetter = RegExp('[$kTurkishLetters]');

/// Turkish chrome words spelled without any of those letters. The letter check
/// alone lets these through, and they are the words a screen is most likely to
/// hold: a button that says Kaydet is as untranslated as one that says Kaydet's
/// dotted cousin.
///
/// The list is deliberately ASCII-only: a word carrying ç, ğ, ı, ö, ş or ü is
/// already caught by the letter check, and listing it twice would only make the
/// two halves of the guard look different.
///
/// Whole-word and case-insensitive. Words that are also ordinary English are
/// left out on purpose (test, sure, son, on, var, bin, gun, ay), because a guard
/// that cries wolf gets switched off, and the ones left are the ones that carry
/// no other meaning in these apps.
const kTurkishWords = <String>{
  'ayar', 'ayarlar', 'kaydet', 'kaydedildi', 'kaydediliyor', 'kayit', 'kayitlar',
  'tamam', 'iptal', 'soru', 'sorular', 'cevap', 'cevaplar', 'cevabi', 'cevapla',
  'puan', 'puanlar', 'geri', 'ileri', 'evet', 'hayir', 'basla', 'baslangic',
  'bitir', 'bitis', 'sonraki', 'onceki', 'tekrar', 'devam', 'kapat', 'acik',
  'kapali', 'sil', 'ekle', 'duzenle', 'goster', 'gizle', 'yukle', 'indir',
  'paylas', 'giris', 'cikis', 'uye', 'uyelik', 'profil', 'hesap', 'sifre',
  'eposta', 'bildirim', 'bildirimler', 'dil', 'tema', 'karanlik', 'basarili',
  'basarisiz', 'hatali', 'dogru', 'yanlis', 'bos', 'dolu', 'toplam', 'sonuc',
  'sonuclar', 'deneme', 'denemeler', 'konu', 'konular', 'ders', 'dersler',
  'sinav', 'sinavlar', 'dakika', 'saniye', 'gunluk', 'hafta', 'haftalik',
  'yil', 'yillik', 'bugun', 'dun', 'yarin', 'simdi', 'yeni', 'eski', 'hepsi',
  'hic', 'yok', 'lutfen', 'tesekkurler', 'merhaba', 'hosgeldin', 'sec', 'secim',
  'secenek', 'secenekler', 'incele', 'oku', 'yaz', 'dinle', 'konus', 'pratik',
  'seviye', 'ilerleme', 'istatistik', 'ara', 'bul',
};

/// A Turkish word standing on its own. The boundary is spelled out rather than
/// left to \b, because \b counts a dotted letter as a word break.
final kTurkishWord = RegExp(
  '(^|[^A-Za-zÇĞİÖŞÜçğıöşü])(${kTurkishWords.join('|')})([^A-Za-zÇĞİÖŞÜçğıöşü]|\$)',
  caseSensitive: false,
);

/// True when a literal holds Turkish text: a Turkish letter anywhere, or one of
/// the words above standing on its own.
bool looksTurkish(String literal) =>
    kTurkishLetter.hasMatch(literal) || kTurkishWord.hasMatch(literal);

/// A literal, single or double quoted, on one line.
final _literals = <RegExp>[
  RegExp(r"'([^'\\]|\\.)*'"),
  RegExp('"([^"\\\\]|\\\\.)*"'),
];

/// Calls whose string argument is a key, not a word a user reads: the string
/// table's own lookups, and the storage keys the progress store keeps.
final _keyCall = RegExp(
  r'(\.t|\.f|\bt|\bf|tr|tx|setString|getString|setInt|getInt|setBool|getBool|'
  r'setDouble|getDouble|setStringList|getStringList|remove|containsKey)\s*\(\s*$',
);

/// The Turkish literals in one file's source, as (line number, literal). Keys,
/// storage keys and import paths are skipped: a key is not a word anyone reads,
/// and a path is not text at all.
List<(int, String)> turkishLiteralsIn(String source) {
  final out = <(int, String)>[];
  final lines = source.split('\n');
  for (var i = 0; i < lines.length; i++) {
    final line = lines[i];
    final trimmed = line.trimLeft();
    // A comment explains the code and an import names a file; neither is shown.
    if (trimmed.startsWith('//') || trimmed.startsWith('import ')) continue;
    for (final re in _literals) {
      for (final m in re.allMatches(line)) {
        final text = m.group(0)!;
        if (!looksTurkish(text)) continue;
        final before = line.substring(0, m.start);
        if (_keyCall.hasMatch(before)) continue;
        // A map key ('denemeler': ...) and an index lookup (j['denemeler']) are
        // names in the store's own JSON, not words on a screen.
        if (line.substring(m.end).trimLeft().startsWith(':')) continue;
        if (before.trimRight().endsWith('[')) continue;
        out.add((i + 1, text));
      }
    }
  }
  return out;
}
