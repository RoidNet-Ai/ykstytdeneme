# Batch N1 (28.11 evening): hand-written, facts checked against MEB curriculum basics.
from fractions import Fraction as F
from math import comb, factorial, perm
from content_math2 import mk

FEN_N1 = [
("Kimya","Elektron dizilimi 2, 8, 1 olan nötr bir atomun atom numarası kaçtır?","11",["8","9","10","12"],"Nötr atomda elektron sayısı proton sayısına eşittir. 2 + 8 + 1 = 11 elektron olduğundan atom numarası 11’dir."),
("Kimya","Proton sayıları aynı, nötron sayıları farklı olan atomlara ne ad verilir?","İzotop",["İzobar","İzoton","Allotrop","Katyon"],"Aynı elementin nötron sayıları farklı atomlarına izotop denir; örneğin karbon-12 ve karbon-14."),
("Kimya","Metallerin genel özelliği aşağıdakilerden hangisidir?","Isıyı ve elektriği iyi iletirler",["Isıyı hiç iletmezler","Elektriği iletmezler","Oda koşulunda gazdırlar","Kırılgan ve matturlar"],"Metaller serbest elektronları sayesinde ısıyı ve elektriği iyi iletir; ayrıca işlenebilir ve parlaktır."),
("Kimya","Kimyasal tepkimelerde kütlenin korunumu yasasını ortaya koyan bilim insanı kimdir?","Lavoisier",["Dalton","Mendeleyev","Rutherford","Avogadro"],"Lavoisier, kapalı kapta yapılan tepkimelerde toplam kütlenin değişmediğini göstermiştir."),
("Kimya","İlk düzenli periyodik tabloyu elementleri atom kütlelerine göre sıralayarak yayımlayan bilim insanı kimdir?","Mendeleyev",["Bohr","Thomson","Curie","Rutherford"],"Mendeleyev 1869’da elementleri artan atom kütlesine ve benzer özelliklerine göre dizdi; henüz bulunmamış elementler için boşluk bıraktı."),
("Kimya","Sofra tuzu olan NaCl bileşiğinde atomlar arasındaki bağ türü hangisidir?","İyonik bağ",["Kovalent bağ","Metalik bağ","Hidrojen bağı","Van der Waals bağı"],"Metal olan sodyum elektron verir, ametal olan klor alır; zıt yüklü iyonlar arasında iyonik bağ oluşur."),
("Kimya","Demirin zamanla paslanması hangi tür değişimdir?","Kimyasal değişim",["Fiziksel değişim","Hal değişimi","Çözünme olayı","Erime olayı"],"Paslanmada demir oksijenle tepkimeye girip yeni bir madde oluşturur; yeni madde oluştuğu için kimyasal değişimdir."),
("Kimya","Mide özsuyunda bulunan ve tuz ruhu olarak da bilinen asit hangisidir?","Hidroklorik asit",["Sülfürik asit","Nitrik asit","Karbonik asit","Asetik asit"],"Mide özsuyunda bulunan asit HCl’dir ve halk arasında tuz ruhu olarak anılır."),
("Biyoloji","DNA’nın yapısındaki nükleotitlerde hangi şeker bulunur?","Deoksiriboz",["Riboz","Glikoz","Früktoz","Sakkaroz"],"DNA’da deoksiriboz şekeri, RNA’da ise riboz şekeri bulunur."),
("Biyoloji","Küçük moleküllerin enerji harcanmadan çok yoğun ortamdan az yoğun ortama geçişine ne ad verilir?","Difüzyon",["Aktif taşıma","Endositoz","Ekzositoz","Fagositoz"],"Difüzyon, derişim farkı yönünde gerçekleşen ve ATP gerektirmeyen pasif taşımadır."),
("Biyoloji","Fotosentezde ışık enerjisi hangi enerji türüne dönüştürülerek depolanır?","Kimyasal enerji",["Isı enerjisi","Ses enerjisi","Elektrik enerjisi","Mekanik enerji"],"Bitkiler ışık enerjisini glikozun kimyasal bağlarında depolar."),
("Biyoloji","İnsan vücudundaki en büyük organ aşağıdakilerden hangisidir?","Deri",["Karaciğer","Akciğer","Kalp","Beyin"],"Deri yüzey alanı ve ağırlığı bakımından vücudun en büyük organıdır."),
("Biyoloji","Kalıtımda baskın özelliğin yanında ortaya çıkmayan özellik için ne denir?","Çekinik özellik",["Eş baskın özellik","Ara özellik","Kalıtsal özellik","Mutasyon"],"Baskın alel varlığında fenotipte görülmeyen, yalnızca iki çekinik alelle ortaya çıkan özelliğe çekinik denir."),
("Biyoloji","Bir insan vücut hücresinde kaç kromozom bulunur?","46",["23","44","48","92"],"İnsan vücut hücreleri 23 çift, yani 46 kromozom taşır; üreme hücreleri ise 23 kromozom taşır."),
("Fizik","Bir cismin hızının zamana göre değişimine ne ad verilir?","İvme",["Sürat","Momentum","Kuvvet","Yer değiştirme"],"İvme, birim zamandaki hız değişimidir; birimi m/s²’dir."),
("Fizik","Işığın boşluktaki yaklaşık hızı aşağıdakilerden hangisidir?","300 000 km/s",["3 000 km/s","30 000 km/s","150 000 km/s","340 000 km/s"],"Işığın boşluktaki hızı yaklaşık 3 · 10⁸ m/s, yani 300 000 km/s’dir."),
("Fizik","Ses aşağıdaki ortamların hangisinde en hızlı yayılır?","Çelik gibi katılarda",["Havada","Hidrojen gazında","Boşlukta","Su buharında"],"Ses, tanecikleri birbirine yakın olan katılarda daha hızlı yayılır; boşlukta hiç yayılmaz."),
("Fizik","Seri bağlı bir devrede ampullerden biri bozulursa ne olur?","Diğer ampuller de söner",["Diğerleri daha parlak yanar","Hiçbir şey değişmez","Yalnızca yanındaki söner","Devre akımı artar"],"Seri devrede tek bir yol vardır; bir ampul bozulunca akım kesilir ve hepsi söner."),
("Fizik","Işığın bir ortamdan başka bir ortama geçerken doğrultu değiştirmesine ne ad verilir?","Kırılma",["Yansıma","Soğurulma","Yayılma","Saçılma"],"Işık yoğunluğu farklı iki ortam arasında geçerken hızı değiştiği için yön değiştirir; buna kırılma denir."),
("Fizik","Kilovatsaat (kWh) hangi fiziksel büyüklüğün birimidir?","Enerji",["Güç","Kuvvet","Gerilim","Akım şiddeti"],"Güç (kW) ile zaman (saat) çarpılınca enerji elde edilir; elektrik faturaları kWh üzerinden hesaplanır."),
]

