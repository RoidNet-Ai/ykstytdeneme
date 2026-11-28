# Hand-written varied TYT math, batch 7; answers computed in code.
from math import comb, factorial
from content_math2 import mk
M7 = []
def add(*a): M7.append(mk(*a, seed=len(M7) * 6007 + 13))

add("Geometri","Kenarları 6 cm ve 8 cm olan bir dikdörtgenin köşegeni kaç cm’dir?",
    10,[7,9,12,14,48],"Köşegen √(6² + 8²) = √100 = 10 cm.")
add("Geometri","Bir kenarı 7 cm olan karenin alanı kaç cm²’dir?",
    49,[14,28,42,56,64],"Alan = 7 · 7 = 49 cm².")
add("Geometri","Taban uzunluğu 10 cm, bu tabana ait yüksekliği 6 cm olan üçgenin alanı kaç cm²’dir?",
    30,[16,24,36,48,60],"Alan = taban · yükseklik / 2 = 10 · 6 / 2 = 30 cm².")
add("Geometri","Ayrıtları 3 cm, 4 cm ve 5 cm olan dikdörtgenler prizmasının hacmi kaç cm³’tür?",
    60,[12,47,50,94,120],"Hacim = 3 · 4 · 5 = 60 cm³.")
add("Geometri","Bir kenarı 4 cm olan küpün yüzey alanı kaç cm²’dir?",
    96,[16,48,64,72,144],"Küpün 6 yüzü vardır. Yüzey alanı 6 · 4² = 96 cm².")
add("Geometri","Yarıçapı 6 cm olan çemberin çevresi kaç cm’dir? (π = 3 alınız.)",
    36,[18,24,30,72,108],"Çevre = 2 · π · r = 2 · 3 · 6 = 36 cm.")
add("Geometri","Bir düzgün altıgenin bir kenarı 5 cm ise çevresi kaç cm’dir?",
    30,[10,25,35,40,60],"Düzgün altıgenin 6 kenarı eşittir. Çevre 6 · 5 = 30 cm.")
add("Geometri","Bir ikizkenar üçgende taban açılarından biri 40° ise tepe açısı kaç derecedir?",
    100,[40,60,80,90,140],"Taban açıları eşittir: 40° + 40° = 80°. Tepe açısı 180° - 80° = 100°.")
add("Geometri","Bir paralelkenarın ardışık iki açısının toplamı kaç derecedir?",
    180,[90,120,270,360,540],"Paralelkenarda komşu açılar bütünlerdir; toplamları 180°’dir.")
add("Problemler","Ali’nin parasının 2/5’i ile 30 TL’lik bir kitap alınabiliyor. Ali’nin parası kaç TL’dir?",
    75,[45,60,70,80,90],"Parasının 2/5’i 30 TL ise parası 30 · 5/2 = 75 TL’dir.")
add("Problemler","Bir musluk bir havuzu 12 saatte, başka bir musluk 4 saatte doldurabiliyor. İkisi birlikte açılırsa havuz kaç saatte dolar?",
    3,[2,4,5,6,8],"Saatte dolan kısım 1/12 + 1/4 = 1/3. Havuz 3 saatte dolar.")
add("Problemler","Bir sınavda 20 sorunun her doğrusu 5 puan, her yanlışı -2 puandır. Boş soru yoktur ve 58 puan alan biri kaç soruyu doğru yapmıştır?",
    14,[10,12,13,15,16],"Doğru sayısı d ise yanlış 20 - d. 5d - 2(20 - d) = 58, 7d = 98 ve d = 14.")
add("Problemler","Bir sayının 3 katının 5 fazlası 29 ise bu sayı kaçtır?",
    8,[6,7,9,10,12],"3x + 5 = 29 ise 3x = 24 ve x = 8.")
add("Problemler","3 işçi bir işi 8 günde bitiriyor. Aynı verimle çalışan 6 işçi aynı işi kaç günde bitirir?",
    4,[2,3,5,6,16],"İş 3 · 8 = 24 işçi-gündür. 6 işçi 24 / 6 = 4 günde bitirir.")
add("Yüzde Problemleri","Bir ürün 250 TL’ye alınıp 300 TL’ye satılıyor. Kâr yüzdesi kaçtır?",
    20,[10,15,25,30,50],"Kâr 50 TL’dir. Kâr yüzdesi 50 / 250 · 100 = %20.")
add("Yüzde Problemleri","Bir okuldaki 600 öğrencinin %35’i kız ise erkek öğrenci sayısı kaçtır?",
    390,[210,350,360,400,420],"Erkekler %65’tir. 600 · 0,65 = 390.")
add("Sayılar","Rakamları toplamı 9 olan en küçük iki basamaklı doğal sayı kaçtır?",
    18,[9,17,27,36,81],"Rakam toplamı 9 olan iki basamaklı sayılar 18, 27, 36, … ’dir. En küçüğü 18’dir.")
add("Sayılar","1’den 20’ye kadar (20 dâhil) olan doğal sayıların içinde kaç tane asal sayı vardır?",
    8,[6,7,9,10,11],"Asallar 2, 3, 5, 7, 11, 13, 17, 19’dur; toplam 8 tanedir.")
add("Bölme ve Bölünebilme","47A üç basamaklı sayısının 3 ile tam bölünebilmesi için A’nın alabileceği en büyük rakam kaçtır?",
    7,[3,5,6,8,9],"4 + 7 + A = 11 + A, 3’ün katı olmalıdır. A = 1, 4, 7 olur. En büyüğü 7’dir.")
add("Sayı Dizileri","2, 6, 18, 54, … dizisinin 5. terimi kaçtır?",
    162,[108,126,148,160,216],"Ortak çarpan 3’tür. 5. terim 54 · 3 = 162.")
add("Ortalama","Ortalaması 12 olan 6 sayının toplamı kaçtır?",
    72,[18,60,66,70,76],"Toplam = ortalama · adet = 12 · 6 = 72.")
add("Olasılık","Bir torbada 3 kırmızı ve 5 mavi top vardır. Rastgele çekilen bir topun kırmızı olma olasılığı kaçtır?",
    "3/8",["1/3","3/5","5/8","1/2","1/8"],"Toplam 8 top vardır, 3’ü kırmızıdır. Olasılık 3/8.")
add("Permütasyon","1, 2, 3 rakamlarıyla rakamları farklı üç basamaklı kaç sayı yazılabilir?",
    6,[3,4,8,9,27],"Üç farklı rakam 3! = 3 · 2 · 1 = 6 farklı biçimde sıralanır.")
add("Kombinasyon","5 kişilik bir gruptan 2 kişi seçilecektir. Kaç farklı seçim yapılabilir?",
    10,[5,8,12,20,25],"Sıra önemli olmadığı için C(5, 2) = (5 · 4) / (2 · 1) = 10 olur.")
add("Denklemler","2(x - 3) = x + 4 denkleminin çözümü kaçtır?",
    10,[1,6,7,8,14],"2x - 6 = x + 4 ise x = 10.")
add("Eşitsizlikler","2x - 5 < 7 eşitsizliğini sağlayan en büyük tam sayı kaçtır?",
    5,[3,4,6,7,12],"2x < 12 ise x < 6. En büyük tam sayı 5’tir.")
add("Mutlak Değer","|2x - 4| = 6 denkleminin çözüm kümesindeki sayıların toplamı kaçtır?",
    4,[-4,0,2,5,10],"2x - 4 = 6 ise x = 5; 2x - 4 = -6 ise x = -1. Toplam 4.")
