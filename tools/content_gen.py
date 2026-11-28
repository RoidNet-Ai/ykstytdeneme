# Generated math family: every answer is computed in code.
import random
from fractions import Fraction as F
from math import gcd
from content_math2 import mk

def _d(ans, cands, rnd):
    out = []
    for c in cands:
        if c != ans and c not in out and c >= 0: out.append(c)
    k = 1
    while len(out) < 4:
        for c in (ans + k, ans - k, ans + 2*k+1):
            if c != ans and c not in out and c >= 0: out.append(c)
        k += 1
    return out[:6]

def gen(n=1600, seed=2027):
    R = random.Random(seed); G = []; seen = set()
    def add(topic, stem, ans, wr, expl):
        if stem in seen: return
        seen.add(stem); G.append(mk(topic, stem, ans, wr, expl, seed=len(G)*7919+3))
    kinds = 14
    i = 0
    while len(G) < n and i < n*40:
        i += 1; k = i % kinds
        if k == 0:
            a, b, c = R.randint(12, 99), R.randint(3, 15), R.randint(2, 40)
            ans = a*b - c
            add("Temel İşlemler", f"{a} · {b} − {c} işleminin sonucu kaçtır?", ans, _d(ans, [ans+b, ans-b, a*b+c, a+b-c, ans+10], R), f"Önce çarpma: {a} · {b} = {a*b}. Sonra {a*b} − {c} = {ans}.")
        elif k == 1:
            p, n_ = R.choice([5,10,15,20,25,30,40,50,60,75]), R.randint(2, 60)*20
            ans = n_*p//100
            add("Yüzde Problemleri", f"{n_} sayısının %{p}’i kaçtır?", ans, _d(ans, [ans*2, n_-ans, ans+p, n_//p, ans+10], R), f"{n_} · {p}/100 = {ans}.")
        elif k == 2:
            a, x, b = R.randint(2, 9), R.randint(2, 25), R.randint(1, 30)
            c = a*x + b
            add("Denklemler", f"{a}x + {b} = {c} denkleminde x kaçtır?", x, _d(x, [x+1, x-1, c-b, (c+b)//a, x+a], R), f"{a}x = {c} − {b} = {c-b}. x = {c-b}/{a} = {x}.")
        elif k == 3:
            v, t = R.randint(30, 110), R.randint(2, 7)
            ans = v*t
            add("Hız Problemleri", f"Sabit {v} km/saat hızla giden bir araç {t} saatte kaç km yol alır?", ans, _d(ans, [v+t, ans+v, ans-v, v*(t+1), ans//2], R), f"Yol = hız · zaman = {v} · {t} = {ans} km.")
        elif k == 4:
            ns = [R.randint(10, 90) for _ in range(R.choice([4,5]))]
            s = sum(ns); L = len(ns)
            if s % L: ns[-1] += L - s % L; s = sum(ns)
            ans = s//L
            add("Ortalama", f"{', '.join(map(str, ns))} sayılarının aritmetik ortalaması kaçtır?", ans, _d(ans, [ans+1, ans-1, ans+2, s//(L-1), max(ns)], R), f"Toplam {s}, sayı adedi {L}. Ortalama = {s}/{L} = {ans}.")
        elif k == 5:
            a, b = R.randint(12, 120), R.randint(12, 120)
            ans = gcd(a, b)
            add("EBOB-EKOK", f"{a} ile {b} sayılarının en büyük ortak böleni (EBOB) kaçtır?", ans, _d(ans, [ans*2, ans+1, max(ans-1,1), min(a,b), a*b//ans], R), f"Asal çarpanlarına ayırarak ortak çarpanların çarpımı alınır: EBOB({a}, {b}) = {ans}.")
        elif k == 6:
            a, b = R.randint(4, 40), R.randint(4, 40)
            ans = a*b//gcd(a, b)
            add("EBOB-EKOK", f"{a} ile {b} sayılarının en küçük ortak katı (EKOK) kaçtır?", ans, _d(ans, [a*b, gcd(a,b), ans+a, ans*2, ans-b], R), f"EKOK = ({a} · {b}) / EBOB = {a*b}/{gcd(a,b)} = {ans}.")
        elif k == 7:
            a, b = R.randint(3, 14), R.randint(3, 14)
            ans = (a*a + b*b)
            h = ans**0.5
            if h != int(h): continue
            ans = int(h)
            add("Geometri", f"Dik kenar uzunlukları {a} cm ve {b} cm olan dik üçgenin hipotenüsü kaç cm’dir?", ans, _d(ans, [a+b, ans+1, ans-1, a*b, ans+2], R), f"Pisagor: {a}² + {b}² = {a*a+b*b} ⇒ hipotenüs {ans}.")
        elif k == 8:
            a, b = R.randint(3, 30), R.randint(3, 30)
            ans = a*b
            add("Geometri", f"Kenar uzunlukları {a} cm ve {b} cm olan dikdörtgenin alanı kaç cm²’dir?", ans, _d(ans, [2*(a+b), a+b, ans+a, ans-b, 2*ans], R), f"Alan = {a} · {b} = {ans} cm².")
        elif k == 9:
            a, b = R.randint(5, 40), R.randint(5, 40)
            ans = 2*(a+b)
            add("Geometri", f"Kenarları {a} cm ve {b} cm olan dikdörtgenin çevresi kaç cm’dir?", ans, _d(ans, [a*b, a+b, ans+4, ans-2, 2*a*b], R), f"Çevre = 2 · ({a} + {b}) = {ans} cm.")
        elif k == 10:
            n_ = R.randint(5, 11); r_ = R.randint(2, n_-1)
            from math import comb
            ans = comb(n_, r_)
            add("Kombinasyon", f"{n_} kişilik bir gruptan {r_} kişilik bir ekip kaç farklı şekilde seçilir?", ans, _d(ans, [ans+n_, ans*r_, n_*r_, ans-r_, ans+10], R), f"C({n_},{r_}) = {ans}.")
        elif k == 11:
            n_ = R.randint(3, 8)
            from math import factorial
            ans = factorial(n_)
            add("Permütasyon", f"{n_} farklı kitap bir rafa yan yana kaç farklı biçimde dizilebilir?", ans, _d(ans, [ans//n_, ans*n_, n_*n_, ans+n_, ans-1], R), f"{n_}! = {ans}.")
        elif k == 12:
            m, n_ = R.randint(2, 9), R.randint(2, 20)
            sm = (n_*(n_+1))//2
            ans = sm
            add("Sayı Dizileri", f"1’den {n_}’e kadar olan doğal sayıların toplamı kaçtır?", ans, _d(ans, [ans+n_, ans-n_, n_*n_, sm*2, ans+1], R), f"n(n+1)/2 = {n_}·{n_+1}/2 = {ans}.")
        else:
            a, b = R.randint(2, 12), R.randint(2, 12)
            ans = a**2 - b**2 if a > b else b**2 - a**2
            hi, lo = max(a,b), min(a,b)
            add("Üslü Sayılar", f"{hi}² − {lo}² işleminin sonucu kaçtır?", ans, _d(ans, [(hi-lo)**2, hi*hi+lo*lo, ans+hi, ans-lo, hi*lo], R), f"{hi}² = {hi*hi}, {lo}² = {lo*lo}. Fark = {ans}.")
    return G

MATH_GEN = gen()
