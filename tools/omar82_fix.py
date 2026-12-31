#!/usr/bin/env python3
"""omar2-audit #82 fix: mental.math.battle Arabic keyword stuffing.
Rewrite ar full+short description concise simple Fusha, same true claims.
Explicit send + independent read-back. Exact package only."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok = R.play_token(); assert ptok
PKG = "com.roidnet.mental.math.battle"

AR_SHORT = "لعبة حساب سريعة: جمع وطرح وضرب وقسمة وجدول الضرب من 1 إلى 12"
AR_FULL = """حرب الرياضيات لعبة حساب ذهني سريعة. دافع عن الكواكب من المذنبات بحل المسائل قبل وصولها، ودرّب سرعتك في الجمع والطرح والضرب والقسمة.

ما الذي ستجده في اللعبة؟
✅ أكثر من 300 مرحلة في عوالم فضائية
✅ مجرات للجمع والطرح والضرب والقسمة والعمليات المشتركة
✅ قسم خاص لجدول الضرب من 1 إلى 12 عبر 8 مراحل لكل رقم
✅ 3 مستويات سرعة: هادئ ومتوازن وسريع
✅ طريقتان للإدخال: لوحة أرقام أو اختيار من متعدد
✅ 21 بطلًا فضائيًا يمكنك فتحهم
✅ نمط بقاء لانهائي لاختبار صمودك
✅ تعمل دون اتصال بالإنترنت

تناسب اللعبة الطلاب ومن يحب ألعاب الأرقام، وتبدأ بمسائل سهلة ثم تزداد صعوبة خطوة بخطوة.

للدعم: info@roidnet.com

سياسة الخصوصية: https://roidnet.com/links/app-privacy.html
الشروط والأحكام: https://roidnet.com/links/app-terms.html"""

assert len(AR_SHORT) <= 80, len(AR_SHORT)
assert len(AR_FULL) <= 4000
assert AR_FULL.count("رياضيات") <= 3, AR_FULL.count("رياضيات")
assert AR_FULL.count("جدول الضرب") <= 3, AR_FULL.count("جدول الضرب")
print("NEW_AR len", len(AR_FULL), "riyadiyat", AR_FULL.count("رياضيات"),
      "jadwal", AR_FULL.count("جدول الضرب"), "short_len", len(AR_SHORT), flush=True)

def open_edit():
    for attempt in range(6):
        st, edit = http("POST", f"{PB}/{PKG}/edits", ptok, {})
        if st == 200:
            return edit["id"]
        print("EDIT_RETRY", st, attempt, flush=True); time.sleep(10)
    raise AssertionError(edit)

eid = open_edit()
st, det = http("GET", f"{PB}/{PKG}/edits/{eid}/details", ptok)
print("DETAILS", st, det.get("contactEmail"), flush=True)
assert det.get("contactEmail") == "info@roidnet.com", det
st, lst = http("GET", f"{PB}/{PKG}/edits/{eid}/listings", ptok)
items = lst.get("listings") or []
ar = [x for x in items if x["language"] == "ar"]
assert len(ar) == 1, [x["language"] for x in items]
ar = ar[0]
print("OLD_AR len", len(ar.get("fullDescription") or ""),
      "riyadiyat", (ar.get("fullDescription") or "").count("رياضيات"),
      "jadwal", (ar.get("fullDescription") or "").count("جدول الضرب"), flush=True)
st, d = http("PUT", f"{PB}/{PKG}/edits/{eid}/listings/ar", ptok,
             {"language": "ar", "title": ar.get("title"),
              "shortDescription": AR_SHORT, "fullDescription": AR_FULL})
print("PUT ar", st, flush=True)
assert st == 200, d
for attempt in range(6):
    st, d = http("POST", f"{PB}/{PKG}/edits/{eid}:validate", ptok, {})
    if st == 200:
        break
    time.sleep(10)
print("VALIDATE", st, flush=True)
assert st == 200, d
for attempt in range(6):
    st, d = http("POST", f"{PB}/{PKG}/edits/{eid}:commit?changesNotSentForReview=false", ptok, {})
    print("COMMIT_SEND", st, attempt, flush=True)
    if st == 200:
        break
    time.sleep(15)
assert st == 200, d

eid2 = open_edit()
st, lst2 = http("GET", f"{PB}/{PKG}/edits/{eid2}/listings", ptok)
ar2 = [x for x in (lst2.get("listings") or []) if x["language"] == "ar"][0]
full2 = ar2.get("fullDescription") or ""
print("READBACK ar len", len(full2), "riyadiyat", full2.count("رياضيات"),
      "jadwal", full2.count("جدول الضرب"), "short", ar2.get("shortDescription"), flush=True)
assert full2 == AR_FULL and ar2.get("shortDescription") == AR_SHORT
http("DELETE", f"{PB}/{PKG}/edits/{eid2}", ptok)
print("FIX_OK", flush=True)
