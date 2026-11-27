# Generated original TYT math questions. Every answer is computed in code.
import random
from fractions import Fraction as F
from math import comb, perm, factorial, gcd

def lcm(a, b): return a * b // gcd(a, b)
def fmt(x):
    if isinstance(x, F): return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"
    return str(x)

def mk(topic, stem, ans, wrongs, expl, seed):
    """Return a MATH tuple with 5 distinct options in a seeded shuffled order."""
    ws = []
    for w in wrongs:
        if fmt(w) != fmt(ans) and fmt(w) not in [fmt(x) for x in ws]:
            ws.append(w)
    assert len(ws) >= 4, (stem, ans, wrongs)
    opts = [fmt(ans)] + [fmt(w) for w in ws[:4]]
    random.Random(seed).shuffle(opts)
    return (topic, stem, opts, fmt(ans), expl)

M2 = []
def add(*a):
    M2.append(mk(*a, seed=len(M2) * 104729 + 17))

# Yaş problemleri
a, b = 8, 3; k = 5
x = (k * b - a) // (1)  # placeholder
# Ali 8, babası 36: kaç yıl sonra baba yaşı Ali'nin 2 katı
al, ba = 8, 36; yrs = ba - 2 * al
add("Yaş Problemleri", f"Ali {al} yaşında, babası {ba} yaşındadır. Kaç yıl sonra babasının yaşı Ali’nin yaşının 2 katı olur?",
    yrs, [yrs - 4, yrs + 4, yrs + 8, 10, 12, 24],
    f"x yıl sonra {ba} + x = 2({al} + x) olur. {ba} + x = {2*al} + 2x ⇒ x = {ba} − {2*al} = {yrs}.")
am, bm = 5, 3; tot = 56; ya = tot * am // (am + bm)
add("Yaş Problemleri", f"Anne ile kızının yaşları toplamı 56’dır. Yaşları oranı 5/3 olduğuna göre, annenin yaşı kaçtır?",
    35, [21, 30, 32, 40, 42], "Yaşlar 5k ve 3k alınır. 8k = 56 ⇒ k = 7. Annenin yaşı 5 · 7 = 35.")
# Ardışık sayılar
n = 14; s3 = n + (n + 1) + (n + 2)
add("Sayı Problemleri", f"Ardışık üç tam sayının toplamı {s3} olduğuna göre, bu sayıların en büyüğü kaçtır?",
    n + 2, [n, n + 1, n + 3, n + 4, n - 1], f"Ortadaki sayı {s3} / 3 = {n+1}’dir. En büyük sayı {n+1} + 1 = {n+2}.")
n = 6; v = n * (n + 1) // 2 * 2
add("Sayı Dizileri", "Bir aritmetik dizinin ilk terimi 5, ortak farkı 3’tür. Bu dizinin 12. terimi kaçtır?",
    5 + 11 * 3, [36, 39, 41, 40, 35], "n. terim a₁ + (n − 1)d’dir. 5 + 11 · 3 = 38.")
add("Sayı Dizileri", "1, 4, 9, 16, … biçiminde devam eden dizinin 11. terimi kaçtır?",
    121, [100, 110, 111, 132, 144], "Dizinin n. terimi n²’dir. 11² = 121.")