SOS_N1 = [
("Coğrafya","Türkiye sınırları içinde doğup yine Türkiye’de denize dökülen en uzun akarsu hangisidir?","Kızılırmak",["Sakarya","Yeşilırmak","Seyhan","Gediz"],"Kızılırmak yaklaşık 1355 km uzunluğuyla Karadeniz’e dökülür ve yolunun tamamı Türkiye sınırları içindedir."),
("Coğrafya","Ölçeği 1/100 000 olan bir haritada 3 cm’lik uzaklık gerçekte kaç km’dir?","3",["30","0,3","300","1,5"],"1 cm harita üzerinde 100 000 cm = 1 km demektir. 3 cm gerçekte 3 km eder."),
("Coğrafya","Dünya’nın kendi ekseni etrafındaki dönüşünün sonucu aşağıdakilerden hangisidir?","Gece ile gündüzün oluşması",["Mevsimlerin oluşması","Yılın 365 gün olması","Gündüz sürelerinin yıl boyunca değişmesi","Yörünge düzleminin eğilmesi"],"Dünya 24 saatte bir kendi etrafında döner; Güneş’e dönük yüz gündüz, dönük olmayan yüz gece olur."),
("Coğrafya","Türkiye’de yıllık yağış miktarının en fazla olduğu kıyı bölümü hangisidir?","Doğu Karadeniz",["Ege kıyıları","Doğu Akdeniz kıyıları","Marmara kıyıları","Güneydoğu Anadolu"],"Doğu Karadeniz, dağların denize paralel uzanması ve nemli hava kütlelerini yükseltmesi nedeniyle en çok yağış alan bölümdür."),
("Tarih","Osmanlı Devleti’nde Orhan Bey döneminde kurulan ilk düzenli ordu birliği hangisidir?","Yaya ve Müsellem",["Yeniçeri Ocağı","Nizam-ı Cedid","Tımarlı sipahi","Sekban"],"Orhan Bey döneminde ücretli, düzenli piyade ve süvari birlikleri olan yaya ve müsellemler kuruldu."),
("Tarih","Tanzimat Fermanı hangi padişah döneminde ilan edilmiştir?","Abdülmecid",["II. Mahmud","Abdülaziz","II. Abdülhamid","III. Selim"],"Tanzimat Fermanı (Gülhane Hatt-ı Hümayunu) 1839’da Abdülmecid döneminde Mustafa Reşit Paşa tarafından okundu."),
("Tarih","Preveze Deniz Savaşı hangi yılda yapılmıştır?","1538",["1453","1517","1571","1683"],"Preveze Deniz Savaşı 1538’de Barbaros Hayreddin Paşa komutasındaki Osmanlı donanmasının zaferiyle sonuçlandı."),
("Tarih","Soyadı Kanunu hangi yılda kabul edilmiştir?","1934",["1926","1928","1930","1938"],"Soyadı Kanunu 1934’te kabul edildi ve aynı yıl Mustafa Kemal’e “Atatürk” soyadı verildi."),
("Tarih","Türk kadınına milletvekili seçme ve seçilme hakkı hangi yılda verilmiştir?","1934",["1923","1926","1930","1945"],"Kadınlara belediye seçimlerinde hak 1930’da, milletvekili seçme ve seçilme hakkı ise 1934’te tanındı."),
("Tarih","Kösedağ Savaşı hangi yılda yapılmıştır?","1243",["1071","1176","1204","1402"],"Kösedağ Savaşı’nda Moğollar 1243’te Anadolu Selçuklularını yendi; devlet Moğol egemenliğine girdi."),
("Felsefe","Bilginin kaynağını, sınırını ve doğruluğunu inceleyen felsefe dalı hangisidir?","Epistemoloji",["Ontoloji","Etik","Estetik","Mantık"],"Epistemoloji, yani bilgi felsefesi bilginin imkânı, kaynağı ve doğruluk ölçütünü inceler."),
("Felsefe","İyi ve kötü davranışları ahlaki açıdan inceleyen felsefe dalı hangisidir?","Etik",["Estetik","Ontoloji","Epistemoloji","Mantık"],"Etik (ahlak felsefesi), insan davranışlarının iyi ya da kötü oluşunu ve ahlaki değerleri inceler."),
("Din Kültürü","Kur’an-ı Kerim’in ilk inen ayetleri hangi sûrenin başında yer alır?","Alak sûresi",["Fâtiha sûresi","Bakara sûresi","Yasin sûresi","İhlâs sûresi"],"İlk vahiy Hira Mağarası’nda gelen “Oku” emriyle başlayan Alak sûresinin ilk beş ayetidir."),
("Din Kültürü","Hz. Muhammed’in Mekke’den hicret ettiği şehir hangisidir?","Medine",["Taif","Kudüs","Şam","Basra"],"Hz. Muhammed 622’de Mekke’den Medine’ye hicret etti; İslam takvimi bu yılı başlangıç alır."),
]

