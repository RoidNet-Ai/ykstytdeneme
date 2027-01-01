#!/usr/bin/env python3
"""omar2-audit #109/#110 fix, guarded on live audit run 53174824410.
#109 math: title case, clean de-stuffed descriptions, remove unlimited
promise, add subscription disclosure (1.99/mo, 11.99/yr, auto-renew, cancel).
#110 wallpapers: add disclosure (free with ads; premium = exclusive images
+ no ads per product benefits; 1.99/mo, 14.99/yr, auto-renew, cancel).
Explicit send + read-back."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok = R.play_token(); assert ptok

def open_edit(pkg):
    for a in range(6):
        st, edit = http("POST", f"{PB}/{pkg}/edits", ptok, {})
        if st == 200: return edit["id"]
        time.sleep(10)
    raise AssertionError(edit)

def commit_send(pkg, eid):
    st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:validate", ptok, {})
    print("VALIDATE", pkg, st, flush=True); assert st == 200, d
    for a in range(6):
        st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false", ptok, {})
        print("COMMIT_SEND", pkg, st, a, flush=True)
        if st == 200: return
        time.sleep(15)
    raise AssertionError(d)

# verify math base-plan periods/prices live (yearly period check)
pkg = "com.roidnet.ai.math.solver.tutor.camera.exercise"
st, d = http("GET", f"{PB}/{pkg}/subscriptions", ptok); assert st == 200
for s in d.get("subscriptions", []):
    for bp in s.get("basePlans", []):
        us = [c for c in bp.get("regionalConfigs", []) if c.get("regionCode") == "US"]
        print("SUBS", s["productId"], bp["basePlanId"], bp.get("state"),
              (bp.get("autoRenewingBasePlanType") or {}).get("billingPeriodDuration"), us, flush=True)

MATH_EN = """🧮 AI Math Solver - Math Tutor

Snap a photo of a math problem and get a clear step-by-step solution in seconds. You can also type the problem or draw it by hand.

What you can do:
✅ Solve problems by camera, typing, or handwriting
✅ See every step explained in simple words, not just the answer
✅ Get hints that help you think before the full solution
✅ Save hard problems in your review library
✅ Track your progress with daily streaks and points
✅ Practice multiplication tables with interactive exercises

From early grades to algebra, geometry, and calculus, the app explains each step so you understand the method and can solve similar problems on your own.

Subscription:
Some features need a Premium subscription. Monthly is 1.99 USD and yearly is 11.99 USD. Prices may differ by country. The subscription renews automatically unless you cancel it before the renewal date. You can cancel anytime from your Google Play subscriptions page.

For support and inquiries: info@roidnet.com

Privacy Policy: https://roidnet.com/links/app-privacy.html
Terms of Use: https://roidnet.com/links/app-terms.html
"""

MATH_AR = """🧮 حل تمارين الرياضيات بالتصوير

صوّر المسألة واحصل على حل واضح خطوة بخطوة في ثوانٍ. ويمكنك أيضًا كتابة المسألة أو رسمها بيدك.

ماذا تستطيع أن تفعل؟
✅ حل المسائل بالكاميرا أو الكتابة أو الرسم اليدوي
✅ شرح كل خطوة بكلمات بسيطة، لا الجواب فقط
✅ تلميحات تساعدك على التفكير قبل الحل الكامل
✅ حفظ المسائل الصعبة في مكتبة التمارين للمراجعة
✅ متابعة تقدمك بالسلسلة اليومية والنقاط
✅ تدريب تفاعلي على جدول الضرب

من الصفوف الأولى إلى الجبر والهندسة والتفاضل والتكامل، يشرح التطبيق كل خطوة حتى تفهم الطريقة وتحل مسائل مشابهة بنفسك.

الاشتراك:
بعض الميزات تحتاج إلى اشتراك مميز. الاشتراك الشهري 1.99 دولار والسنوي 11.99 دولار، وقد تختلف الأسعار حسب البلد. يتجدد الاشتراك تلقائيًا ما لم تلغِه قبل موعد التجديد، ويمكنك إلغاؤه في أي وقت من صفحة الاشتراكات في Google Play.

