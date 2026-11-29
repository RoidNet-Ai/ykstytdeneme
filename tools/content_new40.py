# Batch N40: computed Türkçe items (syllable, vowel, plural harmony).
MATH_N40 = []
FEN_N40 = []
SOS_N40 = []
V = "aeıioöuüAEIİOÖUÜ"
def _syl(w): return sum(1 for ch in w if ch in V)
def _nv(w): return _syl(w)
def _nc(w): return sum(1 for ch in w if ch.isalpha() and ch not in V)
words = ["ağaç","bulut","çocuk","dağ","deniz","elma","göl","gül","kapı","kuş","masa","okul","orman","pencere","sandalye","taş","yol","balık","çiçek","defter","kedi","köpek","köy","nehir","oda","ördek","saç","tarla","ses","şehir","yıldız","yaprak","zil","arı","kol","ot","kalem","bilgisayar","öğretmen","televizyon","kütüphane","bahçe","anne","baba","kardeş","arkadaş","mektup","kahvaltı","çanta","ayakkabı","çorap","gözlük","ekmek","peynir","zeytin","domates","salatalık","portakal","mandalina","kiraz","üzüm","karpuz","kavun","limon","armut","şeftali","vişne","incir","badem","fındık","ceviz","fasulye","nohut","mercimek","pirinç","bulgur","makarna","çorba","yoğurt","ayran","limonata","bisiklet","uçak","gemi","tren","otobüs","araba","helikopter","kamyon","motosiklet","tramvay","vapur","müzik","resim","tiyatro","sinema","stadyum","kitaplık","dolap","koltuk","sehpa","halı","perde","yastık","yorgan","battaniye"]
TR_N40 = []
def opts(ans, extra):
    o = []
    for c in extra:
        c = str(c)
        if c != str(ans) and c not in o and (not c.isdigit() or int(c) > 0): o.append(c)
        if len(o) == 4: break
    return o
for w in words:
    n = _syl(w)
    TR_N40.append(("Dil Bilgisi", f"\"{w}\" sözcüğü kaç hecelidir?", str(n), opts(n, [n+1, n-1, n+2, n+3, n-2]), "Türkçede her ünlü bir hece oluşturur."))
    TR_N40.append(("Dil Bilgisi", f"\"{w}\" sözcüğünde kaç ünlü harf vardır?", str(n), opts(n, [n+1, n-1, n+2, n+3, n-2]), "Ünlüler a, e, ı, i, o, ö, u, ü'dür."))
    c = _nc(w)
    TR_N40.append(("Dil Bilgisi", f"\"{w}\" sözcüğünde kaç ünsüz harf vardır?", str(c), opts(c, [c+1, c-1, c+2, c+3, c-2]), "Ünsüzler ünlü olmayan harflerdir."))
native = [("ağaç","a"),("bulut","u"),("çocuk","u"),("dağ","a"),("deniz","i"),("elma","a"),("göl","ö"),("gül","ü"),("kapı","ı"),("kuş","u"),("masa","a"),("orman","a"),("pencere","e"),("taş","a"),("yol","o"),("balık","ı"),("çiçek","e"),("defter","e"),("kedi","i"),("köpek","e"),("köy","ö"),("nehir","i"),("oda","a"),("ördek","e"),("saç","a"),("tarla","a"),("ses","e"),("şehir","i"),("yıldız","ı"),("yaprak","a"),("zil","i"),("arı","ı"),("kol","o"),("ot","o"),("sandalye","e"),("bahçe","e")]
for w, last in native:
    back = last in "aıou"
    right = w + ("lar" if back else "ler")
    wrong = w + ("ler" if back else "lar")
    TR_N40.append(("Dil Bilgisi", f"\"{w}\" sözcüğünün çoğul biçimi hangisidir?", right, [wrong, w + "lır", w + "lür", w + "lik"], "Çoğul eki ünlü uyumuna göre -lar veya -ler olur."))
