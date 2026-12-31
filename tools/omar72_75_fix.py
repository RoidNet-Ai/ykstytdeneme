#!/usr/bin/env python3
"""omar2-audit #72-#75 fixes (guarded). Dialect fixes in home.cleaning
Arabic, pelvic support line + free-trial claim check, kpssales localized
gov lines, ehliyetsinav remove_ads explanation + support line."""
import json, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok = R.play_token(); assert ptok
PRIV = "https://roidnet.com/links/app-privacy.html"
TERMS = "https://roidnet.com/links/app-terms.html"
EN_DISCLAIMER = "This app does not represent a government entity and is not affiliated with any government agency or exam authority."
LINES = {
 "ar": ("المصدر الرسمي: ", "هذا التطبيق مستقل، وهو غير تابع لأي جهة حكومية أو جهة امتحان، ولا يمثلها.", "للدعم: info@roidnet.com"),
 "tr": ("Resmi kaynak: ", "Bu uygulama bağımsızdır. Hiçbir resmi kurum veya sınav kuruluşuyla bağlantılı değildir ve onları temsil etmez.", "Destek: info@roidnet.com"),
 "en": ("Official source: ", EN_DISCLAIMER, "Support: info@roidnet.com"),
}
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
    print("PKG", pkg, det.get("contactEmail"), [x["language"] for x in items], flush=True)
    assert det.get("contactEmail") == "info@roidnet.com", pkg
    changed = []
    for it in items:
        full = it.get("fullDescription") or ""
        new = transform(it["language"], full)
        if new != full:
            assert len(new) <= 4000, (pkg, it["language"], len(new))
            st, d = http("PUT", f"{PB}/{pkg}/edits/{eid}/listings/{it['language']}", ptok,
                         {"language": it["language"], "title": it.get("title"),
                          "shortDescription": it.get("shortDescription"), "fullDescription": new})
            print(" PUT", it["language"], st, len(full), "->", len(new), flush=True)
            assert st == 200, d
            changed.append(it["language"])
    print("CHANGED", pkg, changed, flush=True)
    if not changed:
        http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok); return items
    for attempt in range(6):
        st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:validate", ptok, {})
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
        print("READBACK", pkg, it["language"], len(it.get("fullDescription") or ""), flush=True)
    http("DELETE", f"{PB}/{pkg}/edits/{eid2}", ptok)
    return items2
def add_before_links(full, line):
    if line.split(":")[0] in full and "info@roidnet.com" in full:
        return full
    for marker in ("Privacy Policy", "سياسة الخصوصية", "Gizlilik"):
        if marker in full:
            head, sep, tail = full.partition(marker)
            return head.rstrip() + "\n\n" + line + "\n\n" + sep + tail
    return full.rstrip() + "\n\n" + line

# #72 dialect
REPL = [("وضيوفك ما يفاجئونك", "ولن يفاجئك الضيوف"),
        ("ضيوف جايين", "الضيوف قادمون"),
        ("واعرف دور مين اليوم", "واعرف على من يقع الدور اليوم"),
        ("دور مين", "دور من"),
        ("عائلة بلا باك إند", "عائلة دون خادم"),
        ("بلا باك إند", "دون خادم"),
        ("مهمة مهمة حتى", "مهمة بعد مهمة حتى")]
def cleaning(lang, full):
    if not lang.startswith("ar"):
        return full
    new = full
    for old, rep in REPL:
        new = new.replace(old, rep)
    return new
items = apply_pkg("com.roidnet.home.cleaning.rotation", cleaning)
for it in items:
    if it["language"].startswith("ar"):
        f = it.get("fullDescription") or ""
        assert "ما يفاجئونك" not in f and "جايين" not in f and "باك إند" not in f and "مهمة مهمة" not in f
print("CLEANING_OK", flush=True)

# #73 pelvic: trial check then support line / claim removal
pkg = "com.roidnet.pelvicfloortrainer"
st, sub = http("GET", f"{PB}/{pkg}/subscriptions/pro_yearly", ptok)
print("PELVIC_SUB_GET", st, flush=True)
blob = json.dumps(sub).lower()
has_trial = ("free" in blob and "trial" in blob) or "introductory" in blob
print("PELVIC_TRIAL_IN_API", has_trial, blob[:600], flush=True)
def pelvic(lang, full):
    new = full
    if not has_trial:
        new = new.replace(" with 7 free days", "").replace(" مع 7 أيام مجانية", "")
        new = new.replace("7 free days", "").replace("7 أيام مجانية", "")
    label, disclaimer, support = LINES.get(lang[:2], LINES["en"])
    if "info@roidnet.com" not in new:
        new = add_before_links(new, support)
    return new
items = apply_pkg(pkg, pelvic)
for it in items:
    f = it.get("fullDescription") or ""
    assert "info@roidnet.com" in f and "nice.org.uk" in f.lower(), it["language"]
    if not has_trial:
        assert "7 free days" not in f and "7 أيام مجانية" not in f, it["language"]
print("PELVIC_OK trial_api", has_trial, flush=True)

# #74 kpssales localize
def kpss(lang, full):
    label, disclaimer, support = LINES.get(lang[:2], LINES["en"])
    new = full
    if lang[:2] != "en":
        new = new.replace(EN_DISCLAIMER, disclaimer).replace("Official source:", label.strip())
    if lang.startswith("ar") and "لا يمثلها" not in new and "لا يمثل" not in new:
        new = add_before_links(new, disclaimer)
    return new
items = apply_pkg("com.roidnet.kpssales", kpss)
for it in items:
    f = it.get("fullDescription") or ""
    assert "osym.gov.tr" in f.lower(), it["language"]
    if not it["language"].startswith("en"):
        assert "Official source:" not in f, it["language"]
print("KPSS_OK", flush=True)

# #75 ehliyetsinav remove_ads explanation + support
REMOVE_ADS = {
 "en": "Remove ads only: $4.99 one payment removes ads only and does not open the full question bank. Pro opens the full question bank.",
 "ar": "إزالة الإعلانات وحدها: 4.99 دولار دفعة واحدة تزيل الإعلانات فقط ولا تفتح بنك الأسئلة كاملًا. برو يفتح بنك الأسئلة كاملًا.",
 "tr": "Yalnızca reklamları kaldırma: 4.99 dolar tek ödeme yalnızca reklamları kaldırır, soru bankasının tamamını açmaz. Pro, soru bankasının tamamını açar.",
}
def ehliyet(lang, full):
    new = full
    line = REMOVE_ADS.get(lang[:2], REMOVE_ADS["en"])
    if "4.99" not in new:
        new = add_before_links(new, line)
    label, disclaimer, support = LINES.get(lang[:2], LINES["en"])
    if "info@roidnet.com" not in new:
        new = add_before_links(new, support)
    return new
items = apply_pkg("com.roidnet.ehliyetsinav", ehliyet)
for it in items:
    f = it.get("fullDescription") or ""
    assert "4.99" in f and "info@roidnet.com" in f and "meb.gov.tr" in f.lower(), it["language"]
print("EHLIYET_OK", flush=True)
print("FIX72_75_DONE_OK")
