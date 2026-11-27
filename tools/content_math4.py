# Hand-written varied TYT math questions; every answer is computed in code.
from fractions import Fraction as F
from math import gcd, comb, factorial
from content_math2 import mk
M4 = []
def add(*a): M4.append(mk(*a, seed=len(M4) * 7919 + 13))
def lcm(a, b): return a * b // gcd(a, b)

# Yaş problemleri
a_now = 12
add("Problemler", "Baba 40, oğlu 12 yaşındadır. Kaç yıl sonra babanın yaşı oğlunun yaşının 2 katı olur?",
    40 - 2*12, [4, 6, 8, 12, 16],
    "x yıl sonra 40 + x = 2(12 + x) olur. 40 + x = 24 + 2x, buradan x = 16 bulunur. Kontrol: 56 = 2 · 28.")
add("Problemler", "Ali ile Veli’nin yaşları toplamı 30, farkı 6’dır. Küçük olanın yaşı kaçtır?",
    (30 - 6)//2, [10, 12, 14, 15, 18],
    "Büyük = (30 + 6) / 2 = 18, küçük = (30 - 6) / 2 = 12. Toplam ve fark bilindiğinde küçük sayı (toplam - fark) / 2’dir.")
# İşçi / havuz
add("Problemler", "Bir işi A tek başına 12 günde, B tek başına 6 günde bitirir. İkisi birlikte çalışırsa işi kaç günde bitirir?",
    1/(F(1,12)+F(1,6)) if False else F(1)/(F(1,12)+F(1,6)), [3, F(9,2), 6, 8, 18],
    "A günde işin 1/12’sini, B 1/6’sını yapar. Birlikte günde 1/12 + 2/12 = 3/12 = 1/4 yaparlar; iş 4 günde biter.")
add("Problemler", "Bir havuzu A musluğu 10 saatte doldurur, B musluğu 15 saatte doldurur. İki musluk birlikte açılırsa havuz kaç saatte dolar?",
    F(1)/(F(1,10)+F(1,15)), [5, 7, F(25,2), 12, 25],
    "Saatte A 1/10, B 1/15 doldurur. Birlikte 3/30 + 2/30 = 5/30 = 1/6 olur; havuz 6 saatte dolar.")
# Hareket
add("Problemler", "Saatte 50 km hızla giden bir araç 150 km yolu kaç saatte alır?",
    F(150, 50), [2, 4, 5, 6, 7],
    "Süre = yol / hız = 150 / 50 = 3 saattir.")
add("Problemler", "Birbirine 360 km uzaklıktaki iki şehirden aynı anda karşılıklı hareket eden iki araç saatte 50 km ve 70 km hızla gidiyor. Kaç saat sonra karşılaşırlar?",
    F(360, 50+70), [2, 4, 5, 6, F(7,2)],
    "Birbirine yaklaşma hızı 50 + 70 = 120 km/sa’tir. Karşılaşma süresi 360 / 120 = 3 saattir.")
# Yüzde, kâr-zarar
add("Problemler", "Bir mal %20 zararla 240 TL’ye satılıyor. Malın alış fiyatı kaç TL’dir?",
    300, [250, 288, 280, 320, 360],
    "Alış fiyatı x ise x · 0,8 = 240 olur. x = 240 / 0,8 = 300 TL’dir.")
add("Problemler", "Fiyatı 400 TL olan bir ürüne önce %25 indirim, sonra indirimli fiyat üzerinden %10 daha indirim yapılıyor. Son fiyat kaç TL’dir?",
    F(400)*F(3,4)*F(9,10), [270, 260, 280, 300, 250],
    "400 · 0,75 = 300 TL, sonra 300 · 0,9 = 270 TL. İki indirim toplanmaz, art arda uygulanır.")
add("Problemler", "Bir sınıfın %60’ı kızdır. Sınıfta 12 erkek öğrenci varsa sınıf mevcudu kaçtır?",
    30, [20, 24, 28, 32, 36],
    "Erkekler %40’tır. 12, mevcudun %40’ı olduğundan mevcut 12 / 0,4 = 30 olur.")
# Oran orantı
add("Problemler", "Bir sınıfta kız sayısının erkek sayısına oranı 3/5’tir. Sınıf mevcudu 40 ise kaç kız öğrenci vardır?",
    40*3//8, [12, 15, 18, 20, 24],
    "Kız : erkek = 3 : 5 olduğundan mevcudun 3/8’i kızdır. 40 · 3 / 8 = 15 kız öğrenci vardır.")
