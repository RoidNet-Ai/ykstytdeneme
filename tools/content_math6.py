# Hand-written varied TYT math, batch 6; answers computed in code.
from fractions import Fraction as F
from math import gcd, comb, factorial
from content_math2 import mk
M6 = []
def add(*a): M6.append(mk(*a, seed=len(M6) * 5563 + 11))

add("Problemler","Bir kitabın önce 1/4’ü, sonra kalanın 1/3’ü okunuyor. Geriye 60 sayfa kaldıysa kitap kaç sayfadır?",
    120,[90,100,150,180,240],"İlk okumadan sonra kalan 3/4’tür. Kalanın 1/3’ü okununca geriye 2/3 · 3/4 = 1/2 kalır. 60 sayfa kitabın yarısıdır, kitap 120 sayfadır.")
add("Problemler","Bir sınıftaki öğrencilerin 3/8’i kızdır. Sınıfta 15 kız varsa erkek öğrenci sayısı kaçtır?",
    25,[20,24,30,35,40],"Kız sayısı 15 ve bu sayı sınıfın 3/8’idir. Sınıf 15 · 8/3 = 40 kişidir. Erkekler 40 - 15 = 25 kişidir.")
add("Hareket Problemleri","Saatte 72 km hızla giden bir araç 150 dakikada kaç km yol alır?",
    180,[144,160,175,200,216],"150 dakika 2,5 saattir. Yol = 72 · 2,5 = 180 km.")
add("Hareket Problemleri","Bir araç gideceği yolun yarısını saatte 40 km, kalan yarısını saatte 60 km hızla gidiyor. Ortalama hızı saatte kaç km’dir?",
    48,[45,50,52,54,100],"Yarı yol d olsun. Süre d/40 + d/60 = 5d/120 = d/24. Toplam yol 2d olduğundan ortalama hız 2d / (d/24) = 48 km/sa.")
