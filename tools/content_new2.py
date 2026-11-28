# Batch N2: hand-written, basic curriculum facts.
from fractions import Fraction as F
from math import comb, factorial, perm
from content_math2 import mk

FEN_N2 = [
("Kimya","Atom numarası 17 olan klor elementi periyodik tabloda hangi grupta yer alır?","7A (halojenler)",["1A (alkali metaller)","2A (toprak alkali)","3A (toprak metalleri)","8A (soy gazlar)"],"Klorun elektron dizilimi 2, 8, 7’dir. Son katmanında 7 elektron bulunduğundan 7A grubundadır; bu gruba halojenler denir."),
("Kimya","Lityum, sodyum ve potasyum gibi elementler periyodik tabloda hangi grupta yer alır?","1A grubunda",["2A grubunda","3A grubunda","7A grubunda","8A grubunda"],"Lityum, sodyum ve potasyum alkali metallerdir ve 1A grubunda bulunur."),
("Kimya","pH değeri 7’den küçük olan çözeltiler nasıl adlandırılır?","Asidik çözelti",["Bazik çözelti","Nötr çözelti","Tuzlu çözelti","Çözünmüş çözelti"],"pH 7’den küçükse asidik, 7’ye eşitse nötr, 7’den büyükse bazik çözeltidir."),
("Kimya","25 °C’deki saf suyun pH değeri kaçtır?","7",["0","1","10","14"],"Saf su nötrdür ve oda sıcaklığında pH değeri 7’dir."),
("Kimya","Su donarken hacmi nasıl değişir?","Artar",["Azalır","Değişmez","Önce azalır sonra artar","Sıfır olur"],"Buz kristal yapısında su moleküllerinin arası açıldığı için buzun hacmi sudan büyüktür; bu yüzden buz suda yüzer."),
("Kimya","Saf maddeler için aşağıdakilerden hangisi doğrudur?","Belirli erime ve kaynama noktaları vardır",["Bileşenleri fiziksel yöntemle ayrılır","Erime noktası karışım oranına bağlıdır","Her zaman birden çok element içerir","Her zaman heterojen görünür"],"Saf maddelerin erime ve kaynama noktaları sabittir; bu özellik onları karışımlardan ayırır."),
("Kimya","Sodyum elementinin simgesi aşağıdakilerden hangisidir?","Na",["So","S","N","Sd"],"Sodyumun simgesi Latince natrium adından gelen Na’dır."),
("Kimya","Demir elementinin simgesi aşağıdakilerden hangisidir?","Fe",["F","Dm","Fr","Ir"],"Demirin simgesi Latince ferrum adından gelen Fe’dir."),
("Biyoloji","Hücrenin yönetim merkezi olarak kabul edilen organel hangisidir?","Çekirdek",["Ribozom","Mitokondri","Koful","Golgi aygıtı"],"Çekirdek, kalıtım maddesini (DNA) taşır ve hücrenin tüm faaliyetlerini yönetir."),
("Biyoloji","Protein sentezinin yapıldığı organel hangisidir?","Ribozom",["Lizozom","Golgi aygıtı","Koful","Kloroplast"],"Ribozomlar amino asitleri birleştirerek protein sentezler."),
("Biyoloji","Aşağıdakilerden hangisi bitki hücresinde bulunup hayvan hücresinde bulunmaz?","Hücre duvarı",["Çekirdek","Mitokondri","Ribozom","Hücre zarı"],"Hücre duvarı ve kloroplast bitki hücresine özgüdür; hayvan hücresinde bulunmaz."),
("Biyoloji","Kanı kalpten akciğerlere taşıyan damar hangisidir?","Akciğer atardamarı",["Akciğer toplardamarı","Ana atardamar","Alt ana toplardamar","Kalp toplardamarı"],"Kalbin sağ karıncığından çıkan akciğer atardamarı oksijenden fakir kanı akciğerlere taşır."),
("Biyoloji","Besinlerin sindirim sonunda kana geçtiği (emildiği) bölüm hangisidir?","İnce bağırsak",["Mide","Yemek borusu","Kalın bağırsak","Karaciğer"],"Bağırsak yüzeyindeki villuslar sayesinde besinlerin büyük bölümü ince bağırsakta kana geçer."),
("Biyoloji","Besin zincirinde üretici konumunda olan canlılar hangileridir?","Yeşil bitkiler",["Otçullar","Etçiller","Ayrıştırıcılar","Parazitler"],"Yeşil bitkiler fotosentezle inorganik maddelerden besin üretir; bu yüzden üreticidir."),
("Biyoloji","Aşıların temel amacı aşağıdakilerden hangisidir?","Hastalığa karşı bağışıklık kazandırmak",["Hastalığı iyileştirmek","Vücut ısısını artırmak","Besin ihtiyacını karşılamak","Kan şekerini düşürmek"],"Aşılar vücudun hastalık etkenine karşı hafızalı bir bağışıklık geliştirmesini sağlar."),
("Fizik","Elektrik akım şiddetinin SI birimi hangisidir?","Amper",["Volt","Ohm","Watt","Joule"],"Akım şiddeti amper (A) ile ölçülür."),
("Fizik","Elektriksel potansiyel farkın (gerilimin) birimi hangisidir?","Volt",["Amper","Ohm","Watt","Newton"],"Gerilim volt (V) ile ölçülür; voltmetre devreye paralel bağlanır."),
("Fizik","Basıncın SI birimi aşağıdakilerden hangisidir?","Pascal",["Newton","Joule","Watt","Amper"],"Basınç = kuvvet / yüzey alanıdır; birimi N/m² yani pascal (Pa)’dır."),
("Fizik","Düzlem aynada oluşan görüntü için aşağıdakilerden hangisi doğrudur?","Cisimle aynı boyda ve sanaldır",["Cisimden küçük ve gerçektir","Cisimden büyük ve gerçektir","Cisimden büyük ve ters","Cisimden küçük ve ters"],"Düzlem aynada görüntü sanaldır, cisimle aynı boydadır ve aynanın arkasında eşit uzaklıkta oluşur."),
("Fizik","Yer çekimi ivmesi yeryüzünde yaklaşık kaç m/s² alınır?","10",["1","5","20","100"],"Sınav sorularında yer çekimi ivmesi yaklaşık g = 10 m/s² alınır (gerçek değer 9,8)."),
("Fizik","Kalın kenarlı (ıraksak) mercek paralel ışınları nasıl etkiler?","Iraksatır",["Tek noktada toplar","Yansıtır","Soğurur","Hiç değiştirmez"],"Kalın kenarlı mercek ışınları yayar (ıraksatır); ince kenarlı mercek toplar (yakınsatır)."),
("Fizik","Kütlenin SI birimi aşağıdakilerden hangisidir?","Kilogram",["Newton","Gram","Litre","Joule"],"SI birim sisteminde kütlenin temel birimi kilogramdır; ağırlığın birimi ise newton’dur."),
("Fizik","Sabit hızla giden bir cisim için aşağıdakilerden hangisi doğrudur?","Net kuvvet sıfırdır",["İvmesi sabit ve sıfırdan büyüktür","Hızı giderek artar","Sürekli kuvvet etki eder","Kütlesi giderek azalır"],"Hız değişmiyorsa ivme sıfırdır; Newton’un ikinci yasasına göre net kuvvet de sıfırdır."),
]