add("Problemler", "5 işçi bir işi 12 günde bitiriyor. Aynı işi 10 işçi kaç günde bitirir? (Tüm işçilerin verimi aynıdır.)",
    5*12//10, [3, 4, 5, 8, 24],
    "İşçi sayısı ile gün ters orantılıdır. 5 · 12 = 10 · x, x = 6 gündür.")
# EBOB EKOK
add("Bölme ve Bölünebilme", "12 ve 18 sayılarının EBOB’u ile EKOK’unun toplamı kaçtır?",
    gcd(12,18)+lcm(12,18), [30, 36, 38, 42, 48],
    "EBOB(12, 18) = 6, EKOK(12, 18) = 36’dır. Toplam 6 + 36 = 42 bulunur.")
add("Bölme ve Bölünebilme", "Boyları 48 cm ve 60 cm olan iki çubuk, aynı uzunlukta ve olabildiğince uzun parçalara hiç artmayacak şekilde bölünecektir. Parçalar kaç cm olmalıdır?",
    gcd(48,60), [6, 8, 10, 12, 24],
    "Parça uzunluğu 48 ve 60’ın en büyük ortak bölenidir. EBOB(48, 60) = 12 cm’dir.")
add("Bölme ve Bölünebilme", "İki zil, biri 4 dakikada bir, diğeri 6 dakikada bir çalıyor. Birlikte çaldıktan kaç dakika sonra yeniden birlikte çalarlar?",
    lcm(4,6), [10, 12, 18, 24, 36],
    "Birlikte çalma aralığı EKOK(4, 6) = 12 dakikadır.")
add("Bölme ve Bölünebilme", "Üç basamaklı en küçük 7’nin katı olan sayı kaçtır?",
    105, [100, 102, 104, 107, 112],
    "7 · 14 = 98 (iki basamaklı), 7 · 15 = 105. En küçük üç basamaklı 7’nin katı 105’tir.")
# Sayılar
add("Sayılar", "Ardışık üç tek sayının toplamı 63’tür. Bu sayıların en büyüğü kaçtır?",
    23, [19, 21, 25, 27, 29],
    "Ortadaki sayı 63 / 3 = 21’dir. Sayılar 19, 21, 23 olur; en büyüğü 23’tür.")
add("Sayılar", "Ardışık dört çift sayının toplamı 100’dür. En küçük sayı kaçtır?",
    22, [20, 24, 26, 28, 30],
    "Sayılar x, x+2, x+4, x+6 ise 4x + 12 = 100, x = 22 bulunur. Sayılar 22, 24, 26, 28’dir.")
add("Sayılar", "Rakamları toplamı 9 olan iki basamaklı en büyük çift sayı kaçtır?",
    90, [72, 54, 36, 18, 81],
    "Rakamları toplamı 9 olan iki basamaklı sayılar 18, 27, 36, 45, 54, 63, 72, 81, 90’dır. Bunların çift olanı içinde en büyüğü 90’dır.")
add("Sayılar", "Bir sayının 3 katının 5 fazlası 29’dur. Bu sayı kaçtır?",
    8, [6, 7, 9, 10, 11],
    "3x + 5 = 29 olur. 3x = 24, x = 8 bulunur.")