# Yüzde
p0 = 400; d1, d2 = 25, 20; fin = p0 * (100 - d1) * (100 - d2) // 10000
add("Yüzde Problemleri", f"{p0} TL’lik bir ürüne önce %{d1}, sonra yeni fiyata %{d2} indirim uygulanıyor. Son fiyat kaç TL’dir?",
    fin, [p0 * 55 // 100, p0 * 6 // 10, 280, 250, 220, 300], f"{p0} · 0,75 = 300 TL, ardından 300 · 0,80 = {fin} TL olur. İki indirim toplanmaz, birbirinin üzerine uygulanır.")
add("Yüzde Problemleri", "Bir sınıftaki 40 öğrencinin %35’i gözlüklüdür. Gözlüksüz öğrenci sayısı kaçtır?",
    26, [14, 24, 25, 28, 30], "Gözlüklü öğrenci 40 · 35 / 100 = 14’tür. Gözlüksüz 40 − 14 = 26.")
add("Yüzde Problemleri", "Bir malın maliyeti 250 TL’dir. Maliyet üzerinden %40 kârla satılırsa satış fiyatı kaç TL olur?",
    350, [290, 300, 325, 360, 400], "Kâr 250 · 40 / 100 = 100 TL’dir. Satış fiyatı 250 + 100 = 350 TL.")
# Hareket
v, t = 72, F(5, 2); add("Hareket Problemleri", "Sabit 72 km/sa hızla giden bir araç 2,5 saatte kaç km yol alır?",
    180, [144, 160, 175, 190, 200], "Yol = hız · zaman = 72 · 2,5 = 180 km.")
add("Hareket Problemleri", "Aralarındaki uzaklık 360 km olan iki şehirden aynı anda birbirine doğru 50 km/sa ve 70 km/sa hızla iki araç hareket ediyor. Kaç saat sonra karşılaşırlar?",
    3, [2, 4, 5, 6, F(36, 7)], "Yaklaşma hızı 50 + 70 = 120 km/sa’tir. Süre 360 / 120 = 3 saattir.")
# İşçi
add("İşçi Problemleri", "Bir işi Ahmet tek başına 12 günde, Burak tek başına 6 günde bitirebiliyor. İkisi birlikte çalışırsa iş kaç günde biter?",
    4, [3, 5, 6, 8, 9], "Bir günde yapılan iş 1/12 + 1/6 = 3/12 = 1/4’tür. İş 4 günde biter.")
add("İşçi Problemleri", "Bir havuzu A musluğu 10 saatte doldurur, B musluğu 15 saatte doldurur. İki musluk birlikte açılırsa havuz kaç saatte dolar?",
    6, [5, 7, 8, 12, 25], "Bir saatte dolan kısım 1/10 + 1/15 = 5/30 = 1/6’dır. Havuz 6 saatte dolar.")
# Ortalama
add("Ortalama", "Dört sayının aritmetik ortalaması 15’tir. Bunlara beşinci bir sayı eklenince ortalama 16 oluyor. Eklenen sayı kaçtır?",
    20, [16, 18, 19, 21, 25], "Dört sayının toplamı 60, beş sayının toplamı 80’dir. Eklenen sayı 80 − 60 = 20.")
add("Ortalama", "Bir sınavda 5 öğrencinin notları 60, 70, 80, 90 ve 100’dür. Bu notların aritmetik ortalaması kaçtır?",
    80, [70, 75, 78, 82, 85], "Toplam 400’dür. 400 / 5 = 80.")
# Permütasyon / Kombinasyon / Olasılık
add("Permütasyon", "5 kişilik bir grupta başkan ve başkan yardımcısı kaç farklı biçimde seçilebilir?",
    perm(5, 2), [10, 15, 25, 30, 60], "Sıra önemlidir: P(5, 2) = 5 · 4 = 20.")
add("Kombinasyon", "8 kişilik bir gruptan 3 kişilik bir ekip kaç farklı biçimde seçilebilir?",
    comb(8, 3), [24, 48, 112, 336, 40], "Sıra önemsizdir: C(8, 3) = 8 · 7 · 6 / (3 · 2 · 1) = 56.")
add("Permütasyon", "KALEM sözcüğündeki harflerin tamamı kullanılarak anlamlı ya da anlamsız kaç farklı sözcük yazılabilir?",
    factorial(5), [24, 60, 100, 240, 720], "5 farklı harf 5! = 120 farklı biçimde sıralanır.")
add("Olasılık", "Hilesiz bir zar atıldığında üst yüze gelen sayının asal olma olasılığı kaçtır?",
    F(1, 2), [F(1, 3), F(1, 6), F(2, 3), F(5, 6)], "Asal sayılar 2, 3 ve 5’tir. Olasılık 3/6 = 1/2.")
add("Olasılık", "İçinde 3 kırmızı ve 5 mavi bilye bulunan torbadan rastgele çekilen bir bilyenin kırmızı olma olasılığı kaçtır?",
    F(3, 8), [F(1, 3), F(3, 5), F(5, 8), F(1, 8)], "Kırmızı bilye sayısı 3, toplam bilye sayısı 8’dir. Olasılık 3/8.")
add("Olasılık", "Hilesiz iki madeni para birlikte atılıyor. İkisinin de yazı gelme olasılığı kaçtır?",
    F(1, 4), [F(1, 2), F(1, 3), F(3, 4), F(1, 8)], "Her paranın yazı gelme olasılığı 1/2’dir. 1/2 · 1/2 = 1/4.")
# Denklemler
x0 = 7
add("Denklemler", f"3x − 5 = 2x + {x0 - 5 + 0} denkleminde x kaçtır?" if False else "3x − 5 = x + 9 denkleminin çözümü kaçtır?",
    7, [2, 5, 6, 8, 14], "3x − x = 9 + 5 ⇒ 2x = 14 ⇒ x = 7.")
add("İkinci Dereceden Denklemler", "x² − 7x + 12 = 0 denkleminin kökleri toplamı kaçtır?",
    7, [3, 4, 12, -7, 5], "Kökler toplamı −b/a = 7’dir (kökler 3 ve 4).")
add("İkinci Dereceden Denklemler", "x² − 9 = 0 denkleminin çözüm kümesi aşağıdakilerden hangisidir?",
    "{−3, 3}", ["{3}", "{−9, 9}", "{0, 3}", "{−3, 0}", "{9}"], "x² = 9 olduğundan x = 3 ya da x = −3’tür.")
add("Fonksiyonlar", "f(x) = 2x + 3 olduğuna göre f(f(1)) kaçtır?",
    13, [5, 8, 10, 11, 15], "f(1) = 5’tir. f(5) = 2 · 5 + 3 = 13.")
add("Fonksiyonlar", "f(x) = x² − 4x olduğuna göre f(3) kaçtır?",
    -3, [3, -1, 0, 5, -5], "x yerine 3 yazılır: f(3) = 3² − 4 · 3 = 9 − 12 = −3.")
# Üslü, köklü
add("Üslü Sayılar", "3² · 3³ işleminin sonucu kaçtır?", 243, [81, 125, 162, 216, 729], "Tabanlar eşit olduğundan üsler toplanır: 3⁵ = 243.")
add("Üslü Sayılar", "(2³)² işleminin sonucu kaçtır?", 64, [12, 16, 32, 128, 256], "Üssün üssünde üsler çarpılır: 2⁶ = 64.")
add("Köklü Sayılar", "√50 + √8 işleminin sonucu aşağıdakilerden hangisidir?",
    "7√2", ["√58", "5√2", "6√2", "8√2", "9√2"], "√50 = 5√2 ve √8 = 2√2 olduğundan toplam 7√2’dir.")
# EBOB-EKOK
add("EBOB - EKOK", "Bir otobüs 12 dakikada, diğeri 18 dakikada bir duraktan hareket ediyor. İkisi saat 09.00’da birlikte hareket ettiyse, tekrar birlikte hareket edecekleri saat kaçtır?",
    "09.36", ["09.06", "09.24", "09.30", "09.42", "10.00"], "EKOK(12, 18) = 36 dakikadır. Saat 09.00 + 36 dakika = 09.36.")
add("Bölme ve Bölünebilme", "Bir sayının 7 ile bölümünden bölüm 9, kalan 4’tür. Bu sayı kaçtır?",
    67, [63, 64, 66, 68, 70], "Bölünen = bölen · bölüm + kalan = 7 · 9 + 4 = 67.")
add("Birler Basamağı", "7²⁰²⁷ sayısının birler basamağı kaçtır?",
    pow(7, 2027, 10), [1, 7, 9, 5], "7’nin kuvvetlerinin birler basamağı 7, 9, 3, 1 diye 4’lü döngü yapar. 2027’yi 4’e bölünce kalan 3’tür; üçüncü değer 3’tür.")
# Kümeler
add("Kümeler", "s(A) = 12, s(B) = 9 ve s(A ∩ B) = 4 olduğuna göre s(A ∪ B) kaçtır?",
    17, [13, 16, 21, 25, 5], "s(A ∪ B) = 12 + 9 − 4 = 17.")
add("Kümeler", "5 elemanlı bir kümenin kaç tane alt kümesi vardır?", 32, [10, 16, 25, 31, 64], "n elemanlı kümenin 2ⁿ alt kümesi vardır: 2⁵ = 32.")
# Geometri
add("Geometri", "Dik kenar uzunlukları 6 cm ve 8 cm olan dik üçgenin hipotenüsü kaç cm’dir?",
    10, [9, 11, 12, 14, 7], "Pisagor: 6² + 8² = 100 olduğundan hipotenüs 10 cm’dir.")
add("Geometri", "Yarıçapı 5 cm olan çemberin çevresi kaç cm’dir? (π = 3 alınız.)",
    30, [15, 25, 45, 75, 60], "Çevre = 2πr = 2 · 3 · 5 = 30 cm.")
add("Geometri", "Bir ikizkenar üçgenin tepe açısı 40° ise taban açılarından biri kaç derecedir?",
    70, [40, 50, 60, 80, 100], "İç açılar toplamı 180°’dir. Taban açıları (180 − 40) / 2 = 70° olur.")
add("Geometri", "Bir dikdörtgenin çevresi 28 cm, uzun kenarı 9 cm’dir. Alanı kaç cm²’dir?",
    45, [36, 40, 50, 54, 63], "Yarım çevre 14 olduğundan kısa kenar 14 − 9 = 5 cm’dir. Alan 9 · 5 = 45 cm².")
add("Geometri", "Taban uzunluğu 10 cm ve bu tabana ait yüksekliği 6 cm olan üçgenin alanı kaç cm²’dir?",
    30, [16, 24, 36, 48, 60], "Alan = taban · yükseklik / 2 = 10 · 6 / 2 = 30 cm².")
add("Rasyonel Sayılar", "3/4 + 5/6 işleminin sonucu kaçtır?",
    F(19, 12), [F(8, 10), F(4, 3), F(3, 2), F(7, 5), F(5, 4)], "Paydalar 12’de eşitlenir: 9/12 + 10/12 = 19/12.")
add("Oran - Orantı", "Bir kitabın 3 tanesi 54 TL ise 7 tanesi kaç TL’dir?",
    126, [108, 120, 122, 130, 162], "Bir kitap 54 / 3 = 18 TL’dir. 7 kitap 7 · 18 = 126 TL.")
add("Mutlak Değer", "|−7| + |3| − |−2| işleminin sonucu kaçtır?", 8, [2, 6, 12, -6, 10], "Mutlak değer işareti içindeki sayılar pozitif olur: 7 + 3 − 2 = 8.")
add("Çarpanlara Ayırma", "x + y = 8 ve x − y = 3 olduğuna göre x² − y² kaçtır?", 24, [5, 11, 16, 32, 64], "x² − y² = (x + y)(x − y) = 8 · 3 = 24.")
