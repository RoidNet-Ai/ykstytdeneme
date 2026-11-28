# Batch N5: hand-written, basic curriculum facts.
from fractions import Fraction as F
from math import comb, factorial
from content_math2 import mk

FEN_N5 = [
("Kimya","Aşağıdakilerden hangisi homojen bir karışımdır?","Tuzlu su",["Çamurlu su","Zeytinyağı-su karışımı","Salata","Kum-su karışımı"],"Tuzlu su her yerinde aynı özelliği gösterdiği için homojendir; diğerlerinde bileşenler ayrı ayrı görülür."),
("Kimya","Aşağıdakilerden hangisi heterojen bir karışımdır?","Çamurlu su",["Tuzlu su","Şekerli su","Hava","Çay"],"Çamurlu suda katı parçacıklar çözünmeden bulunur; karışım her yerinde aynı görünmez."),
("Kimya","Atomun çekirdeğinde hangi tanecikler bulunur?","Proton ve nötron",["Proton ve elektron","Nötron ve elektron","Yalnızca elektron","Yalnızca proton"],"Proton ve nötron çekirdekte, elektronlar ise çekirdek çevresindeki katmanlarda bulunur."),
("Kimya","Elektronun yükü nasıldır?","Negatiftir",["Pozitiftir","Yüksüzdür","Değişkendir","Sıfırdır"],"Proton pozitif, elektron negatif yüklüdür; nötron yüksüzdür."),
("Kimya","Katı bir maddenin sıvı hâle geçmeden doğrudan gaz hâle geçmesine ne ad verilir?","Süblimleşme",["Erime","Buharlaşma","Yoğuşma","Donma"],"Naftalin ve iyot gibi maddeler ısınınca sıvılaşmadan gaza geçer; buna süblimleşme denir."),
("Kimya","Gaz hâlindeki maddenin sıvı hâle geçmesine ne ad verilir?","Yoğuşma",["Buharlaşma","Erime","Donma","Süblimleşme"],"Soğuk bir bardağın dışında oluşan su damlaları, havadaki su buharının yoğuşmasıdır."),
("Kimya","Elektron vererek pozitif yüklü hâle gelen taneciğe ne ad verilir?","Katyon",["Anyon","İzotop","Molekül","Element"],"Elektron kaybeden atom pozitif yüklü iyon, yani katyon olur."),
("Biyoloji","Fotosentez sırasında açığa çıkan gaz hangisidir?","Oksijen",["Karbondioksit","Azot","Hidrojen","Metan"],"Fotosentezde su ayrışır ve oksijen gazı açığa çıkar."),
("Biyoloji","C vitamini eksikliğinde ortaya çıkan hastalık hangisidir?","Iskorbüt",["Raşitizm","Gece körlüğü","Kansızlık","Guatr"],"C vitamini eksikliği diş etlerinde kanama ve yara iyileşmesinde gecikmeyle görülen iskorbüte yol açar."),
("Biyoloji","D vitamini eksikliğinde çocuklarda görülen hastalık hangisidir?","Raşitizm",["Iskorbüt","Gece körlüğü","Kansızlık","Guatr"],"D vitamini kalsiyum emilimini sağlar; eksikliğinde kemik gelişimi bozulur ve raşitizm görülür."),
("Biyoloji","İyot eksikliğinde tiroit bezinin büyümesiyle ortaya çıkan hastalık hangisidir?","Guatr",["Raşitizm","Iskorbüt","Şeker hastalığı","Kansızlık"],"İyot tiroit hormonunun yapısında bulunur; eksikliğinde bez büyür ve guatr oluşur."),
("Biyoloji","Proteinlerin yapı taşı aşağıdakilerden hangisidir?","Amino asit",["Glikoz","Yağ asidi","Nükleotit","Vitamin"],"Proteinler amino asitlerin birleşmesiyle oluşur."),
("Biyoloji","Heyecan ve korku anında salgılanan hormon hangisidir?","Adrenalin",["İnsülin","Tiroksin","Büyüme hormonu","Östrojen"],"Adrenalin, böbrek üstü bezlerinden salgılanır; kalp atışını ve kan şekerini artırır."),
("Biyoloji","Balıkların solunum organı hangisidir?","Solungaç",["Akciğer","Deri","Soluk borusu","Hava kesesi"],"Balıklar suda çözünmüş oksijeni solungaçlarıyla alır."),
("Fizik","Eylemsizlik ilkesine göre net kuvvetin sıfır olduğu bir cisim ne yapar?","Hareket durumunu korur",["Mutlaka durur","Sürekli hızlanır","Yön değiştirir","Kütlesi artar"],"Net kuvvet sıfırsa durgun cisim durur, hareketli cisim sabit hızla doğrusal hareketini sürdürür."),
("Fizik","Newton’un üçüncü yasasına (etki-tepki) göre aşağıdakilerden hangisi doğrudur?","Etkiye eşit büyüklükte ve zıt yönde tepki oluşur",["Tepki her zaman etkiden büyüktür","Etki ve tepki aynı cisme etki eder","Tepki etkiyle aynı yöndedir","Tepki yalnızca hareketli cisimlerde olur"],"Etki ve tepki kuvvetleri eşit büyüklükte, zıt yönlüdür ve farklı cisimlere uygulanır."),
("Fizik","Sürtünme kuvvetinin yönü hareket yönüne göre nasıldır?","Harekete zıt yöndedir",["Hareketle aynı yöndedir","Harekete diktir","Yönü yoktur","Yukarı doğrudur"],"Sürtünme kuvveti hareketi engellemeye çalışır; bu yüzden harekete zıt yöndedir."),
("Fizik","Kütlesi 6 kg olan cismin ağırlığı kaç N’dur? (g = 10 m/s²)","60",["6","16","36","600"],"Ağırlık = m · g = 6 · 10 = 60 N."),
("Fizik","Düzlem aynada yansıma kanununa göre aşağıdakilerden hangisi doğrudur?","Gelme açısı yansıma açısına eşittir",["Gelme açısı yansıma açısından büyüktür","Gelme açısı yansıma açısından küçüktür","Açılar birbirinden bağımsızdır","Yansıma açısı hep 90° olur"],"Yansıma kanununa göre gelme açısı yansıma açısına eşittir; ışınlar normalle aynı düzlemdedir."),
("Fizik","Ampermetre devreye nasıl bağlanır?","Seri",["Paralel","Hem seri hem paralel","Devreye bağlanmaz","Yalnızca üretece paralel"],"Ampermetre akımı ölçtüğü için ölçülecek koldan geçen akımın içinden geçmesi gerekir; seri bağlanır."),
("Fizik","Voltmetre devreye nasıl bağlanır?","Paralel",["Seri","Hem seri hem paralel","Devreye bağlanmaz","Yalnızca anahtara seri"],"Voltmetre iki nokta arasındaki potansiyel farkı ölçtüğü için o noktalara paralel bağlanır."),
("Fizik","Mıknatıs aşağıdakilerden hangisini çeker?","Demir",["Bakır","Alüminyum","Plastik","Cam"],"Demir, nikel ve kobalt gibi maddeler mıknatıs tarafından çekilir."),
("Fizik","Isı enerjisinin SI birimi aşağıdakilerden hangisidir?","Joule",["Watt","Newton","Pascal","Volt"],"Isı da bir enerji türüdür; SI birimi joule (J)’dür."),
]