للدعم والاستفسارات: info@roidnet.com

سياسة الخصوصية: https://roidnet.com/links/app-privacy.html
الشروط والأحكام: https://roidnet.com/links/app-terms.html
"""

WALL_EN_ADD = """
━━━━━━━━━━━━━━━━━━━━━━
💎 Free and Premium
━━━━━━━━━━━━━━━━━━━━━━

The free version shows ads, and some exclusive wallpapers are locked. The Premium subscription removes ads and unlocks all exclusive images. Monthly is 1.99 USD and yearly is 14.99 USD. Prices may differ by country. The subscription renews automatically unless you cancel it before the renewal date. You can cancel anytime from your Google Play subscriptions page.
"""

WALL_AR_ADD = """
━━━━━━━━━━━━━━━━━━━━━━
💎 المجاني والمميز
━━━━━━━━━━━━━━━━━━━━━━

النسخة المجانية تعرض إعلانات، وبعض الخلفيات الحصرية مقفلة. الاشتراك المميز يزيل الإعلانات ويفتح كل الصور الحصرية. الاشتراك الشهري 1.99 دولار والسنوي 14.99 دولار، وقد تختلف الأسعار حسب البلد. يتجدد الاشتراك تلقائيًا ما لم تلغِه قبل موعد التجديد، ويمكنك إلغاؤه في أي وقت من صفحة الاشتراكات في Google Play.
"""

def apply(pkg, transform):
    eid = open_edit(pkg)
    st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
    new = {}
    for it in lst.get("listings") or []:
        lang = it["language"]
        title, full = transform(lang, it.get("title"), it.get("fullDescription") or "")
        assert len(title) <= 30 and len(full) <= 4000, (lang, len(title), len(full))
        new[lang] = (title, full)
        st, d = http("PUT", f"{PB}/{pkg}/edits/{eid}/listings/{lang}", ptok,
                     {"language": lang, "title": title,
                      "shortDescription": it.get("shortDescription"), "fullDescription": full})
        print("PUT listing", pkg, lang, st, repr(title), len(full), flush=True); assert st == 200, d
    commit_send(pkg, eid)
    eid = open_edit(pkg)
    st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
    for it in lst.get("listings") or []:
        assert it.get("title")==new[it["language"]][0] and (it.get("fullDescription") or "").rstrip()==new[it["language"]][1].rstrip(), it["language"]
        print("READBACK_OK", pkg, it["language"], repr(it.get("title")), flush=True)
    http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)
    return new

def math_t(lang, title, full):
    if lang == "en-US":
        assert title == "AI math solver - Math tutor", title
        assert "without limits" in full and "subscription" not in full.lower()
        return "AI Math Solver - Math Tutor", MATH_EN
    assert lang == "ar", lang
    assert "بلا حدود" in full and "اشتراك" not in full
    return title, MATH_AR

new = {"en-US": ("AI Math Solver - Math Tutor", MATH_EN), "ar": ("", MATH_AR)}
assert "without limits" not in new["en-US"][1] and "بلا حدود" not in new["ar"][1]
assert "subscription" in new["en-US"][1].lower() and "اشتراك" in new["ar"][1]

pkg2 = "com.roidnet.wallpapers.backgrounds.offline"
def wall_t(lang, title, full):
    if lang == "en-US":
        assert "subscription" not in full.lower()
        marker = "Privacy Policy:"
        assert marker in full
        return title, full.replace(marker, WALL_EN_ADD.strip() + "\n\n" + marker, 1)
    assert lang == "ar", lang
    assert "اشتراك" not in full
    marker = "Terms of Use (EULA):"
    assert marker in full
    return title, full.replace(marker, WALL_AR_ADD.strip() + "\n\n" + marker, 1)

new2 = apply(pkg2, wall_t)
assert "subscription" in new2["en-US"][1].lower() and "اشتراك" in new2["ar"][1]
print("FIX_OK", flush=True)
