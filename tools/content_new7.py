# Batch N7: hand-written, basic curriculum facts.
from fractions import Fraction as F
from math import comb, factorial, perm
from content_math2 import mk

FEN_N7 = [
("Kimya","Asit yağmurlarına en çok neden olan gazlardan biri hangisidir?","Kükürt dioksit",["Oksijen","Azot","Helyum","Argon"],"Kükürt dioksit (SO₂) havadaki suyla birleşerek asit oluşturur ve asit yağmurlarına yol açar."),
("Kimya","Küresel ısınmaya yol açan sera gazlarından biri hangisidir?","Karbondioksit",["Oksijen","Azot","Argon","Helyum"],"Karbondioksit atmosferde ısıyı tutarak sera etkisini artıran gazdır."),
("Kimya","Ozon tabakası Güneş’ten gelen hangi ışınları büyük ölçüde tutar?","Mor ötesi ışınları",["Kızıl ötesi ışınları","Görünür ışığı","Radyo dalgalarını","Ses dalgalarını"],"Ozon tabakası canlılar için zararlı mor ötesi (UV) ışınlarının büyük bölümünü süzer."),
("Kimya","Bronz hangi elementlerin alaşımıdır?","Bakır ve kalay",["Demir ve karbon","Altın ve gümüş","Alüminyum ve demir","Bakır ve çinko"],"Bronz bakır ile kalayın, pirinç ise bakır ile çinkonun alaşımıdır."),
("Kimya","Çelik hangi elementlerin alaşımıdır?","Demir ve karbon",["Bakır ve kalay","Altın ve bakır","Alüminyum ve çinko","Bakır ve çinko"],"Çelik, demire az miktarda karbon katılarak elde edilir."),
("Kimya","Belirli bir sıcaklıkta daha fazla madde çözemeyen çözeltiye ne ad verilir?","Doymuş çözelti",["Seyreltik çözelti","Doymamış çözelti","Nötr çözelti","Asidik çözelti"],"Çözebileceği en fazla miktarda maddeyi çözmüş olan çözelti doymuştur."),
("Kimya","Katı maddelerin çözünürlüğü sıcaklık artınca genellikle nasıl değişir?","Artar",["Azalır","Değişmez","Sıfır olur","Önce azalır sonra değişmez"],"Çoğu katı madde, sıcak suda soğuk sudan daha fazla çözünür."),
("Biyoloji","Enerji piramidinde üst basamaklara çıkıldıkça enerji miktarı nasıl değişir?","Azalır",["Artar","Değişmez","Sıfır olur","Önce artar sonra azalır"],"Her basamakta enerjinin büyük bölümü ısı olarak kaybolur; üst basamaklara az enerji aktarılır."),
("Biyoloji","Bitki ile hayvanın bulunduğu bir besin zincirinde otçul canlılar hangi basamaktadır?","Birinci dereceden tüketici",["Üretici","İkinci dereceden tüketici","Ayrıştırıcı","Üçüncü dereceden tüketici"],"Doğrudan bitkilerle beslenen otçullar birinci dereceden tüketicidir."),
("Biyoloji","İki canlının da birbirinden yarar sağladığı ilişkiye ne ad verilir?","Mutualizm",["Parazitlik","Rekabet","Avcılık","Kommensalizm"],"Baklagiller ile azot bağlayan bakteriler arasındaki gibi karşılıklı yarar ilişkisine mutualizm denir."),
("Biyoloji","Bir canlının başka bir canlıdan besin alıp ona zarar verdiği ilişkiye ne ad verilir?","Parazitlik",["Mutualizm","Kommensalizm","Rekabet","Simbiyoz"],"Parazit, konağından beslenir ve ona zarar verir; bit ve tenya örnektir."),
("Biyoloji","Belirli bir bölgede yaşayan aynı türe ait bireyler topluluğuna ne ad verilir?","Popülasyon",["Komünite","Ekosistem","Biyosfer","Habitat"],"Aynı türden bireylerin belli bir yerde oluşturduğu topluluğa popülasyon denir."),
("Biyoloji","Nefes alırken diyafram kası nasıl değişir?","Kasılır ve düzleşir",["Gevşer ve kubbeleşir","Değişmez","Kemikleşir","İki parçaya ayrılır"],"Diyafram kasılıp düzleşince göğüs boşluğu genişler ve hava akciğerlere dolar."),
("Biyoloji","İnsan derisinin rengini belirleyen pigment hangisidir?","Melanin",["Hemoglobin","Klorofil","Keratin","Kollajen"],"Deride üretilen melanin, ten rengini belirler ve mor ötesi ışınlara karşı korur."),
("Fizik","Direnci 4 Ω olan bir iletkenin uçlarına 12 V gerilim uygulanırsa akım şiddeti kaç A olur?","3",["2","4","8","48"],"Ohm Yasası: I = V / R = 12 / 4 = 3 A."),
("Fizik","3 Ω ve 5 Ω’luk iki direnç seri bağlandığında eş değer direnç kaç Ω olur?","8",["2","4","15","16"],"Seri bağlı dirençler toplanır: 3 + 5 = 8 Ω."),
("Fizik","Özdeş 6 Ω’luk iki direnç paralel bağlandığında eş değer direnç kaç Ω olur?","3",["2","6","12","0"],"Özdeş n direnç paralel bağlanınca eş değer direnç R / n olur: 6 / 2 = 3 Ω."),
("Fizik","Gücü 2 kW olan bir cihaz 3 saat çalışırsa kaç kWh enerji harcar?","6",["1","5","9","12"],"Enerji = güç · zaman = 2 · 3 = 6 kWh."),
("Fizik","Ay’da yer çekimi ivmesi Dünya’dakine göre nasıldır?","Daha küçüktür",["Daha büyüktür","Aynıdır","Sıfırdır","Dört kat fazladır"],"Ay’ın kütlesi Dünya’dan küçük olduğu için yer çekimi ivmesi yaklaşık altıda bire eşittir."),
("Fizik","Kuvvet sabitken temas yüzey alanı yarıya indirilirse basınç nasıl değişir?","İki katına çıkar",["Yarıya iner","Değişmez","Dört katına çıkar","Sıfır olur"],"Basınç P = F / A olduğundan alan yarıya inince basınç iki katına çıkar."),
("Fizik","Yoğunluğu suyunkinden küçük olan bir cisim suya bırakılırsa ne olur?","Yüzer",["Batar","Askıda kalır","Erir","Buharlaşır"],"Yoğunluğu sudan küçük olan cisimlerde kaldırma kuvveti ağırlığı yener; cisim yüzer."),
("Fizik","20 N’luk net kuvvetin etkisindeki 4 kg’lık cismin ivmesi kaç m/s² olur?","5",["4","16","24","80"],"a = F / m = 20 / 4 = 5 m/s²."),
("Fizik","Periyodu 0,5 s olan bir dalganın frekansı kaç Hz’dir?","2",["0,5","1","4","5"],"Frekans periyodun tersidir: f = 1 / T = 1 / 0,5 = 2 Hz."),
("Fizik","Araç farlarında ışığı paralel demet hâline getirmek için hangi ayna kullanılır?","Çukur ayna",["Tümsek ayna","Düzlem ayna","Kalın kenarlı mercek","Prizma"],"Çukur aynanın odağına konan ışık kaynağından çıkan ışınlar yansıyınca paralel gider."),
]

