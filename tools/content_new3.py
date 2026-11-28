# Batch N3: hand-written, basic curriculum facts.
from fractions import Fraction as F
from math import comb, factorial, perm
from content_math2 import mk

FEN_N3 = [
("Kimya","Aynı periyotta soldan sağa doğru gidildikçe elementlerin atom numarası nasıl değişir?","Artar",["Azalır","Değişmez","Önce artar sonra azalır","Sıfır olur"],"Periyodik tablo atom numarasına göre dizilir; bir periyotta soldan sağa her elementte bir proton fazlası vardır."),
("Kimya","Su ve zeytinyağı karışımı hangi yöntemle ayrılır?","Ayırma hunisi ile",["Süzme ile","Eleme ile","Mıknatısla ayırma ile","Buharlaştırma ile"],"Birbirine karışmayan sıvılar yoğunluk farkından yararlanılarak ayırma hunisiyle ayrılır."),
("Kimya","Kum ve su karışımını ayırmak için hangi yöntem kullanılır?","Süzme",["Mıknatısla ayırma","Eleme","Damıtma","Kristallendirme"],"Çözünmeyen katı, süzgeç kâğıdında kalır; su ise geçer. Bu yüzden süzme uygundur."),
("Kimya","Tuzlu suyu damıtarak içilebilir su elde etmek hangi özellik farkına dayanır?","Kaynama noktası farkına",["Yoğunluk farkına","Mıknatıs çekimine","Tanecik boyutuna","Renk farkına"],"Su düşük sıcaklıkta buharlaşır, tuz geride kalır; buhar yoğunlaştırılınca saf su elde edilir."),
("Kimya","Asitlerin turnusol kâğıdı üzerindeki etkisi nasıldır?","Mavi turnusolu kırmızıya çevirir",["Kırmızı turnusolu maviye çevirir","Turnusol kâğıdını etkilemez","Her iki kâğıdı da yeşil yapar","Her iki kâğıdı da renksiz yapar"],"Asitler mavi turnusol kâğıdını kırmızıya çevirir; bazlar ise kırmızı turnusolu maviye çevirir."),
("Kimya","Bazlar için aşağıdakilerden hangisi doğrudur?","Ele kayganlık hissi verir",["Tadı ekşidir","pH değeri 7’den küçüktür","Mavi turnusolu kırmızı yapar","Metalle hidrojen gazı çıkarır"],"Bazlar acımsı tada sahiptir, ele kayganlık hissi verir ve pH değerleri 7’den büyüktür."),
("Kimya","Bir mol maddede yaklaşık kaç tane tanecik bulunur?","6,02 · 10²³",["3 · 10⁸","6,02 · 10²⁰","1,6 · 10⁻¹⁹","9,8 · 10⁰"],"Avogadro sayısı yaklaşık 6,02 · 10²³’tür; bir mol maddede bu kadar tanecik vardır."),
("Kimya","Aşağıdakilerden hangisi bir bileşiktir?","Su",["Oksijen","Altın","Azot","Demir"],"Su, hidrojen ve oksijen elementlerinin belli oranda birleşmesiyle oluşan bir bileşiktir."),
("Biyoloji","Mitoz bölünme sonunda oluşan yavru hücrelerin kromozom sayısı ana hücreye göre nasıldır?","Aynıdır",["Yarısıdır","İki katıdır","Dörtte biridir","Sıfırdır"],"Mitozda kromozom sayısı korunur; ana hücre 2n ise yavru hücreler de 2n’dir."),
("Biyoloji","Mayoz bölünme canlı vücudunda hangi hücrelerde gerçekleşir?","Eşey ana hücrelerinde",["Deri hücrelerinde","Kas hücrelerinde","Sinir hücrelerinde","Kemik hücrelerinde"],"Mayoz, eşey (gamet) oluşumunu sağlar ve eşey ana hücrelerinde gerçekleşir."),
("Biyoloji","Evrensel alıcı olarak kabul edilen kan grubu hangisidir?","AB Rh+",["0 Rh−","A Rh+","B Rh−","A Rh−"],"AB Rh+ kan grubunun alyuvarında anti-A, anti-B ve anti-Rh antikoru olmadığından her gruptan kan alabilir."),
("Biyoloji","Evrensel verici olarak kabul edilen kan grubu hangisidir?","0 Rh−",["AB Rh+","A Rh+","B Rh+","AB Rh−"],"0 Rh− alyuvarında A, B ve Rh antijeni bulunmadığı için her gruba verilebilir."),
("Biyoloji","Nefron hangi organın yapı ve görev birimidir?","Böbrek",["Karaciğer","Akciğer","Kalp","Mide"],"Nefronlar böbreğin süzme işlemini yapan yapı ve görev birimleridir."),
("Biyoloji","Solunum sisteminde gaz alışverişinin gerçekleştiği yapı hangisidir?","Alveol",["Bronş","Soluk borusu","Diyafram","Gırtlak"],"Akciğerdeki alveoller ince duvarlı kılcal damarlarla sarılıdır; O₂ ve CO₂ burada değişir."),
("Biyoloji","İnsülin hormonu hangi organ tarafından salgılanır?","Pankreas",["Karaciğer","Böbrek","Mide","Tiroit bezi"],"İnsülin pankreastaki Langerhans adacıklarından salgılanır ve kan şekerini düşürür."),
("Biyoloji","Hücresel solunumla ATP üretimi yapılan organel hangisidir?","Mitokondri",["Kloroplast","Ribozom","Koful","Lizozom"],"Mitokondri hücrenin enerji santralidir; organik besinlerin oksijenli solunumla yıkılmasıyla ATP üretir."),
("Biyoloji","Fotosentezin gerçekleştiği organel hangisidir?","Kloroplast",["Mitokondri","Golgi aygıtı","Lizozom","Çekirdekçik"],"Kloroplast klorofil taşır ve ışık enerjisini kullanarak glikoz sentezler."),
("Fizik","10 N’luk kuvvet bir cismi kuvvet doğrultusunda 5 m yer değiştirirse yapılan iş kaç J’dür?","50",["2","15","5","500"],"İş = kuvvet · yol = 10 · 5 = 50 J."),
("Fizik","100 J’lük iş 4 saniyede yapılırsa gücü kaç W’tır?","25",["4","50","400","104"],"Güç = iş / zaman = 100 / 4 = 25 W."),
("Fizik","Direnci 6 Ω olan bir iletkenden 2 A akım geçiyorsa uçları arasındaki potansiyel fark kaç V’tur?","12",["3","4","8","24"],"Ohm Yasası: V = I · R = 2 · 6 = 12 V."),
("Fizik","Durgun bir sıvıda derinlik arttıkça sıvı basıncı nasıl değişir?","Artar",["Azalır","Değişmez","Önce artar sonra azalır","Önce azalır sonra artar"],"Sıvı basıncı P = h · d · g bağıntısıyla derinlikle doğru orantılı olarak artar."),
("Fizik","Gölge oluşumu ışığın hangi özelliğinin sonucudur?","Doğrusal yayılması",["Kırılması","Yansıması","Soğurulması","Kırınımı"],"Işık homojen ortamda doğrusal yayılır; ışığın önüne konan saydam olmayan cisim gölge oluşturur."),
("Fizik","Ay tutulması sırasında Güneş, Dünya ve Ay’ın dizilişi nasıldır?","Dünya, Güneş ile Ay’ın arasındadır",["Ay, Güneş ile Dünya’nın arasındadır","Güneş, Dünya ile Ay’ın arasındadır","Üçü de dik açı yapar","Dünya, Güneş’ten uzaklaşır"],"Ay tutulmasında Dünya’nın gölgesi Ay’ın üzerine düşer; Dünya Güneş ile Ay’ın arasındadır."),
("Fizik","Isı alışverişinde ısı akışı hangi yönde olur?","Sıcak cisimden soğuk cisme",["Soğuk cisimden sıcak cisme","Her iki yönde eşit","Akış hiç olmaz","Büyük cisimden küçük cisme"],"Isı kendiliğinden her zaman sıcaklığı yüksek olandan düşük olana doğru akar."),
]