SOS_N2 = [
("Tarih","Mudanya Ateşkes Antlaşması hangi yılda imzalanmıştır?","1922",["1920","1921","1923","1924"],"Mudanya Ateşkesi Ekim 1922’de imzalanarak Batı Cephesi’ndeki savaşı sona erdirdi."),
("Tarih","Lozan Barış Antlaşması ile kapitülasyonlara ne olmuştur?","Kaldırılmıştır",["Genişletilmiştir","Aynen sürdürülmüştür","Yenilenmiştir","Yalnızca ertelenmiştir"],"Lozan’da kapitülasyonlar kaldırılarak Türkiye’nin tam bağımsızlığı uluslararası alanda kabul edildi."),
("Tarih","Saltanat hangi yılda kaldırılmıştır?","1922",["1920","1923","1924","1926"],"Saltanat 1 Kasım 1922’de TBMM kararıyla kaldırılmıştır."),
("Tarih","Halifelik hangi yılda kaldırılmıştır?","1924",["1920","1922","1923","1926"],"Halifelik 3 Mart 1924’te kaldırılmış, aynı gün Tevhid-i Tedrisat Kanunu da kabul edilmiştir."),
("Tarih","I. Dünya Savaşı sonunda Osmanlı Devleti hangi ateşkes antlaşmasını imzalamıştır?","Mondros Ateşkes Antlaşması",["Mudanya Ateşkes Antlaşması","Sevr Antlaşması","Lozan Antlaşması","Ankara Antlaşması"],"Osmanlı Devleti, 30 Ekim 1918’de Mondros Ateşkes Antlaşması’nı imzalayarak savaştan çekildi."),
("Tarih","Çaldıran Savaşı’nda Osmanlı Devleti hangi devletle savaşmıştır?","Safevi Devleti",["Memlük Devleti","Venedik Cumhuriyeti","Avusturya","Bizans İmparatorluğu"],"Yavuz Sultan Selim, 1514’te Çaldıran’da Safevi Devleti’ni yenmiştir."),
("Tarih","Osmanlı Devleti’nin kurucusu kimdir?","Osman Bey",["Ertuğrul Gazi","Orhan Bey","I. Murad","Yıldırım Bayezid"],"Osmanlı Devleti, Osman Bey tarafından 1299 civarında Söğüt çevresinde kurulmuştur."),
("Tarih","“Hattı müdafaa yoktur, sath-ı müdafaa vardır. O satıh bütün vatandır.” sözünü kim söylemiştir?","Mustafa Kemal Atatürk",["İsmet İnönü","Fevzi Çakmak","Kazım Karabekir","Refet Bele"],"Bu söz Sakarya Meydan Muharebesi öncesinde Mustafa Kemal tarafından söylenmiştir."),
("Coğrafya","Türkiye’nin en büyük adası hangisidir?","Gökçeada",["Bozcaada","Marmara Adası","Avşa Adası","Büyükada"],"Gökçeada yaklaşık 290 km² ile Türkiye’nin en büyük adasıdır."),
("Coğrafya","Kuzey Yarım Küre’de gündüzün en uzun olduğu tarih hangisidir?","21 Haziran",["21 Mart","23 Eylül","21 Aralık","23 Nisan"],"21 Haziran’da Güneş ışınları Yengeç Dönencesi’ne dik gelir; Kuzey Yarım Küre’de en uzun gündüz yaşanır."),
("Coğrafya","Ekvator’un uzunluğu yaklaşık kaç km’dir?","40 000",["20 000","30 000","50 000","12 700"],"Dünya’nın çevresi Ekvator’da yaklaşık 40 000 km’dir."),
("Coğrafya","Türkiye’de nüfus yoğunluğunun en fazla olduğu coğrafi bölge hangisidir?","Marmara Bölgesi",["Ege Bölgesi","İç Anadolu Bölgesi","Karadeniz Bölgesi","Doğu Anadolu Bölgesi"],"Sanayi ve ticaret imkânlarının yoğunluğu nedeniyle nüfus yoğunluğu en fazla Marmara Bölgesi’ndedir."),
("Felsefe","“Felsefe” sözcüğünün Yunanca kökeninin anlamı nedir?","Bilgelik sevgisi",["Bilgi toplamak","Doğa bilgisi","Düşünce kuramı","Kanıt aramak"],"Felsefe, Yunanca philo (sevgi) ve sophia (bilgelik) sözcüklerinden gelir: bilgelik sevgisi."),
("Felsefe","Sokrates’in karşısındakine sorular sorarak doğruyu buldurma yöntemine ne ad verilir?","Ebelik (doğurtma) yöntemi",["Tümevarım yöntemi","Deney yöntemi","Şüphe yöntemi","Diyalektik hesaplama"],"Sokrates, annesinin mesleğinden esinlenerek bilgiyi karşısındakinin zihninden doğurtmaya çalıştığı için yöntemine ebelik adı verilir."),
("Din Kültürü","Ramazan ayında yerine getirilen farz ibadet hangisidir?","Oruç",["Hac","Zekât","Kurban","Umre"],"Ramazan ayında her gün tutulan oruç İslam’ın beş şartından biridir."),
("Din Kültürü","Hac ibadetinde Kâbe’nin etrafında yedi tur dönmeye ne ad verilir?","Tavaf",["Sa’y","Vakfe","İhram","Telbiye"],"Kâbe etrafında yedi kez dönmeye tavaf denir; Safa ile Merve arasında gidip gelmeye ise sa’y denir."),
("Din Kültürü","Zekât ibadeti hangi ibadet türüne girer?","Malî ibadet",["Bedenî ibadet","Hem bedenî hem malî ibadet","Kalbî ibadet","Sosyal sözleşme"],"Zekât, belli miktarda malın ihtiyaç sahiplerine verilmesiyle yapıldığı için malî ibadettir."),
]