SOS_N7 = [
("Tarih","Yazıyı ilk kullanan uygarlık olarak kabul edilen topluluk hangisidir?","Sümerler",["Mısırlılar","Hititler","Fenikeliler","Persler"],"Sümerler M.Ö. 3200 civarında çivi yazısını geliştirmiştir."),
("Tarih","Alfabeyi geliştirerek Akdeniz çevresinde yayan uygarlık hangisidir?","Fenikeliler",["Sümerler","Mısırlılar","Hititler","Lidyalılar"],"Ticaretle uğraşan Fenikeliler harf temelli alfabeyi yaymıştır."),
("Tarih","Anadolu’da ilk parayı basan uygarlık hangisidir?","Lidyalılar",["Hititler","Frigler","Urartular","Persler"],"Lidyalılar M.Ö. 7. yüzyılda ilk parayı bastı ve ticareti kolaylaştırdı."),
("Tarih","Tarih öncesi ile tarih çağlarını birbirinden ayıran olay hangisidir?","Yazının bulunması",["Tekerleğin icadı","Ateşin bulunması","Tarımın başlaması","Madenlerin bulunması"],"Yazının bulunuşundan önceki dönem tarih öncesi, sonrası tarih çağlarıdır."),
("Tarih","Çatalhöyük yerleşimi hangi döneme aittir?","Neolitik (Cilalı Taş) Dönem",["Paleolitik Dönem","Tunç Çağı","Demir Çağı","Orta Çağ"],"Konya’daki Çatalhöyük, tarıma geçişin görüldüğü Neolitik döneme ait bir yerleşimdir."),
("Tarih","Troya (Truva) antik kenti hangi ilimizdedir?","Çanakkale",["İzmir","Muğla","Aydın","Balıkesir"],"Troya antik kenti Çanakkale’nin Tevfikiye köyü yakınlarındadır."),
("Tarih","Göbeklitepe hangi ilimizdedir?","Şanlıurfa",["Mardin","Diyarbakır","Gaziantep","Adıyaman"],"Göbeklitepe, Şanlıurfa’da bulunan ve yaklaşık 12 bin yıllık bir tapınak alanıdır."),
("Tarih","Mimar Sinan’ın ustalık eseri olarak kabul edilen yapı hangisidir?","Selimiye Camii",["Süleymaniye Camii","Sultanahmet Camii","Şehzade Camii","Yeşil Cami"],"Edirne’deki Selimiye Camii, Mimar Sinan’ın ustalık eseri olarak bilinir."),
("Tarih","Sarıkamış Harekâtı I. Dünya Savaşı’nda hangi cephede yapılmıştır?","Kafkas Cephesi",["Çanakkale Cephesi","Irak Cephesi","Galiçya Cephesi","Filistin Cephesi"],"Sarıkamış Harekâtı 1914-1915 kışında Kafkas Cephesi’nde yapılmıştır."),
("Tarih","Çanakkale Savaşları hangi yılda yaşanmıştır?","1915",["1912","1914","1918","1922"],"Çanakkale Savaşları 1915’te İtilaf devletlerinin Boğazlar’ı geçme girişimine karşı yapıldı."),
("Coğrafya","Nemrut Dağı’ndaki dev heykellerle ünlü anıt mezar hangi ilimizdedir?","Adıyaman",["Malatya","Elazığ","Şanlıurfa","Bitlis"],"Kommagene Krallığı’na ait Nemrut Dağı Anıt Mezarı Adıyaman’dadır."),
("Coğrafya","Travertenleriyle ünlü Pamukkale hangi ilimizdedir?","Denizli",["Aydın","Muğla","Uşak","Manisa"],"Pamukkale travertenleri Denizli’dedir."),
("Coğrafya","Peribacalarıyla ünlü Kapadokya bölgesi hangi ilimizin sınırları içinde yer alır?","Nevşehir",["Kırşehir","Yozgat","Çorum","Sivas"],"Kapadokya’nın merkezi Nevşehir’dir; Göreme ve Ürgüp bu ildedir."),
("Coğrafya","Sümela Manastırı hangi ilimizdedir?","Trabzon",["Rize","Giresun","Ordu","Samsun"],"Sümela Manastırı Trabzon’un Maçka ilçesinde kayalıklar üzerine kurulmuştur."),
("Coğrafya","Türkiye’de muz tarımı en çok hangi kıyı bölgesinde yapılır?","Akdeniz kıyıları",["Karadeniz kıyıları","Marmara kıyıları","İç Anadolu","Doğu Anadolu"],"Muz, kışları ılık geçen Akdeniz kıyılarında (Anamur gibi) yetiştirilir."),
("Coğrafya","Dünya bor rezervlerinin en büyük bölümü hangi ülkede bulunur?","Türkiye",["Rusya","ABD","Çin","Şili"],"Türkiye, dünya bor rezervlerinin yaklaşık yarısına sahiptir."),
("Coğrafya","Ege kıyılarının girintili çıkıntılı olmasının temel nedeni nedir?","Dağların denize dik uzanması",["Dağların denize paralel uzanması","Akarsuların azlığı","Rüzgârların şiddeti","Yağışın çok olması"],"Ege Bölgesi’nde dağlar ve ovalar denize dik uzandığı için kıyı girintili çıkıntılıdır."),
("Felsefe","“Bildiğim tek şey hiçbir şey bilmediğimdir.” sözü kime aittir?","Sokrates",["Platon","Aristoteles","Thales","Descartes"],"Bu söz, Sokrates’in bilgelik ve alçakgönüllülük anlayışını anlatır."),
("Felsefe","Mağara alegorisi ile gerçek ve görünüş ayrımını anlatan filozof kimdir?","Platon",["Aristoteles","Sokrates","Thales","Herakleitos"],"Platon, Devlet adlı eserinde mağara alegorisiyle idealar dünyasını anlatır."),
("Felsefe","El-Kanun fi’t-Tıb adlı tıp eserinin yazarı kimdir?","İbn-i Sina",["Farabi","İbn-i Rüşd","Kindi","Gazali"],"İbn-i Sina’nın bu eseri yüzyıllarca Avrupa’da tıp okullarında okutulmuştur."),
("Felsefe","“İkinci Öğretmen” unvanıyla anılan Türk-İslam düşünürü kimdir?","Farabi",["İbn-i Sina","Gazali","Kindi","Biruni"],"Farabi, Aristoteles’ten sonra mantığı ve felsefeyi sistemleştirdiği için “İkinci Öğretmen” diye anılır."),
("Din Kültürü","Hz. Ebû Bekir’den sonra halife olan kişi kimdir?","Hz. Ömer",["Hz. Osman","Hz. Ali","Hz. Hamza","Hz. Bilâl"],"Dört halife sırasıyla Hz. Ebû Bekir, Hz. Ömer, Hz. Osman ve Hz. Ali’dir."),
("Din Kültürü","Kur’an-ı Kerim kaç cüzden oluşur?","30",["20","24","40","60"],"Kur’an-ı Kerim, okumayı kolaylaştırmak için 30 cüze ayrılmıştır."),
]

