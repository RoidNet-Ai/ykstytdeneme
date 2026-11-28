# Batch N8: hand-written, basic curriculum facts.
from fractions import Fraction as F
from math import comb, factorial, perm
from content_math2 import mk

FEN_N8 = [
("Kimya","Aşağıdakilerden hangisi asidik özelliktedir?","Limon suyu",["Sabunlu su","Çamaşır suyu","Kireç suyu","Karbonatlı su"],"Limon suyunda sitrik asit bulunur ve pH değeri 7’den küçüktür."),
("Kimya","Aşağıdakilerden hangisi bazik özelliktedir?","Sabunlu su",["Limon suyu","Sirke","Mide özsuyu","Gazoz"],"Sabunlu su bazik çözeltidir ve ele kayganlık hissi verir."),
("Kimya","Sirkenin içindeki asit hangisidir?","Asetik asit",["Sitrik asit","Hidroklorik asit","Sülfürik asit","Karbonik asit"],"Sirkede asetik asit bulunur ve ekşi tadı bundandır."),
("Kimya","Periyodik tabloda kaç periyot (yatay sıra) bulunur?","7",["5","6","8","18"],"Periyodik tabloda 7 periyot ve 18 grup vardır."),
("Kimya","Amonyağın formülü hangisidir?","NH₃",["N₂H","NO₃","N₃H","NH₂"],"Amonyak bir azot ve üç hidrojen atomundan oluşur."),
("Kimya","Doğal gazın ana bileşeni hangisidir?","Metan",["Propan","Bütan","Hidrojen","Karbonmonoksit"],"Doğal gazın büyük bölümü metan (CH₄) gazından oluşur."),
("Kimya","Sofra tuzunun kimyasal adı nedir?","Sodyum klorür",["Sodyum karbonat","Potasyum klorür","Kalsiyum klorür","Sodyum hidroksit"],"Sofra tuzu sodyum ve klordan oluşan sodyum klorür (NaCl) bileşiğidir."),
("Biyoloji","Bir hücre mitoz bölünme geçirdiğinde kaç yavru hücre oluşur?","2",["1","3","4","8"],"Mitoz bölünmede bir ana hücreden iki yavru hücre oluşur."),
("Biyoloji","Bir hücre mayoz bölünme sonunda kaç yavru hücre oluşturur?","4",["2","3","6","8"],"Mayozda iki ardışık bölünme gerçekleşir ve dört yavru hücre oluşur."),
("Biyoloji","Döllenme sonucunda oluşan ilk hücreye ne ad verilir?","Zigot",["Gamet","Embriyo","Spor","Tohum"],"Sperm ile yumurtanın birleşmesiyle oluşan hücre zigottur."),
("Biyoloji","Çiçekli bitkilerde polenlerin dişi organın tepeciğine ulaşmasına ne ad verilir?","Tozlaşma",["Döllenme","Çimlenme","Fotosentez","Terleme"],"Polenin dişi organa taşınması tozlaşmadır; döllenmeden önce gerçekleşir."),
("Biyoloji","Aşağıdakilerden hangisi tohumun çimlenmesi için gerekli koşullardan biri değildir?","Güneş ışığı",["Su","Oksijen","Uygun sıcaklık","Tohumun canlı olması"],"Çimlenme için su, oksijen ve uygun sıcaklık gerekir; ışık çoğu tohum için şart değildir."),
("Biyoloji","Kolun biseps kası kasıldığında triseps kası nasıl davranır?","Gevşer",["Kasılır","Kopar","Kemikleşir","Aynı kalır"],"Kaslar karşılıklı çalışır; biseps kasılınca triseps gevşer ve kol bükülür."),
("Biyoloji","Kan şekerini artıran hormon hangisidir?","Glukagon",["İnsülin","Tiroksin","Östrojen","Büyüme hormonu"],"Glukagon karaciğerdeki glikojenin yıkılmasını sağlayarak kan şekerini yükseltir."),
("Biyoloji","Metabolizma hızını düzenleyen hormon hangisidir?","Tiroksin",["İnsülin","Adrenalin","Testosteron","Östrojen"],"Tiroit bezinden salgılanan tiroksin, vücudun metabolizma hızını ayarlar."),
("Biyoloji","Denge ve koordinasyonu sağlayan beyin bölümü hangisidir?","Beyincik",["Büyük beyin","Omurilik soğanı","Omurilik","Hipotalamus"],"Beyincik kasların uyumlu çalışmasını ve vücut dengesini sağlar."),
("Fizik","300 km’lik yolu 4 saatte alan aracın ortalama hızı kaç km/sa’tir?","75",["60","70","80","100"],"Hız = yol / zaman = 300 / 4 = 75 km/sa."),
("Fizik","Durgun hâlden harekete başlayan cisim 5 saniyede 20 m/s hıza ulaşırsa ivmesi kaç m/s² olur?","4",["2","5","15","100"],"İvme = hız değişimi / zaman = 20 / 5 = 4 m/s²."),
("Fizik","Yük kolu 20 cm olan kaldıraçta 50 N’luk yük, kuvvet kolu 50 cm iken kaç N’luk kuvvetle dengelenir?","20",["10","25","30","125"],"Kaldıraç dengesi: kuvvet · kuvvet kolu = yük · yük kolu ⇒ F · 50 = 50 · 20 ⇒ F = 20 N."),
("Fizik","Basit makinelerle ilgili hangisi doğrudur?","İşten kazanç sağlamazlar",["İşten kazanç sağlarlar","Enerji üretirler","Hem kuvvetten hem işten kazandırırlar","Sürtünmeyi tamamen yok ederler"],"Basit makineler kuvvetten ya da yoldan kazandırır ama işten kazanç sağlamaz."),
("Fizik","Sabit makara ne işe yarar?","Kuvvetin yönünü değiştirir",["Kuvvetten kazandırır","İşten kazandırır","Yoldan kazandırır","Enerji üretir"],"Sabit makara kuvvetten kazanç sağlamaz, yalnızca uygulanan kuvvetin yönünü değiştirir."),
("Fizik","Kütlesi 400 g, hacmi 200 cm³ olan cismin yoğunluğu kaç g/cm³’tür?","2",["0,5","1","4","200"],"Yoğunluk = kütle / hacim = 400 / 200 = 2 g/cm³."),
("Fizik","0 °C kaç kelvin (K) eder?","273",["0","100","173","373"],"Kelvin = Celsius + 273 olduğundan 0 °C yaklaşık 273 K’dir."),
("Fizik","Frekansı yüksek olan ses nasıl algılanır?","İnce",["Kalın","Şiddetli","Yavaş","Hiç duyulmaz"],"Frekans arttıkça sesin tonu incelir; frekans azaldıkça ses kalınlaşır."),
("Fizik","İnsan kulağı yaklaşık hangi frekans aralığındaki sesleri duyabilir?","20-20 000 Hz",["2-200 Hz","200-2000 Hz","2000-200 000 Hz","20-2000 Hz"],"İnsan kulağı yaklaşık 20 Hz ile 20 000 Hz arasındaki sesleri duyar."),
("Fizik","Tarakla sürtülen kâğıt parçalarını çeken plastik tarakta hangi elektriklenme türü görülür?","Sürtünme ile elektriklenme",["Dokunma ile elektriklenme","Etki ile elektriklenme","Isıtma ile elektriklenme","Topraklama ile elektriklenme"],"Plastik tarak saça sürtününce elektron alıp negatif yüklenir; bu sürtünme ile elektriklenmedir."),
]