SOS_N3 = [
("Tarih","Balkan Savaşları hangi yıllar arasında yaşanmıştır?","1912-1913",["1908-1909","1914-1918","1919-1922","1877-1878"],"Birinci Balkan Savaşı 1912’de, İkinci Balkan Savaşı 1913’te yaşanmıştır."),
("Tarih","II. Meşrutiyet hangi yılda ilan edilmiştir?","1908",["1876","1909","1913","1918"],"II. Abdülhamid, 1908’de Kanun-ı Esasi’yi yeniden yürürlüğe koyarak II. Meşrutiyet’i ilan etti."),
("Tarih","Osmanlı Devleti’nin ilk anayasası hangisidir?","Kanun-ı Esasi",["Sened-i İttifak","Tanzimat Fermanı","Islahat Fermanı","Teşkilat-ı Esasiye"],"Kanun-ı Esasi 1876’da ilan edilen ilk Osmanlı anayasasıdır."),
("Tarih","Malazgirt Savaşı’nda Bizans İmparatoru’nu esir alan Selçuklu sultanı kimdir?","Alp Arslan",["Melikşah","Tuğrul Bey","Çağrı Bey","Kılıç Arslan"],"Alp Arslan, 1071’de Malazgirt’te Bizans İmparatoru Romanos Diogenes’i yenip esir aldı."),
("Tarih","1187’de Kudüs’ü Haçlılardan geri alan komutan kimdir?","Selahaddin Eyyubi",["Nureddin Zengi","Baybars","Alp Arslan","Kılıç Arslan"],"Selahaddin Eyyubi, 1187’deki Hıttin Savaşı’ndan sonra Kudüs’ü Haçlılardan geri aldı."),
("Tarih","Lale Devri hangi Osmanlı padişahı döneminde yaşanmıştır?","III. Ahmed",["II. Mustafa","IV. Murad","II. Selim","I. Abdülhamid"],"Lale Devri, Pasarofça Antlaşması’ndan sonra III. Ahmed döneminde (1718-1730) yaşanmıştır."),
("Tarih","Nizam-ı Cedid ordusunu hangi padişah kurmuştur?","III. Selim",["II. Mahmud","Abdülmecid","IV. Murad","III. Mustafa"],"III. Selim, Avrupa tarzı modern ordu olarak Nizam-ı Cedid’i kurdu."),
("Tarih","Yeniçeri Ocağı hangi olayla ve hangi padişah döneminde kaldırılmıştır?","Vaka-i Hayriye, II. Mahmud",["Vaka-i Hayriye, III. Selim","Kabakçı İsyanı, II. Mahmud","Vaka-i Vakvakiye, IV. Murad","Çaldıran Savaşı, Yavuz Selim"],"Yeniçeri Ocağı 1826’da II. Mahmud döneminde Vaka-i Hayriye ile kaldırılmıştır."),
("Tarih","Cumhuriyet döneminin ilk başbakanı kimdir?","İsmet İnönü",["Fethi Okyar","Rauf Orbay","Kazım Özalp","Celal Bayar"],"İsmet İnönü, 1923’te kurulan ilk Cumhuriyet hükümetinin başbakanıdır."),
("Tarih","“Milletin istiklalini yine milletin azim ve kararı kurtaracaktır.” ilkesi hangi belgede yer alır?","Amasya Genelgesi",["Misak-ı Millî","Teşkilat-ı Esasiye Kanunu","Lozan Antlaşması","Sevr Antlaşması"],"Bu ilke 1919’da yayımlanan Amasya Genelgesi’nde yer alır; Millî Mücadele’nin gerekçesini ve yöntemini belirler."),
("Coğrafya","Türkiye’nin en yüksek dağı hangisidir?","Ağrı Dağı",["Erciyes Dağı","Uludağ","Kaçkar Dağı","Süphan Dağı"],"Ağrı Dağı yaklaşık 5137 m yüksekliğiyle Türkiye’nin en yüksek dağıdır."),
("Coğrafya","Dünya’nın en büyük okyanusu hangisidir?","Büyük Okyanus",["Atlas Okyanusu","Hint Okyanusu","Arktik Okyanusu","Güney Okyanusu"],"Büyük Okyanus (Pasifik) Dünya’nın en büyük ve en derin okyanusudur."),
("Coğrafya","Dünya’nın en yüksek dağı hangisidir?","Everest",["K2","Kilimanjaro","Mont Blanc","Elbruz"],"Everest Dağı yaklaşık 8849 m ile deniz seviyesinden ölçülen en yüksek dağdır."),
("Coğrafya","Çukurova hangi coğrafi bölgemizde yer alır?","Akdeniz Bölgesi",["Ege Bölgesi","Marmara Bölgesi","İç Anadolu Bölgesi","Karadeniz Bölgesi"],"Çukurova, Adana ve çevresindeki verimli ova olup Akdeniz Bölgesi’ndedir."),
("Coğrafya","Dünya’nın en büyük kıtası hangisidir?","Asya",["Afrika","Kuzey Amerika","Avrupa","Güney Amerika"],"Asya yaklaşık 44 milyon km² ile hem yüzölçümü hem nüfus bakımından en büyük kıtadır."),
("Felsefe","Platon’un Atina’da kurduğu felsefe okulunun adı nedir?","Akademia",["Lykeion","Stoa","Bahçe","Elea"],"Platon, M.Ö. 387 civarında Atina’da Akademia’yı kurmuştur."),
("Felsefe","Aristoteles’in Atina’da kurduğu okulun adı nedir?","Lykeion",["Akademia","Stoa","Bahçe","Elea"],"Aristoteles, Atina’da Lykeion adlı okulu kurmuştur."),
("Felsefe","Mantığı sistemli bir bilim olarak ilk kez ortaya koyan filozof kimdir?","Aristoteles",["Sokrates","Platon","Thales","Herakleitos"],"Aristoteles, çıkarım ve kıyas kurallarını sistemleştirerek mantığın kurucusu sayılır."),
("Din Kültürü","Kur’an-ı Kerim kaç sûreden oluşur?","114",["99","110","120","124"],"Kur’an-ı Kerim 114 sûreden oluşur."),
("Din Kültürü","İslam’ın şartları kaç tanedir?","5",["3","4","6","7"],"İslam’ın şartları kelime-i şehadet, namaz, oruç, zekât ve hac olmak üzere beştir."),
]

