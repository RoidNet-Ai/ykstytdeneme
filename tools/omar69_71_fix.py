#!/usr/bin/env python3
"""omar2-audit #69/#70/#71 fixes (guarded, exact packages + contact email).
1. Gov source + disclaimer, localized, for the 5 apps still missing them
   (mileagetracker, smallbusinessdeductions, toddlerspeech, migrainediary,
   pelvicfloortrainer); localize any English disclaimer/source label left
   in non-English locales of the other gov apps.
2. pinkwallpaper: rewrite Play EN/AR descriptions, shorter, with the
   Premium subscription paragraph (monthly 1.99 / yearly 14.99 USD).
3. travel.packinglist: add explicit Plus pricing paragraph EN/AR; delete
   the DRAFT packing_pack_lifetime Play product if Play allows it.
Explicit send per app + independent read-back assertions."""
import json, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok = R.play_token(); assert ptok
PRIV = "https://roidnet.com/links/app-privacy.html"
TERMS = "https://roidnet.com/links/app-terms.html"

LINES = {
 "en": ("Official source: ", "This app is independent. It is not affiliated with any government agency or exam authority, and it does not represent them."),
 "ar": ("المصدر الرسمي: ", "هذا التطبيق مستقل، وهو غير تابع لأي جهة حكومية أو جهة امتحان، ولا يمثلها."),
 "es": ("Fuente oficial: ", "Esta aplicación es independiente. No está afiliada a ningún organismo gubernamental ni autoridad examinadora, ni los representa."),
 "tr": ("Resmi kaynak: ", "Bu uygulama bağımsızdır. Hiçbir resmi kurum veya sınav kuruluşuyla bağlantılı değildir ve onları temsil etmez."),
 "de": ("Offizielle Quelle: ", "Diese App ist unabhängig. Sie ist mit keiner Behörde oder Prüfungsstelle verbunden und vertritt keine."),
 "fil": ("Opisyal na pinagmulan: ", "Independent ang app na ito. Hindi ito kaanib ng anumang ahensya ng pamahalaan o awtoridad sa pagsusulit, at hindi nito kinakatawan ang mga ito."),
 "hi": ("आधिकारिक स्रोत: ", "यह ऐप स्वतंत्र है। यह किसी सरकारी एजेंसी या परीक्षा प्राधिकरण से संबद्ध नहीं है और उनका प्रतिनिधित्व नहीं करता है।"),
 "vi": ("Nguồn chính thức: ", "Ứng dụng này độc lập. Ứng dụng không liên kết với bất kỳ cơ quan chính phủ hoặc cơ quan tổ chức kỳ thi nào và không đại diện cho họ."),
 "zh": ("官方来源：", "本应用为独立应用，与任何政府机构或考试机构没有关联，也不代表它们。"),
}
def lines_for(lang):
    return LINES.get(lang[:2], LINES["en"])
EN_DISCLAIMER = "This app does not represent a government entity and is not affiliated with any government agency or exam authority."
DIS_RE = re.compile(r"(not affiliated|does not represent|غير تابع|لا يمثل|bağlı değil|temsil etmez|no está afiliad|nicht verbunden|keiner Behörde|hindi kaanib|संबद्ध नहीं|không liên kết|没有关联|无关联)", re.I)

MILEAGE_SOURCES = ("IRS https://www.irs.gov, HMRC https://www.gov.uk/government/organisations/hm-revenue-customs, "
                   "ATO https://www.ato.gov.au, CRA https://www.canada.ca/en/revenue-agency.html, "
                   "BMF https://www.bundesfinanzministerium.de, GİB https://www.gib.gov.tr")
GOV_FIX = {
 "com.roidnet.mileagetracker": ("irs.gov", MILEAGE_SOURCES),
 "com.roidnet.smallbusinessdeductions": ("irs.gov", "https://www.irs.gov"),
 "com.roidnet.toddlerspeech": ("cdc.gov", "https://www.cdc.gov/act-early"),
 "com.roidnet.migrainediary": ("nice.org.uk", "https://www.nice.org.uk/guidance/cg150"),
 "com.roidnet.pelvicfloortrainer": ("nice.org.uk", "https://www.nice.org.uk"),
}
GOV_LOCALIZE_ONLY = ["com.roidnet.nclexrn", "com.roidnet.pmpprep", "com.roidnet.satprep",
                     "com.roidnet.securityplusprep", "com.roidnet.awscloudpractitioner",
                     "com.roidnet.asvabprep", "com.roidnet.ielts", "com.roidnet.citizenshiptest",
                     "com.roidnet.ehliyetsinav"]

