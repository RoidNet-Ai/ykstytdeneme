# More hand-written varied TYT math; every answer is computed in code.
from fractions import Fraction as F
from math import gcd, comb, factorial
from content_math2 import mk
M5 = []
def add(*a): M5.append(mk(*a, seed=len(M5) * 4421 + 7))

add("Problemler", "Bir alışverişte 3 kalem ve 2 defter 46 TL, 1 kalem ve 2 defter 34 TL’dir. Bir kalem kaç TL’dir?",
    (46-34)//2, [4, 5, 8, 10, 12],
    "İki denklemi çıkarınca 2 kalem = 46 - 34 = 12 TL, yani 1 kalem 6 TL bulunur.")
add("Problemler", "Bir manav elmayı kilosu 20 TL’den aldı, %30 kârla sattı. Satış fiyatı kilo başına kaç TL’dir?",
    20*13//10, [24, 25, 28, 30, 36],
    "Satış fiyatı alış fiyatının %130’udur. 20 · 1,3 = 26 TL.")
add("Problemler", "Bir depodaki suyun 2/5’i kullanıldığında geriye 90 litre kalıyor. Depodaki suyun ilk miktarı kaç litredir?",
    150, [120, 135, 180, 200, 225],
    "Geriye kalan 3/5’tir. 90 / (3/5) = 150 litredir.")
add("Problemler", "Bir sayının yarısının 3 fazlası, aynı sayının üçte birinin 9 fazlasına eşittir. Bu sayı kaçtır?",
    36, [18, 24, 30, 42, 48],
    "x/2 + 3 = x/3 + 9 olur. x/2 - x/3 = 6 ve x/6 = 6, yani x = 36’dır.")
add("Problemler", "Bir bisikletçi saatte 15 km hızla 2 saat, sonra saatte 20 km hızla 3 saat gidiyor. Ortalama hızı saatte kaç km’dir?",
    F(15*2+20*3, 5), [16, 17, 17.5, 18, 19],
    "Toplam yol 30 + 60 = 90 km, toplam süre 5 saattir. Ortalama hız 90 / 5 = 18 km/sa.")
add("Problemler", "Bir havuzun 1/3’ü doludur. 40 litre su eklenince havuzun yarısı doluyor. Havuzun tamamı kaç litre alır?",
    240, [120, 160, 200, 280, 300],
    "1/2 - 1/3 = 1/6 havuz 40 litredir. Tamamı 40 · 6 = 240 litredir.")
add("Problemler", "Bir sınıftaki öğrencilerin 3’erli sıralanmasında 2, 4’erli sıralanmasında 3 öğrenci artıyor. Sınıf 40’tan az olduğuna göre öğrenci sayısı en çok kaçtır?",
    35, [23, 26, 29, 32, 38],
    "N = 3a + 2 ve N = 4b + 3 olduğundan N + 1, hem 3’e hem 4’e bölünür; yani 12’nin katıdır. N + 1 = 36 için N = 35 (40’tan küçük en büyük değer).")
add("Rasyonel Sayılar", "1/2 + 1/3 + 1/6 toplamı kaçtır?",
    1, [F(5,6), F(7,6), 2, F(1,2)],
    "Ortak payda 6: 3/6 + 2/6 + 1/6 = 6/6 = 1.")
add("Rasyonel Sayılar", "3/4 : 3/8 işleminin sonucu kaçtır?",
    2, [F(1,2), F(9,32), 4, F(3,2)],
    "Bölme, ikinci kesrin tersiyle çarpmadır: 3/4 · 8/3 = 2.")
add("Rasyonel Sayılar", "0,25 + 0,75 · 2 işleminin sonucu kaçtır?",
    F(7,4), [1, F(3,2), 2, F(5,4)],
    "Önce çarpma: 0,75 · 2 = 1,5. Sonra toplama: 0,25 + 1,5 = 1,75 = 7/4.")
add("Üslü Sayılar", "2^5 / 2^2 işleminin sonucu kaçtır?",
    8, [4, 16, 32, 2],
    "Tabanlar aynı olduğunda üsler çıkarılır: 2^(5-2) = 2^3 = 8.")
add("Üslü Sayılar", "10^3 + 10^2 + 10 toplamı kaçtır?",
    1110, [1100, 1010, 1011, 111],
    "1000 + 100 + 10 = 1110.")
add("Köklü Sayılar", "√12 · √3 işleminin sonucu kaçtır?",
    6, [3, 4, 9, 36],
    "√12 · √3 = √36 = 6.")
