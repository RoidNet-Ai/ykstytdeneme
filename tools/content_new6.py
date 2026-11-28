# Batch N6: hand-written, basic curriculum facts.
from fractions import Fraction as F
from math import comb, factorial
from content_math2 import mk

FEN_N6 = [
("Kimya","Aşağıdakilerden hangisi fiziksel bir değişimdir?","Buzun erimesi",["Odunun yanması","Demirin paslanması","Sütün ekşimesi","Yumurtanın pişmesi"],"Buz erirken yalnızca hâl değiştirir, yeni bir madde oluşmaz; bu yüzden fiziksel değişimdir."),
("Kimya","Aşağıdakilerden hangisi kimyasal bir değişimdir?","Odunun yanması",["Buzun erimesi","Suyun buharlaşması","Şekerin suda çözünmesi","Kâğıdın yırtılması"],"Odun yanınca kül, karbondioksit ve su buharı gibi yeni maddeler oluşur; bu kimyasal değişimdir."),
("Kimya","Yanma olayının gerçekleşmesi için gerekli gaz hangisidir?","Oksijen",["Azot","Karbondioksit","Helyum","Argon"],"Yanma, yanıcı madde ile oksijenin tepkimesidir; oksijen olmadan yanma sürmez."),
("Kimya","Aşağıdakilerden hangisi bir elementtir?","Altın",["Su","Sofra tuzu","Şeker","Hava"],"Altın yalnızca altın atomlarından oluşan saf bir elementtir; diğerleri bileşik ya da karışımdır."),
("Kimya","O₂ molekülü kaç atomdan oluşur?","2",["1","3","4","8"],"Alt indis, bir molekülde kaç atom bulunduğunu gösterir; O₂ iki oksijen atomundan oluşur."),
("Kimya","H₂SO₄ bileşiğinde kaç farklı tür atom bulunur?","3",["2","4","7","1"],"Bileşikte hidrojen (H), kükürt (S) ve oksijen (O) olmak üzere üç tür atom vardır."),
("Kimya","Bir kapta 10 g madde ile 6 g madde tamamen tepkimeye girerek yeni bir madde oluşturuyor. Oluşan maddenin kütlesi kaç g’dır?","16",["4","6","10","60"],"Kütlenin korunumu yasasına göre girenlerin kütlesi ürünlerin kütlesine eşittir: 10 + 6 = 16 g."),
("Biyoloji","Hücreyi ilk kez mikroskopla gözlemleyen bilim insanı kimdir?","Robert Hooke",["Pasteur","Mendel","Darwin","Lamarck"],"Robert Hooke 1665’te mantar kesitinde gördüğü boşluklara hücre adını verdi."),
("Biyoloji","Kalıtımın temel yasalarını bezelyeler üzerinde yapılan çalışmalarla bulan bilim insanı kimdir?","Mendel",["Darwin","Hooke","Pasteur","Linné"],"Mendel bezelye çaprazlamalarıyla kalıtım ilkelerini ortaya koyduğu için genetiğin kurucusu sayılır."),
("Biyoloji","Doğal seçilim kuramını ortaya atan bilim insanı kimdir?","Charles Darwin",["Mendel","Hooke","Pasteur","Newton"],"Darwin, canlıların çevreye uyum sağlama yoluyla değiştiğini doğal seçilim kuramıyla açıkladı."),
("Biyoloji","Tükürükte nişastanın sindirimini başlatan enzim hangisidir?","Amilaz",["Pepsin","Lipaz","Tripsin","Laktaz"],"Ağızdaki tükürük amilazı nişastayı daha küçük şekerlere parçalamaya başlar."),
("Biyoloji","Midede proteinlerin sindirimini sağlayan enzim hangisidir?","Pepsin",["Amilaz","Lipaz","İnsülin","Laktaz"],"Pepsin mide özsuyunda bulunur ve proteinleri kısa zincirlere parçalar."),
("Biyoloji","Yağların sindirimini sağlayan enzim hangisidir?","Lipaz",["Amilaz","Pepsin","Laktaz","İnsülin"],"Lipaz yağları yağ asitleri ve gliserole parçalayan enzimdir."),
("Biyoloji","İskelet kasları hangi tür kas yapısına sahiptir?","Çizgili ve istemli",["Düz ve istemsiz","Çizgili ve istemsiz","Düz ve istemli","Hem düz hem istemsiz"],"İskelet kasları çizgili yapıdadır ve irademizle çalışır."),
("Biyoloji","Sinir sisteminin yapı ve görev birimi hangisidir?","Nöron",["Nefron","Alveol","Villus","Kloroplast"],"Nöronlar sinir impulslarını ileten sinir hücreleridir."),
("Fizik","Havası boşaltılmış bir ortamda aynı yükseklikten bırakılan tüy ve taş için ne söylenebilir?","Aynı anda yere düşerler",["Taş önce düşer","Tüy önce düşer","İkisi de havada kalır","İkisi de yukarı çıkar"],"Havasız ortamda hava direnci olmadığından tüm cisimler aynı ivmeyle düşer."),
("Fizik","Hızı iki katına çıkarılan bir cismin kinetik enerjisi kaç katına çıkar?","4",["2","3","6","8"],"Ek = ½ m v² olduğundan hız 2 katına çıkınca enerji 2² = 4 katına çıkar."),
("Fizik","Yerden yüksekliği iki katına çıkarılan cismin yer çekimi potansiyel enerjisi nasıl değişir?","İki katına çıkar",["Yarıya iner","Dört katına çıkar","Değişmez","Sıfır olur"],"Ep = m · g · h olduğundan yükseklik ile doğru orantılıdır."),
("Fizik","Sesin bir engelden yansıyarak tekrar duyulmasına ne ad verilir?","Yankı",["Kırılma","Soğurulma","Rezonans","Gürültü"],"Ses yeterli uzaklıktaki engelden yansıyıp geri dönerse yankı olarak duyulur."),
("Fizik","Beyaz ışığın bir prizmadan geçerken renklerine ayrılmasına ne ad verilir?","Işığın dağılması",["Işığın soğurulması","Işığın yansıması","Işığın gölgelenmesi","Işığın kırınımı"],"Her rengin kırılma miktarı farklı olduğu için beyaz ışık prizmada renklere ayrılır; gökkuşağı da buna örnektir."),
("Fizik","Beyaz ışık kaç ana renge ayrılır?","7",["3","5","6","9"],"Beyaz ışık kırmızı, turuncu, sarı, yeşil, mavi, lacivert ve mor olmak üzere yedi renge ayrılır."),
("Fizik","Ay’ın evrelerinin oluşmasının temel nedeni nedir?","Ay’ın Dünya çevresinde dönmesi",["Dünya’nın gölgesi","Ay’ın kendi ışığı","Güneş’in hareketi","Bulutların varlığı"],"Ay Dünya çevresinde dönerken Güneş ışığıyla aydınlanan yarısının bize görünen bölümü değişir."),
("Fizik","Mevsimlerin oluşmasının temel nedeni nedir?","Dünya ekseninin eğik olması ve Güneş çevresinde dolanması",["Dünya’nın kendi çevresinde dönmesi","Güneş’e olan uzaklığın değişmesi","Ay’ın çekimi","Güneş’in ısı yaymasının artması"],"Eksen eğikliği nedeniyle Güneş ışınlarının geliş açısı yıl boyunca değişir; bu da mevsimleri oluşturur."),
]