TR_N3 = [
("Sözcükte Anlam","Aşağıdaki sözcüklerden hangisi eş seslidir (sesteş)?","Yüz",["Kitap","Masa","Defter","Okul"],"“Yüz” hem sayı hem vücut bölümü hem de eylem (yüzmek) anlamlarında kullanılan eş sesli bir sözcüktür."),
("Sözcükte Anlam","“Çabuk” sözcüğünün eş anlamlısı aşağıdakilerden hangisidir?","Hızlı",["Yavaş","Ağır","Geç","Sakin"],"“Çabuk” ve “hızlı” aynı anlamı taşır."),
("Sözcükte Anlam","“Burnu havada olmak” deyiminin anlamı aşağıdakilerden hangisidir?","Kibirli davranmak",["Hasta olmak","Çok koşmak","Uykusuz olmak","Yalnız kalmak"],"Bu deyim, kendini başkalarından üstün gören kibirli kişiler için kullanılır."),
("Sözcükte Anlam","“Kulak vermek” deyiminin anlamı aşağıdakilerden hangisidir?","Dikkatle dinlemek",["Duymazdan gelmek","Fısıldamak","Bağırmak","Söz vermek"],"“Kulak vermek”, birini ya da bir şeyi dikkatle dinlemek demektir."),
("Sözcükte Anlam","“Ağaç yaşken eğilir.” atasözünün anlamı aşağıdakilerden hangisidir?","Eğitim küçük yaşta verilirse kalıcı olur.",["Ağaçlar yağmurla büyür.","Yaşlılar eğitilemez.","Ağaçlar kolay kırılır.","Bahçeler özenle sulanmalıdır."],"Atasözü, bir insanın tutum ve alışkanlıklarının küçük yaşta kazanıldığında kalıcı olacağını anlatır."),
("Sözcükte Anlam","“Bir elin nesi var, iki elin sesi var.” atasözünün anlamı aşağıdakilerden hangisidir?","İş birliğiyle işler daha iyi yürür.",["Her işi tek başına yapmak gerekir.","Sesli konuşmak iyidir.","Eller dikkatle kullanılmalıdır.","Alkış tutmak herkese yakışır."],"Atasözü, birlikte çalışmanın tek başına çalışmaktan daha verimli olduğunu anlatır."),
("Noktalama İşaretleri","Aşağıdaki cümlelerin hangisinin sonuna ünlem işareti konmalıdır?","Eyvah, otobüs kaçtı",["Dün akşam sinemaya gittik","Kitabı masaya bıraktı","Yarın okula gideceğim","Bugün hava çok sıcak değildi"],"“Eyvah” ünlemiyle başlayan cümle şaşkınlık ve üzüntü bildirir; sonuna ünlem konur. Diğerleri haber cümlesidir."),
("Cümle Bilgisi","Aşağıdaki cümlelerden hangisi birleşik cümledir?","Yağmur yağınca eve girdik.",["Çocuklar bahçede oynuyor.","Bugün hava çok güzel.","Ali dün okula gitmedi.","Annem pazara gitti."],"İlk cümlede “yağınca” zarf-fiil eki alan yardımcı yüklem ve “girdik” yüklemi vardır; iki yargı içerdiği için birleşiktir."),
("Cümle Bilgisi","Aşağıdaki cümlelerden hangisi isim cümlesidir?","Hava çok soğuk.",["Ali eve geldi.","Çocuk bahçede koşuyor.","Kitabı dün okudu.","Gökte yıldızlar parlıyor."],"“Soğuk” sözcüğü isim soylu bir yüklemdir; yüklemi isim olan cümleye isim cümlesi denir."),
("Sözcük Türleri","“Bu kalemi sen mi aldın?” cümlesindeki “sen” sözcüğü hangi türdedir?","Zamir",["İsim","Sıfat","Zarf","Edat"],"“Sen”, ismin yerini tutan kişi zamiridir."),
("Sözcük Türleri","“Ali ve Ayşe yarın gelecek.” cümlesindeki “ve” sözcüğü hangi türdedir?","Bağlaç",["Edat","Zarf","Zamir","Sıfat"],"“Ve”, eş görevli iki sözcüğü birbirine bağladığı için bağlaçtır."),
("Sözcük Türleri","“Bu hediyeyi senin için aldım.” cümlesindeki “için” sözcüğü hangi türdedir?","Edat",["Bağlaç","Zarf","Sıfat","Zamir"],"“İçin”, tek başına anlamı olmayan ve “senin” sözcüğüyle birlikte amaç bildiren edattır."),
("Paragraf","Erken kalkmak, güne zaman kazanmış başlamaktır. Sabahın sessizliğinde yapılan işler daha verimli olur. Bu parçaya göre erken kalkmanın sonucu hangisidir?","Güne verimli başlamak",["Gece uyumamak","Sessizlikten rahatsız olmak","İşleri ertelemek","Daha az çalışmak"],"Parçada erken kalkmanın zaman kazandırdığı ve sabah yapılan işlerin verimli olduğu söylenir."),
]