SOS_N5 = [
("Tarih","Kıbrıs Barış Harekâtı hangi yılda yapılmıştır?","1974",["1964","1968","1980","1983"],"Kıbrıs Barış Harekâtı Temmuz 1974’te gerçekleştirilmiştir."),
("Tarih","Türkiye NATO’ya hangi yılda üye olmuştur?","1952",["1945","1949","1955","1960"],"Türkiye 1952’de Yunanistan’la birlikte NATO’ya üye olmuştur."),
("Tarih","Demokrat Parti hangi yılda kurulmuştur?","1946",["1923","1930","1950","1960"],"Demokrat Parti 1946’da Celal Bayar, Adnan Menderes ve arkadaşlarınca kurulmuş, çok partili hayatın başlangıcı sayılmıştır."),
("Tarih","Osmanlı Devleti’nde kapitülasyonlar ilk kez hangi devlete verilmiştir?","Fransa",["İngiltere","Rusya","Almanya","İspanya"],"Kapitülasyonlar ilk kez 1535’te Kanuni döneminde Fransa’ya verilmiştir."),
("Tarih","Osmanlı Devleti’nin ilk büyük toprak kaybına yol açan antlaşma hangisidir?","Karlofça Antlaşması",["Küçük Kaynarca Antlaşması","Yaş Antlaşması","Bükreş Antlaşması","Edirne Antlaşması"],"1699’da imzalanan Karlofça Antlaşması ile Osmanlı Devleti ilk kez büyük çapta toprak kaybetmiştir."),
("Tarih","Fransız İhtilali hangi yılda başlamıştır?","1789",["1776","1799","1815","1848"],"Fransız İhtilali 1789’da başladı; özgürlük, eşitlik ve ulusal egemenlik fikirlerini yaydı."),
("Tarih","Amerikan Bağımsızlık Bildirgesi hangi yılda yayımlanmıştır?","1776",["1789","1763","1812","1865"],"Amerika’daki on üç koloni 1776’da bağımsızlıklarını ilan etti."),
("Tarih","Rönesans hareketi hangi ülkede başlamıştır?","İtalya",["Fransa","İngiltere","Almanya","İspanya"],"Rönesans 14. yüzyılda İtalya’da başlayıp Avrupa’ya yayıldı."),
("Tarih","Hareketli harflerle matbaayı Avrupa’da geliştiren kişi kimdir?","Gutenberg",["Newton","Galileo","Kopernik","Leonardo da Vinci"],"Gutenberg 15. yüzyılda hareketli metal harflerle matbaayı geliştirdi; bilgi daha geniş kitlelere ulaştı."),
("Tarih","Kristof Kolomb Amerika kıtasına hangi yılda ulaşmıştır?","1492",["1453","1487","1519","1571"],"Kolomb, İspanya adına çıktığı seferde 1492’de Amerika’ya ulaştı."),
("Coğrafya","Gece ile gündüzün eşit olduğu tarihlerden biri hangisidir?","21 Mart",["21 Haziran","21 Aralık","23 Nisan","1 Ocak"],"21 Mart ve 23 Eylül’de Güneş ışınları Ekvator’a dik gelir; gece ve gündüz eşittir."),
("Coğrafya","Akarsuyun denize döküldüğü yerde taşıdığı malzemeleri biriktirmesiyle oluşan şekle ne ad verilir?","Delta",["Kanyon","Vadi","Peneplen","Falez"],"Akarsu hızını kaybedince denize ulaştığında malzemeyi biriktirir ve delta ovası oluşur."),
("Coğrafya","Dünya’nın en soğuk kıtası hangisidir?","Antarktika",["Asya","Avrupa","Kuzey Amerika","Avustralya"],"Antarktika, kutup bölgesinde olduğu için en soğuk kıtadır."),
("Coğrafya","Türkiye’nin ilk entegre demir-çelik tesisi hangi ilde kurulmuştur?","Karabük",["İskenderun","Ereğli","İzmir","Kayseri"],"Türkiye’nin ilk entegre demir-çelik tesisi 1939’da Karabük’te kurulmuştur."),
("Felsefe","İlk filozof olarak kabul edilen ve ilk maddenin su olduğunu söyleyen düşünür kimdir?","Thales",["Anaksimenes","Herakleitos","Demokritos","Pisagor"],"Thales evrenin ilk maddesinin (arkhe) su olduğunu söyleyerek açıklamayı mitolojiden akla taşıdı."),
("Felsefe","Evrenin temel maddesinin ateş olduğunu savunan filozof kimdir?","Herakleitos",["Thales","Anaksimenes","Demokritos","Empedokles"],"Herakleitos, her şeyin sürekli değiştiğini ve temel maddenin ateş olduğunu savundu."),
("Din Kültürü","Kurban kesme olayında adı geçen Hz. İbrahim’in oğlu kimdir?","Hz. İsmail",["Hz. İshak","Hz. Yusuf","Hz. Musa","Hz. Yakup"],"Kurban Bayramı, Hz. İbrahim’in oğlu Hz. İsmail’i Allah’a teslimiyetle kurban etmeye hazırlanmasını anar."),
("Din Kültürü","Zebur hangi peygambere indirilmiştir?","Hz. Davud",["Hz. Musa","Hz. İsa","Hz. Muhammed","Hz. İbrahim"],"Tevrat Hz. Musa’ya, Zebur Hz. Davud’a, İncil Hz. İsa’ya, Kur’an Hz. Muhammed’e indirilmiştir."),
("Din Kültürü","Allah’tan peygamberlere vahiy getiren melek hangisidir?","Cebrail",["Mikail","İsrafil","Azrail","Münker"],"Vahiy meleği Cebrail’dir."),
]