PINK_EN = f"""Give your phone a fresh pink look with beautiful HD wallpapers for your home screen and lock screen.

Browse soft pink, light pink, hot pink and plain pink backgrounds, plus cute bows, flowers, roses and pink-and-green designs. Preview any wallpaper on your screen, then set it in a few taps.

What is free
You can browse and use many pink wallpapers for free, with ads.

Premium subscription
Premium unlocks the full collection of exclusive images and removes ads. Choose monthly for $1.99 or yearly for $14.99 (US prices; your store shows the price in your country). The subscription renews automatically until you cancel it in your store account. You can cancel at any time, and you keep Premium until the end of the paid period.

Support: info@roidnet.com
Privacy Policy: {PRIV}
Terms of Use: {TERMS}"""
PINK_AR = f"""امنح هاتفك مظهرًا ورديًا جميلًا مع خلفيات عالية الجودة لشاشتك الرئيسية وشاشة القفل.

تصفح خلفيات وردية فاتحة وداكنة وبسيطة، وصورًا لطيفة للفيونكات والزهور والورود وتصاميم وردية وخضراء. عاين أي خلفية على شاشتك ثم عيّنها بخطوات بسيطة.

ما هو مجاني
يمكنك تصفح واستخدام كثير من الخلفيات الوردية مجانًا، مع إعلانات.

الاشتراك المميز
الاشتراك المميز يفتح المجموعة الكاملة من الصور الحصرية ويزيل الإعلانات. اختر الشهري بسعر 1.99 دولار أو السنوي بسعر 14.99 دولار (أسعار أمريكا، ويظهر لك المتجر السعر في بلدك). يتجدد الاشتراك تلقائيًا حتى تلغيه من حسابك في المتجر. يمكنك الإلغاء في أي وقت، ويبقى الاشتراك فعالًا حتى نهاية الفترة المدفوعة.

للدعم: info@roidnet.com
سياسة الخصوصية: {PRIV}
شروط الاستخدام: {TERMS}"""
TRAVEL_PRICE_EN = ("Packing List Plus plans (US prices; your store shows the price in your country): "
                   "weekly $2.99, monthly $3.99, yearly $19.99, yearly offer $14.99, "
                   "lifetime $39.99, lifetime offer $29.99. Every Plus plan opens all eight templates "
                   "and removes ads. Subscriptions renew automatically until you cancel in your store "
                   "account. Lifetime is one payment with no renewal.")
TRAVEL_PRICE_AR = ("خطط بلس (أسعار أمريكا، ويظهر لك المتجر السعر في بلدك): أسبوعي 2.99 دولار، "
                   "شهري 3.99 دولار، سنوي 19.99 دولار، سنوي مخفض 14.99 دولار، مدى الحياة 39.99 دولار، "
                   "مدى الحياة مخفض 29.99 دولار. كل خطط بلس تفتح القوالب الثمانية كلها وتزيل الإعلانات. "
                   "الاشتراكات تتجدد تلقائيًا حتى تلغيها من حسابك في المتجر. خطة مدى الحياة دفعة واحدة بلا تجديد.")

def listings(pkg):
    for attempt in range(6):
        st, edit = http("POST", f"{PB}/{pkg}/edits", ptok, {})
        if st == 200:
            break
        print("EDIT_RETRY", pkg, st, attempt, flush=True); time.sleep(10)
    assert st == 200, (pkg, edit)
    eid = edit["id"]
    st, det = http("GET", f"{PB}/{pkg}/edits/{eid}/details", ptok)
    st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
    return eid, det, lst.get("listings") or []

