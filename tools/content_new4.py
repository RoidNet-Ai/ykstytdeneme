# Batch N4: hand-written, basic curriculum facts.
from fractions import Fraction as F
from math import comb, factorial, perm, gcd
from content_math2 import mk

FEN_N4 = [
("Kimya","Atom numarası 20 olan element aşağıdakilerden hangisidir?","Kalsiyum",["Potasyum","Magnezyum","Sodyum","Alüminyum"],"Periyodik tabloda 20. sırada kalsiyum (Ca) yer alır. Atom numarası proton sayısına eşittir."),
("Kimya","En hafif element olan ve atom numarası 1 olan element hangisidir?","Hidrojen",["Helyum","Lityum","Oksijen","Azot"],"Hidrojenin çekirdeğinde 1 proton vardır; atom numarası 1’dir ve en hafif elementtir."),
("Kimya","Simgesi Au olan element hangisidir?","Altın",["Gümüş","Bakır","Alüminyum","Argon"],"Altının simgesi Latince aurum adından gelen Au’dur."),
("Kimya","Simgesi Ag olan element hangisidir?","Gümüş",["Altın","Argon","Alüminyum","Azot"],"Gümüşün simgesi Latince argentum adından gelen Ag’dir."),
("Kimya","Simgesi Cu olan element hangisidir?","Bakır",["Karbon","Kalsiyum","Klor","Kobalt"],"Bakırın simgesi Latince cuprum adından gelen Cu’dur."),
("Kimya","Aşağıdakilerden hangisi bir soy gazdır?","Neon",["Oksijen","Azot","Klor","Hidrojen"],"Helyum, neon ve argon gibi 8A grubu elementleri soy gazdır; kararlı yapıları nedeniyle tepkimeye isteksizdirler."),
("Kimya","Atmosferde en fazla bulunan gaz hangisidir?","Azot",["Oksijen","Karbondioksit","Argon","Hidrojen"],"Havanın yaklaşık %78’i azot, %21’i oksijendir."),
("Kimya","Karbondioksit gazının formülü hangisidir?","CO₂",["CO","C₂O","CO₃","C₂O₂"],"Karbondioksit bir karbon ve iki oksijen atomundan oluşur; formülü CO₂’dir."),
("Biyoloji","Hücre zarının temel görevi aşağıdakilerden hangisidir?","Madde alışverişini denetlemek",["Protein sentezlemek","ATP üretmek","Kalıtım bilgisini taşımak","Besinleri depolamak"],"Hücre zarı seçici geçirgendir; hücreye girip çıkan maddeleri denetler."),
("Biyoloji","Akyuvarların (beyaz kan hücreleri) temel görevi nedir?","Vücudu mikroplara karşı savunmak",["Oksijen taşımak","Kanı pıhtılaştırmak","Besin taşımak","Hormon üretmek"],"Akyuvarlar bağışıklık sisteminin hücreleridir; mikroorganizmalara karşı savunma yapar."),
("Biyoloji","Kan pulcuklarının (trombositlerin) görevi nedir?","Kanın pıhtılaşmasını sağlamak",["Oksijen taşımak","Mikropları yok etmek","Hormon taşımak","Besin sindirmek"],"Trombositler yaralanma durumunda pıhtı oluşturarak kanamayı durdurur."),
("Biyoloji","İnsan kalbi kaç odacıktan oluşur?","4",["2","3","5","6"],"İnsan kalbinde iki kulakçık ve iki karıncık olmak üzere dört odacık vardır."),
("Biyoloji","Bitkilerde su ve mineral maddeleri kökten yapraklara taşıyan doku hangisidir?","Odun borusu",["Soymuk borusu","Örtü doku","Depo doku","Fotosentez dokusu"],"Odun boruları kökten alınan su ve mineralleri yapraklara iletir; soymuk boruları ise besini taşır."),
("Biyoloji","Yaprakta gaz alışverişinin yapıldığı yapı hangisidir?","Gözenek (stoma)",["Kütikula","Odun borusu","Kök tüyü","Çiçek tozu"],"Yaprağın alt yüzeyinde bulunan gözenekler CO₂ alıp O₂ ve su buharı verir."),
("Biyoloji","Kalıtsal özellikleri taşıyan DNA parçalarına ne ad verilir?","Gen",["Hormon","Enzim","Protein","Vitamin"],"Gen, bir özelliğin oluşumunu belirleyen DNA parçasıdır."),
("Biyoloji","Aşağıdaki canlılardan hangisi memeli bir hayvandır?","Yarasa",["Penguen","Timsah","Kurbağa","Yılan"],"Yarasa uçabilen bir memelidir; yavrusunu doğurur ve sütle besler."),
("Biyoloji","Aşağıdaki canlılardan hangisi omurgasızdır?","Solucan",["Balık","Kurbağa","Kuş","Yılan"],"Solucan halkalı solucanlar grubundandır ve omurgası yoktur."),
("Fizik","Dinamo hangi enerji dönüşümünü sağlar?","Hareket enerjisini elektrik enerjisine",["Elektrik enerjisini hareket enerjisine","Işık enerjisini ısıya","Kimyasal enerjiyi ışığa","Isı enerjisini sese"],"Dinamo dönen bir mıknatıs ya da bobinle mekanik enerjiyi elektrik enerjisine çevirir."),
("Fizik","Pil hangi enerji dönüşümünü gerçekleştirir?","Kimyasal enerjiyi elektrik enerjisine",["Işık enerjisini elektrik enerjisine","Elektrik enerjisini ısıya","Hareket enerjisini sese","Isı enerjisini ışığa"],"Pillerde kimyasal tepkimeler elektrik enerjisi üretir."),
("Fizik","Aşağıdakilerden hangisi yenilenebilir enerji kaynağıdır?","Rüzgâr",["Kömür","Petrol","Doğal gaz","Uranyum"],"Rüzgâr, güneş ve su gibi kaynaklar doğada kendini yeniler; kömür, petrol ve doğal gaz fosil yakıttır."),
("Fizik","Güneş Sistemi’nin en büyük gezegeni hangisidir?","Jüpiter",["Satürn","Neptün","Dünya","Mars"],"Jüpiter, Güneş Sistemi’nin en büyük gezegenidir."),
("Fizik","Güneş’e en yakın gezegen hangisidir?","Merkür",["Venüs","Dünya","Mars","Jüpiter"],"Merkür, Güneş’e en yakın gezegendir."),
("Fizik","Kızıl gezegen olarak bilinen gezegen hangisidir?","Mars",["Venüs","Merkür","Satürn","Neptün"],"Mars yüzeyindeki demir oksit nedeniyle kızıl görünür."),
("Fizik","Sesin şiddeti hangi birimle ölçülür?","Desibel",["Hertz","Joule","Watt","Metre"],"Ses şiddeti desibel (dB), frekans ise hertz (Hz) ile ölçülür."),
("Fizik","Işık yılı hangi büyüklüğün birimidir?","Uzunluk",["Zaman","Hız","Enerji","Kütle"],"Işık yılı, ışığın bir yılda aldığı yoldur; bir uzaklık birimidir."),
]

