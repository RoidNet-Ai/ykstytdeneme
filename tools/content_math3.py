# Hand-written varied-style TYT math questions; answers are computed.
from fractions import Fraction as F
from math import comb, factorial, gcd
from content_math2 import mk
M3 = []
def add(*a): M3.append(mk(*a, seed=len(M3) * 6007 + 41))

# Mantık / günlük hayat problemleri
add("Problemler","Bir kafede çay 15 TL, simit 10 TL’dir. Ayşe 3 çay ve 2 simit, Mert 2 çay ve 4 simit aldı. İkisinin ödediği toplam tutar kaç TL’dir?",
    3*15+2*10+2*15+4*10, [135, 125, 145, 150, 115],
    "Ayşe 3 · 15 + 2 · 10 = 65 TL, Mert 2 · 15 + 4 · 10 = 70 TL öder. Toplam 65 + 70 = 135 TL.")
add("Problemler","Bir kitabın ilk gün 1/4’ü, ikinci gün kalanın 1/3’ü okunuyor. Kitabın okunmayan kısmı kaçta kaçıdır?",
    F(1,2), [F(1,3), F(2,3), F(5,12), F(3,4)],
    "İlk gün 1/4 okunur, 3/4 kalır. İkinci gün 3/4 · 1/3 = 1/4 okunur. Kalan 3/4 − 1/4 = 1/2.")
add("Problemler","Bir sınıfta kız öğrenci sayısı erkek öğrenci sayısının 2 katından 3 eksiktir. Sınıf mevcudu 30 ise erkek öğrenci sayısı kaçtır?",
    11, [9, 10, 12, 13, 19],
    "Erkek sayısı x olsun, kız 2x − 3 olur. x + 2x − 3 = 30 ⇒ 3x = 33 ⇒ x = 11.")
add("Problemler","Ahmet’in parasının yarısı ile Burak’ın parasının üçte biri eşittir. Ahmet’in 60 TL’si varsa Burak’ın kaç TL’si vardır?",
    90, [20, 40, 80, 100, 120],
    "Ahmet’in parasının yarısı 30 TL’dir. Burak’ın parası b ise b/3 = 30 ⇒ b = 90 TL.")
add("Problemler","Bir tren 360 km’lik yolun ilk yarısını 60 km/sa, ikinci yarısını 90 km/sa hızla alıyor. Trenin tüm yolu kaç saatte aldığı?",
    F(180,60)+F(180,90), [4, 5, 6, F(9,2), F(11,2)],
    "İlk 180 km için 180 / 60 = 3 saat, ikinci 180 km için 180 / 90 = 2 saat gerekir. Toplam 5 saat.")
add("Problemler","Bir havuzun 1/3’ü doludur. Havuza 40 litre su eklenince 1/2’si doluyor. Havuzun tamamı kaç litre alır?",
    240, [120, 160, 200, 280, 300],
    "1/2 − 1/3 = 1/6 havuz 40 litredir. Tamamı 40 · 6 = 240 litredir.")
add("Problemler","Bir telefonun fiyatına önce %20 zam yapılıp ardından yeni fiyatın %20’si kadar indirim yapılıyor. Son fiyat ilk fiyata göre nasıl değişmiştir?",
    "%4 azalmıştır", ["%0, değişmemiştir","%4 artmıştır","%2 azalmıştır","%20 artmıştır"],
    "Fiyat 100 ise 120 olur, sonra 120 · 0,8 = 96 olur. İlk fiyata göre %4 azalmıştır.")
add("Problemler","Bir koşucu 400 metrelik pistte 5 tur atıyor. Her tur 80 saniye sürdüğüne göre ortalama hızı kaç m/s’dir?",
    5, [4, 6, 8, F(16,3), 400], "Toplam yol 5 · 400 = 2000 m, süre 5 · 80 = 400 s. Hız 2000 / 400 = 5 m/s.")
add("Problemler","Ali’nin yaşı Veli’nin yaşının 3 katıdır. 6 yıl sonra Ali’nin yaşı Veli’nin yaşının 2 katı olacaktır. Veli şimdi kaç yaşındadır?",
    6, [3, 4, 5, 8, 9], "Veli v yaşındaysa Ali 3v’dir. 3v + 6 = 2(v + 6) ⇒ v = 6.")