TR_N5 = [
("Sözcükte Anlam","Aşağıdaki cümlelerin hangisinde “soğuk” sözcüğü mecaz anlamda kullanılmıştır?","Beni soğuk bir bakışla karşıladı.",["Soğuk su içtim.","Hava çok soğuktu.","Soğuk çorbayı ısıttı.","Buzdolabı yiyecekleri soğuk tutar."],"İlk cümlede “soğuk”, ilgisiz ve mesafeli anlamında kullanılmıştır; diğerlerinde sıcaklık bildirir."),
("Sözcükte Anlam","“İçini dökmek” deyiminin anlamı aşağıdakilerden hangisidir?","Derdini anlatıp rahatlamak",["Çok yemek yemek","Su içmek","Eşyaları boşaltmak","Sinirlenip bağırmak"],"“İçini dökmek”, bir kimseye dert ya da sırlarını anlatarak rahatlamak demektir."),
("Sözcükte Anlam","“Göz yummak” deyiminin anlamı aşağıdakilerden hangisidir?","Görmezden gelmek",["Uyumak","Dikkatle bakmak","Gözünü korumak","Göz kırpmak"],"“Göz yummak”, bir yanlışı ya da eksikliği bilerek görmezden gelmektir."),
("Sözcükte Anlam","“Sakla samanı, gelir zamanı.” atasözünün anlamı aşağıdakilerden hangisidir?","Bugün işe yaramayan şey ileride lazım olabilir.",["Saman çok değerlidir.","Her şey hemen harcanmalıdır.","Zamanı boşa harcamamak gerekir.","Hayvanlar iyi beslenmelidir."],"Atasözü, şimdilik gereksiz görünen şeylerin ileride işe yarayabileceğini anlatır."),
("Sözcükte Anlam","“Üzüm üzüme baka baka kararır.” atasözünün anlamı aşağıdakilerden hangisidir?","İnsan çevresindekilerden etkilenir.",["Üzümler güneşte olgunlaşır.","Herkes aynı işi yapmalıdır.","Bağ bakımı önemlidir.","Renkler zamanla değişir."],"Atasözü, insanların birlikte olduğu kişilerin huy ve davranışlarını benimsediğini anlatır."),
("Ses Bilgisi","“Sokakta” sözcüğünde hangi ses olayı vardır?","Ünsüz benzeşmesi",["Ünsüz yumuşaması","Ünlü düşmesi","Ünlü daralması","Ulama"],"“Sokak” sert ünsüzle (k) bittiği için “-da” eki “-ta” olmuştur; bu olaya ünsüz benzeşmesi denir."),
("Ses Bilgisi","“Bekliyor” sözcüğünde (bekle + -yor) hangi ses olayı vardır?","Ünlü daralması",["Ünlü düşmesi","Ünsüz benzeşmesi","Ünsüz yumuşaması","Ses türemesi"],"“Bekle-” fiilinin sonundaki “e” ünlüsü “-yor” ekinden önce daralarak “i” olmuştur."),
("Yazım Kuralları","Aşağıdaki cümlelerin hangisinde kesme işareti yanlış kullanılmıştır?","Kitap’ı masaya koydu.",["Ankara’ya gittik.","Ali’nin evi uzak.","1923’te kuruldu.","Atatürk’ü andık."],"Kesme işareti özel adlardan sonra gelen eklerde kullanılır; “kitap” cins isimdir, doğrusu “kitabı”dır."),
("Sözcük Türleri","Aşağıdaki cümlelerin hangisinde “çok” sözcüğü zarf olarak kullanılmıştır?","Bugün çok yoruldum.",["Çok kitap aldı.","Çok insan geldi.","Çok çocuk vardı.","Sepete çok elma koydu."],"İlk cümlede “çok”, “yoruldum” eylemini niteler; zarftır. Diğerlerinde isimleri niteleyen sıfattır."),
("Dil Bilgisi","Aşağıdakilerden hangisi sıfat tamlamasıdır?","Kırmızı elma",["Elma ağacı","Okulun bahçesi","Annemin eli","Bahçe kapısı"],"“Kırmızı elma”da ilk sözcük ikinciyi niteler; sıfat tamlamasıdır."),
("Dil Bilgisi","Aşağıdakilerden hangisi belirtili isim tamlamasıdır?","Okulun bahçesi",["Kırmızı elma","Güzel ev","Büyük bahçe","Yüksek dağ"],"“Okulun bahçesi”nde tamlayan “-ın”, tamlanan “-si” ekini almıştır; belirtili isim tamlamasıdır."),
("Paragraf","Çocuklar oyunla öğrenir. Oyun, onların dünyayı keşfetmesinin en doğal yoludur. Bu parçanın konusu aşağıdakilerden hangisidir?","Çocukların oyun yoluyla öğrenmesi",["Çocukların uyku düzeni","Oyuncak seçimi","Okul kuralları","Çocuk beslenmesi"],"Parça oyunun çocuklar için öğrenme yolu olduğunu anlatır."),
]