TR_N1 = [
("Yazım Kuralları","Aşağıdaki cümlelerin hangisinde “de” bağlaç olduğu için ayrı yazılmıştır?","Ben de seninle geleceğim.",["Evde kimse yoktu bugün.","Okulda toplantı yapılıyor.","Yolda arkadaşımı gördüm.","Sokakta çocuklar oynuyor."],"“Ben de” cümlesinde “de” ‘ben dahil’ anlamı katan bağlaçtır, ayrı yazılır. Diğerlerinde “-de” bulunma hâli ekidir ve bitişik yazılır."),
("Yazım Kuralları","Aşağıdaki cümlelerin hangisinde “ki” bağlaç olduğu için ayrı yazılmıştır?","Öyle yoruldum ki konuşamadım.",["Sınıftaki öğrenciler sustu.","Masadaki kalem benim.","Bahçedeki çiçekler açtı.","Dünkü ders çok güzeldi."],"İlk cümledeki “ki” iki cümleyi bağlayan bağlaçtır ve ayrı yazılır. Diğerlerinde “-ki” aitlik eki olduğundan bitişik yazılır."),
("Ses Bilgisi","“Kitap” sözcüğüne “-ı” eki gelince “kitabı” biçimine dönüşmesi hangi ses olayıdır?","Ünsüz yumuşaması",["Ünlü düşmesi","Ünsüz benzeşmesi","Ünlü daralması","Ses türemesi"],"Sert ünsüz “p”, ünlüyle başlayan ek gelince yumuşak “b” olur; bu olaya ünsüz yumuşaması denir."),
("Ses Bilgisi","“Ağız” sözcüğüne “-ı” eki gelince “ağzı” olması hangi ses olayıdır?","Ünlü düşmesi",["Ünsüz yumuşaması","Ünsüz düşmesi","Ünlü daralması","Ses türemesi"],"“Ağız” sözcüğünün ikinci hecesindeki “ı” ünlüsü ek gelince düşer; bu olay ünlü düşmesidir."),
("Sözcük Türleri","“Yavaş yavaş yürüdü.” cümlesindeki “yavaş yavaş” sözcük grubu hangi türdedir?","Zarf",["Sıfat","Zamir","Edat","Bağlaç"],"“Yavaş yavaş”, “yürüdü” eylemini nasıl sorusuyla niteler; eylemi niteleyen sözcükler zarftır."),
("Sözcük Türleri","Aşağıdaki sözcüklerden hangisi yapım eki almıştır?","Gözlük",["Kitaplar","Kalemim","Okulda","Defterden"],"“Gözlük”te “-lik” yapım eki yeni bir sözcük türetmiştir. Diğerlerinde çoğul, iyelik, bulunma ve çıkma hâli gibi çekim ekleri vardır."),
("Cümle Bilgisi","Aşağıdaki cümlelerin hangisinde belirtili nesne vardır?","Ayşe mektubu yazdı.",["Ayşe okula gitti.","Ayşe hızlı koştu.","Ayşe dün hastaydı.","Ayşe bahçede oturdu."],"“Mektubu” sözcüğü “-u” ekiyle belirtili nesnedir; yüklem “neyi” sorusuna cevap alır. Diğerlerinde nesne yoktur."),
("Anlatım Bozukluğu","Aşağıdaki cümlelerin hangisinde gereksiz sözcük kullanımı vardır?","Karşılıklı olarak birbirimize sarıldık.",["Uzun süre birbirimizi bekledik.","Eski dostlarla yeniden buluştuk.","Toplantıya hep birlikte katıldık.","Odanın penceresini yavaşça açtık."],"“Karşılıklı” ve “birbirimize” aynı anlamı iki kez verdiği için gereksiz sözcük kullanımı vardır."),
("Paragraf","Bilgi, paylaşıldıkça çoğalan nadir varlıklardandır. Para harcandıkça azalır; oysa bir bilgiyi başkasına anlatan kişi onu kaybetmez, aksine pekiştirir. Bu parçanın ana düşüncesi hangisidir?","Bilgi paylaşıldıkça değer kazanır.",["Para bilgiden daha değerlidir.","Bilgi yalnızca okulda öğrenilir.","Harcamak insanı mutlu eder.","Anlatmak bilgiyi eksiltir."],"Parça, bilginin paranın aksine paylaşıldıkça azalmadığını, pekiştiğini vurgular; ana düşünce budur."),
("Noktalama İşaretleri","Aşağıdaki cümlelerden hangisinin sonuna nokta konmalıdır?","Ayşe bana nereye gittiğini sordu",["Sen şimdi nereye gidiyorsun","Bu kitabı kim yazmış acaba","Saat kaçta buluşacağız","Yarın bize gelir misin"],"İlk cümle dolaylı anlatım olduğu için haber cümlesidir ve nokta ile biter. Diğerleri doğrudan soru olduğundan soru işareti alır."),
]