TR_N7 = [
("Dil Bilgisi","Aşağıdaki sözcüklerden hangisi fiilden türemiş bir isimdir?","Gidiş",["Evler","Kitaplık","Göz","Kapı"],"“Gidiş”, “git-” fiil kökünden “-iş” yapım ekiyle türemiş isimdir."),
("Dil Bilgisi","Aşağıdaki fiillerden hangisi isimden türemiştir?","Sulamak",["Gelmek","Okumak","Yazmak","Koşmak"],"“Sulamak”, “su” isminden “-la” yapım ekiyle türemiş fiildir; diğerleri kök fiildir."),
("Dil Bilgisi","“Okumak insanı geliştirir.” cümlesindeki “okumak” sözcüğü hangi tür fiilimsidir?","İsim-fiil",["Sıfat-fiil","Zarf-fiil","Çekimli fiil","Edat"],"“-mak” eki fiili isim gibi kullanılır; bu sözcük isim-fiildir ve cümlenin özne görevindedir."),
("Dil Bilgisi","“Koşan çocuk yoruldu.” cümlesindeki “koşan” sözcüğü hangi tür fiilimsidir?","Sıfat-fiil",["İsim-fiil","Zarf-fiil","Çekimli fiil","Bağlaç"],"“-an” eki fiili sıfat gibi kullanır; “koşan” sözcüğü “çocuk” ismini niteler."),
("Yazım Kuralları","Aşağıdaki sözcüklerden hangisi doğru yazılmıştır?","Birkaç",["Bir kaç","Birkac","Birkaş","Bırkaç"],"“Birkaç” sözcüğü bitişik yazılır ve “ç” harfiyle biter."),
("Yazım Kuralları","Aşağıdaki sözcüklerden hangisi doğru yazılmıştır?","Herhangi",["Her hangi","Herhangı","Herhanği","Herhanjı"],"“Herhangi” bitişik yazılan bir sözcüktür."),
("Cümlede Anlam","Aşağıdaki cümlelerden hangisi öznel (kişisel) bir yargı taşır?","Bu film çok sıkıcıydı.",["Film iki saat sürdü.","Film dün gösterime girdi.","Filmde üç oyuncu var.","Film Türkiye’de çekildi."],"“Sıkıcı” sözcüğü kişiden kişiye değişen bir değerlendirmedir; diğerleri doğrulanabilir bilgidir."),
("Cümlede Anlam","Aşağıdaki cümlelerden hangisi nesnel bir yargı taşır?","Türkiye’nin başkenti Ankara’dır.",["Ankara en güzel şehirdir.","Ankara’da yaşamak çok keyiflidir.","Ankara herkese göre sıkıcıdır.","Ankara’nın sonbaharı en iyisidir."],"Başkentin Ankara olduğu doğrulanabilir bir bilgidir; diğerleri kişisel beğeni bildirir."),
("Paragraf","Okumak yalnızca bilgi edinmek değil, farklı hayatlar yaşamaktır. Her kitap bizi başka bir dünyaya götürür. Bu parçanın ana düşüncesi hangisidir?","Okumak bizi farklı dünyalarla tanıştırır.",["Kitaplar pahalıdır.","Bilgi yalnızca kitaptan edinilir.","Herkes aynı kitabı okumalıdır.","Okumak vakit kaybıdır."],"Parça, okumanın bilgi vermenin yanı sıra farklı yaşamları tanıtmasını vurgular."),
("Paragraf","Teknoloji hayatımızı kolaylaştırıyor; ancak aşırı kullanımı insanları birbirinden uzaklaştırıyor. Bu parçaya göre yazarın görüşü hangisidir?","Teknoloji bilinçli kullanılmalıdır.",["Teknoloji bırakılmalıdır.","Teknoloji hiçbir zaman zararlı değildir.","İnsanlar yalnız kalmalıdır.","Teknoloji yalnızca eğlence içindir."],"Yazar teknolojinin yararını kabul eder ama aşırı kullanımın zararına dikkat çeker; bu nedenle bilinçli kullanımı önerir."),
("Sözcükte Anlam","“Gönül almak” deyiminin anlamı aşağıdakilerden hangisidir?","Kırılan birini hoş tutmak",["Birinin parasını almak","Kalp ameliyatı olmak","Çok yemek yemek","Bir şey satın almak"],"“Gönül almak”, üzülen ya da kırılan kişiyi iyi sözlerle yatıştırmaktır."),
("Sözcükte Anlam","“Dost acı söyler.” atasözünün anlamı aşağıdakilerden hangisidir?","Gerçek dost doğruyu söylemekten çekinmez.",["Dostlar sert konuşur.","Acı yemek sağlıklıdır.","Herkes dostuna kızar.","Arkadaşlık zordur."],"Atasözü, gerçek dostun hoşa gitmese bile doğruyu söyleyeceğini anlatır."),
]