SOS_N6 = [
("Tarih","Anadolu Selçuklu Devleti’nin en uzun süre başkent olan şehri hangisidir?","Konya",["Kayseri","Sivas","Ankara","Bursa"],"Anadolu Selçuklu Devleti’nin başkenti uzun süre Konya olmuştur."),
("Tarih","Ankara Savaşı’nda Osmanlı Devleti’ni yenen hükümdar kimdir?","Timur",["Cengiz Han","Hülagü","Uzun Hasan","Şah İsmail"],"1402’deki Ankara Savaşı’nda Timur, Yıldırım Bayezid’i yenmiştir."),
("Tarih","Ankara Savaşı’ndan sonra şehzadeler arasında yaşanan taht mücadelesi dönemine ne ad verilir?","Fetret Devri",["Lale Devri","Duraklama Dönemi","Tanzimat Dönemi","Yükselme Dönemi"],"Fetret Devri 1402-1413 arasında şehzadelerin taht mücadelesi verdiği dönemdir."),
("Tarih","Halifelik unvanı Osmanlı padişahlarına hangi padişah döneminde geçmiştir?","Yavuz Sultan Selim",["Fatih Sultan Mehmed","Kanuni Sultan Süleyman","II. Mahmud","II. Abdülhamid"],"Yavuz Sultan Selim, Mısır Seferi’nden sonra halifelik unvanını Osmanlı’ya geçirmiştir."),
("Tarih","Islahat Fermanı hangi yılda ilan edilmiştir?","1856",["1839","1876","1908","1914"],"Islahat Fermanı 1856’da Abdülmecid döneminde ilan edilmiştir."),
("Tarih","Buhar makinesini geliştirerek Sanayi Devrimi’ne öncülük eden mucit kimdir?","James Watt",["Newton","Edison","Pasteur","Galileo"],"James Watt’ın geliştirdiği buhar makinesi fabrikalarda ve ulaşımda büyük değişim yarattı."),
("Tarih","Büyük Taarruz hangi tarihte başlamıştır?","26 Ağustos 1922",["30 Ağustos 1922","9 Eylül 1922","1 Kasım 1922","23 Nisan 1920"],"Büyük Taarruz 26 Ağustos 1922 sabahı Kocatepe’den başlamıştır."),
("Tarih","İzmir’in düşman işgalinden kurtulduğu tarih hangisidir?","9 Eylül 1922",["26 Ağustos 1922","30 Ağustos 1922","29 Ekim 1923","23 Nisan 1920"],"Türk ordusu 9 Eylül 1922’de İzmir’e girmiştir."),
("Tarih","Devletin ekonomik alanda da faaliyet göstermesini öngören Atatürk ilkesi hangisidir?","Devletçilik",["Halkçılık","Laiklik","İnkılapçılık","Milliyetçilik"],"Devletçilik ilkesine göre devlet, özel girişimin yetersiz kaldığı alanlarda ekonomik faaliyetlerde bulunur."),
("Tarih","Din ve devlet işlerinin birbirinden ayrılmasını ifade eden Atatürk ilkesi hangisidir?","Laiklik",["Devletçilik","Halkçılık","Cumhuriyetçilik","Milliyetçilik"],"Laiklik, din ve devlet işlerinin ayrılması ilkesidir."),
("Tarih","Sürekli yenilenmeyi ve çağdaşlaşmayı hedefleyen Atatürk ilkesi hangisidir?","İnkılapçılık",["Laiklik","Devletçilik","Cumhuriyetçilik","Halkçılık"],"İnkılapçılık, toplumun çağdaş gelişmelere ayak uydurmasını ve yenilikleri korumasını hedefler."),
("Coğrafya","Yerin en dış katmanı hangisidir?","Yer kabuğu",["Manto","Dış çekirdek","İç çekirdek","Magma"],"Yer kabuğu, yerin üzerinde yaşadığımız ince en dış katmanıdır."),
("Coğrafya","Aşağıdakilerden hangisi volkanik bir dağdır?","Erciyes Dağı",["Toros Dağları","Uludağ","Kaz Dağları","Munzur Dağları"],"Erciyes Dağı, volkanik püskürmelerle oluşmuş sönmüş bir volkandır."),
("Coğrafya","Aşağıdaki ülkelerden hangisi Türkiye’nin kara komşusu değildir?","Mısır",["Suriye","Irak","İran","Gürcistan"],"Mısır’la Türkiye’nin kara sınırı yoktur; diğerleri Türkiye ile kara sınırı olan ülkelerdir."),
("Coğrafya","Türkiye’nin yüzölçümü yaklaşık kaç km²’dir?","783 bin",["500 bin","650 bin","900 bin","1 milyon"],"Türkiye’nin yüzölçümü yaklaşık 783 bin km²’dir."),
("Coğrafya","Yengeç Dönencesi hangi enlemdedir?","23° 27′ Kuzey",["0°","23° 27′ Güney","66° 33′ Kuzey","90° Kuzey"],"Yengeç Dönencesi Kuzey Yarım Küre’de 23° 27′ enleminden geçer."),
("Coğrafya","Boylamlar arasında 1 derecelik fark kaç dakikalık yerel saat farkı oluşturur?","4",["1","2","8","15"],"Dünya 24 saatte 360° döner; 1° boylam farkı 4 dakikalık yerel saat farkıdır."),
("Felsefe","Bilginin kaynağının deneyim olduğunu savunan görüş hangisidir?","Empirizm",["Rasyonalizm","Septisizm","Dogmatizm","İdealizm"],"Empirizm (deneycilik), bilginin duyu deneyimiyle kazanıldığını savunur."),
("Felsefe","Bilginin kaynağının akıl olduğunu savunan görüş hangisidir?","Rasyonalizm",["Empirizm","Septisizm","Pozitivizm","Sofizm"],"Rasyonalizm (akılcılık), kesin bilginin akıl yoluyla elde edildiğini savunur."),
("Felsefe","Saf Aklın Eleştirisi adlı eserin yazarı kimdir?","Immanuel Kant",["Hegel","Hume","Locke","Platon"],"Immanuel Kant, bu eseriyle akıl ve deney arasındaki ilişkiyi yeniden yorumlamıştır."),
("Din Kültürü","Nakit paranın zekât oranı yaklaşık yüzde kaçtır?","2,5",["1","5","10","20"],"Nisap miktarını aşan nakit paranın kırkta biri, yani yüzde 2,5’i zekât olarak verilir."),
("Din Kültürü","Mesnevi adlı eserin yazarı kimdir?","Mevlânâ",["Yunus Emre","Hacı Bektaş Veli","Ahmet Yesevi","Âşık Paşa"],"Mevlânâ Celâleddin-i Rûmî, Mesnevi’yi yazmıştır."),
("Din Kültürü","Divan-ı Hikmet adlı eserin yazarı kimdir?","Ahmet Yesevi",["Mevlânâ","Yunus Emre","Hacı Bektaş Veli","Kaşgarlı Mahmud"],"Ahmet Yesevi, Divan-ı Hikmet’i yazarak Türk dünyasında tasavvufu yaymıştır."),
]

