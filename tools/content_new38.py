# Batch N38: computed Fen calculation questions (exact formulas, g=10).
import random
MATH_N38 = []
SOS_N38 = []
TR_N38 = []
_r = random.Random(38)
def _fmt(x):
    return str(int(x)) if float(x).is_integer() else str(round(x, 2)).replace(".", ",")
def _q(topic, stem, ans, expl):
    ws = set()
    cands = [ans * 2, ans / 2, ans + 10, max(ans - 10, 1), ans * 10, ans + 5, ans * 3, ans + 2]
    for c in cands:
        if c != ans and c > 0:
            ws.add(_fmt(c))
        if len(ws) == 4:
            break
    ws = sorted(ws)[:4]
    return (topic, stem, _fmt(ans), ws, expl)
FEN_N38 = []
for v, t in [(3,7),(4,9),(6,5),(7,8),(9,6),(11,4),(13,3),(15,8),(18,5),(22,4),(25,6),(35,2)]:
    FEN_N38.append(_q("Fizik", f"Sabit {v} m/s hızla giden cisim {t} saniyede kaç m yol alır?", v*t, "x = v · t."))
for x, t in [(60,6),(150,5),(84,12),(200,8),(96,16),(450,9),(280,14),(360,12)]:
    FEN_N38.append(_q("Fizik", f"{x} m yolu {t} saniyede alan cismin ortalama hızı kaç m/s'dir?", x/t, "v = x / t."))
for m, a in [(2,6),(3,8),(5,4),(6,7),(8,5),(4,9),(10,3),(12,2)]:
    FEN_N38.append(_q("Fizik", f"Kütlesi {m} kg olan cisme {a} m/s² ivme kazandıran net kuvvet kaç N'dur?", m*a, "F = m · a."))
for m, h in [(2,5),(4,3),(5,6),(3,8),(6,4),(8,2),(10,7),(7,5)]:
    FEN_N38.append(_q("Fizik", f"{m} kg kütleli cisim {h} m yüksekliğe çıkarılırsa potansiyel enerjisi kaç J olur? (g=10)", m*10*h, "Ep = m · g · h."))
for m, v in [(2,4),(4,3),(6,5),(8,2),(10,3),(3,6),(5,4),(12,1)]:
    FEN_N38.append(_q("Fizik", f"{m} kg kütleli cisim {v} m/s hızla giderken kinetik enerjisi kaç J'dür?", m*v*v/2, "Ek = ½ · m · v²."))
for d, v in [(2,5),(3,4),(4,6),(5,3),(6,7),(8,2),(1,9),(7,4)]:
    FEN_N38.append(_q("Fizik", f"Yoğunluğu {d} g/cm³ olan cismin {v*3} cm³ hacmindeki kütlesi kaç gramdır?", d*v*3, "m = d · V."))
for V, R in [(12,4),(24,6),(30,5),(18,3),(20,10),(36,9),(16,8),(45,15)]:
    FEN_N38.append(_q("Fizik", f"{V} V gerilimli üretece {R} Ω'luk direnç bağlanırsa devreden geçen akım kaç A'dır?", V/R, "I = V / R."))
for V, I in [(6,2),(12,3),(9,4),(20,5),(15,2),(30,3),(24,5),(8,6)]:
    FEN_N38.append(_q("Fizik", f"{V} V gerilimde {I} A akım çeken cihazın gücü kaç W'tır?", V*I, "P = V · I."))
for F, A in [(100,4),(200,5),(300,6),(500,10),(240,8),(90,3),(150,5),(360,9)]:
    FEN_N38.append(_q("Fizik", f"{F} N'luk kuvvet {A} m²'lik yüzeye dik etki ederse basınç kaç Pa'dır?", F/A, "P = F / A."))
for h, d in [(2,1000),(3,1000),(5,1000),(4,800),(10,1000),(6,1000),(2,1200),(8,1000)]:
    FEN_N38.append(_q("Fizik", f"Özkütlesi {d} kg/m³ olan sıvıda {h} m derinlikteki sıvı basıncı kaç Pa'dır? (g=10)", h*d*10, "P = h · d · g."))
for vk in [36,72,108,54,90,144,180,126]:
    FEN_N38.append(_q("Fizik", f"{vk} km/saat hız kaç m/s'dir?", vk/3.6, "km/saat değeri 3,6'ya bölünür."))
for w, t in [(200,4),(450,9),(600,12),(300,6),(800,16),(1000,20),(360,12),(150,3)]:
    FEN_N38.append(_q("Fizik", f"{w} J iş {t} saniyede yapılırsa güç kaç W olur?", w/t, "P = W / t."))