add("Yüzde Problemleri","Fiyatı 400 TL olan bir ürüne önce %25 zam, sonra %20 indirim yapılıyor. Son fiyat kaç TL olur?",
    400*125*80//10000,[300,380,400,420,450],"Zamdan sonra 400 · 1,25 = 500 TL olur. %20 indirimle 500 · 0,8 = 400 TL olur.")
add("Yüzde Problemleri","Bir sayının %40’ı 18 ise bu sayının %70’i kaçtır?",
    "31,5",["25","28","30","36","32"],"Sayı 18 / 0,4 = 45’tir. 45’in %70’i 31,5 olur.")
add("Oran - Orantı","Bir işi 6 işçi 10 günde bitiriyor. Aynı işi 4 işçi kaç günde bitirir?",
    15,[12,14,16,18,20],"İş miktarı 6 · 10 = 60 işçi-gündür. 4 işçi bu işi 60 / 4 = 15 günde bitirir.")
add("Oran - Orantı","a/b = 3/5 ve b = 20 ise a kaçtır?",
    12,[8,10,15,18,25],"a = 3/5 · 20 = 12.")
add("Sayılar","Ardışık üç tek sayının toplamı 57 ise en büyük sayı kaçtır?",
    21,[17,19,23,25,27],"Ortadaki sayı 57/3 = 19’dur. Sayılar 17, 19, 21 olur; en büyüğü 21’dir.")
add("Sayılar","İki sayının toplamı 30, farkı 8 ise büyük sayı kaçtır?",
    19,[11,15,16,22,23],"Büyük sayı (30 + 8) / 2 = 19’dur, küçük sayı 11’dir.")
add("EBOB - EKOK","12 ile 18’in EKOK’u kaçtır?",
    36,[6,24,48,72,216],"12 = 2²·3 ve 18 = 2·3². EKOK = 2²·3² = 36.")
add("EBOB - EKOK","Boyutları 24 cm ve 36 cm olan dikdörtgen biçimli bir zemin, kenarı tam sayı olan kareler kullanılarak boşluksuz döşenecektir. En az kaç kare gerekir?",
    6,[4,8,9,12,24],"En büyük kare kenarı EBOB(24, 36) = 12 cm’dir. (24/12) · (36/12) = 2 · 3 = 6 kare gerekir.")
add("Üslü Sayılar","2⁵ + 2⁴ işleminin sonucu kaçtır?",
    48,[24,32,36,64,96],"2⁵ = 32 ve 2⁴ = 16. Toplam 48.")
add("Köklü Sayılar","√50 + √18 işleminin sonucu aşağıdakilerden hangisine eşittir?",
    "8√2",["5√2","6√2","7√2","9√2","10√2"],"√50 = 5√2 ve √18 = 3√2. Toplam 8√2.")
add("Denklemler","3x - 7 = 2x + 5 denkleminin çözümü kaçtır?",
    12,[-12,2,5,7,10],"3x - 2x = 5 + 7, buradan x = 12.")
add("Denklemler","x + y = 14 ve x - y = 4 ise x · y kaçtır?",
    45,[28,36,40,50,56],"Taraf tarafa toplanırsa 2x = 18, x = 9; y = 5. Çarpım 45.")
add("Geometri","Bir üçgenin iki iç açısı 50° ve 70° ise üçüncü açısı kaç derecedir?",
    60,[40,50,70,80,120],"İç açılar toplamı 180°’dir. 180 - 50 - 70 = 60°.")
add("Geometri","Kenar uzunlukları 5 cm ve 12 cm olan dik üçgenin hipotenüsü kaç cm’dir?",
    13,[11,14,15,17,60],"Pisagor teoremine göre 5² + 12² = 25 + 144 = 169, hipotenüs √169 = 13 cm.")
add("Geometri","Kısa kenarı 6 cm, uzun kenarı 9 cm olan dikdörtgenin çevresi kaç cm’dir?",
    30,[15,27,36,45,54],"Çevre = 2 · (6 + 9) = 30 cm.")
add("Olasılık","Hilesiz bir zar atıldığında üst yüze gelen sayının asal olma olasılığı kaçtır?",
    "1/2",["1/3","1/6","2/3","5/6","1/4"],"Asal sayılar 2, 3 ve 5’tir; 6 durumdan 3’ü uygundur. Olasılık 3/6 = 1/2.")
add("Permütasyon","4 farklı kitap bir rafa kaç farklı biçimde sıralanabilir?",
    24,[12,16,20,48,64],"4! = 4 · 3 · 2 · 1 = 24.")
add("Kombinasyon","7 kişilik bir gruptan 3 kişilik bir ekip kaç farklı biçimde seçilebilir?",
    35,[21,30,42,70,210],"C(7, 3) = 7·6·5 / (3·2·1) = 35.")
add("Ortalama","Beş sayının aritmetik ortalaması 14’tür. Bu sayılara 20 eklenirse yeni ortalama kaç olur?",
    15,[14,16,17,18,20],"Toplam 5 · 14 = 70 olur. Yeni toplam 90, sayı adedi 6’dır. 90 / 6 = 15.")
add("Mutlak Değer","|x - 3| = 5 denkleminin çözüm kümesi aşağıdakilerden hangisidir?",
    "{-2, 8}",["{2, 8}","{-8, 2}","{-2, 5}","{3, 5}","{-5, 5}"],"x - 3 = 5 ise x = 8; x - 3 = -5 ise x = -2.")
add("Fonksiyonlar","f(x) = 2x² - 3 olduğuna göre f(3) kaçtır?",
    15,[3,9,12,18,21],"f(3) = 2 · 9 - 3 = 15.")
add("Kümeler","A kümesinin 5 elemanı varsa A’nın kaç alt kümesi vardır?",
    32,[10,16,25,31,64],"n elemanlı bir kümenin 2ⁿ alt kümesi vardır. 2⁵ = 32.")
add("Sayı Dizileri","3, 7, 11, 15, … aritmetik dizisinin 10. terimi kaçtır?",
    39,[35,37,40,41,43],"İlk terim 3, ortak fark 4. 10. terim 3 + 9 · 4 = 39.")
add("Yaş Problemleri","Anne 36, kızı 6 yaşındadır. Kaç yıl sonra anne kızının yaşının 3 katı olur?",
    9,[6,7,8,10,12],"x yıl sonra 36 + x = 3 · (6 + x) olur. 36 + x = 18 + 3x ve x = 9.")
add("Çarpanlara Ayırma","x² - 9 ifadesinin çarpanlara ayrılmış hâli aşağıdakilerden hangisidir?",
    "(x - 3)(x + 3)",["(x - 9)(x + 1)","(x - 3)²","(x + 3)²","(x - 9)(x + 9)","x(x - 9)"],"İki kare farkı özdeşliğinden x² - 9 = (x - 3)(x + 3).")
