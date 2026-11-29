# Batch N45: generated math family 3 (all answers computed).
import random
from math import gcd, isqrt
from fractions import Fraction as F
from content_math2 import mk
def _wr(ans, cands):
    out = []
    for c in list(cands) + [ans+1, ans-1, ans+2, ans-2, ans+10, ans*2, ans+5]:
        if c != ans and c not in out and c >= 0: out.append(c)
        if len(out) == 5: break
    return out
def gen45(n=450, seed=45):
    R = random.Random(seed); G = []; seen = set()
    def add(topic, stem, ans, wr, expl):
        if stem in seen: return
        seen.add(stem); G.append(mk(topic, stem, ans, wr, expl, seed=len(G)*130363+11))
    kinds = 14; i = 0
    while len(G) < n and i < n*60:
        i += 1; k = i % kinds
        if k == 0:
            a, b = R.randint(2, 9), R.randint(2, 9); m = R.randint(2, 12)
            x = a*m; y = b*m
            add("Oran Orantı", f"{a}/{b} = x/{y} orantısında x kaçtır?", x, _wr(x, [y, a+b, x+m]), f"x = {a}·{y}/{b} = {x}.")
        elif k == 1:
            a, b = R.randint(1, 6), R.randint(2, 9); c, d = R.randint(1, 6), R.randint(2, 9)
            r = F(a, b) + F(c, d)
            if r.denominator == 1: continue
            ans = f"{r.numerator}/{r.denominator}"
            wrs = [f"{a+c}/{b+d}", f"{a+c}/{b*d}", f"{a*d+c*b+1}/{b*d}", f"{a*c}/{b*d}", f"{a*d+c*b}/{b+d}"]
            wrs = [w for w in wrs if w != ans]
            add("Rasyonel Sayılar", f"{a}/{b} + {c}/{d} işleminin sonucu kaçtır?", ans, wrs, f"Paydalar eşitlenir: {ans}.")
        elif k == 2:
            v, t = R.randint(30, 120), R.randint(2, 8)
            add("Hareket Problemleri", f"Saatte {v} km hızla giden araç {t} saatte kaç km yol alır?", v*t, _wr(v*t, [v+t, v*t+v, v*t-v]), f"Yol = hız · süre = {v*t}.")
        elif k == 3:
            p, r, t = R.choice([1000, 2000, 5000, 10000]), R.choice([10, 20, 30, 40]), R.randint(1, 5)
            ans = p*r*t//100
            add("Faiz Problemleri", f"{p} TL anaparaya yıllık %{r} basit faizle {t} yıl sonunda kaç TL faiz işler?", ans, _wr(ans, [ans+p, p*r//100, ans*2]), f"Faiz = {p}·{r}·{t}/100 = {ans}.")
        elif k == 4:
            a, b = R.randint(2, 12), R.randint(2, 12)
            ans = a*b//gcd(a, b)*0 + (a*b)//(a+b) if (a*b) % (a+b) == 0 else None
            if ans is None: continue
            add("İşçi Problemleri", f"Bir işi A ustası {a} günde, B ustası {b} günde yapıyor. İkisi birlikte kaç günde yapar?", ans, _wr(ans, [a+b, a, b]), f"1/{a} + 1/{b} toplam hızıdır; {ans} gün.")
        elif k == 5:
            n_ = R.randint(3, 15)
            s = n_*(n_+1)//2
            add("Sayı Dizileri", f"1'den {n_}'e kadar doğal sayıların toplamı kaçtır?", s, _wr(s, [s+n_, s-n_, n_*n_, n_*(n_+1)]), f"n(n+1)/2 = {s}.")
        elif k == 6:
            a, b, c = R.randint(10, 40), R.randint(10, 40), R.randint(2, 15)
            ans = a + b - c
            add("Kümeler", f"Bir sınıfta matematiği {a}, fiziği {b} öğrenci seviyor. İkisini de seven {c} öğrenci varsa en az birini seven kaç öğrenci vardır?", ans, _wr(ans, [a+b, a+b+c, a-c]), f"|A∪B| = {a}+{b}−{c} = {ans}.")
        elif k == 7:
            x = R.randint(2, 30)
            add("Karekök", f"√{x*x} değeri kaçtır?", x, _wr(x, [x*x, x+1, x-1, x*2]), f"{x}² = {x*x}.")
        elif k == 8:
            a, b = R.randint(-20, -1), R.randint(1, 20)
            add("Mutlak Değer", f"|{a}| + |{b}| işleminin sonucu kaçtır?", abs(a)+abs(b), _wr(abs(a)+abs(b), [abs(a+b), abs(b-a)+1, abs(a)*abs(b)]), f"|{a}| = {abs(a)}, |{b}| = {b}.")
        elif k == 9:
            a, b = R.randint(-9, 5), R.randint(8, 25)
            cnt = b - a - 1
            add("Eşitsizlikler", f"{a} < x < {b} koşulunu sağlayan kaç tane tam sayı x vardır?", cnt, _wr(cnt, [cnt+1, cnt+2, b-a]), f"{a} ile {b} arasında {cnt} tam sayı vardır.")
        elif k == 10:
            a = R.randint(3, 12); d = R.randint(2, 6)
            n_ = a*d + R.randint(2, 20)
            add("Yaş Problemleri", f"Ali {a} yaşında, babası {n_} yaşındadır. Aralarındaki yaş farkı kaçtır?", n_-a, _wr(n_-a, [n_+a, n_, a]), f"{n_} − {a} = {n_-a}.")
        elif k == 11:
            r, g = R.randint(2, 9), R.randint(2, 9)
            f = F(r, r+g)
            ans = f"{f.numerator}/{f.denominator}"
            wrs = [f"{g}/{r+g}", f"{r}/{g}" if r != g else "1/2", f"{r+1}/{r+g}", f"{r}/{r+g+1}", f"{g}/{r}"]
            wrs = [w for w in wrs if w != ans]
            if len(set(wrs)) < 4: continue
            add("Olasılık", f"Bir torbada {r} kırmızı, {g} mavi top vardır. Rastgele çekilen topun kırmızı olma olasılığı kaçtır?", ans, wrs, f"{r}/{r+g} olasılığı verir.")
        elif k == 12:
            a, b, c = R.randint(2, 9), R.randint(2, 9), R.randint(1, 5)
            ans = a**2 + b*c
            add("Temel İşlemler", f"{a}² + {b} · {c} işleminin sonucu kaçtır?", ans, _wr(ans, [(a+b)*c, a*2+b*c, a**2+b+c]), f"{a**2} + {b*c} = {ans}.")
        else:
            m, d = R.randint(2, 9), R.randint(2, 9)
            x = m*d
            add("Bölünebilme", f"{x*11} sayısının {d} ile bölümünden kalan kaçtır?", (x*11) % d, _wr((x*11) % d, [d-1, 1, 2, 3]), f"{x*11} sayısı {d}'in katıdır; kalan {(x*11)%d}.")
    return G
def _ok(q):
    try:
        vals = [F(o) for o in q[2]]
    except Exception:
        return True
    return len(set(vals)) == len(vals)
MATH_N45 = [q for q in gen45(520) if _ok(q)]
FEN_N45 = []; SOS_N45 = []; TR_N45 = []
