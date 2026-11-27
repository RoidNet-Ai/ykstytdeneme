# Template-based original questions. Answers are computed; distractors are
# common mistakes (wrong operation, off-by-one) so options are plausible.
import random
from fractions import Fraction as F
from math import gcd, comb, perm, factorial
from content_math2 import mk

def lcm(a, b): return a * b // gcd(a, b)
R = random.Random(2027)
MB, FB = [], []
seen = set()
def pad(ans, wr):
    from content_math2 import fmt
    out=[]
    for w in wr:
        if w is not None and fmt(w)!=fmt(ans) and fmt(w) not in [fmt(x) for x in out]: out.append(w)
    if isinstance(ans,(int,F)):
        for d in (1,-1,2,-2,3,-3,5,10):
            if len(out)>=6: break
            c=ans+d
            if isinstance(ans,int) and c<0 and ans>=0: continue
            if fmt(c)!=fmt(ans) and fmt(c) not in [fmt(x) for x in out]: out.append(c)
    return out

def addm(topic, stem, ans, wr, expl):
    if stem in seen: return
    seen.add(stem)
    wr = pad(ans, wr)
    MB.append(mk(topic, stem, ans, wr, expl, seed=len(MB) * 7 + 3))
def addf(topic, stem, ans, wr, expl, unit=""):
    if stem in seen: return
    seen.add(stem)
    wr = pad(ans, wr)
    t = mk(topic, stem, ans, wr, expl, seed=len(FB) * 11 + 5)
    FB.append(t)

