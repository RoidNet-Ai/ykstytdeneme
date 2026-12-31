#!/usr/bin/env python3
"""omar2-audit #69 remainder + #76 + #77 fixes (guarded, exact packages).
mileagetracker de/tr disclaimer; collage.arabic + smallbusinessdeductions
subscription/renewal/price paragraphs EN+AR; smallbusiness Arabic wording.
Explicit send per app + independent read-back assertions."""
import json, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok = R.play_token(); assert ptok

DE_DIS = "Diese App ist unabhängig. Sie ist mit keiner Behörde oder Prüfungsstelle verbunden und vertritt keine."
TR_DIS = "Bu uygulama bağımsızdır. Hiçbir resmi kurum veya sınav kuruluşuyla bağlantılı değildir ve onları temsil etmez."

COLLAGE_EN = ("Pro subscription and lifetime\n"
 "Pro opens all 42 templates and all 8 Arabic fonts and removes ads. "
 "US prices (your store shows the price in your country): weekly $1.99, monthly $3.99, "
 "yearly $19.99, yearly offer $14.99, lifetime $39.99, lifetime offer $29.99. "
 "Subscriptions renew automatically until you cancel in Google Play. You can cancel at any time, "
 "and you keep Pro until the end of the paid period. Lifetime is one payment with no renewal.")
COLLAGE_AR = ("اشتراك Pro ومدى الحياة\n"
 "يفتح Pro القوالب الـ42 كلها والخطوط العربية الـ8 كلها ويزيل الإعلانات. "
 "أسعار أمريكا (ويظهر لك المتجر السعر في بلدك): أسبوعي 1.99 دولار، شهري 3.99 دولار، "
 "سنوي 19.99 دولار، سنوي مخفض 14.99 دولار، مدى الحياة 39.99 دولار، مدى الحياة مخفض 29.99 دولار. "
 "الاشتراكات تتجدد تلقائيًا حتى تلغيها من Google Play. يمكنك الإلغاء في أي وقت، "
 "ويبقى Pro فعالًا حتى نهاية الفترة المدفوعة. خطة مدى الحياة دفعة واحدة بلا تجديد.")
SMALL_EN = ("Pro subscription and lifetime\n"
 "US prices (your store shows the price in your country): yearly subscription $29.99, "
 "yearly offer $19.99, lifetime $59.99, lifetime offer $39.99. "
 "The yearly subscription renews automatically until you cancel in Google Play. You can cancel "
 "at any time, and you keep Pro until the end of the paid period. Lifetime is one payment with no renewal.")
SMALL_AR = ("اشتراك Pro ومدى الحياة\n"
 "أسعار أمريكا (ويظهر لك المتجر السعر في بلدك): اشتراك سنوي 29.99 دولار، "
 "سنوي مخفض 19.99 دولار، مدى الحياة 59.99 دولار، مدى الحياة مخفض 39.99 دولار. "
 "الاشتراك السنوي يتجدد تلقائيًا حتى تلغيه من Google Play. يمكنك الإلغاء في أي وقت، "
 "ويبقى Pro فعالًا حتى نهاية الفترة المدفوعة. خطة مدى الحياة دفعة واحدة بلا تجديد.")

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
    st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:validate", ptok, {})
    print("VALIDATE", pkg, st, flush=True); assert st == 200, d
    st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false", ptok, {})
    print("COMMIT_SEND", pkg, st, flush=True); assert st == 200, d
    eid2, det2, items2 = listings(pkg)
    for it in items2:
        print("READBACK", pkg, it["language"], "len", len(it.get("fullDescription") or ""), flush=True)
    http("DELETE", f"{PB}/{pkg}/edits/{eid2}", ptok)
    return items2

def insert_para(full, para):
    if para.split("\n")[0] in full:
        return full
    for marker in ("Support:", "للدعم", "الدعم:", "Privacy Policy", "سياسة الخصوصية"):
        if marker in full:
            head, sep, tail = full.partition(marker)
            return head.rstrip() + "\n\n" + para + "\n\n" + sep + tail
    return full.rstrip() + "\n\n" + para

def mileage_transform(lang, full):
    if lang.startswith("de") and "keiner Behörde" not in full:
        return insert_para(full, DE_DIS)
    if lang.startswith("tr") and "bağlantılı değildir" not in full:
        return insert_para(full, TR_DIS)
    return full

items = apply_pkg("com.roidnet.mileagetracker", mileage_transform)
for it in items:
    full = it.get("fullDescription") or ""
    print("MILEAGE_CHECK", it["language"], "irs", "irs.gov" in full.lower(), flush=True)
    assert "irs.gov" in full.lower(), it["language"]
    if it["language"].startswith("de"):
        assert "keiner Behörde" in full
    if it["language"].startswith("tr"):
        assert "bağlantılı değildir" in full
print("MILEAGE_OK", flush=True)

def collage_transform(lang, full):
    if lang.startswith("ar"):
        return insert_para(full.replace("برو", "Pro"), COLLAGE_AR)
    return insert_para(full, COLLAGE_EN)

items = apply_pkg("com.roidnet.collage.arabic", collage_transform)
for it in items:
    full = it.get("fullDescription") or ""
    for price in ("1.99", "3.99", "19.99", "14.99", "39.99", "29.99"):
        assert price in full, (it["language"], price)
    if it["language"].startswith("ar"):
        assert "اشتراك" in full and "تتجدد تلقائيًا" in full and "برو" not in full
    else:
        assert "subscription" in full.lower() and "renew automatically" in full.lower()
print("COLLAGE_OK", flush=True)

def small_transform(lang, full):
    if lang.startswith("ar"):
        full = full.replace("مبلغ الجنّب الربع سنوي", "المبلغ الذي تجنّبه كل ربع")
        full = full.replace("من 94,800 إيراداً", "من 94,800 من الإيرادات")
        return insert_para(full, SMALL_AR)
    return insert_para(full, SMALL_EN)

items = apply_pkg("com.roidnet.smallbusinessdeductions", small_transform)
for it in items:
    full = it.get("fullDescription") or ""
    for price in ("29.99", "19.99", "59.99", "39.99"):
        assert price in full, (it["language"], price)
    assert "irs.gov" in full.lower(), it["language"]
    if it["language"].startswith("ar"):
        assert "يتجدد تلقائيًا" in full and "الجنّب" not in full
    else:
        assert "renews automatically" in full.lower()
print("SMALL_OK", flush=True)
print("FIX_DONE_OK")