TR_N2 = [
("Sözcükte Anlam","Aşağıdaki cümlelerin hangisinde “keskin” sözcüğü mecaz anlamda kullanılmıştır?","Keskin zekâsıyla herkesi şaşırttı.",["Keskin bıçak elini kesti.","Ekmeği keskin bıçakla doğradı.","Keskin kenarlı taşa dikkat et.","Bıçağın keskin yanı sivridir."],"İlk cümlede “keskin” zekâyı niteler ve “çok güçlü” anlamında kullanılmıştır; diğerlerinde bıçağın ya da taşın gerçek özelliğini bildirir."),
("Sözcükte Anlam","“Gözden düşmek” deyiminin anlamı aşağıdakilerden hangisidir?","Sevgi ve saygısını yitirmek",["Bir şeyi çok sevmek","Çok ağlamak","Uykusuz kalmak","Bir yeri terk etmek"],"“Gözden düşmek” bir kişinin başkalarının gözünde değerini kaybetmesi demektir."),
("Sözcükte Anlam","“Ayağını yorganına göre uzat.” atasözünün anlamı aşağıdakilerden hangisidir?","Gelirine göre harcama yap.",["Rahat bir yaşam sür.","Yatağını sık sık değiştir.","Uzun süre uyuma.","Başkalarına yük olma."],"Atasözü, kişinin imkânlarının sınırlarını aşmadan harcama yapması gerektiğini söyler."),
("Sözcükte Anlam","“Damlaya damlaya göl olur.” atasözünün anlamı aşağıdakilerden hangisidir?","Küçük birikimler zamanla büyür.",["Su israf edilmemelidir.","Göller yağmurla oluşur.","Her iş hemen sonuç verir.","Acele işe şeytan karışır."],"Küçük şeylerin sabırla birikmesiyle büyük sonuçlar elde edileceği anlatılır."),
("Cümlede Anlam","Aşağıdaki cümlelerin hangisinde neden-sonuç ilişkisi vardır?","Yağmur yağdığı için maç ertelendi.",["Hava güzel olursa pikniğe gideceğiz.","Maçı izlemek için stada gittik.","Yağmur yağarken maç sürdü.","Maç yarın saat beşte başlayacak."],"İlk cümlede maçın ertelenmesinin nedeni yağmurdur. İkinci cümle koşul, üçüncü cümle amaç, dördüncü cümle zaman bildirir."),
("Cümlede Anlam","Aşağıdaki cümlelerin hangisinde amaç-sonuç ilişkisi vardır?","Sınavı kazanmak için gece gündüz çalıştı.",["Hava soğuduğu için içeri girdik.","Çalışırsan sınavı kazanırsın.","Sınavı kazandı ve çok sevindi.","Sınav bitince eve döndük."],"İlk cümlede çalışmanın amacı sınavı kazanmaktır. Diğerleri neden, koşul, art arda olay ve zaman bildirir."),
("Dil Bilgisi","Aşağıdaki sözcüklerden hangisi birleşik sözcüktür?","Hanımeli",["Gözlük","Kalemlik","Evlerde","Güzelce"],"“Hanımeli”, “hanım” ve “eli” sözcüklerinin birleşmesiyle yeni bir anlam kazanmıştır; birleşik sözcüktür."),
("Dil Bilgisi","Aşağıdaki sözcüklerden hangisi türemiş sözcüktür?","Çalışkan",["Okul","Defter","Kapı","Pencere"],"“Çalışkan”, “çalış-” kökünden “-kan” yapım ekiyle türetilmiştir. Diğerleri yapım eki almamış basit sözcüklerdir."),
("Dil Bilgisi","Aşağıdaki sözcüklerden hangisi basit sözcüktür?","Deniz",["Denizci","Denizaltı","Denizlik","Denizanası"],"“Deniz” yapım eki almamış, birleşik de olmayan basit bir sözcüktür."),
("Yazım Kuralları","Aşağıdaki cümlelerden hangisinde yazım yanlışı vardır?","Herşeyi yeniden düşündü.",["Her şeyi yeniden düşündü.","Ali’yle yarın buluşacağız.","Pazar günü bize gelirsin.","Ankara’ya gece vardık."],"“Her şey” ayrı yazılır; “herşey” biçimi yanlıştır. Diğer cümlelerde yazım yanlışı yoktur."),
("Paragraf","Su, yeryüzündeki yaşamın temelidir. Ancak temiz su kaynakları her geçen yıl azalmaktadır. Bu nedenle suyu tasarruflu kullanmak herkesin sorumluluğudur. Bu parçanın ana düşüncesi hangisidir?","Suyu tasarruflu kullanmalıyız.",["Yeryüzünün büyük bölümü sudur.","Temiz su kaynakları artmaktadır.","Su yalnızca içmek için kullanılır.","Yaşam sudan bağımsız sürer."],"Parça, temiz suyun azaldığını söyleyip sonunda herkese tasarruf sorumluluğu yükler; ana düşünce budur."),
("Paragraf","Kitap okumak kişinin kelime hazinesini genişletir, düşünme becerisini geliştirir ve hayal gücünü besler. Ayrıca anlatım gücünü de artırır. Bu parçada kitap okumanın aşağıdakilerden hangisine etkisinden söz edilmemiştir?","Fiziksel gücü artırmasına",["Kelime hazinesini genişletmesine","Düşünme becerisini geliştirmesine","Hayal gücünü beslemesine","Anlatım gücünü artırmasına"],"Parçada kelime hazinesi, düşünme, hayal gücü ve anlatım gücünden söz edilir; fiziksel güçten söz edilmez."),
]

