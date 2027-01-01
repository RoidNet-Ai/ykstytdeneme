#!/usr/bin/env python3
"""omar2-audit #85/#86 guarded listing fixes. Exact packages only.
85 dua.hajjumrah: remove 'Nusuk platform' claim, add official-source +
non-affiliation lines (Nusuk/Ministry), fix hamza/typos, madhhab note.
Feature claims (live stream etc.) NOT touched: unverified in live 1.4.3.
86 hemma.challenge: spelling fixes only. Local-vs-global counter
contradiction NOT touched: needs owner answer. Explicit send + read-back."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok = R.play_token(); assert ptok

DUA_DIS = """

تنبيه مهم: تصاريح الحج والعمرة والمواعيد الرسمية تصدر من منصة نسك الرسمية التابعة لوزارة الحج والعمرة في السعودية: https://www.nusuk.sa وموقع الوزارة: https://www.haj.gov.sa . هذا التطبيق غير تابع لمنصة نسك ولا لوزارة الحج والعمرة ولا لأي جهة رسمية، وهو دليل مساعد فقط. تحقق دائمًا من المصادر الرسمية قبل السفر.
ملاحظة فقهية: يعرض هذا الدليل الممارسة الشائعة عند أهل السنة، وقد تختلف بعض التفاصيل بين المذاهب، فراجع أهل العلم عند الحاجة.
سياسة الخصوصية: https://roidnet.com/links/app-privacy.html
الشروط والأحكام: https://roidnet.com/links/app-terms.html"""

def open_edit(pkg):
    for a in range(6):
        st, e = http("POST", f"{PB}/{pkg}/edits", ptok, {})
        if st == 200: return e["id"]
        print("EDIT_RETRY", pkg, st, a, flush=True); time.sleep(10)
    raise AssertionError((pkg, e))

def process(pkg, transform):
    eid = open_edit(pkg)
    st, det = http("GET", f"{PB}/{pkg}/edits/{eid}/details", ptok)
    print("DETAILS", pkg, st, det.get("contactEmail"), det.get("contactPhone"), flush=True)
    assert det.get("contactEmail") == "info@roidnet.com", det
    st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
    items = {x["language"]: x for x in (lst.get("listings") or [])}
    print("LANGS", pkg, sorted(items), flush=True)
    changed = False
    for lang, title, short, full in transform(items):
        assert len(full) <= 4000, (lang, len(full))
        st, d = http("PUT", f"{PB}/{pkg}/edits/{eid}/listings/{lang}", ptok,
                     {"language": lang, "title": title,
                      "shortDescription": short, "fullDescription": full})
        print("PUT", pkg, lang, st, len(full), flush=True)
        assert st == 200, (lang, d); changed = True
    if not changed:
        http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)
        print("NOCHANGE", pkg, flush=True); return items
    st, tr = http("GET", f"{PB}/{pkg}/edits/{eid}/tracks", ptok)
    draft = any(t.get("track") == "production" and r.get("status") == "draft"
                for t in (tr.get("tracks") or []) for r in t.get("releases", []))
    st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:validate", ptok, {})
    print("VALIDATE", pkg, st, "draft", draft, flush=True); assert st == 200, d
    st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview={'true' if draft else 'false'}", ptok, {})
    if st == 400 and "must not be set" in str(d):
        st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:commit", ptok, {}); draft = False
    print("COMMIT", pkg, st, "not_sent", draft, flush=True); assert st == 200, d
    eid2 = open_edit(pkg)
    st, lst2 = http("GET", f"{PB}/{pkg}/edits/{eid2}/listings", ptok)
    langs = {x["language"]: x for x in (lst2.get("listings") or [])}
    http("DELETE", f"{PB}/{pkg}/edits/{eid2}", ptok)
    print("READBACK", pkg, sorted(langs), flush=True)
    return langs

def dua_transform(items):
    ar = items.get("ar"); assert ar, sorted(items)
    full = ar.get("fullDescription") or ""
    for probe in ("منصة نسك", "الماركة", "اشهر معلومات", "اركان", "الاحرام", "ادعيه"):
        print("PROBE85", probe, full.count(probe), flush=True)
    reps = [
        ("هذا التطبيق هو منصة الحج و منصة نسك في جيبك.",
         "هذا التطبيق دليل مساعد للحج والعمرة في جيبك."),
        ("هو منصة الحج و منصة نسك", "هو دليل مساعد للحج والعمرة"),
        ("منصة الحج و منصة نسك في جيبك", "دليل الحج والعمرة في جيبك"),
        ("رحلتك الماركة", "رحلتك المباركة"),
        ("الحج اشهر معلومات", "الحج أشهر معلومات"),
        ("اركان العمرة", "أركان العمرة"),
        ("اركان الحج", "أركان الحج"),
        ("الاحرام", "الإحرام"),
        ("ادعيه العمره", "أدعية العمرة"),
        ("و مناسك", "ومنسك"),  # placeholder removed below if wrong
    ]
    reps = reps[:-1]
    for a, b in reps:
        full = full.replace(a, b)
    if "nusuk.sa" not in full:
        full = full.rstrip() + DUA_DIS
    print("AFTER85 nusuk_claim", full.count("هو منصة"), "disclaimer",
          "غير تابع لمنصة نسك" in full, "len", len(full), flush=True)
    assert "غير تابع لمنصة نسك" in full and "الماركة" not in full
    if full == (ar.get("fullDescription") or ""):
        return []
    return [("ar", ar.get("title"), ar.get("shortDescription"), full)]

def hemma_transform(items):
    ar = items.get("ar"); assert ar, sorted(items)
    full = ar.get("fullDescription") or ""
    title = ar.get("title") or ""; short = ar.get("shortDescription") or ""
    for probe in ("اسلامي", "الـ همة", "تصميم محترم", "محفوظة محلياً", "العداد العالمي"):
        print("PROBE86", probe, full.count(probe), flush=True)
    def fix(t):
        t = t.replace("اسلامية", "إسلامية").replace("اسلامي", "إسلامي")
        t = t.replace("الـ همة", "الهمة").replace("تصميم محترم", "تصميم محترف")
        return t
    new_full, new_title, new_short = fix(full), fix(title), fix(short)
    print("AFTER86 islamic_no_hamza", new_full.count("اسلامي"),
          "len", len(new_full), flush=True)
    if (new_full, new_title, new_short) == (full, title, short):
        return []
    return [("ar", new_title, new_short, new_full)]

langs = process("com.roidnet.dua.hajjumrah", dua_transform)
assert "غير تابع لمنصة نسك" in (langs["ar"].get("fullDescription") or "")
langs = process("com.roidnet.hemma.challenge", hemma_transform)
assert "اسلامي" not in (langs["ar"].get("fullDescription") or "")
print("FIX_OK", flush=True)