def apply_pkg(pkg, transform):
    eid, det, items = listings(pkg)
    print("PKG", pkg, "email", det.get("contactEmail"), "locales", [x["language"] for x in items], flush=True)
    assert det.get("contactEmail") == "info@roidnet.com", (pkg, det.get("contactEmail"))
    changed = []
    for it in items:
        full = it.get("fullDescription") or ""
        new = transform(it["language"], full)
        if new != full:
            assert len(new) <= 4000, (pkg, it["language"], len(new))
            body = {"language": it["language"], "title": it.get("title"),
                    "shortDescription": it.get("shortDescription"), "fullDescription": new}
            st, d = http("PUT", f"{PB}/{pkg}/edits/{eid}/listings/{it['language']}", ptok, body)
            print(" PUT", it["language"], st, len(full), "->", len(new), flush=True)
            assert st == 200, d
            changed.append(it["language"])
    print("CHANGED", pkg, changed, flush=True)
    if not changed:
        http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok); print("NOCHANGE", pkg, flush=True)
        return items
    for attempt in range(6):
        st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:validate", ptok, {})
        print("VALIDATE", pkg, st, attempt, flush=True)
        if st == 200:
            break
        time.sleep(10)
    assert st == 200, d
    for attempt in range(6):
        st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false", ptok, {})
        print("COMMIT_SEND", pkg, st, attempt, flush=True)
        if st == 200:
            break
        time.sleep(15)
    assert st == 200, d
    eid2, det2, items2 = listings(pkg)
    for it in items2:
        full = it.get("fullDescription") or ""
        print("READBACK", pkg, it["language"], "len", len(full),
              "priv", PRIV in full, "terms", TERMS in full, flush=True)
    http("DELETE", f"{PB}/{pkg}/edits/{eid2}", ptok)
    return items2

def gov_transform(domain, source_text):
    def f(lang, full):
        label, disclaimer = lines_for(lang)
        all_labels = {v[0].strip() for v in LINES.values()} | {"Official sources:"}
        new = "\n".join(l for l in full.split("\n") if l.strip() not in all_labels)
        if lang[:2] != "en":
            new = new.replace(EN_DISCLAIMER, disclaimer).replace("Official source:", label.strip())
            new = new.replace("Official sources:", label.strip())
        add = []
        if domain and domain not in new.lower():
            add.append(label + source_text)
        if not DIS_RE.search(new):
            add.append(disclaimer)
        if add:
            parts = new.split("\n\n", 1)
            block = "\n".join(add)
            new = parts[0] + "\n\n" + block + ("\n\n" + parts[1] if len(parts) > 1 else "")
        return new
    return f

for pkg, (domain, source_text) in GOV_FIX.items():
    items = apply_pkg(pkg, gov_transform(domain, source_text))
    for it in items:
        full = it.get("fullDescription") or ""
        assert domain in full.lower(), (pkg, it["language"], "source missing")
        assert DIS_RE.search(full), (pkg, it["language"], "disclaimer missing")
    print("GOV_OK", pkg, flush=True)

for pkg in GOV_LOCALIZE_ONLY:
    items = apply_pkg(pkg, gov_transform(None, ""))
    print("LOCALIZE_CHECKED", pkg, flush=True)

def pink_transform(lang, full):
    return PINK_AR if lang.startswith("ar") else PINK_EN
items = apply_pkg("com.roidnet.pinkwallpaper", pink_transform)
for it in items:
    full = it.get("fullDescription") or ""
    assert "1.99" in full and "14.99" in full, it["language"]
    if it["language"].startswith("ar"):
        assert "اشتراك" in full
    else:
        assert "subscription" in full.lower()
print("PINK_OK", flush=True)

def travel_transform(lang, full):
    if "2.99" in full and "39.99" in full:
        return full
    para = TRAVEL_PRICE_AR if lang.startswith("ar") else TRAVEL_PRICE_EN
    for marker in ("Support:", "للدعم", "الدعم:", "Privacy Policy", "سياسة الخصوصية"):
        if marker in full:
            head, sep, tail = full.partition(marker)
            return head.rstrip() + "\n\n" + para + "\n\n" + sep + tail
    return full.rstrip() + "\n\n" + para
items = apply_pkg("com.roidnet.travel.packinglist", travel_transform)
for it in items:
    full = it.get("fullDescription") or ""
    assert "2.99" in full and "39.99" in full and "14.99" in full, it["language"]
print("TRAVEL_DESC_OK", flush=True)

# Delete the DRAFT legacy product if Play allows; never touch ACTIVE ones.
pkg = "com.roidnet.travel.packinglist"
st, d = http("GET", f"{PB}/{pkg}/oneTimeProducts/packing_pack_lifetime", ptok)
print("LEGACY_GET", st, flush=True)
if st == 200:
    states = [po.get("state") for po in d.get("purchaseOptions") or []]
    print("LEGACY_STATES", states, flush=True)
    if states and all(s == "DRAFT" for s in states):
        st2, d2 = http("DELETE", f"{PB}/{pkg}/oneTimeProducts/packing_pack_lifetime", ptok)
        print("LEGACY_DELETE", st2, json.dumps(d2)[:300], flush=True)
        st3, d3 = http("GET", f"{PB}/{pkg}/oneTimeProducts/packing_pack_lifetime", ptok)
        print("LEGACY_AFTER", st3, flush=True)
print("FIX_DONE_OK")