add("Problemler","Bir mağazada 3 gömlek alana 1 gömlek bedava veriliyor. Gömlek tanesi 80 TL ise 8 gömlek için en az kaç TL ödenir?",
    6*80, [480, 560, 400, 640, 320],
    "Her 4 gömlekten 3’ü ödenir. 8 gömlek için 6 gömleğin parası ödenir: 6 · 80 = 480 TL.")
# Sayma / olasılık
add("Olasılık","İki hilesiz zar birlikte atılıyor. Üst yüzlerdeki sayıların toplamının 7 olma olasılığı kaçtır?",
    F(1,6), [F(1,12), F(1,36), F(7,36), F(1,3)], "Toplamı 7 olan 6 durum vardır: (1,6), (2,5), (3,4), (4,3), (5,2), (6,1). Toplam 36 durumdur. 6/36 = 1/6.")
add("Olasılık","1’den 20’ye kadar numaralanmış 20 karttan rastgele çekilen bir kartın 4’ün katı olma olasılığı kaçtır?",
    F(1,4), [F(1,5), F(1,2), F(3,10), F(1,20)], "4’ün katları 4, 8, 12, 16, 20’dir. 5 / 20 = 1/4.")
add("Olasılık","Torbada 4 kırmızı, 6 mavi top vardır. Geri koymadan arka arkaya 2 top çekiliyor. İkisinin de kırmızı olma olasılığı kaçtır?",
    F(4,10)*F(3,9), [F(4,25), F(2,5), F(1,3), F(1,5)], "İlk top kırmızı 4/10, ikincisi 3/9: 4/10 · 3/9 = 12/90 = 2/15.")
add("Kombinasyon","5 farklı pantolon ve 4 farklı gömleği olan biri, bir pantolon ve bir gömleği kaç farklı biçimde seçebilir?",
    20, [9, 10, 16, 25, 40], "Çarpma kuralı: 5 · 4 = 20.")
add("Permütasyon","1, 2, 3, 4 rakamları birer kez kullanılarak üç basamaklı kaç farklı sayı yazılabilir?",
    24, [12, 16, 18, 64, 81], "Yüzler basamağı için 4, onlar için 3, birler için 2 seçenek vardır: 4 · 3 · 2 = 24.")
add("Kombinasyon","Bir turnuvada 6 takım, her takım diğer takımlarla birer kez oynuyor. Toplam kaç maç oynanır?",
    comb(6,2), [12, 18, 30, 36, 6], "Her maç 2 takım gerektirir: C(6, 2) = 15.")
# Sayılar
add("Sayı Basamakları","İki basamaklı bir sayının rakamları toplamı 11’dir. Rakamlarının yeri değiştirilince sayı 27 artıyor. İlk sayı kaçtır?",
    47, [29, 38, 56, 65, 74], "Sayı 10a + b, yeni sayı 10b + a olsun. 9(b − a) = 27 ⇒ b − a = 3 ve a + b = 11 ⇒ a = 4, b = 7. Sayı 47’dir (74 − 47 = 27).")
add("Sayı Basamakları","Üç basamaklı en büyük çift doğal sayı ile iki basamaklı en küçük tek doğal sayının farkı kaçtır?",
    998-11, [988, 987-1, 989, 977, 998], "Üç basamaklı en büyük çift sayı 998, iki basamaklı en küçük tek sayı 11’dir. 998 − 11 = 987.")
add("Bölme ve Bölünebilme","Üç basamaklı 2A4 sayısı 9 ile tam bölünebiliyorsa A kaçtır?",
    3, [1, 2, 4, 6, 9], "Rakamlar toplamı 2 + A + 4 = 6 + A, 9’un katı olmalıdır. A = 3 için toplam 9 olur.")
add("Asal Sayılar","10 ile 30 arasında kaç tane asal sayı vardır?",
    6, [4, 5, 7, 8, 10], "11, 13, 17, 19, 23 ve 29 asaldır: 6 tane.")