SOS_N8 = [
("Tarih","Mustafa Kemal Atatürk Samsun’a hangi tarihte çıkmıştır?","19 Mayıs 1919",["23 Nisan 1920","30 Ağustos 1922","29 Ekim 1923","4 Eylül 1919"],"Mustafa Kemal 19 Mayıs 1919’da Samsun’a çıkarak Millî Mücadele’yi başlattı."),
("Tarih","Sivas Kongresi hangi tarihte toplanmıştır?","4 Eylül 1919",["23 Temmuz 1919","19 Mayıs 1919","23 Nisan 1920","1 Kasım 1922"],"Sivas Kongresi 4 Eylül 1919’da toplanmıştır."),
("Tarih","Doğu Cephesi’nde Ermenilerle yapılan antlaşma hangisidir?","Gümrü Antlaşması",["Moskova Antlaşması","Mudanya Ateşkesi","Ankara Antlaşması","Sevr Antlaşması"],"Gümrü Antlaşması 1920’de TBMM’nin imzaladığı ilk antlaşmadır."),
("Tarih","Sakarya Zaferi’nden sonra TBMM, Mustafa Kemal’e hangi unvanı ve rütbeyi vermiştir?","Gazilik unvanı ve Mareşallik rütbesi",["Cumhurbaşkanlığı ve Başbakanlık","Paşalık ve Beylik","Halifelik ve Gazilik","Müşirlik ve Vezirlik"],"Sakarya Meydan Muharebesi’nden sonra Mustafa Kemal’e Gazi unvanı ve Mareşal rütbesi verildi."),
("Tarih","TBMM’nin kabul ettiği ilk anayasa hangisidir?","Teşkilat-ı Esasiye Kanunu",["Kanun-ı Esasi","1924 Anayasası","1961 Anayasası","Sened-i İttifak"],"Teşkilat-ı Esasiye Kanunu 1921’de kabul edilen ve millî egemenliği esas alan ilk anayasadır."),
("Tarih","Şapka Kanunu hangi yılda kabul edilmiştir?","1925",["1923","1924","1926","1928"],"Şapka Kanunu 1925’te kabul edilmiş, kıyafet alanındaki yeniliklerin başlangıcı olmuştur."),
("Tarih","Türk Dil Kurumu hangi yılda kurulmuştur?","1932",["1928","1930","1934","1936"],"Türk Dil Kurumu 1932’de Türkçeyi araştırmak ve geliştirmek amacıyla kurulmuştur."),
("Tarih","Türkiye II. Dünya Savaşı’nda genel olarak hangi politikayı izlemiştir?","Tarafsızlık",["İttifak","Saldırganlık","Yayılmacılık","Sömürgecilik"],"Türkiye savaşın büyük bölümünde tarafsız kalmaya çalışmış, 1945’te savaşa sembolik olarak katılmıştır."),
("Tarih","Birleşmiş Milletler hangi yılda kurulmuştur?","1945",["1919","1939","1950","1960"],"Birleşmiş Milletler II. Dünya Savaşı sonrasında 1945’te kurulmuştur."),
("Coğrafya","Türkiye hangi iki kıtada toprağa sahiptir?","Asya ve Avrupa",["Asya ve Afrika","Avrupa ve Afrika","Asya ve Amerika","Avrupa ve Amerika"],"Türkiye’nin büyük bölümü Asya’da, Trakya bölümü Avrupa’dadır."),
("Coğrafya","Dünya’nın en derin okyanus çukuru hangisidir?","Mariana Çukuru",["Puerto Riko Çukuru","Java Çukuru","Peru-Şili Çukuru","Kuril Çukuru"],"Mariana Çukuru Büyük Okyanus’ta yer alır ve yaklaşık 11 bin metre derindir."),
("Coğrafya","Dünya’nın en büyük sıcak çölü hangisidir?","Sahra Çölü",["Gobi Çölü","Kalahari Çölü","Atacama Çölü","Thar Çölü"],"Sahra Çölü Kuzey Afrika’da yer alır ve en büyük sıcak çöldür."),
("Coğrafya","Amazon Nehri hangi kıtada yer alır?","Güney Amerika",["Afrika","Asya","Avrupa","Avustralya"],"Amazon, Güney Amerika’da akar ve dünyanın en çok su taşıyan nehridir."),
("Coğrafya","Bir yerde uzun yıllar boyunca görülen hava olaylarının ortalamasına ne ad verilir?","İklim",["Hava durumu","Mevsim","Sıcaklık","Basınç"],"Hava durumu kısa süreli, iklim ise uzun yıllar boyunca ortalama hava koşullarıdır."),
("Coğrafya","Hava basıncı hangi aletle ölçülür?","Barometre",["Termometre","Higrometre","Anemometre","Pluviyometre"],"Barometre hava basıncını ölçer; termometre sıcaklığı, anemometre rüzgâr hızını ölçer."),
("Coğrafya","Depremin büyüklüğünü ölçmek için kullanılan ölçek hangisidir?","Richter ölçeği",["Beaufort ölçeği","Celsius ölçeği","Mohs ölçeği","Kelvin ölçeği"],"Richter ölçeği depremin yaydığı enerjiye göre büyüklüğünü ifade eder."),
("Coğrafya","Deprem dalgalarını kaydeden alet hangisidir?","Sismograf",["Barometre","Termometre","Anemometre","Higrometre"],"Sismograf, yer sarsıntılarını kaydeden alettir."),
("Felsefe","Genelden özele doğru giden akıl yürütme yöntemi hangisidir?","Tümdengelim",["Tümevarım","Analoji","Karşılaştırma","Sezgi"],"Tümdengelimde genel bir ilkeden yola çıkılarak özel sonuçlara varılır."),
("Felsefe","Özel örneklerden genel bir sonuca giden akıl yürütme yöntemi hangisidir?","Tümevarım",["Tümdengelim","Analoji","Sezgi","Diyalektik"],"Tümevarımda gözlenen özel örneklerden genel bir yargıya ulaşılır."),
("Felsefe","Güzel ve sanat üzerine düşünen felsefe dalı hangisidir?","Estetik",["Etik","Ontoloji","Epistemoloji","Mantık"],"Estetik, güzellik, sanat ve sanat eserlerinin değeri üzerine düşünür."),
("Din Kültürü","İslam tarihinde ilk müezzin kimdir?","Hz. Bilâl",["Hz. Ali","Hz. Ömer","Hz. Hamza","Hz. Osman"],"Hz. Bilâl-i Habeşî ezanı ilk okuyan müezzin olarak bilinir."),
("Din Kültürü","Müslümanların namazda yöneldiği yön neresidir?","Kâbe",["Mescid-i Nebevî","Mescid-i Aksâ","Arafat","Medine"],"Namazda yönelinen yöne kıble denir; kıble Mekke’deki Kâbe’dir."),
]