add("Köklü Sayılar", "√(81) - √(49) işleminin sonucu kaçtır?",
    2, [4, 7, 9, 16],
    "√81 = 9 ve √49 = 7 olduğundan 9 - 7 = 2.")
add("Mutlak Değer", "|x - 3| = 5 denklemini sağlayan x değerlerinin toplamı kaçtır?",
    6, [-2, 8, 2, 10],
    "x - 3 = 5 veya x - 3 = -5; x = 8 veya x = -2. Toplam 8 + (-2) = 6.")
add("Mutlak Değer", "|-7| + |3| - |-2| işleminin sonucu kaçtır?",
    8, [6, 12, 2, 10],
    "7 + 3 - 2 = 8.")
add("Denklemler", "x + y = 10 ve 2x - y = 5 ise x kaçtır?",
    5, [3, 4, 6, 7],
    "Denklemleri taraf tarafa toplarsak 3x = 15, yani x = 5 bulunur.")
add("Denklemler", "3(x - 2) = 2x + 4 ise x kaçtır?",
    10, [2, 4, 6, 8],
    "3x - 6 = 2x + 4 olduğundan x = 10 bulunur.")
add("İkinci Dereceden Denklemler", "x² - 5x + 6 = 0 denkleminin kökleri toplamı kaçtır?",
    5, [-5, 6, 1, 11],
    "Kökler 2 ve 3’tür; toplamı 5’tir. (Köklerin toplamı = -b/a = 5.)")
add("İkinci Dereceden Denklemler", "x² - 49 = 0 denkleminin pozitif kökü kaçtır?",
    7, [-7, 49, 14, 5],
    "x² = 49 olduğundan x = 7 veya x = -7’dir. Pozitif kök 7’dir.")
add("Fonksiyonlar", "f(x) = 3x - 2 ise f(4) kaçtır?",
    10, [8, 12, 14, 6],
    "f(4) = 3 · 4 - 2 = 10.")
add("Fonksiyonlar", "f(x) = x² + 1 ise f(3) - f(2) kaçtır?",
    5, [4, 6, 3, 7],
    "f(3) = 10 ve f(2) = 5 olduğundan fark 5’tir.")
add("Ortalama", "Üç sayının ortalaması 10’dur. Bu sayılardan ikisi 8 ve 12 ise üçüncü sayı kaçtır?",
    10, [8, 9, 11, 12],
    "Toplam 30’dur. 30 - (8 + 12) = 10 bulunur.")
add("Ortalama", "Bir öğrencinin 4 sınavdan aldığı notlar 70, 80, 90 ve 60’tır. Ortalaması kaçtır?",
    75, [70, 72, 78, 80],
    "Toplam 300’dür. 300 / 4 = 75.")
add("Olasılık", "Bir zar atıldığında üst yüze çift sayı gelme olasılığı kaçtır?",
    F(1,2), [F(1,3), F(1,6), F(2,3), F(1,4)],
    "Çift sayılar 2, 4, 6’dır (3 tane). Olasılık 3/6 = 1/2.")
add("Olasılık", "İki madeni para atıldığında ikisinin de yazı gelme olasılığı kaçtır?",
    F(1,4), [F(1,2), F(1,3), F(3,4), F(1,8)],
    "Her bir paranın yazı gelme olasılığı 1/2’dir. 1/2 · 1/2 = 1/4.")
add("Permütasyon", "TATLI sözcüğünün harfleri ile (anlamlı ya da anlamsız) 5 harfli kaç farklı sözcük yazılabilir?",
    factorial(5)//2, [60, 120, 24, 30, 720],
    "5 harf vardır ve T harfi 2 kez geçer. 5! / 2! = 120 / 2 = 60.")
add("Geometri", "Bir karenin çevresi 36 cm ise alanı kaç cm²’dir?",
    81, [36, 72, 64, 100],
    "Kenar 36 / 4 = 9 cm’dir. Alan 9² = 81 cm².")
add("Geometri", "Bir eşkenar üçgenin çevresi 27 cm ise bir kenarı kaç cm’dir?",
    9, [3, 6, 12, 13.5],
    "Eşkenar üçgenin üç kenarı eşittir. 27 / 3 = 9 cm.")
add("Geometri", "Bir dairenin yarıçapı iki katına çıkarılırsa alanı kaç katına çıkar?",
    4, [2, 3, 6, 8],
    "Alan = π r². r yerine 2r yazınca π (2r)² = 4π r² olur; alan 4 katına çıkar.")
add("Sayı Basamakları", "Üç basamaklı en büyük sayı ile iki basamaklı en küçük sayının farkı kaçtır?",
    999-10, [990, 900, 889, 1009] , "999 - 10 = 989.")