add("Üslü Sayılar","2^10 sayısı aşağıdakilerden hangisine eşittir?",
    1024, [100, 512, 1000, 2048, 4096], "2^10 = 2^5 · 2^5 = 32 · 32 = 1024.")
add("Üslü Sayılar","(−2)³ + 3² işleminin sonucu kaçtır?", 1, [-17, -1, 5, 17, 13], "(−2)³ = −8 ve 3² = 9’dur. −8 + 9 = 1.")
add("Köklü Sayılar","√(49) · √(4) işleminin sonucu kaçtır?", 14, [11, 28, 196, 7, 9], "√49 = 7, √4 = 2; çarpım 14’tür.")
add("Rasyonel Sayılar","a = 2/3 ve b = 3/4 ise a · b − a ÷ b işleminin sonucu kaçtır?",
    F(2,3)*F(3,4)-F(2,3)/F(3,4), [F(1,2), F(7,18), F(-7,18), F(1,3), F(8,9)],
    "a · b = 1/2 ve a ÷ b = 2/3 · 4/3 = 8/9’dur. 1/2 − 8/9 = 9/18 − 16/18 = −7/18.")
add("Eşitsizlikler","2x − 3 < 7 eşitsizliğini sağlayan en büyük tam sayı kaçtır?",
    4, [3, 5, 6, 7, 10], "2x < 10 ⇒ x < 5. Eşitlik dahil olmadığından en büyük tam sayı 4’tür.")
add("Mutlak Değer","|x| < 3 koşulunu sağlayan kaç tam sayı vardır?", 5, [3, 4, 6, 7, 2], "−3 < x < 3 olduğundan x = −2, −1, 0, 1, 2: 5 tam sayı.")
add("Fonksiyonlar","f(x) = 3x − 1 ve g(x) = x + 2 ise (f ∘ g)(1) kaçtır?",
    8, [2, 5, 6, 9, 10], "g(1) = 3, f(3) = 3 · 3 − 1 = 8.")
add("Denklemler","Bir sayının 3 katının 4 fazlası, aynı sayının 5 katının 2 eksiğine eşittir. Bu sayı kaçtır?",
    3, [1, 2, 4, 5, 6], "3x + 4 = 5x − 2 ⇒ 6 = 2x ⇒ x = 3.")
add("İkinci Dereceden Denklemler","x² − 5x + 6 = 0 denkleminin kökleri çarpımı kaçtır?",
    6, [-6, 5, -5, 1, 11], "Kökler çarpımı c/a = 6’dır (kökler 2 ve 3).")
add("Geometri","Bir eşkenar üçgenin çevresi 36 cm ise bir kenarı kaç cm’dir?",
    12, [6, 9, 18, 24, 72], "Üç kenar eşit olduğundan 36 / 3 = 12 cm.")
add("Geometri","İç açıları 3x, 4x ve 5x olan üçgenin en büyük açısı kaç derecedir?",
    75, [45, 60, 70, 80, 90], "12x = 180° ⇒ x = 15°. En büyük açı 5 · 15 = 75°.")
add("Geometri","Kenar uzunluğu 5 cm olan bir karenin köşegeni ile aynı uzunlukta kenarı olan karenin alanı kaç cm²’dir?",
    50, [25, 40, 45, 75, 100], "Köşegen 5√2’dir. Bu uzunlukta kenarlı karenin alanı (5√2)² = 50 cm².")
add("Geometri","Bir dikdörtgenin kısa kenarı 6, köşegeni 10 cm’dir. Alanı kaç cm²’dir?",
    48, [36, 40, 60, 64, 80], "Uzun kenar √(10² − 6²) = 8 cm’dir. Alan 6 · 8 = 48 cm².")
add("Ortalama","5 sayının ortalaması 12’dir. Bunlardan biri atılınca kalan 4 sayının ortalaması 11 oluyor. Atılan sayı kaçtır?",
    16, [11, 12, 14, 15, 18], "Toplam 60, kalan toplam 44’tür. Atılan sayı 60 − 44 = 16.")