def _m():
    L = []
    def add(*a): L.append(mk(*a, seed=len(L) * 8209 + 31))
    add("Kümeler","3 elemanlı bir kümenin kaç tane öz alt kümesi vardır?",2**3-1,[3,6,8,9],"3 elemanlı kümenin 2³ = 8 alt kümesi vardır. Kendisi öz alt küme sayılmadığından 8 − 1 = 7 öz alt küme vardır.")
    add("Ortalama","5 sayının aritmetik ortalaması 8’dir. Her sayı 3 artırılırsa yeni ortalama kaç olur?",11,[3,8,13,24],"Her sayı 3 arttığında ortalama da 3 artar: 8 + 3 = 11.")
    add("Mutlak Değer","|2x − 4| = 6 denkleminin çözüm kümesindeki sayıların toplamı kaçtır?",4,[2,5,6,8],"2x − 4 = 6 ⇒ x = 5, 2x − 4 = −6 ⇒ x = −1. Toplam 5 + (−1) = 4.")
    add("Fonksiyonlar","f(x) = x² − 3x ise f(4) kaçtır?",4,[1,7,8,12],"f(4) = 16 − 12 = 4.")
    add("Fonksiyonlar","f(x) = 3x − 2 ise f⁻¹(7) kaçtır?",3,[1,2,4,5],"f(x) = 7 ⇒ 3x − 2 = 7 ⇒ x = 3. Dolayısıyla f⁻¹(7) = 3.")
    add("İkinci Dereceden Denklemler","x² − 7x + 12 = 0 denkleminin kökleri çarpımı kaçtır?",12,[7,-7,-12,4],"Kökler çarpımı c/a = 12’dir (kökler 3 ve 4).")
    add("İkinci Dereceden Denklemler","x² − 6x + 9 = 0 denkleminin kökü kaçtır?",3,[-3,0,6,9],"x² − 6x + 9 = (x − 3)² olduğundan çift katlı kök x = 3’tür.")
    add("Olasılık","Hilesiz bir zar atıldığında üst yüzdeki sayının asal olma olasılığı kaçtır?",F(1,2),[F(1,3),F(1,6),F(2,3),F(5,6)],"Asal sayılar 2, 3, 5’tir. Olasılık 3/6 = 1/2.")
    add("Olasılık","Torbada 3 kırmızı ve 2 mavi top vardır. Rastgele 2 top aynı anda çekiliyor. İkisinin aynı renk olma olasılığı kaçtır?",F(comb(3,2)+comb(2,2),comb(5,2)),[F(3,10),F(1,2),F(3,5),F(1,5)],"Toplam seçim C(5, 2) = 10’dur. İkisi kırmızı C(3, 2) = 3, ikisi mavi C(2, 2) = 1 yolla olur. Olasılık 4/10 = 2/5.")
    add("Permütasyon","MASA sözcüğünün harfleri ile anlamlı ya da anlamsız 4 harfli kaç farklı sözcük yazılabilir?",factorial(4)//2,[6,8,16,24],"4 harf vardır ve A iki kez geçer. 4! / 2! = 24 / 2 = 12.")
    add("Kombinasyon","12 kişilik bir gruptan 2 kişilik bir ekip kaç farklı biçimde seçilebilir?",comb(12,2),[24,33,132,144],"C(12, 2) = 12 · 11 / 2 = 66.")
    add("Yüzde Problemleri","Etiket fiyatı 40 TL olan bir kitap %25 indirimle satılıyor. İndirimli fiyat kaç TL’dir?",30,[10,32,35,15],"İndirim 40 · 0,25 = 10 TL’dir. Fiyat 40 − 10 = 30 TL.")
    add("Oran - Orantı","A ile B sayıları 3 : 4 oranındadır. A + B = 56 ise A kaçtır?",24,[21,28,32,42],"Toplam 7 paydır. 1 pay 56 / 7 = 8, A = 3 · 8 = 24.")
    add("Sayı Basamakları","Rakamları toplamı 9 olan iki basamaklı ab sayısı ile ba sayısının farkı 27’dir (ab > ba). ab kaçtır?",63,[36,54,72,81],"9(a − b) = 27 ⇒ a − b = 3 ve a + b = 9 ⇒ a = 6, b = 3. Sayı 63; 63 − 36 = 27.")
    add("Geometri","Yarıçapı 7 cm olan dairenin alanı kaç cm²’dir? (π = 22/7 alınız.)",154,[44,49,196,308],"Alan = π r² = 22/7 · 49 = 154 cm².")
    add("Geometri","Tepe açısı 40° olan bir ikizkenar üçgenin taban açılarından biri kaç derecedir?",70,[40,50,60,80],"Taban açıları eşittir. 180 − 40 = 140 ve 140 / 2 = 70°.")
    add("Geometri","Tabanları 6 cm ve 10 cm, yüksekliği 4 cm olan yamuğun alanı kaç cm²’dir?",32,[16,24,40,64],"Alan = (6 + 10) · 4 / 2 = 32 cm².")
    add("Geometri","Bir ayrıtı 3 cm olan küpün hacmi kaç cm³’tür?",27,[9,18,54,81],"Hacim = 3 · 3 · 3 = 27 cm³.")
    return L
MATH_N2 = _m()