def _m():
    L = []
    def add(*a): L.append(mk(*a, seed=len(L) * 9227 + 59))
    add("Çarpanlara Ayırma","a² − b² = 21 ve a − b = 3 ise a + b kaçtır?",7,[3,4,18,63],"a² − b² = (a − b)(a + b) olduğundan 21 = 3 · (a + b) ve a + b = 7.")
    add("Çarpanlara Ayırma","x² + y² = 25 ve x · y = 12 ise (x + y)² kaçtır?",49,[13,25,37,61],"(x + y)² = x² + y² + 2xy = 25 + 24 = 49.")
    add("Çarpanlara Ayırma","x + y = 10 ve x · y = 21 ise x² + y² kaçtır?",58,[42,47,79,100],"x² + y² = (x + y)² − 2xy = 100 − 42 = 58.")
    add("Köklü Sayılar","√50 − √2 işleminin sonucu aşağıdakilerden hangisidir?","4√2",["√48","3√2","5√2","2√2"],"√50 = 5√2 olduğundan 5√2 − √2 = 4√2.")
    add("Rasyonel Sayılar","2/3 : 4/9 işleminin sonucu kaçtır?",F(3,2),[F(8,27),F(2,3),F(4,3),F(9,8)],"Bölme, tersiyle çarpmadır: 2/3 · 9/4 = 18/12 = 3/2.")
    add("Denklemler","(x − 1) / 2 = (x + 3) / 4 ise x kaçtır?",5,[1,3,4,7],"İçler dışlar çarpımı: 4(x − 1) = 2(x + 3) ⇒ 4x − 4 = 2x + 6 ⇒ x = 5.")
    add("Eşitsizlikler","−2 < x ≤ 3 eşitsizliğini sağlayan kaç tam sayı vardır?",5,[3,4,6,7],"x = −1, 0, 1, 2, 3 değerleri uygundur: 5 tam sayı.")
    add("Kümeler","s(A) = 7, s(B) = 5 ve s(A ∩ B) = 2 ise s(A ∪ B) kaçtır?",10,[9,11,12,14],"s(A ∪ B) = 7 + 5 − 2 = 10.")
    add("Olasılık","52’lik bir iskambil destesinden rastgele çekilen bir kartın as olma olasılığı kaçtır?",F(1,13),[F(1,4),F(1,26),F(1,52),F(4,13)],"Destede 4 as vardır. Olasılık 4/52 = 1/13.")
    add("Permütasyon","4 kişi arasından bir birinci ve bir ikinci seçilecektir. Kaç farklı sonuç olabilir?",perm(4,2),[6,8,16,24],"Birinciyi 4, ikinciyi kalan 3 kişiden seçeriz: 4 · 3 = 12.")
    add("Kombinasyon","8 kişilik bir gruptan 2 kişilik bir ekip kaç farklı biçimde seçilebilir?",comb(8,2),[16,24,56,64],"C(8, 2) = 8 · 7 / 2 = 28.")
    add("Ortalama","10 sayının aritmetik ortalaması 7 ise bu sayıların toplamı kaçtır?",70,[17,49,63,77],"Toplam = ortalama · sayı adedi = 7 · 10 = 70.")
    add("Hareket Problemleri","Boyu 150 m olan bir tren 30 m/s sabit hızla giderken bir direği kaç saniyede geçer?",5,[3,4,6,10],"Tren direği geçerken kendi boyu kadar yol alır: 150 / 30 = 5 s.")
    add("Yaş Problemleri","Baba ile oğlun yaşları toplamı 50’dir. Babanın yaşı oğlunun yaşının 4 katı ise oğul kaç yaşındadır?",10,[8,12,15,40],"Oğul x yaşındaysa x + 4x = 50 ⇒ x = 10.")
    add("Karışım Problemleri","Hacmece %30’luk 20 litrelik alkollü çözeltide kaç litre alkol vardır?",6,[3,5,10,14],"20 · 0,30 = 6 litre alkol vardır.")
    add("Geometri","Beşgenin iç açıları toplamı kaç derecedir?",540,[360,450,720,900],"n kenarlı çokgenin iç açıları toplamı (n − 2) · 180’dir. (5 − 2) · 180 = 540°.")
    add("Geometri","Düzgün altıgenin bir iç açısı kaç derecedir?",120,[60,90,108,135],"Altıgenin iç açıları toplamı 720° olduğundan bir iç açı 720 / 6 = 120°.")
    add("Geometri","Köşegeni 5 cm, bir kenarı 3 cm olan dikdörtgenin alanı kaç cm²’dir?",12,[6,10,15,20],"Diğer kenar √(25 − 9) = 4 cm’dir. Alan 3 · 4 = 12 cm².")
    add("Köklü Sayılar","∛64 + √9 işleminin sonucu kaçtır?",7,[5,6,8,12],"∛64 = 4 ve √9 = 3’tür. Toplam 7.")
    add("Üslü Sayılar","10³ · 10⁻¹ işleminin sonucu kaçtır?",100,[10,1000,1,0],"Üsler toplanır: 10^(3 − 1) = 10² = 100.")
    return L
MATH_N7 = _m()