# ---- Matematik ----
for a, b in [(36,48),(24,60),(18,45),(40,72),(30,42),(54,90),(28,70),(45,75),(32,56),(84,126),(20,50),(66,99)]:
    addm("EBOB - EKOK", f"{a} ve {b} sayılarının EBOB’u kaçtır?", gcd(a,b), [lcm(a,b), a+b-gcd(a,b), gcd(a,b)*2, gcd(a,b)+1, gcd(a,b)-1 or 3],
         f"Ortak asal çarpanların en küçük üsleri çarpılır. EBOB({a}, {b}) = {gcd(a,b)}.")
    addm("EBOB - EKOK", f"{a} ve {b} sayılarının EKOK’u kaçtır?", lcm(a,b), [a*b, gcd(a,b), lcm(a,b)//2 if lcm(a,b)%2==0 else lcm(a,b)+a, lcm(a,b)+gcd(a,b), a+b],
         f"EKOK = a · b / EBOB = {a} · {b} / {gcd(a,b)} = {lcm(a,b)}.")
for x in range(3, 12):
    k = R.choice([2,3,4,5]); c = R.randint(1, 9); rhs = k*x + c
    addm("Denklemler", f"{k}x + {c} = {rhs} denklemini sağlayan x değeri kaçtır?", x, [x+1, x-1, x+2, rhs-c, (rhs+c)//k if (rhs+c)%k==0 else x+3],
         f"{k}x = {rhs} − {c} = {rhs-c} olur. x = {rhs-c} / {k} = {x}.")
for p, q in [(2,3),(3,4),(1,5),(2,7),(3,5),(4,5),(1,6),(5,6),(2,9),(7,3)]:
    for r in (2,3):
        pass
for a, b, c, d in [(1,2,1,3),(2,3,1,4),(3,5,1,2),(1,4,2,3),(5,6,1,3),(3,4,1,6),(2,5,3,10),(7,8,1,4),(1,2,3,4),(2,3,3,5),(5,8,1,4),(4,5,1,2)]:
    v = F(a,b)+F(c,d)
    addm("Rasyonel Sayılar", f"{a}/{b} + {c}/{d} işleminin sonucu kaçtır?", v, [F(a+c,b+d), F(a*c,b*d), v+F(1,b*d), abs(F(a,b)-F(c,d)), v*2],
         f"Paydalar eşitlenir: sonuç {v.numerator}/{v.denominator} olur. Payları ve paydaları ayrı ayrı toplamak yanlıştır.")
for n in [4,5,6,7,8,9,10]:
    addm("Permütasyon", f"{n} farklı kitap bir rafa yan yana kaç farklı biçimde dizilebilir?", factorial(n), [n*n, factorial(n-1), factorial(n)//2, n*(n-1), factorial(n+1)],
         f"{n} nesnenin sıralanışı {n}! = {factorial(n)} tanedir.")
for n, r in [(6,2),(7,3),(8,2),(9,3),(10,2),(10,3),(6,3),(7,2),(9,2),(8,4),(5,3),(12,2)]:
    addm("Kombinasyon", f"{n} kişilik bir gruptan {r} kişilik bir kurul kaç farklı biçimde seçilebilir?", comb(n,r), [perm(n,r), n*r, comb(n,r)+n, comb(n,r)-1, comb(n+1,r)],
         f"Sıra önemli olmadığından C({n}, {r}) = {comb(n,r)} bulunur. Sıra önemli olsaydı P({n}, {r}) = {perm(n,r)} olurdu.")
for a, d, n in [(3,4,10),(7,3,8),(2,5,12),(10,6,9),(4,7,11),(1,9,15),(6,2,20),(12,5,7),(5,8,10),(9,4,13)]:
    t = a+(n-1)*d
    addm("Sayı Dizileri", f"İlk terimi {a}, ortak farkı {d} olan aritmetik dizinin {n}. terimi kaçtır?", t, [a+n*d, t-d, t+d, a*n+d, a+(n-2)*d],
         f"a_n = a_1 + (n − 1)d = {a} + {n-1} · {d} = {t}.")
for n in [8,10,12,15,20,25,30,40,50]:
    addm("Sayı Dizileri", f"1’den {n}’e kadar olan doğal sayıların toplamı kaçtır?", n*(n+1)//2, [n*n, n*(n+1), n*(n-1)//2, n*(n+1)//2+n, n*(n+1)//2-n],
         f"Toplam n(n + 1)/2 = {n} · {n+1} / 2 = {n*(n+1)//2}.")
for price, off in [(240,25),(500,30),(360,15),(800,35),(150,20),(1200,45),(640,25),(900,10),(75,40),(420,35),(250,12)]:
    left = price*(100-off)//100 if price*(100-off)%100==0 else None
    if left is None: continue
    addm("Yüzde Problemleri", f"{price} TL’lik bir ürüne %{off} indirim yapılırsa yeni fiyat kaç TL olur?", left, [price*off//100, price-off, price+price*off//100, price*(100-off)//100+off, left-off],
         f"İndirim {price} · {off} / 100 = {price*off//100} TL’dir. Yeni fiyat {price} − {price*off//100} = {left} TL.")
for v1, v2, d in [(40,60,300),(30,50,320),(45,55,500),(60,90,450),(50,70,600),(35,65,400),(25,75,500),(80,100,720),(70,80,600)]:
    t = F(d, v1+v2)
    if t.denominator != 1: continue
    addm("Hareket Problemleri", f"Aralarında {d} km mesafe bulunan iki araç birbirine doğru aynı anda {v1} km/sa ve {v2} km/sa hızla yola çıkıyor. Kaç saat sonra karşılaşırlar?", t,
         [F(d, v2-v1) if v2!=v1 and (d%(v2-v1)==0) else t+1, t+1, t-1 if t>1 else t+2, d//v1 if d%v1==0 else t+2, t*2],
         f"Karşılaşma süresi mesafenin hızlar toplamına oranıdır: {d} / ({v1} + {v2}) = {t} saat.")
for a, b, c in [(10,15,30),(12,6,4),(20,30,60),(8,24,12),(15,10,30),(14,21,42),(9,18,6)]:
    pass
for t1, t2 in [(6,3),(10,15),(12,4),(20,5),(8,8),(9,18),(15,10),(12,6),(24,8),(30,15)]:
    t = F(t1*t2, t1+t2)
    if t.denominator != 1: continue
    addm("İşçi Problemleri", f"Bir işi A kişisi tek başına {t1} günde, B kişisi tek başına {t2} günde bitirebiliyor. İkisi birlikte çalışırsa iş kaç günde biter?", t,
         [F(t1+t2,2) if (t1+t2)%2==0 else t+1, t1+t2, t+1, t-1 if t>1 else 5, abs(t1-t2) or 7],
         f"Günlük iş 1/{t1} + 1/{t2} = {F(1,t1)+F(1,t2)} olur. İş {t} günde biter.")
for a, b, c, d in [(20,10,40,20),(30,15,60,30),(10,20,40,10),(25,8,50,17),(12,9,30,16),(15,5,45,25),(20,8,60,30)]:
    pass
for ma, pa, mb, pb in [(10,20,20,50),(20,30,10,60),(30,10,20,40),(15,40,25,20),(40,25,10,50),(10,60,30,20),(20,15,30,35),(50,10,50,30)]:
    tot = ma*pa + mb*pb
    if tot % (ma+mb): continue
    r = tot // (ma+mb)
    addm("Karışım Problemleri", f"%{pa}’lik {ma} litre tuzlu su ile %{pb}’lik {mb} litre tuzlu su karıştırılıyor. Karışımın tuz oranı yüzde kaçtır?", r,
         [(pa+pb)//2, r+5, r-5, abs(pb-pa), max(pa,pb)],
         f"Tuz miktarı {ma*pa//100 if ma*pa%100==0 else ma*pa/100} + {mb*pb//100 if mb*pb%100==0 else mb*pb/100} litredir; toplam {ma+mb} litredir. Oran %{r}. Oranların ortalaması alınamaz, çünkü miktarlar eşit değildir.")
for a, b in [(5,12),(8,15),(7,24),(9,12),(20,21),(6,8),(15,20),(12,16),(9,40),(11,60)]:
    h2 = a*a + b*b; h = int(round(h2**0.5))
    if h*h != h2: continue
    addm("Geometri", f"Dik kenarları {a} cm ve {b} cm olan dik üçgenin hipotenüsü kaç cm’dir?", h, [a+b, h+1, h-1, a*b//2 if (a*b)%2==0 else h+2, h2],
         f"Pisagor: {a}² + {b}² = {h2}. Hipotenüs √{h2} = {h} cm.")
for a, b in [(8,5),(12,7),(15,9),(20,6),(11,4),(14,10),(9,9),(18,5),(16,12)]:
    addm("Geometri", f"Kenar uzunlukları {a} cm ve {b} cm olan dikdörtgenin çevresi kaç cm’dir?", 2*(a+b), [a*b, a+b, 2*a*b, 2*(a+b)+2, 2*(a+b)-2],
         f"Çevre = 2(a + b) = 2 · ({a} + {b}) = {2*(a+b)} cm.")
for n in range(5, 13):
    addm("Geometri", f"Bir {n}-genin iç açıları toplamı kaç derecedir?", (n-2)*180, [n*180, (n-1)*180, (n-3)*180, (n-2)*90, 360],
         f"n kenarlı çokgenin iç açıları toplamı (n − 2) · 180°’dir: ({n} − 2) · 180 = {(n-2)*180}°.")
for r in [3,4,5,6,7,8,9,10]:
    addm("Geometri", f"Yarıçapı {r} cm olan dairenin alanı kaç cm²’dir? (π = 3 alınız.)", 3*r*r, [2*3*r, 3*r, 3*2*r*r, 3*r*r+r, 3*(r+1)**2 if r<9 else 3*r*r-3],
         f"Alan = πr² = 3 · {r}² = {3*r*r} cm². Çevre formülüyle (2πr) karıştırılmamalıdır.")
for a, b, c in [(3,5,7),(4,6,8),(5,5,10),(2,9,4),(6,6,6),(10,15,5)]:
    pass
for n, m in [(4,10),(5,12),(6,15),(8,9),(10,7)]:
    addm("Ortalama", f"{n} sayının aritmetik ortalaması {m}’dir. Bu sayıların toplamı kaçtır?", n*m, [n+m, m, n*m+n, n*m-m, n*m*2],
         f"Toplam = ortalama · eleman sayısı = {m} · {n} = {n*m}.")
for a in [2,3,4,5,6,7,8,9]:
    for n in [2,3,4]:
        addm("Üslü Sayılar", f"{a}^{n} değeri kaçtır?", a**n, [a*n, a**(n-1), a**(n+1), a+n, n**a], f"{a}^{n} = {' · '.join([str(a)]*n)} = {a**n}.")
for a in [12,18,20,27,32,45,48,50,72,75,98]:
    # simplify sqrt
    k = max(i for i in range(1, int(a**0.5)+1) if a % (i*i) == 0); m = a//(k*k)
    if k == 1 or m == 1: continue
    addm("Köklü Sayılar", f"√{a} sayısı aşağıdakilerden hangisine eşittir?", f"{k}√{m}", [f"{m}√{k}", f"√{a-1}", f"{k+1}√{m}", f"{k}√{m+1}", f"{k*m}"],
         f"{a} = {k*k} · {m} olduğundan √{a} = {k}√{m}.")
for n in [37,41,43,51,57,59,61,63,67,69,71,87,91,97]:
    pr = all(n % i for i in range(2, int(n**0.5)+1))
    addm("Asal Sayılar", f"{n} sayısı için aşağıdakilerden hangisi doğrudur?", "Asaldır" if pr else "Asal değildir", ["Çifttir", "Hem asal hem çifttir", "Asaldır" if not pr else "Asal değildir", "Tam kare sayıdır"],
         f"{n} sayısını " + ("1 ve kendisinden başka sayı bölmez; asaldır." if pr else f"{next(i for i in range(2,n) if n%i==0)} de böler; asal değildir."))
for a, b, r in [(7,3,1),(13,5,3),(25,6,1),(47,8,7),(100,9,1),(59,7,3),(83,10,3),(125,11,4),(200,13,5),(77,12,5)]:
    addm("Bölme ve Bölünebilme", f"{a} sayısının {b} ile bölümünden kalan kaçtır?", a % b, [(a % b)+1, b-(a%b) if b-(a%b)!=(a%b) else b, a//b if a//b!=(a%b) else a//b+1, 0, (a%b)+2],
         f"{a} = {b} · {a//b} + {a%b} olduğundan kalan {a%b} bulunur.") if a % b == r else None
for k in range(2, 11):
    for n in [k+4, k+8]:
        pass
for x, y in [(5,2),(7,3),(9,4),(8,3),(10,6),(6,1),(11,5)]:
    addm("Çarpanlara Ayırma", f"x = {x} ve y = {y} için x² − y² ifadesinin değeri kaçtır?", x*x-y*y, [(x-y)**2, x*x+y*y, x-y, x+y, 2*x*y],
         f"x² − y² = (x − y)(x + y) = {x-y} · {x+y} = {x*x-y*y}.")
for a, b in [(3,4),(2,7),(5,3),(6,2),(4,9),(8,5)]:
    addm("Fonksiyonlar", f"f(x) = {a}x + {b} olduğuna göre f(2) kaçtır?", a*2+b, [a+2+b, a*b+2, a*(2+b), a*2-b, 2*a*b], f"x yerine 2 yazılır: f(2) = {a} · 2 + {b} = {a*2+b}.")
for a in [2,3,4,5,6]:
    addm("Mutlak Değer", f"|x − {a}| = {a+2} denkleminin çözüm kümesindeki sayıların çarpımı kaçtır?", (a+(a+2))*(a-(a+2)), [a*(a+2), -(a+2), (a+2)**2, a*a, -(a*a)],
         f"x = {a+(a+2)} ya da x = {a-(a+2)} bulunur. Çarpım {a+(a+2)} · ({a-(a+2)}) = {(a+(a+2))*(a-(a+2))}.")
for a, b, u in [(12,9,4),(15,10,6),(20,14,8),(30,18,9),(25,17,10),(40,22,12)]:
    addm("Kümeler", f"s(A) = {a}, s(B) = {b} ve s(A ∩ B) = {u} ise s(A ∪ B) kaçtır?", a+b-u, [a+b, a+b+u, a-u, a+b-2*u, max(a,b)],
         f"s(A ∪ B) = s(A) + s(B) − s(A ∩ B) = {a} + {b} − {u} = {a+b-u}.")

# ---- Fen ----
for v, t in [(10,6),(15,8),(25,4),(30,12),(12,15),(18,5),(40,3),(8,25),(60,2),(5,36)]:
    addf("Fizik", f"Sabit {v} m/s hızla giden bir cisim {t} saniyede kaç metre yol alır?", v*t, [v+t, v*t*2, v*t//2 if (v*t)%2==0 else v*t+v, v*t+t, abs(v-t) or 3],
         f"Yol = hız · zaman = {v} · {t} = {v*t} m.")
for m, a in [(2,3),(5,4),(10,2),(4,6),(3,8),(8,5),(6,7),(12,3),(7,4),(9,5)]:
    addf("Fizik", f"Kütlesi {m} kg olan bir cisme {a} m/s² ivme kazandırmak için gereken net kuvvet kaç N’dur?", m*a, [m+a, m*a*2, m*a+m, (m*a)//2 if (m*a)%2==0 else m*a+1, m*a-a],
         f"F = m · a = {m} · {a} = {m*a} N.")
for v, i in [(12,3),(24,6),(20,4),(30,5),(18,9),(36,12),(15,5),(40,8),(9,3),(60,10)]:
    addf("Fizik", f"Uçları arasındaki potansiyel fark {v} V, üzerinden geçen akım {i} A olan direncin değeri kaç Ω’dur?", v//i, [v*i, v+i, v-i, i, v//i+1],
         f"Ohm Yasası: R = V / I = {v} / {i} = {v//i} Ω.")
for m, h in [(2,5),(4,10),(5,8),(3,20),(10,4),(6,15),(8,5),(1,30),(5,12),(2,25)]:
    addf("Fizik", f"Kütlesi {m} kg olan bir cisim yerden {h} m yüksekliktedir. Yer çekimi potansiyel enerjisi kaç J’dür? (g = 10 m/s²)", m*h*10, [m*h, m*h*100, m*10+h, m*h*5, m*h*10+m],
         f"Ep = m · g · h = {m} · 10 · {h} = {m*h*10} J.")
for f_, a in [(60,3),(100,5),(80,4),(120,6),(200,8),(90,3),(150,5),(48,6)]:
    addf("Fizik", f"{f_} N’luk kuvvet {a} m² yüzeye düzgün dağılarak etki ediyorsa basınç kaç Pa’dır?", f_//a if f_%a==0 else None, [f_*a, f_+a, f_-a, a, f_//a*2 if f_%a==0 else 5],
         f"Basınç = kuvvet / alan = {f_} / {a} = {f_//a if f_%a==0 else 0} Pa.") if f_%a==0 else None
for m, v in [(2,3),(4,5),(6,2),(10,4),(8,3),(5,6),(3,10),(2,12)]:
    addf("Fizik", f"Kütlesi {m} kg olan cisim {v} m/s hızla hareket ediyor. Kinetik enerjisi kaç J’dür?", F(m*v*v,2), [m*v, m*v*v, m*v*v*2, (m*v)//2 if (m*v)%2==0 else m*v+1, m+v],
         f"Ek = 1/2 · m · v² = 1/2 · {m} · {v}² = {F(m*v*v,2)} J.")
for m, V in [(200,50),(120,40),(90,30),(300,100),(160,20),(450,150),(80,16),(240,60)]:
    addf("Fizik", f"Kütlesi {m} g, hacmi {V} cm³ olan cismin yoğunluğu kaç g/cm³’tür?", F(m,V), [m*V, m+V, F(V,m), m-V, F(m,V)+1],
         f"Yoğunluk = kütle / hacim = {m} / {V} = {F(m,V)} g/cm³.")
for A, B in [(2,3),(4,5),(1,2),(3,7),(5,9)]:
    pass
for z, name in [(6,"karbon"),(8,"oksijen"),(11,"sodyum"),(17,"klor"),(12,"magnezyum"),(20,"kalsiyum"),(7,"azot"),(10,"neon")]:
    addf("Kimya", f"Atom numarası {z} olan element aşağıdakilerden hangisidir?", name.capitalize(), [n.capitalize() for n in ["karbon","oksijen","sodyum","klor","magnezyum","kalsiyum","azot","neon"] if n != name][:4],
         f"Periyodik tabloda atom numarası {z} olan element {name}’dir. Atom numarası, çekirdekteki proton sayısına eşittir.")
for p, n in [(6,6),(8,8),(11,12),(17,18),(12,12),(20,20),(7,7),(26,30),(13,14),(15,16)]:
    addf("Kimya", f"Proton sayısı {p}, nötron sayısı {n} olan nötr bir atomun kütle numarası kaçtır?", p+n, [p, n, p-n if p>n else n-p+1, 2*p, p+n+p],
         f"Kütle numarası = proton + nötron = {p} + {n} = {p+n}.")
for p, e in [(11,10),(17,18),(12,10),(8,10),(13,10),(16,18),(20,18),(9,10)]:
    q = p - e
    addf("Kimya", f"Proton sayısı {p}, elektron sayısı {e} olan taneciğin yükü nedir?", f"{q:+d}".replace("-", "−") if abs(q)!=1 else ("+1" if q>0 else "−1"), ["0", "+1" if q!=1 else "+2", "−1" if q!=-1 else "−2", "+3", "−3"],
         f"Yük = proton sayısı − elektron sayısı = {p} − {e} = {q:+d}.".replace("-", "−"))
for m, M in [(36,18),(44,22),(64,32),(90,18),(100,20),(54,27),(60,30),(88,44)]:
    addf("Kimya", f"Kütlesi {m} g olan bir maddenin mol kütlesi {M} g/mol ise kaç mol madde vardır?", F(m,M), [m*M, m+M, F(M,m), m-M, F(m,M)+1],
         f"Mol sayısı = kütle / mol kütlesi = {m} / {M} = {F(m,M)}.")
for a, b in [(3,2),(4,3),(5,2),(6,4),(8,2),(9,3)]:
    pass
for n in [2,3,4,5,6,8,10]:
    addf("Biyoloji", f"Bir hücre mitozla {n} kez art arda bölünürse kaç hücre oluşur?", 2**n, [2*n, n*n, 2**n-1, 2**(n+1), n],
         f"Her bölünmede hücre sayısı iki katına çıkar: 2^{n} = {2**n}.")
for n in [4,6,8,10,12,16,20,22,23,46,48]:
    addf("Biyoloji", f"Kromozom sayısı 2n = {n} olan bir hücre mayoz bölünme sonunda oluşan her yavru hücrede kaç kromozom bulunur?", n//2, [n, n*2, n//2+1, n//4 if n%4==0 else n//2+2, n-2],
         f"Mayozda kromozom sayısı yarıya iner: {n} / 2 = {n//2}.")
for gen in ["AA × aa","Aa × Aa","Aa × aa","AA × Aa"]:
    pass