TR_N6 = [
("Sözcükte Anlam","“Güzel” sözcüğünün zıt anlamlısı aşağıdakilerden hangisidir?","Çirkin",["Hoş","Şirin","Tatlı","Alımlı"],"“Güzel” ile “çirkin” zıt anlamlıdır; diğer sözcükler güzel anlamına yakındır."),
("Sözcükte Anlam","“Ağzı kulaklarına varmak” deyiminin anlamı aşağıdakilerden hangisidir?","Çok sevinmek",["Çok konuşmak","Çok yemek yemek","Çok üzülmek","Kulağı ağrımak"],"Çok sevinen kişinin yüzü gülmekten genişler; deyim bunu anlatır."),
("Sözcükte Anlam","“Dilinin ucunda olmak” deyiminin anlamı aşağıdakilerden hangisidir?","Hatırlayıp söyleyememek",["Çok konuşmak","Tat almak","Yalan söylemek","Bağırmak"],"Bu deyim, bir şeyi bilip tam olarak hatırlayamadığımız durumu anlatır."),
("Sözcükte Anlam","“Gülü seven dikenine katlanır.” atasözünün anlamı aşağıdakilerden hangisidir?","Bir şeyi isteyen onun zorluklarına katlanır.",["Güller dikenli olur.","Çiçek yetiştirmek kolaydır.","Bahçe bakımı zordur.","Dikenden kaçınmak gerekir."],"Atasözü, değerli bir şeye ulaşmak isteyenin zorluklara katlanması gerektiğini anlatır."),
("Sözcükte Anlam","“Komşu komşunun külüne muhtaçtır.” atasözünün anlamı aşağıdakilerden hangisidir?","İnsanlar birbirine ihtiyaç duyar.",["Komşular her zaman tartışır.","Kül çok değerlidir.","Evler yakın olmalıdır.","Yardım istemek ayıptır."],"Atasözü, insanların birbirinin yardımına her zaman ihtiyaç duyabileceğini anlatır."),
("Ses Bilgisi","“Ağaç” sözcüğüne “-ı” eki gelince “ağacı” olması hangi ses olayıdır?","Ünsüz yumuşaması",["Ünlü düşmesi","Ünlü daralması","Ünsüz benzeşmesi","Ses türemesi"],"Sert ünsüz “ç”, ünlüyle başlayan ek gelince yumuşak “c” olmuştur."),
("Cümle Bilgisi","“Kuşlar sabah erkenden ötüyor.” cümlesinin öznesi hangisidir?","Kuşlar",["sabah","erkenden","ötüyor","Yoktur"],"“Ötüyor” eylemini yapan “kuşlar” cümlenin öznesidir."),
("Cümle Bilgisi","“Annem bana yeni bir elbise aldı.” cümlesinde nesne hangisidir?","elbise",["bana","annem","yeni","aldı"],"Yüklemin “neyi?” sorusuna cevap veren sözcük “elbise”dir; belirtisiz nesnedir."),
("Cümle Bilgisi","Aşağıdaki cümlelerden hangisi olumsuzdur?","Bugün okula gitmedi.",["Bugün okula gitti.","Bugün okula gidecek.","Bugün okula gidiyor.","Bugün okula gelir."],"“Gitmedi” sözcüğündeki “-me” olumsuzluk ekidir."),
("Yazım Kuralları","Aşağıdaki cümlelerin hangisinde “ki” bitişik yazılmalıdır?","Masadaki kitabı al.",["Sandım ki gelmeyeceksin.","Öyle sevindi ki ağladı.","Bilirsin ki yalan söylemem.","Dedi ki yarın gelirim."],"“Masadaki”nin “-ki” eki aitlik bildiren ektir ve bitişik yazılır. Diğerlerindeki “ki” bağlaçtır ve ayrı yazılır."),
("Noktalama İşaretleri","Aşağıdaki cümlelerin hangisinde iki nokta (:) doğru kullanılmıştır?","Sepete şunları koydum: elma, armut ve muz.",["Ali: dün okula gitmedi.","Sepete: elma armut ve muz koydum.","Okula: gitmek istemedi.","Bu: kitabı okudum."],"İki nokta, açıklama ya da sıralama yapılacak yerde kullanılır; ilk cümlede sıralamadan önce doğru yerdedir."),
("Paragraf","Trafik kurallarına uymak, yalnızca ceza almamak için değil, hayat kurtarmak için de gereklidir. Bu parçada vurgulanan düşünce hangisidir?","Trafik kuralları can güvenliği için gereklidir.",["Cezalar artırılmalıdır.","Araç sayısı azaltılmalıdır.","Yürümek en iyi ulaşımdır.","Yollar genişletilmelidir."],"Parça, kurallara uymanın asıl amacının can güvenliği olduğunu söyler."),
]