def _m():
    L = []
    def add(*a): L.append(mk(*a, seed=len(L) * 7459 + 47))
    add("İkinci Dereceden Denklemler","x² − 9 = 0 denkleminin kökleri toplamı kaçtır?",0,[-9,-3,3,9],"Kökler 3 ve −3’tür. Toplamları 0’dır.")
    add("Üslü Sayılar","(−3)² − 2³ işleminin sonucu kaçtır?",1,[-17,-1,5,17],"(−3)² = 9 ve 2³ = 8’dir. 9 − 8 = 1.")
    add("Köklü Sayılar","√16 + ∛27 işleminin sonucu kaçtır?",7,[5,6,8,43],"√16 = 4 ve ∛27 = 3’tür. Toplam 7.")
    add("Mutlak Değer","Sayı doğrusunda −3 ile 5 arasındaki uzaklık kaç birimdir?",8,[2,5,7,15],"Uzaklık |5 − (−3)| = 8 birimdir.")
    add("Ortalama","2, 4, 6, 8 ve x sayılarının aritmetik ortalaması 6 ise x kaçtır?",10,[8,9,11,12],"Toplam 5 · 6 = 30’dur. 2 + 4 + 6 + 8 = 20 olduğundan x = 10.")
    add("Ortalama","2, 9, 4, 7, 5 sayılarının ortancası (medyanı) kaçtır?",5,[4,7,9,2],"Sayılar sıralanınca 2, 4, 5, 7, 9 olur. Ortadaki sayı 5’tir.")
    add("İkinci Dereceden Denklemler","y = x² − 4x + 3 parabolünün alabileceği en küçük değer kaçtır?",-1,[-3,0,1,3],"Tepe noktasının apsisi x = 4/2 = 2’dir. y = 4 − 8 + 3 = −1.")
    add("Geometri","İç açıları 2x, 3x ve 4x olan üçgenin en küçük açısı kaç derecedir?",40,[20,60,80,90],"9x = 180° ⇒ x = 20°. En küçük açı 2x = 40°.")
    add("Geometri","Bir çemberde bir yayı gören merkez açı 80° ise aynı yayı gören çevre açı kaç derecedir?",40,[20,80,100,160],"Çevre açı, aynı yayı gören merkez açının yarısıdır: 80 / 2 = 40°.")
    add("Geometri","Kenarı 6 cm olan eşkenar üçgenin alanı kaç cm²’dir?","9√3",["6√3","12√3","18√3","9√2"],"Alan = a²√3 / 4 = 36√3 / 4 = 9√3 cm².")
    add("Geometri","Yarıçapı 2 cm, yüksekliği 5 cm olan silindirin hacmi kaç cm³’tür? (π = 3 alınız.)",60,[20,30,40,120],"V = π r² h = 3 · 4 · 5 = 60 cm³.")
    add("Sayı Dizileri","İlk terimi 5, ortak farkı 4 olan aritmetik dizinin 10. terimi kaçtır?",41,[39,40,45,49],"a₁₀ = 5 + 9 · 4 = 41.")
    add("Kombinasyon","C(6, 3) değeri kaçtır?",comb(6,3),[10,15,30,120],"C(6, 3) = 6 · 5 · 4 / (3 · 2 · 1) = 20.")
    add("Faktöriyel","5! / 3! işleminin sonucu kaçtır?",factorial(5)//factorial(3),[10,15,24,60],"5! / 3! = 5 · 4 = 20.")
    add("Olasılık","1’den 10’a kadar numaralanmış kartlardan rastgele çekilen kartın çift ya da 3’ün katı olma olasılığı kaçtır?",F(7,10),[F(1,2),F(3,5),F(4,5),F(9,10)],"Çiftler 2, 4, 6, 8, 10 ve 3’ün tek katları 3, 9 olmak üzere 7 kart uygundur. Olasılık 7/10.")
    add("Problemler","Bir sayının 1/3’ü 12 ise bu sayı kaçtır?",36,[4,24,48,60],"Sayı 12 · 3 = 36’dır.")
    add("Oran - Orantı","A / B = 2 / 3 ve B / C = 3 / 5 ise A / C kaçtır?",F(2,5),[F(1,3),F(2,3),F(3,5),F(5,2)],"A / C = (A / B) · (B / C) = 2/3 · 3/5 = 2/5.")
    add("Denklemler","3x + 2 = 17 ise x kaçtır?",5,[3,4,6,7],"3x = 15 ⇒ x = 5.")
    return L
MATH_N5 = _m()