def _m():
    L = []
    def add(*a): L.append(mk(*a, seed=len(L) * 9173 + 37))
    add("Mutlak Değer","|x − 2| < 3 eşitsizliğini sağlayan kaç tam sayı vardır?",5,[3,4,6,7],"−3 < x − 2 < 3 ⇒ −1 < x < 5. Tam sayılar 0, 1, 2, 3, 4’tür: 5 tane.")
    add("Üslü Sayılar","2^x = 1/8 ise x kaçtır?",-3,[-4,-2,2,3],"1/8 = 2⁻³ olduğundan x = −3.")
    add("Köklü Sayılar","√72 sayısının sadeleştirilmiş biçimi aşağıdakilerden hangisidir?","6√2",["6√3","4√2","12√2","8√3"],"72 = 36 · 2 olduğundan √72 = 6√2.")
    add("Çarpanlara Ayırma","a + b = 7 ve a · b = 10 ise a² + b² kaçtır?",29,[17,24,39,49],"a² + b² = (a + b)² − 2ab = 49 − 20 = 29.")
    add("Çarpanlara Ayırma","a − b = 3 ve a · b = 4 ise a² + b² kaçtır?",17,[9,13,21,25],"a² + b² = (a − b)² + 2ab = 9 + 8 = 17.")
    add("Denklemler","x/2 + x/3 = 10 ise x kaçtır?",12,[10,15,20,24],"Payda eşitlenirse 5x/6 = 10 ve x = 12. Kontrol: 6 + 4 = 10.")
    add("Denklemler","3x − y = 7 ve x + y = 5 ise x kaçtır?",3,[2,4,5,6],"Taraf tarafa toplayınca 4x = 12 ve x = 3 bulunur. Bu durumda y = 2’dir.")
    add("Sayı Dizileri","3, 6, 12, 24, ... şeklindeki geometrik dizinin 7. terimi kaçtır?",192,[96,144,162,384],"Ortak çarpan 2’dir. a₇ = 3 · 2⁶ = 192.")
    add("Ortalama","Bir sınıfta 20 öğrencinin not ortalaması 70, diğer 10 öğrencinin 85’tir. Sınıfın ortalaması kaçtır?",75,[72,77,78,80],"Toplam puan 20 · 70 + 10 · 85 = 2250’dir. 2250 / 30 = 75.")
    add("Hareket Problemleri","Saatte 90 km hızla giden araç 2,5 saatte kaç km yol alır?",225,[180,200,250,270],"Yol = hız · zaman = 90 · 2,5 = 225 km.")
    add("İşçi Problemleri","6 işçi bir işi 10 günde bitiriyor. Aynı işi 15 işçi kaç günde bitirir?",4,[2,5,6,9],"İşçi sayısı ve gün ters orantılıdır: 6 · 10 = 15 · x ⇒ x = 4.")
    add("Yüzde Problemleri","200 TL’ye alınan bir mal %15 kârla satılırsa satış fiyatı kaç TL olur?",230,[215,220,240,250],"Kâr 200 · 0,15 = 30 TL’dir. Satış fiyatı 230 TL.")
    add("Kombinasyon","5 erkek ve 4 kız öğrenci arasından 2 erkek ve 1 kız öğrenci kaç farklı biçimde seçilebilir?",comb(5,2)*comb(4,1),[20,30,60,90],"C(5, 2) · C(4, 1) = 10 · 4 = 40.")
    add("Permütasyon","5 kişi yuvarlak bir masa etrafına kaç farklı biçimde oturabilir?",factorial(4),[12,60,120,720],"Dairesel dizilişte (n − 1)! kullanılır: 4! = 24.")
    add("Rasyonel Sayılar","1/2 + 1/4 + 1/8 işleminin sonucu kaçtır?",F(7,8),[F(3,4),F(3,8),F(5,8),1],"Payda 8’e eşitlenirse 4/8 + 2/8 + 1/8 = 7/8.")
    add("Rasyonel Sayılar","0,2 + 1/4 işleminin sonucu kaçtır?",F(9,20),[F(1,2),F(3,10),F(11,20),F(2,5)],"0,2 = 4/20 ve 1/4 = 5/20. Toplam 9/20.")
    add("Geometri","Çevresi 20π cm olan çemberin yarıçapı kaç cm’dir?",10,[5,20,40,100],"Çevre = 2πr = 20π ⇒ r = 10 cm.")
    add("Geometri","Ayrıtları 2 cm, 3 cm ve 4 cm olan dikdörtgenler prizmasının hacmi kaç cm³’tür?",24,[9,12,26,48],"Hacim = 2 · 3 · 4 = 24 cm³.")
    add("Geometri","Köşegen uzunlukları 6 cm ve 8 cm olan eşkenar dörtgenin alanı kaç cm²’dir?",24,[14,28,48,96],"Alan = köşegenlerin çarpımı / 2 = 6 · 8 / 2 = 24 cm².")
    add("Geometri","Dik kenarları 8 cm ve 15 cm olan dik üçgenin hipotenüsü kaç cm’dir?",17,[16,18,19,23],"8² + 15² = 64 + 225 = 289 = 17².")
    add("Geometri","Bir üçgenin iki iç açısı 50° ve 60° ise üçüncü köşedeki dış açı kaç derecedir?",110,[70,100,120,130],"Bir dış açı, kendisine komşu olmayan iki iç açının toplamına eşittir: 50 + 60 = 110°.")
    return L
MATH_N3 = _m()
