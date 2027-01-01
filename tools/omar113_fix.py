#!/usr/bin/env python3
"""omar2-audit #113 fix, guarded on live audit run 53203910941.
wallpapers.letters.backgrounds: remove Arabic 'completely free for everyone'
claim, add subscription+ads disclosure AR/EN (1.99/mo, 14.99/yr, auto-renew,
cancel), fix EN title grammar, align in-body names, add Arabic listing to
yearly subscription. Explicit send + read-back."""
import sys, time, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
pkg = "com.roidnet.wallpapers.letters.backgrounds"
ptok = R.play_token(); assert ptok

def open_edit():
    for a in range(6):
        st, edit = http("POST", f"{PB}/{pkg}/edits", ptok, {})
        if st == 200: return edit["id"]
        time.sleep(10)
    raise AssertionError(edit)

EN_ADD = """💎 Free and Premium

The free version shows ads, and some exclusive wallpapers are locked. The Premium subscription removes ads and unlocks all exclusive images. Monthly is 1.99 USD and yearly is 14.99 USD. Prices may differ by country. The subscription renews automatically unless you cancel it before the renewal date. You can cancel anytime from your Google Play subscriptions page.

"""
AR_ADD = """💎 المجاني والمميز

النسخة المجانية تعرض إعلانات، وبعض الصور الحصرية مقفلة. الاشتراك المميز يزيل الإعلانات ويفتح كل الصور الحصرية. الاشتراك الشهري 1.99 دولار والسنوي 14.99 دولار، وقد تختلف الأسعار حسب البلد. يتجدد الاشتراك تلقائيًا ما لم تلغِه قبل موعد التجديد، ويمكنك إلغاؤه في أي وقت من صفحة الاشتراكات في Google Play.

"""

eid = open_edit()
st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
new = {}
for it in lst.get("listings") or []:
    lang, title, full = it["language"], it.get("title"), it.get("fullDescription") or ""
    if lang == "en-US":
        assert title == "background for letters", title
        assert "subscription" not in full.lower() and "ads" not in full.lower()
        title = "Letter Wallpapers & Alphabet"
        full = full.replace('"Letter Wallpapers & Alphabet HD"', '"Letter Wallpapers & Alphabet"')
        marker = "Privacy Policy:"
        assert marker in full
        full = full.replace(marker, EN_ADD + marker, 1)
    elif lang == "ar":
        assert "بشكل مجاني تماماً للجميع" in full and "اشتراك" not in full
        full = full.replace(" بشكل مجاني تماماً للجميع", "")
        # trim support filler to stay under 4000 with disclosure
        full = full.replace("نحن نؤمن بأن رضاكم هو سر نجاحنا. إذا كنت تبحث عن اسم معين في خلفيات اسماء ولم تجده، أو تريد إضافة تصاميم خاصة لـ الكلمات المفتاحية المفضلة لديك، لا تتردد في مراسلتنا.\n\n", "")
        full = full.replace("نحن نعمل جاهدين ليكون برنامج خلفيات حروف انجليزي و صور حروف عند حسن ظنك. شكراً لثقتكم بنا وبكم نكبر ونستمر! 🏆\n\n", "")
        full = full.replace('"صور خلفيات حروف بدون نت"', '"صور خلفيات حروف فخمة بدون نت"', 1)
        marker = "سياسة الخصوصية:"
        assert marker in full
        full = full.replace(marker, AR_ADD + marker, 1)
    else:
        raise AssertionError(lang)
    assert len(title) <= 30 and len(full) <= 4000, (lang, len(title), len(full))
    new[lang] = (title, full)
    st, d = http("PUT", f"{PB}/{pkg}/edits/{eid}/listings/{lang}", ptok,
                 {"language": lang, "title": title,
                  "shortDescription": it.get("shortDescription"), "fullDescription": full})
    print("PUT listing", lang, st, repr(title), len(full), flush=True); assert st == 200, d

st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:validate", ptok, {})
print("VALIDATE", st, flush=True); assert st == 200, d
for a in range(6):
    st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false", ptok, {})
    print("COMMIT_SEND", st, a, flush=True)
    if st == 200: break
    time.sleep(15)
else:
    raise AssertionError(d)

# yearly subscription: add Arabic listing (mirror monthly Arabic benefits)
st, d = http("GET", f"{PB}/{pkg}/subscriptions", ptok); assert st == 200
for s in d.get("subscriptions", []):
    if s["productId"].endswith(".yr"):
        langs = [l["languageCode"] for l in s.get("listings", [])]
        assert langs == ["en-US"], langs
        listings = list(s.get("listings", [])) + [{
            "languageCode": "ar", "title": "الاشتراك السنوي المميز",
            "benefits": ["تجربة مميزة بدون إعلانات", "وصول كامل للصور الحصرية"],
            "description": "تجربة مميزة بدون إعلانات + وصول كامل للصور الحصرية"}]
        rv = (s.get("regionsVersion") or {}).get("version", "2026/01")
        body = {"packageName": pkg, "productId": s["productId"], "listings": listings}
        st2, r = http("PATCH", f"{PB}/{pkg}/subscriptions/{s['productId']}?updateMask=listings&regionsVersion.version={rv}", ptok, body)
        print("PATCH_YR", st2, flush=True); assert st2 == 200, r

# independent read-back
eid = open_edit()
st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
for it in lst.get("listings") or []:
    assert (it.get("title"), it.get("fullDescription") or "") == new[it["language"]], it["language"]
    print("READBACK_OK", it["language"], repr(it.get("title")), len(it.get("fullDescription") or ""), flush=True)
http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)
assert "مجاني تماماً للجميع" not in new["ar"][1]
assert "اشتراك" in new["ar"][1] and "1.99" in new["ar"][1] and "14.99" in new["ar"][1]
assert "subscription" in new["en-US"][1].lower() and "ads" in new["en-US"][1].lower()
st, d = http("GET", f"{PB}/{pkg}/subscriptions", ptok); assert st == 200
for s in d.get("subscriptions", []):
    langs = sorted(l["languageCode"] for l in s.get("listings", []))
    print("SUB_READBACK", s["productId"], langs, flush=True)
    assert langs == ["ar", "en-US"]
print("FIX_OK", flush=True)