SOS_N4 = [
("Tarih","Göktürklerin yazılı belgeleri olan yazıtlar hangi adla bilinir?","Orhun Yazıtları",["Kutadgu Bilig","Divanü Lügati’t-Türk","Atabetü’l-Hakayık","Dede Korkut Hikâyeleri"],"Orhun Yazıtları 8. yüzyılda dikilmiş, Türk adının geçtiği en eski yazılı belgelerdir."),
("Tarih","Divanü Lügati’t-Türk’ün yazarı kimdir?","Kaşgarlı Mahmud",["Yusuf Has Hacib","Ahmet Yesevi","Yunus Emre","Edip Ahmet Yükneki"],"Kaşgarlı Mahmud 11. yüzyılda Türkçenin ilk sözlüğünü yazmıştır."),
("Tarih","Kutadgu Bilig adlı eserin yazarı kimdir?","Yusuf Has Hacib",["Kaşgarlı Mahmud","Ahmet Yesevi","Mevlânâ","Edip Ahmet Yükneki"],"Yusuf Has Hacib, Karahanlı döneminde yazdığı Kutadgu Bilig’de devlet yönetimi ve ahlak konularını işler."),
("Tarih","Müslüman olan ilk Türk devleti hangisidir?","Karahanlılar",["Göktürkler","Uygurlar","Hunlar","Osmanlılar"],"Karahanlılar Satuk Buğra Han döneminde İslamiyet’i kabul eden ilk Türk devletidir."),
("Tarih","Nizamiye Medreselerini kuran Selçuklu veziri kimdir?","Nizamülmülk",["Alp Arslan","Melikşah","Tuğrul Bey","Selahaddin Eyyubi"],"Nizamülmülk, Büyük Selçuklu Devleti’nde eğitimi yaygınlaştırmak için Nizamiye Medreselerini kurmuştur."),
("Tarih","Mohaç Meydan Muharebesi hangi padişah döneminde yapılmıştır?","Kanuni Sultan Süleyman",["Fatih Sultan Mehmed","Yavuz Sultan Selim","II. Selim","IV. Murad"],"Mohaç Savaşı 1526’da Kanuni Sultan Süleyman döneminde yapılmış, Macar Krallığı yenilmiştir."),
("Tarih","Divan-ı Hümayun’a padişah adına kim başkanlık ederdi?","Sadrazam",["Şeyhülislam","Defterdar","Nişancı","Kazasker"],"Divan-ı Hümayun’a padişah adına sadrazam başkanlık ederdi."),
("Tarih","Osmanlı Devleti’nde mali işlerden sorumlu üst görevli kimdir?","Defterdar",["Nişancı","Kazasker","Sadrazam","Kadı"],"Defterdar, devletin gelir ve giderleriyle ilgili mali işlerden sorumludur."),
("Tarih","Ankara hangi tarihte başkent ilan edilmiştir?","13 Ekim 1923",["23 Nisan 1920","29 Ekim 1923","30 Ağustos 1922","24 Temmuz 1923"],"Ankara, 13 Ekim 1923’te TBMM kararıyla başkent ilan edilmiştir."),
("Tarih","Başkomutanlık Meydan Muharebesi hangi yılda yapılmıştır?","1922",["1920","1921","1923","1924"],"Başkomutanlık Meydan Muharebesi 26 Ağustos-18 Eylül 1922’de yapılmış, 30 Ağustos’ta kesin zafer kazanılmıştır."),
("Coğrafya","Çanakkale Boğazı hangi iki denizi birbirine bağlar?","Marmara Denizi ile Ege Denizi",["Karadeniz ile Marmara Denizi","Ege Denizi ile Akdeniz","Karadeniz ile Ege Denizi","Marmara Denizi ile Akdeniz"],"Çanakkale Boğazı Marmara Denizi’ni Ege Denizi’ne, İstanbul Boğazı ise Karadeniz’i Marmara Denizi’ne bağlar."),
("Coğrafya","Zeytin en çok hangi iklim tipinin görüldüğü yerlerde yetişir?","Akdeniz iklimi",["Karasal iklim","Karadeniz iklimi","Kutup iklimi","Çöl iklimi"],"Zeytin, yazları sıcak ve kurak, kışları ılık ve yağışlı Akdeniz ikliminde iyi yetişir."),
("Coğrafya","Türkiye’de çay tarımı en çok hangi bölgede yapılır?","Karadeniz Bölgesi",["Ege Bölgesi","Marmara Bölgesi","Akdeniz Bölgesi","İç Anadolu Bölgesi"],"Çay, yıl boyu yağış alan Doğu Karadeniz kıyılarında yetiştirilir."),
("Coğrafya","Fiziki haritalarda mavi renk genellikle neyi gösterir?","Su alanlarını",["Dağları","Ovaları","Çölleri","Şehirleri"],"Fiziki haritalarda mavi tonlar deniz, göl ve akarsu gibi su alanlarını gösterir."),
("Coğrafya","Harita ölçeği büyüdükçe haritada ne olur?","Ayrıntı artar, gösterilen alan küçülür",["Ayrıntı azalır, alan büyür","Ayrıntı ve alan aynı kalır","Yalnızca renkler değişir","Harita bozulur"],"Büyük ölçekli haritalar küçük alanları ayrıntılı gösterir; küçük ölçekli haritalar geniş alanları genel hatlarıyla gösterir."),
("Din Kültürü","Ramazan Bayramı hangi hicrî ayın ilk günüdür?","Şevval",["Zilhicce","Muharrem","Recep","Şaban"],"Ramazan ayından sonra gelen Şevval ayının ilk günü Ramazan Bayramı’dır."),
("Din Kültürü","Kurban Bayramı hangi hicrî ayda kutlanır?","Zilhicce",["Şevval","Muharrem","Recep","Safer"],"Kurban Bayramı, Zilhicce ayının 10. gününde başlar ve hac mevsimine denk gelir."),
("Din Kültürü","İslam tarihinde ilk halife kimdir?","Hz. Ebû Bekir",["Hz. Ömer","Hz. Osman","Hz. Ali","Hz. Hamza"],"Hz. Muhammed’in vefatından sonra seçilen ilk halife Hz. Ebû Bekir’dir."),
("Felsefe","Bilimsel bilginin ayırt edici özelliklerinden biri aşağıdakilerden hangisidir?","Test edilebilir olması",["Kişiden kişiye değişmesi","Yalnızca inanca dayanması","Hiç değişmemesi","Sezgiyle kesinleşmesi"],"Bilimsel bilgi gözlem ve deneyle sınanabilir; yeni kanıtlarla gelişebilir."),
]