TR_N8 = [
("Cümle Bilgisi","“Dün gece çok yağmur yağdı.” cümlesinde “dün gece” hangi ögedir?","Zarf tümleci",["Özne","Nesne","Dolaylı tümleç","Yüklem"],"“Dün gece” eylemin zamanını bildirir; bu nedenle zarf tümlecidir."),
("Cümle Bilgisi","“Ali okula gitti.” cümlesinde “okula” hangi ögedir?","Dolaylı tümleç",["Özne","Belirtili nesne","Zarf tümleci","Yüklem"],"“Okula” yönelme hâli ekiyle “nereye?” sorusuna cevap verir; dolaylı tümleçtir."),
("Cümle Bilgisi","Aşağıdaki cümlelerden hangisi koşul bildirir?","Çalışırsan başarırsın.",["Çalıştı ve başardı.","Çalıştığı için başardı.","Başarmak için çalıştı.","Çalışırken şarkı söyledi."],"“-sa/-se” eki koşul bildirir; başarı çalışmaya bağlanmıştır."),
("Cümlede Anlam","Aşağıdaki cümlelerden hangisinde karşılaştırma vardır?","Ali, Veli’den daha uzundur.",["Ali dün okula gitti.","Ali hasta olduğu için gelmedi.","Ali kitap okumayı sever.","Ali yarın gelecek."],"“Daha uzundur” ifadesiyle iki kişi boy yönünden karşılaştırılmıştır."),
("Sözcükte Anlam","“Ateş pahası” deyiminin anlamı aşağıdakilerden hangisidir?","Çok pahalı",["Çok ucuz","Yanıcı","Sıcak","Kullanışlı"],"“Ateş pahası”, fiyatı çok yüksek olan şey için kullanılır."),
("Sözcükte Anlam","“Çam devirmek” deyiminin anlamı aşağıdakilerden hangisidir?","Yersiz ve ters bir söz söylemek",["Odun kesmek","Ormanı korumak","Çok çalışmak","Sert yürümek"],"“Çam devirmek”, yerinde olmayan, kırıcı bir söz söylemek demektir."),
("Sözcükte Anlam","“İşleyen demir ışıldar.” atasözünün anlamı aşağıdakilerden hangisidir?","Çalışan insan gelişir ve değer kazanır.",["Demir parlak bir madendir.","Her iş kolaydır.","Demir işlemek zordur.","Dinlenmek gerekir."],"Atasözü, çalışmaya devam eden kişinin yeteneklerinin geliştiğini anlatır."),
("Ses Bilgisi","“Çocuklar” sözcüğü kaç heceden oluşur?","3",["2","4","5","6"],"Sözcük ço-cuk-lar biçiminde üç heceye ayrılır."),
("Yazım Kuralları","Aşağıdakilerden hangisi doğru yazılmıştır?","Yirmi beş",["Yirmibeş","Yirmı beş","Yirmi-beş","Yirmibes"],"Sayılar yazıyla yazılırken her sözcük ayrı yazılır: “yirmi beş”."),
("Yazım Kuralları","Aşağıdaki cümlelerden hangisinde büyük harf kullanımı yanlıştır?","Pazartesi günü Okula gittim.",["Ankara Türkiye’nin başkentidir.","Dedem Mehmet Bey’e uğradı.","İstanbul’da hava soğuk.","Atatürk Barajı çok büyüktür."],"“Okul” cins isim olduğu için cümle içinde büyük harfle yazılmaz."),
("Paragraf","“Sabır acıdır ama meyvesi tatlıdır.” sözü ne anlatır?","Sabrın sonunda iyi sonuç alınır.",["Acı yemek sağlıklıdır.","Meyve ağaçları hızlı büyür.","Sabırsız olmak iyidir.","Her iş çabuk biter."],"Söz, sabırla beklemenin zahmetli olduğunu ama sonunda tatlı bir sonuç getirdiğini anlatır."),
]