add("Sayılar", "x + y = 14 ve x - y = 4 ise x · y kaçtır?",
    ((14+4)//2)*((14-4)//2), [40, 42, 44, 48, 36],
    "x = (14 + 4) / 2 = 9, y = (14 - 4) / 2 = 5’tir. x · y = 45 bulunur.")
# Kümeler
add("Kümeler", "Bir sınıfta 30 öğrenciden 18’i futbol, 15’i basketbol oynuyor ve her öğrenci en az bir sporu yapıyor. Her iki sporu da yapan kaç öğrenci vardır?",
    18+15-30, [1, 2, 4, 5, 6],
    "Birleşim 30 olduğundan kesişim = 18 + 15 - 30 = 3 öğrencidir.")
add("Kümeler", "A = {1, 2, 3, 4} kümesinin kaç tane alt kümesi vardır?",
    2**4, [8, 12, 15, 24, 32],
    "n elemanlı bir kümenin 2^n alt kümesi vardır. 2^4 = 16 bulunur.")
add("Kümeler", "A kümesinin 5 elemanlı olduğu bilindiğine göre, A’nın boş küme dışındaki alt kümelerinin sayısı kaçtır?",
    2**5-1, [30, 32, 25, 15, 16],
    "5 elemanlı kümenin 2^5 = 32 alt kümesi vardır. Boş kümeyi çıkarınca 31 bulunur.")
# Üslü ve köklü
add("Üslü Sayılar", "2^3 · 2^4 işleminin sonucu kaçtır?",
    2**7, [64, 256, 32, 48, 512],
    "Tabanlar aynı olduğunda üsler toplanır: 2^(3+4) = 2^7 = 128.")
add("Üslü Sayılar", "(3^2)^3 işleminin sonucu kaçtır?",
    3**6, [243, 81, 27, 1458, 2187],
    "Üssün üssünde üsler çarpılır: 3^(2 · 3) = 3^6 = 729.")
add("Köklü Sayılar", "√50 + √18 işleminin sonucu aşağıdakilerden hangisidir?",
    "8√2", ["7√2", "6√2", "9√2", "√68"],
    "√50 = 5√2, √18 = 3√2’dir. Toplam 8√2 olur. √68 yanlıştır çünkü köklü sayılar kök içinde toplanmaz.")
# Denklem, eşitsizlik
add("Denklemler", "2x - 7 = 3x + 5 ise x kaçtır?",
    -12, [-2, 2, 12, 6, -6],
    "2x - 3x = 5 + 7 olduğundan -x = 12 olur. x = -12 bulunur.")
add("Eşitsizlikler", "3x - 5 < 10 eşitsizliğini sağlayan en büyük tam sayı kaçtır?",
    4, [3, 5, 6, 15, 2],
    "3x < 15 olur, x < 5 bulunur. x = 5 eşitsizliği sağlamaz; en büyük tam sayı 4’tür.")
# Ortalama / Permütasyon / Olasılık
add("Ortalama", "Beş sayının aritmetik ortalaması 12’dir. Bu sayılara 6 sayısı eklenirse yeni ortalama kaç olur?",
    F(5*12+6, 6), [10, 11, 12, 13, 9],
    "Sayıların toplamı 5 · 12 = 60’tır. 6 eklenince toplam 66 olur ve 6 sayı vardır; ortalama 66 / 6 = 11 olur.")
add("Olasılık", "Bir torbada 4 kırmızı ve 6 mavi bilye vardır. Rastgele çekilen bir bilyenin kırmızı olma olasılığı kaçtır?",
    F(4,10), [F(1,2), F(3,5), F(1,10), F(6,10)+F(1,10), F(2,3)],
    "Kırmızı bilye sayısı 4, toplam bilye sayısı 10’dur. Olasılık 4 / 10 = 2 / 5’tir.")
add("Permütasyon", "5 kişi bir sırada kaç farklı şekilde dizilebilir?",
    factorial(5), [25, 60, 100, 24, 720],
    "n kişi n! şekilde sıralanır. 5! = 5 · 4 · 3 · 2 · 1 = 120’dir.")
add("Kombinasyon", "10 kişilik bir gruptan 3 kişilik bir komite kaç farklı şekilde seçilebilir?",
    comb(10,3), [30, 90, 720, 100, 60],
    "Sıra önemli olmadığı için kombinasyon kullanılır: C(10, 3) = 10 · 9 · 8 / 6 = 120’dir.")
# Geometri
add("Geometri", "Bir dikdörtgenin kenar uzunlukları 6 cm ve 9 cm’dir. Çevresi kaç cm’dir?",
    2*(6+9), [15, 24, 54, 60, 36],
    "Çevre = 2 · (6 + 9) = 30 cm’dir. Alan ise 6 · 9 = 54 cm² olur.")
add("Geometri", "Bir ABC üçgeninde iki iç açı 50° ve 60° ise üçüncü açı kaç derecedir?",
    180-110, [60, 70, 80, 90, 130],
    "Üçgenin iç açıları toplamı 180°’dir. 180 - (50 + 60) = 70° bulunur.")
add("Geometri", "Dik kenarları 6 cm ve 8 cm olan dik üçgenin hipotenüsü kaç cm’dir?",
    10, [9, 11, 12, 14, 7],
    "Pisagor teoremine göre hipotenüs² = 6² + 8² = 36 + 64 = 100 olur. Hipotenüs = 10 cm’dir.")
add("Geometri", "Yarıçapı 5 cm olan bir dairenin çevresi kaç cm’dir? (π ≈ 3 alınız.)",
    2*3*5, [15, 25, 75, 45, 60],
    "Çevre = 2πr = 2 · 3 · 5 = 30 cm bulunur.")