TR_N4 = [
("Ses Bilgisi","Aşağıdaki sözcüklerden hangisi büyük ünlü uyumuna uymaz?","Kalem",["Okul","Gözlük","Çocuk","Kuzu"],"“Kalem” sözcüğünde kalın ünlü (a) ile ince ünlü (e) bir arada bulunduğu için büyük ünlü uyumuna uymaz."),
("Ses Bilgisi","Aşağıdaki sözcüklerden hangisi büyük ünlü uyumuna uyar?","Okul",["Kalem","Elma","Anne","Kitap"],"“Okul” sözcüğünde iki ünlü de kalın (o, u) olduğu için büyük ünlü uyumuna uyar."),
("Yazım Kuralları","Aşağıdaki cümlelerin hangisinde “mi” soru ekinin yazımı yanlıştır?","Sen geldinmi?",["Sen geldin mi?","Gelecek misin?","Okudun mu?","Hazır mısın?"],"Soru eki “mi” her zaman ayrı yazılır. “Geldinmi” yanlıştır; doğrusu “geldin mi”dir."),
("Yazım Kuralları","Aşağıdaki sözcüklerden hangisi doğru yazılmıştır?","Yanlış",["Yalnış","Yanliş","Yanlıs","Yannış"],"Doğru yazım “yanlış”tır."),
("Yazım Kuralları","Aşağıdaki sözcüklerden hangisi doğru yazılmıştır?","Şoför",["Şöför","Şofor","Soför","Şöfer"],"Fransızcadan geçen sözcüğün Türkçedeki doğru yazımı “şoför”dür."),
("Sözcük Türleri","Aşağıdaki cümlelerin hangisinde “güzel” sözcüğü zarf olarak kullanılmıştır?","Çocuk şiiri güzel okudu.",["Güzel bir şiir okudu.","Bahçede güzel çiçekler açtı.","Güzel kızı gördüm.","Güzel günler yakındır."],"İlk cümlede “güzel”, “okudu” eylemini nasıl sorusuyla niteler; zarftır. Diğerlerinde isimleri niteleyen sıfattır."),
("Sözcük Türleri","Aşağıdaki cümlelerden hangisinde zarf-fiil vardır?","Koşarak eve geldi.",["Koştu.","Koşuyorum.","Koşacağız.","Koşmuştuk."],"“Koşarak” sözcüğündeki “-arak” eki zarf-fiil yapar; diğerleri çekimli fiillerdir."),
("Dil Bilgisi","“Yarın sinemaya gideceğiz.” cümlesindeki yüklemin kipi nedir?","Gelecek zaman",["Geniş zaman","Şimdiki zaman","Görülen geçmiş zaman","Emir kipi"],"“-ecek” eki gelecek zaman kipini bildirir."),
("Dil Bilgisi","“Her sabah erkenden kalkar.” cümlesindeki yüklemin kipi nedir?","Geniş zaman",["Gelecek zaman","Şimdiki zaman","Görülen geçmiş zaman","Dilek kipi"],"“-r” eki alışkanlık bildiren geniş zaman kipidir."),
("Dil Bilgisi","“Dün akşam eve erken geldim.” cümlesindeki yüklemin kipi nedir?","Görülen geçmiş zaman",["Gelecek zaman","Geniş zaman","Şimdiki zaman","Emir kipi"],"“-di” eki kişinin şahit olduğu geçmiş olayları bildirir."),
("Cümle Bilgisi","“Ali dün bana bir kitap verdi.” cümlesinde dolaylı tümleç hangisidir?","bana",["Ali","dün","kitap","verdi"],"“Bana” yönelme hâli ekiyle “kime?” sorusuna cevap veren dolaylı tümleçtir."),
("Paragraf","Spor yapmak vücudu güçlendirir, stresi azaltır ve uykuyu düzenler. Bu parça aşağıdakilerden hangisini anlatmaktadır?","Sporun yararlarını",["Beslenme kurallarını","Uykunun önemini","Stresin nedenlerini","Vücut yapısını"],"Parçada sporun vücuda, ruh haline ve uykuya faydaları sıralanır."),
]

