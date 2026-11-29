# Batch N44: generated math family 2 (all answers computed).
import random
from math import gcd, comb, factorial
from content_math2 import mk
FEN_N44 = []; SOS_N44 = []; TR_N44 = []
def _wr(ans, cands):
    out = []
    for c in list(cands) + [ans+1, ans-1, ans+2, ans-2, ans+10, ans*2, ans+5]:
        if c != ans and c not in out and c >= 0: out.append(c)
        if len(out) == 5: break
    return out
def gen44(n=420, seed=44):
    R = random.Random(seed); G = []; seen = set()
    def add(topic, stem, ans, wr, expl):
        if stem in seen: return
        seen.add(stem); G.append(mk(topic, stem, ans, wr, expl, seed=len(G)*104729+7))
    kinds = 14; i = 0
    while len(G) < n and i < n*60:
        i += 1; k = i % kinds
        if k == 0:
            a, b = R.randint(2, 20)*R.choice([2,3,4,6]), R.randint(2, 20)*R.choice([2,3,5])
            g = gcd(a, b)
            add("EBOB-EKOK", f"{a} ve {b} sayılarının EBOB'u kaçtır?", g, _wr(g, [a//g, b//g, g*2, a+b]), f"{a} ve {b} sayılarının en büyük ortak böleni {g}'dir.")
        elif k == 1:
            a, b = R.randint(2, 15), R.randint(2, 15)
            l = a*b//gcd(a, b)
            add("EBOB-EKOK", f"{a} ve {b} sayılarının EKOK'u kaçtır?", l, _wr(l, [a*b, a+b, l*2, gcd(a,b)]), f"EKOK = {a}·{b} / EBOB = {l}.")
        elif k == 2:
            a1, d, n_ = R.randint(1, 20), R.randint(2, 9), R.randint(8, 30)
            an = a1 + (n_-1)*d
            add("Sayı Dizileri", f"İlk terimi {a1}, ortak farkı {d} olan aritmetik dizinin {n_}. terimi kaçtır?", an, _wr(an, [an+d, an-d, a1+n_*d, a1*n_]), f"a_n = a₁ + (n−1)·d = {a1} + {n_-1}·{d} = {an}.")
        elif k == 3:
            xs = [R.randint(3, 40) for _ in range(4)]
            xs[3] += (4 - sum(xs) % 4) % 4
            m = sum(xs)//4
            add("Ortalama", f"{xs[0]}, {xs[1]}, {xs[2]} ve {xs[3]} sayılarının aritmetik ortalaması kaçtır?", m, _wr(m, [m+1, m-1, sum(xs), max(xs)]), f"Toplam {sum(xs)}; 4'e bölününce {m}.")
        elif k == 4:
            a, b = R.randint(3, 25), R.randint(3, 25)
            add("Geometri", f"Kenar uzunlukları {a} cm ve {b} cm olan dikdörtgenin çevresi kaç cm'dir?", 2*(a+b), _wr(2*(a+b), [a*b, a+b, 2*a*b]), f"Çevre = 2·({a}+{b}) = {2*(a+b)}.")
        elif k == 5:
            a, b = R.randint(3, 25), R.randint(3, 25)
            add("Geometri", f"Kenar uzunlukları {a} cm ve {b} cm olan dikdörtgenin alanı kaç cm²'dir?", a*b, _wr(a*b, [2*(a+b), a+b, a*b+a]), f"Alan = {a}·{b} = {a*b}.")
        elif k == 6:
            t, h = R.randint(2, 20)*2, R.randint(3, 25)
            add("Geometri", f"Taban uzunluğu {t} cm, yüksekliği {h} cm olan üçgenin alanı kaç cm²'dir?", t*h//2, _wr(t*h//2, [t*h, t+h, t*h//4]), f"Alan = taban·yükseklik/2 = {t*h//2}.")
        elif k == 7:
            a, x, b = R.randint(2, 9), R.randint(2, 20), R.randint(1, 30)
            c = a*x + b
            add("Denklemler", f"{a}x + {b} = {c} denkleminde x kaçtır?", x, _wr(x, [x+1, x-1, c-b, (c+b)//a]), f"{a}x = {c-b}, x = {x}.")
        elif k == 8:
            n_, p = R.randint(2, 20)*10, R.choice([10, 20, 25, 40, 50])
            ans = n_ + n_*p//100
            add("Yüzde Problemleri", f"{n_} TL'lik bir ürüne %{p} zam yapılırsa yeni fiyat kaç TL olur?", ans, _wr(ans, [n_-n_*p//100, n_*p//100, ans+n_//10]), f"Zam = {n_*p//100}; yeni fiyat {ans}.")
        elif k == 9:
            n_, m_ = R.randint(50, 500), R.randint(3, 12)
            r = n_ % m_
            add("Bölme-Kalan", f"{n_} sayısının {m_} ile bölümünden kalan kaçtır?", r, _wr(r, [r+1, m_-r, n_//m_]), f"{n_} = {m_}·{n_//m_} + {r}.")
        elif k == 10:
            b, e = R.randint(2, 9), R.randint(2, 4)
            add("Üslü Sayılar", f"{b}^{e} değeri kaçtır?", b**e, _wr(b**e, [b*e, b**(e-1), b**(e+1), b+e]), f"{b} sayısı {e} kez çarpılır: {b**e}.")
        elif k == 11:
            n_ = R.randint(8, 60)
            m_ = R.randint(3, 9)
            add("Sayılar", f"1'den {n_*m_}'e kadar kaç tane {m_}'nin katı vardır?", n_, _wr(n_, [n_+1, n_-1, n_*m_//2]), f"{n_*m_}/{m_} = {n_}.")
        elif k == 12:
            n_ = R.randint(4, 14)
            add("Kombinasyon", f"{n_} kişilik bir gruptan 2 kişilik ekip kaç farklı şekilde seçilir?", comb(n_, 2), _wr(comb(n_, 2), [n_*(n_-1), n_*2, comb(n_,3)]), f"C({n_},2) = {comb(n_,2)}.")
        else:
            n_ = R.randint(3, 7)
            add("Permütasyon", f"{n_} kişi bir sırada kaç farklı şekilde sıralanır?", factorial(n_), _wr(factorial(n_), [factorial(n_-1), n_*n_, factorial(n_+1)]), f"{n_}! = {factorial(n_)}.")
    return G
MATH_N44 = gen44()
