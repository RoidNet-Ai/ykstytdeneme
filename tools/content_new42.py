# Batch N42: computed items (units, temperature, local time, alphabet order, letter count).
import random, itertools
MATH_N42 = []
def _fmt(x):
    return str(int(x)) if float(x).is_integer() else str(round(x, 2)).replace(".", ",")
def _opts(ans, extra):
    o = []
    for c in extra:
        s = _fmt(c)
        if s != _fmt(ans) and s not in o and c > 0: o.append(s)
        if len(o) == 4: break
    return o
FEN_N42 = []
for km in [2,3,5,7,12,15,25,40]:
    FEN_N42.append(("Fizik", f"{km} km kaç metredir?", _fmt(km*1000), _opts(km*1000,[km*100,km*10,km*10000,km]), "1 km = 1000 m."))
for m in [3,8,15,24,50,120,250,600]:
    FEN_N42.append(("Fizik", f"{m} m kaç santimetredir?", _fmt(m*100), _opts(m*100,[m*10,m*1000,m,m/10]), "1 m = 100 cm."))
for kg in [2,4,6,9,15,30,45,80]:
    FEN_N42.append(("Fizik", f"{kg} kg kaç gramdır?", _fmt(kg*1000), _opts(kg*1000,[kg*100,kg*10,kg*10000,kg]), "1 kg = 1000 g."))
for L in [2,3,5,8,12,20,35]:
    FEN_N42.append(("Fizik", f"{L} litre kaç mililitredir?", _fmt(L*1000), _opts(L*1000,[L*100,L*10,L*10000,L]), "1 L = 1000 mL."))
for h in [2,3,4,5,6,8,10]:
    FEN_N42.append(("Fizik", f"{h} saat kaç dakikadır?", _fmt(h*60), _opts(h*60,[h*100,h*30,h*24,h*3600]), "1 saat = 60 dakika."))
for m in [2,3,5,10,15,20,30]:
    FEN_N42.append(("Fizik", f"{m} dakika kaç saniyedir?", _fmt(m*60), _opts(m*60,[m*100,m*30,m*24,m*3600]), "1 dakika = 60 saniye."))
for c in [0,10,20,25,30,37,50,100,-10,-20]:
    k = c + 273
    FEN_N42.append(("Fizik", f"{c} °C kaç Kelvin'dir? (K = °C + 273)", _fmt(k), _opts(k,[k+10,k-10,k+100,k*2,k+27]), "K = °C + 273."))
for k in [273,283,293,300,310,323,373,250]:
    c = k - 273
    ans = _fmt(c)
    FEN_N42.append(("Fizik", f"{k} Kelvin kaç °C'dir? (K = °C + 273)", ans, [x for x in [_fmt(c+10),_fmt(c-10),_fmt(c+100),_fmt(c+27),_fmt(c*2+1)] if x != ans][:4], "°C = K − 273."))
for v1, t1, v2, t2 in [(10,2,20,3),(15,4,5,4),(12,5,8,5),(30,2,10,2),(6,10,4,10),(20,3,10,6),(8,5,12,5),(5,6,15,2)]:
    avg = (v1*t1+v2*t2)/(t1+t2)
    x = v1*t1+v2*t2
    FEN_N42.append(("Fizik", f"Bir cisim {v1} m/s hızla {t1} saniye, sonra {v2} m/s hızla {t2} saniye gidiyor. Toplam yol kaç m'dir?", _fmt(x), _opts(x,[x+10,x-10,x*2,v1+v2,x+5]), "Toplam yol, hız çarpı süre toplamıdır."))
    FEN_N42.append(("Fizik", f"Bir cisim {v1} m/s hızla {t1} saniye, sonra {v2} m/s hızla {t2} saniye gidiyor. Ortalama hızı kaç m/s'dir?", _fmt(avg), _opts(avg,[avg+1,avg-1,avg+2,(v1+v2)/2+3,avg*2]), "Ortalama hız = toplam yol / toplam süre."))
SOS_N42 = []
for lon in [15,30,45,60,75,90,105,120]:
    for base in [12, 6, 9]:
        add = lon*4/60
        h = (base + add)
        hh = int(h); mm = int(round((h-hh)*60))
        ans = f"{hh:02d}.{mm:02d}"
        def f(t):
            t = t % 24
            return f"{int(t):02d}.{int(round((t-int(t))*60)):02d}"
        wr = [f(h+1), f(h-1), f(h+2), f(h-2)]
        if len(set(wr+[ans]))==5 and ans==f(h):
            SOS_N42.append(("Coğrafya", f"Başlangıç meridyeninde yerel saat {base:02d}.00 iken {lon}° Doğu boylamında yerel saat kaçtır?", ans, wr, "Her 15° boylam 1 saat fark yaratır; doğuda saat ileridir."))
    h = 12 - lon/15
    def f2(t):
        return f"{int(t):02d}.{int(round((t-int(t))*60)):02d}"
    ans = f2(h)
    wr = [f2(h+1), f2(h-1), f2((12+lon/15)%24), f2(h+2)]
    if len(set(wr+[ans]))==5:
        SOS_N42.append(("Coğrafya", f"Başlangıç meridyeninde yerel saat 12.00 iken {lon}° Batı boylamında yerel saat kaçtır?", ans, wr, "Batıda saat geridedir; her 15° için 1 saat."))
for lon in [15,30,45,60,90,120,150,180]:
    SOS_N42.append(("Coğrafya", f"{lon}° boylam farkı kaç dakikalık yerel saat farkı yaratır?", _fmt(lon*4), _opts(lon*4,[lon*2,lon*3,lon*5,lon,lon*6]), "Her derece boylam 4 dakikadır."))
TR_N42 = []
alpha = "abcçdefgğhıijklmnoöprsştuüvyz"
def key(w): return [alpha.index(c) for c in w.lower() if c in alpha]
pool = ["ağaç","balık","cam","çiçek","dağ","deniz","elma","fare","gül","ğ","hava","ılık","iğne","jüri","kapı","lamba","masa","nehir","okul","ördek","para","reçel","sabah","şeker","taş","uçak","ülke","vapur","yaz","zeytin","arı","bulut","ceviz","çay","defter","eşek","fındık","göz","halı","ışık","irmak","kalem","limon","mavi","narin","oda","öğle","pamuk","rüzgar","sepet","şiir","tarla","umut","ütü","vazo","yol","zil"]
pool = [w for w in pool if w != "ğ"]
rr = random.Random(42)
for _ in range(110):
    ws = rr.sample(pool, 4)
    if len(set(w[0] for w in ws)) < 4: continue
    srt = sorted(ws, key=key)
    TR_N42.append(("Dil Bilgisi", "Aşağıdaki sözcüklerden hangisi Türk alfabesindeki sıraya göre en önce gelir? (" + ", ".join(ws) + ")", srt[0], [w for w in ws if w != srt[0]] + [srt[-1] + "i"] if False else [w for w in ws if w != srt[0]] + ["hiçbiri"], "İlk harfin alfabedeki sırasına bakılır."))
    TR_N42.append(("Dil Bilgisi", "Aşağıdaki sözcüklerden hangisi Türk alfabesindeki sıraya göre en son gelir? (" + ", ".join(ws) + ")", srt[-1], [w for w in ws if w != srt[-1]] + ["hiçbiri"], "İlk harfin alfabedeki sırasına bakılır."))
seen=set(); tmp=[]
for q in TR_N42:
    if q[1] in seen: continue
    seen.add(q[1]); tmp.append(q)
TR_N42 = tmp