def _m():
    L = []
    def add(*a): L.append(mk(*a, seed=len(L) * 7607 + 61))
    add("Rasyonel Sayılar","1/2 : 1/4 işleminin sonucu kaçtır?",2,[F(1,8),F(1,2),4,8],"Bölme, tersiyle çarpmadır: 1/2 · 4 = 2.")
    add("Rasyonel Sayılar","0,5 · 0,4 işleminin sonucu kaçtır?",F(1,5),[F(9,10),F(1,10),F(2,5),F(1,2)],"5 · 4 = 20 ve iki ondalık basamak olduğundan 0,20 = 1/5.")
    add("Temel Kavramlar","3 − 2 · (4 − 6) işleminin sonucu kaçtır?",7,[-1,1,-7,5],"Parantez: 4 − 6 = −2. 2 · (−2) = −4. 3 − (−4) = 7.")
    add("Temel Kavramlar","−3 + (−5) − (−2) işleminin sonucu kaçtır?",-6,[-10,-4,0,6],"−3 − 5 + 2 = −6.")
    add("Temel Kavramlar","(−2) · (−3) · (−4) işleminin sonucu kaçtır?",-24,[-12,-9,12,24],"İki negatifin çarpımı pozitiftir: 6. 6 · (−4) = −24.")
    add("EBOB - EKOK","15 ve 25 sayılarının EKOK’u kaçtır?",75,[5,50,100,375],"15 = 3 · 5, 25 = 5². En büyük üsler: 3 · 5² = 75.")
    add("Sayılar","Ardışık üç doğal sayının toplamı 72’dir. Bu sayıların en büyüğü kaçtır?",25,[23,24,26,27],"Ortadaki sayı 72 / 3 = 24’tür. Sayılar 23, 24, 25; en büyüğü 25.")
    add("Üslü Sayılar","x³ = −27 ise x kaçtır?",-3,[-9,-27,3,9],"(−3)³ = −27 olduğundan x = −3.")
    add("Fonksiyonlar","f(x) = x² − 1 ise f(−3) kaçtır?",8,[-10,-8,2,10],"f(−3) = 9 − 1 = 8.")
    add("Denklemler","2x − 3y = 1 denkleminde x = 2 ise y kaçtır?",1,[-1,0,2,3],"4 − 3y = 1 ⇒ y = 1.")
    add("Ortalama","4 sayının ortalaması 9’dur. Bu sayılara bir sayı eklenince ortalama 10 oluyor. Eklenen sayı kaçtır?",14,[10,12,15,18],"İlk toplam 36, yeni toplam 5 · 10 = 50. Eklenen sayı 50 − 36 = 14.")
    add("Hareket Problemleri","300 km’lik yolu 4 saatte alan aracın ortalama hızı kaç km/sa’tir?",75,[60,70,80,100],"Hız = yol / zaman = 300 / 4 = 75 km/sa.")
    add("İşçi Problemleri","Bir işi A tek başına 15 günde, B tek başına 10 günde bitirir. İkisi birlikte kaç günde bitirir?",6,[5,7,12,25],"Günlük iş 1/15 + 1/10 = 5/30 = 1/6. Birlikte 6 günde biter.")
    add("Oran - Orantı","24 elma iki kişi arasında 3 : 5 oranında paylaştırılıyor. Büyük pay kaç elmadır?",15,[9,12,16,18],"Toplam 8 paydır. 1 pay 3 elmadır. Büyük pay 5 · 3 = 15.")
    add("Olasılık","Hilesiz bir madeni para iki kez atılıyor. Birinin yazı, diğerinin tura gelme olasılığı kaçtır?",F(1,2),[F(1,4),F(1,3),F(3,4),F(1,8)],"YT ve TY olmak üzere 2 durum vardır; toplam 4 durum. Olasılık 2/4 = 1/2.")
    add("Permütasyon","1, 2, 3 rakamları birer kez kullanılarak üç basamaklı kaç farklı sayı yazılabilir?",6,[3,9,12,27],"3! = 6 farklı sayı yazılır.")
    add("Kombinasyon","7 kişilik bir gruptan 3 kişilik bir ekip kaç farklı biçimde seçilebilir?",comb(7,3),[21,42,70,210],"C(7, 3) = 7 · 6 · 5 / 6 = 35.")
    add("Geometri","Bir açının tümleyeni 35° ise bu açı kaç derecedir?",55,[45,65,125,145],"Tümler açıların toplamı 90°’dir. 90 − 35 = 55°.")
    add("Geometri","Bir açının bütünleyeni 65° ise bu açı kaç derecedir?",115,[25,65,105,125],"Bütünler açıların toplamı 180°’dir. 180 − 65 = 115°.")
    add("Geometri","Dik kenarları 9 cm ve 12 cm olan dik üçgenin hipotenüsü kaç cm’dir?",15,[13,14,16,21],"9² + 12² = 81 + 144 = 225 = 15².")
    add("Geometri","Köşegeni 10√2 cm olan karenin alanı kaç cm²’dir?",100,[50,20,200,10],"Köşegen = kenar · √2 olduğundan kenar 10 cm’dir. Alan 100 cm².")
    add("Geometri","Tabanı 9 cm, yüksekliği 4 cm olan paralelkenarın alanı kaç cm²’dir?",36,[13,18,26,72],"Alan = taban · yükseklik = 9 · 4 = 36 cm².")
    return L
MATH_N8 = _m()