def _m():
    L = []
    def add(*a): L.append(mk(*a, seed=len(L) * 8861 + 53))
    add("İkinci Dereceden Denklemler","x² + x − 6 = 0 denkleminin pozitif kökü kaçtır?",2,[1,3,6,-3],"x² + x − 6 = (x + 3)(x − 2) olduğundan kökler −3 ve 2’dir. Pozitif kök 2’dir.")
    add("İkinci Dereceden Denklemler","x² = 2x denkleminin kökleri toplamı kaçtır?",2,[0,1,3,4],"x² − 2x = x(x − 2) = 0 ⇒ x = 0 veya x = 2. Toplam 2.")
    add("Fonksiyonlar","f(x) = 2x − 1 ise f(3) + f(−1) kaçtır?",2,[1,3,4,8],"f(3) = 5 ve f(−1) = −3 olduğundan toplam 2’dir.")
    add("Üslü Sayılar","(2³)² işleminin sonucu kaçtır?",64,[12,32,36,128],"(2³)² = 2⁶ = 64.")
    add("Üslü Sayılar","2⁵ · 2⁻² işleminin sonucu kaçtır?",8,[4,16,32,64],"Üsler toplanır: 2^(5 − 2) = 2³ = 8.")
    add("Köklü Sayılar","√2 · √8 işleminin sonucu kaçtır?",4,[2,6,10,16],"√2 · √8 = √16 = 4.")
    add("Mutlak Değer","|a| = 3 ve |b| = 4 ise a + b toplamının alabileceği en büyük değer kaçtır?",7,[1,5,12,-7],"En büyük toplam a = 3 ve b = 4 için 7’dir.")
    add("Ortalama","3, 5, 7, 9, 11 sayılarının aritmetik ortalaması kaçtır?",7,[5,6,8,9],"Toplam 35, 35 / 5 = 7.")
    add("Temel Kavramlar","Üç basamaklı kaç tane doğal sayı vardır?",900,[899,999,1000,800],"En küçük 100, en büyük 999’dur. 999 − 100 + 1 = 900.")
    add("Bölme ve Bölünebilme","1 ile 50 arasında (1 ve 50 dahil) kaç tane 7’nin katı vardır?",7,[5,6,8,9],"50 / 7 = 7,14 olduğundan 7, 14, 21, 28, 35, 42, 49: 7 tane.")
    add("Asal Sayılar","100’den küçük kaç tane asal sayı vardır?",25,[20,23,24,26],"100’e kadar 2, 3, 5, 7, 11, ..., 97 olmak üzere 25 asal sayı bulunur.")
    add("EBOB - EKOK","12, 18 ve 30 sayılarının EBOB’u kaçtır?",6,[2,3,12,18],"12 = 2²·3, 18 = 2·3², 30 = 2·3·5. Ortak çarpanlar 2 ve 3: EBOB = 6.")
    add("Sayı Dizileri","4 + 7 + 10 + ... + 31 toplamı kaçtır?",175,[155,165,185,350],"Terim sayısı (31 − 4) / 3 + 1 = 10’dur. Toplam 10 · (4 + 31) / 2 = 175.")
    add("Sayı Dizileri","1 + 2 + 4 + 8 + 16 toplamı kaçtır?",31,[16,30,32,63],"Terimleri toplarsak 1 + 2 + 4 + 8 + 16 = 31 (2⁵ − 1).")
    add("Geometri","Çevresi 30 cm olan bir dikdörtgenin uzun kenarı kısa kenarının 2 katıdır. Alanı kaç cm²’dir?",50,[25,45,75,100],"Kenarlar a ve 2a ise 2(a + 2a) = 30 ⇒ a = 5. Alan 5 · 10 = 50 cm².")
    add("Geometri","Çevresi 24 cm olan karenin alanı kaç cm²’dir?",36,[24,48,64,144],"Kenar 24 / 4 = 6 cm’dir. Alan 36 cm².")
    add("Geometri","Tabanı 10 cm, yüksekliği 6 cm olan üçgenin alanı kaç cm²’dir?",30,[15,16,32,60],"Alan = taban · yükseklik / 2 = 10 · 6 / 2 = 30 cm².")
    add("Geometri","Çevresi 12π cm olan dairenin alanı kaç cm²’dir?","36π",["6π","12π","72π","144π"],"2πr = 12π ⇒ r = 6. Alan = π r² = 36π cm².")
    add("Yüzde Problemleri","80 TL’ye alınan bir mal %25 zararla satılırsa satış fiyatı kaç TL olur?",60,[20,55,64,100],"Zarar 80 · 0,25 = 20 TL’dir. Satış fiyatı 80 − 20 = 60 TL.")
    add("Yüzde Problemleri","1000 TL’lik anaparaya yıllık %10 basit faizle 2 yılda kaç TL faiz işler?",200,[100,110,210,220],"Faiz = 1000 · 0,10 · 2 = 200 TL.")
    add("İşçi Problemleri","Bir musluk boş bir havuzu 6 saatte doldurmaktadır. Musluk 2 saat açık kalırsa havuzun kaçta kaçı dolar?",F(1,3),[F(1,6),F(1,2),F(2,3),F(1,12)],"Musluk saatte havuzun 1/6’sını doldurur. 2 saatte 2/6 = 1/3’ü dolar.")
    return L
MATH_N6 = _m()