def _m():
    L = []
    def add(*a): L.append(mk(*a, seed=len(L) * 7121 + 29))
    add("Faktöriyel","6! / 4! işleminin sonucu kaçtır?",factorial(6)//factorial(4),[20,36,42,120],"6! = 6 · 5 · 4! olduğundan 6! / 4! = 6 · 5 = 30.")
    add("Faktöriyel","(n + 1)! / n! = 8 ise n kaçtır?",7,[5,6,8,9],"(n + 1)! = (n + 1) · n! olduğundan oran n + 1’dir. n + 1 = 8 ⇒ n = 7.")
    add("Birler Basamağı","7^2026 sayısının birler basamağı kaçtır?",9,[1,3,5,7],"7’nin kuvvetlerinin birler basamağı 7, 9, 3, 1 diye 4’lü döngü yapar. 2026 = 4 · 506 + 2 olduğundan ikinci terim olan 9 çıkar.")
    add("Birler Basamağı","3^100 sayısının birler basamağı kaçtır?",1,[0,3,7,9],"3’ün kuvvetlerinin birler basamağı 3, 9, 7, 1 diye 4’lü döngü yapar. 100 4’ün katı olduğundan son terim olan 1 çıkar.")
    add("Oran - Orantı","a / b = 2 / 3 ve b / c = 4 / 5 ise a / c kaçtır?",F(8,15),[F(2,5),F(5,6),F(8,9),F(3,5)],"a / c = (a / b) · (b / c) = 2/3 · 4/5 = 8/15.")
    add("Karışım Problemleri","Kütlece %20’lik 300 gram tuzlu suya kaç gram saf su eklenirse karışım %15’lik olur?",100,[50,75,120,150],"Tuz 300 · 0,2 = 60 gramdır. Yeni toplam 60 / 0,15 = 400 gram olmalıdır. Eklenen su 400 − 300 = 100 gramdır.")
    add("Yaş Problemleri","Anne 36, kızı 6 yaşındadır. Kaç yıl önce annenin yaşı kızının yaşının 11 katıydı?",3,[2,4,5,6],"x yıl önce 36 − x = 11(6 − x) olur. 36 − x = 66 − 11x ⇒ 10x = 30 ⇒ x = 3. Kontrol: 33 = 11 · 3.")
    add("Temel Kavramlar","Çarpımları 156 olan iki ardışık pozitif tam sayının toplamı kaçtır?",25,[23,24,26,27],"12 · 13 = 156 olduğundan sayılar 12 ve 13’tür. Toplamları 25’tir.")
    add("Sayı Problemleri","İki sayının toplamı 40, farkı 12’dir. Büyük sayının küçük sayıya oranı kaçtır?",F(13,7),[F(7,13),2,F(3,2),F(5,4)],"Büyük (40 + 12) / 2 = 26, küçük (40 − 12) / 2 = 14’tür. Oran 26 / 14 = 13/7.")
    add("Yüzde Problemleri","Bir sayının %40’ı 48’dir. Aynı sayının %25’i kaçtır?",30,[12,24,36,60],"Sayı 48 / 0,4 = 120’dir. 120’nin %25’i 30’dur.")
    add("Hareket Problemleri","Bir araç A’dan B’ye 60 km/sa, aynı yoldan dönüşte 40 km/sa hızla gidiyor. Tüm yolculuktaki ortalama hızı kaç km/sa’dir?",48,[45,50,52,56],"Yol d olsun. Toplam yol 2d, süre d/60 + d/40 = d/24 olur. Ortalama hız 2d / (d/24) = 48 km/sa.")
    add("Permütasyon","7 kişilik bir gruptan bir başkan ve bir başkan yardımcısı kaç farklı biçimde seçilebilir?",perm(7,2),[14,21,49,84],"Başkan 7, yardımcı kalan 6 kişiden seçilir: 7 · 6 = 42.")
    add("Olasılık","Hilesiz bir madeni para 3 kez atılıyor. En az bir kez yazı gelme olasılığı kaçtır?",F(7,8),[F(1,8),F(1,2),F(3,4),F(5,8)],"Hiç yazı gelmemesi (3 tura) olasılığı (1/2)³ = 1/8’dir. İstenen 1 − 1/8 = 7/8.")
    add("Sayı Dizileri","2, 5, 8, 11, ... şeklinde devam eden aritmetik dizinin 20. terimi kaçtır?",59,[57,58,60,62],"Ortak fark 3’tür. a₂₀ = 2 + 19 · 3 = 59.")
    add("Üslü Sayılar","2^(x + 1) = 64 ise x kaçtır?",5,[3,4,6,7],"64 = 2⁶ olduğundan x + 1 = 6 ve x = 5.")
    return L
MATH_N1 = _m()
