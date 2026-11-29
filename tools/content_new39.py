# Batch N39: computed questions (Fen atom/series-parallel, Sosyal year differences).
import random, itertools
MATH_N39 = []
TR_N39 = []
def _fmt(x):
    return str(int(x)) if float(x).is_integer() else str(round(x, 2)).replace(".", ",")
def _q(topic, stem, ans, expl, extra=()):
    ws = []
    for c in list(extra) + [ans + 1, ans - 1, ans + 2, ans * 2, ans + 10, ans - 2, ans + 3]:
        if c != ans and c > 0 and _fmt(c) not in ws:
            ws.append(_fmt(c))
        if len(ws) == 4:
            break
    return (topic, stem, _fmt(ans), ws, expl)
FEN_N39 = []
els = [("Karbon",6,12),("Azot",7,14),("Oksijen",8,16),("Flor",9,19),("Neon",10,20),("Sodyum",11,23),("Magnezyum",12,24),("Alüminyum",13,27),("Silisyum",14,28),("Fosfor",15,31),("Kükürt",16,32),("Klor",17,35),("Potasyum",19,39),("Kalsiyum",20,40),("Lityum",3,7),("Berilyum",4,9),("Bor",5,11)]
for n, z, a in els:
    FEN_N39.append(_q("Kimya", f"{n} atomunun atom numarası {z}, kütle numarası {a} ise nötron sayısı kaçtır?", a - z, "Nötron sayısı = kütle numarası − atom numarası.", [z, a]))
    FEN_N39.append(_q("Kimya", f"Atom numarası {z} olan nötr bir atomda kaç elektron bulunur?", z, "Nötr atomda elektron sayısı proton sayısına eşittir.", [z+1, z-1, a]))
for z in [8, 11, 12, 13, 16, 17, 19, 20]:
    FEN_N39.append(_q("Kimya", f"Atom numarası {z} olan atom 1 elektron kaybederek +1 yüklü iyon olursa elektron sayısı kaç olur?", z - 1, "Elektron sayısı 1 azalır."))
    FEN_N39.append(_q("Kimya", f"Atom numarası {z} olan atom 2 elektron alarak −2 yüklü iyon olursa elektron sayısı kaç olur?", z + 2, "Elektron sayısı 2 artar."))
for a, b in [(2,3),(3,6),(4,12),(5,20),(6,3),(8,8),(10,15),(12,4),(9,18),(7,21)]:
    FEN_N39.append(_q("Fizik", f"{a} Ω ve {b} Ω'luk iki direnç seri bağlanırsa eşdeğer direnç kaç Ω'dur?", a + b, "Seri bağlamada dirençler toplanır."))
for a, b in [(2,2),(3,6),(4,12),(6,3),(10,10),(12,4),(6,6),(20,5),(15,10),(30,30),(8,8)]:
    e = a * b / (a + b)
    FEN_N39.append(_q("Fizik", f"{a} Ω ve {b} Ω'luk iki direnç paralel bağlanırsa eşdeğer direnç kaç Ω'dur?", e, "Eşdeğer direnç çarpım bölü toplamdır.", [a + b, a, b]))
for v, a, t in [(0,2,5),(0,3,4),(5,2,3),(10,4,2),(0,6,3),(2,3,4),(8,2,5),(0,5,6),(4,4,4),(0,10,2)]:
    FEN_N39.append(_q("Fizik", f"İlk hızı {v} m/s olan cisim {a} m/s² ivmeyle {t} saniye hızlanırsa son hızı kaç m/s olur?", v + a * t, "v = v₀ + a · t."))
for g, t in [(1,10),(2,10),(3,10),(4,10),(5,10),(2,5),(3,5),(4,5)]:
    pass
for m, g in [(2,10),(3,10),(5,10),(7,10),(9,10),(12,10),(15,10),(20,10)]:
    FEN_N39.append(_q("Fizik", f"Kütlesi {m} kg olan cismin Dünya'daki ağırlığı kaç N'dur? (g=10)", m * g, "G = m · g."))
SOS_N39 = []
ev = [("Malazgirt Savaşı",1071),("Osmanlı Devleti'nin kuruluşu",1299),("İstanbul'un fethi",1453),("Mısır'ın fethi (Ridaniye)",1517),("TBMM'nin açılışı",1920),("Cumhuriyet'in ilanı",1923),("Soyadı Kanunu",1934),("Atatürk'ün vefatı",1938),("Tanzimat Fermanı",1839),("I. Meşrutiyet",1876),("Harf Devrimi",1928),("Çanakkale Deniz Zaferi",1915)]
for (n1, y1), (n2, y2) in itertools.combinations(sorted(ev, key=lambda x: x[1]), 2):
    d = y2 - y1
    if d <= 0 or d > 700: continue
    SOS_N39.append(("Tarih", f"{n1} ({y1}) ile {n2} ({y2}) arasında kaç yıl vardır?", _fmt(d), [_fmt(d + 10), _fmt(d - 10), _fmt(d + 1), _fmt(d + 100)], f"{y2} − {y1} = {d}."))