def _m():
    L = []
    def add(*a): L.append(mk(*a, seed=len(L) * 6841 + 43))
    add("Sayılar","Ardışık üç çift sayının toplamı 48’dir. Bu sayıların en küçüğü kaçtır?",14,[10,12,16,18],"Ortadaki sayı 48 / 3 = 16’dır. Sayılar 14, 16, 18 olur; en küçüğü 14.")
    add("Çarpanlara Ayırma","x + 1/x = 3 ise x² + 1/x² kaçtır?",7,[5,6,9,11],"(x + 1/x)² = x² + 2 + 1/x² = 9 ⇒ x² + 1/x² = 7.")
    add("Eşitsizlikler","2x + 3 < 11 eşitsizliğini sağlayan en büyük tam sayı kaçtır?",3,[2,4,5,8],"2x < 8 ⇒ x < 4. Eşitlik dahil olmadığı için en büyük tam sayı 3’tür.")
    add("Kümeler","A = {1, 2, 3, 4, 5} ve B = {4, 5, 6, 7, 8} ise A ∩ B kümesinin kaç elemanı vardır?",2,[1,3,4,5],"Ortak elemanlar 4 ve 5’tir; kesişimde 2 eleman vardır.")
    add("Bölme ve Bölünebilme","Bir sayı 5’e bölündüğünde bölüm 7, kalan 3’tür. Bu sayı kaçtır?",38,[33,35,40,42],"Bölünen = bölen · bölüm + kalan = 5 · 7 + 3 = 38.")
    add("EBOB - EKOK","24 ve 36 sayılarının EBOB’u kaçtır?",gcd(24,36),[6,8,18,72],"24 = 2³ · 3 ve 36 = 2² · 3². Ortak çarpanların en küçük üsleri: 2² · 3 = 12.")
    add("EBOB - EKOK","6 ve 8 sayılarının EKOK’u kaçtır?",24,[2,12,14,48],"6 = 2 · 3 ve 8 = 2³. En büyük üsler: 2³ · 3 = 24.")
    add("Köklü Sayılar","√(x + 1) = 4 ise x kaçtır?",15,[3,4,16,17],"Her iki tarafın karesi alınırsa x + 1 = 16 ve x = 15.")
    add("Fonksiyonlar","f(x) = x + 3 ve g(x) = 2x ise (g ∘ f)(2) kaçtır?",10,[7,8,9,14],"f(2) = 5, g(5) = 10.")
    add("Sayı Dizileri","1 + 2 + 3 + ... + 10 toplamı kaçtır?",55,[45,50,60,100],"n(n + 1) / 2 = 10 · 11 / 2 = 55.")
    add("Olasılık","İki hilesiz zar atıldığında üst yüzlerdeki sayıların toplamının 5 olma olasılığı kaçtır?",F(1,9),[F(1,12),F(1,6),F(5,36),F(1,4)],"Toplamı 5 yapan durumlar (1,4), (2,3), (3,2), (4,1) olmak üzere 4’tür. 4/36 = 1/9.")
    add("Permütasyon","6 kişi sıraya dizilirken belirli iki kişi yan yana durmak istiyor. Kaç farklı sıralama vardır?",2*factorial(5),[120,360,480,720],"İki kişiyi tek bir blok sayarsak 5! dizilim olur; blok içinde 2! sıralama vardır: 120 · 2 = 240.")
    add("Geometri","Bir kenarı 6 cm olan karenin köşegeni kaç cm’dir?","6√2",["6√3","12","3√2","6"],"Köşegen = kenar · √2 = 6√2.")
    add("Geometri","Yarıçapı 3 cm olan dairenin alanı kaç cm²’dir?","9π",["3π","6π","18π","27π"],"Alan = π r² = 9π cm².")
    add("Geometri","Kenar uzunlukları 3 cm, 4 cm ve x cm olan bir üçgende x tam sayı ise x en çok kaç olabilir?",6,[4,5,7,8],"Üçgen eşitsizliğine göre x < 3 + 4 = 7. Tam sayı olarak en büyük değer 6’dır.")
    add("Denklemler","Bir sayının 2 katının 3 eksiği 15’tir. Bu sayı kaçtır?",9,[6,8,12,18],"2x − 3 = 15 ⇒ 2x = 18 ⇒ x = 9.")
    add("Hareket Problemleri","Saatte 72 km hızla giden aracın hızı kaç m/s’dir?",20,[10,25,36,72],"72 km/sa = 72 · 1000 / 3600 = 20 m/s.")
    add("Yüzde Problemleri","25 sayısının %20’si kaçtır?",5,[2,4,10,20],"25 · 0,2 = 5.")
    return L
MATH_N4 = _m()
