#!/usr/bin/env python3
"""menopausetracker records/products/store preparation. NO submission.
Guarded to com.roidnet.menopausetracker only. Modes audit|apply.
Apply: AdMob read-verify; Play listings/details (commit
changesNotSentForReview=true ONLY, never plain auto-send), products,
Data Safety POST; Apple version/appInfo/locs/categories/age/review
notes/availability 175/AFTER_APPROVAL/free price/products; RevenueCat
projf7b3f1b8 apps/products/entitlement pro/offerings/credentials.
No images, no code, no review/production submission, no certificates.
429 = hard stop. Secrets from CI env only, never printed.
"""
import csv, io, json, os, re, sys, time
import requests

MODE = os.environ.get("MODE", "audit")
APPLY = MODE == "apply"
PKG = "com.roidnet.menopausetracker"
VERSION = "1.1.2"
RC_PROJECT = "projf7b3f1b8"
PRIVACY = "https://roidnet.com/links/app-privacy.html"
TERMS = "https://roidnet.com/links/app-terms.html"
SITE = "https://roidnet.com"
EMAIL = "info@roidnet.com"
PHONE = "+905510185488"
COPYRIGHT = "2026 RoidNet"
FAIL = []
# pid: kind, apple period, USD, EN name, AR name, play base plan, play period
PRODUCTS = {
 "pro_monthly": ("sub", "ONE_MONTH", "4.99", "Pro Monthly", "برو شهري", "monthly", "P1M"),
 "pro_yearly": ("sub", "ONE_YEAR", "29.99", "Pro Yearly", "برو سنوي", "yearly", "P1Y"),
 "pro_lifetime": ("iap", None, "59.99", "Pro Lifetime", "برو مدى الحياة", None, None),
 "pro_yearly_discount": ("sub", "ONE_YEAR", "19.99", "Pro Yearly Offer", "عرض برو السنوي", "yearly-discount", "P1Y"),
 "pro_lifetime_discount": ("iap", None, "44.99", "Pro Lifetime Offer", "عرض برو مدى الحياة", None, None),
}
PDESC = {"en-US": "Full library, detailed doctor sheet, remove all ads.",
         "ar-SA": "المكتبة كاملة وصفحة الطبيب المفصلة وإزالة كل الإعلانات."}
FOOT_EN = f"\n\nFor support and inquiries: {EMAIL}\nTerms of Use (EULA): {TERMS}\nPrivacy Policy: {PRIVACY}"
FOOT_AR = f"\n\nللدعم والاستفسارات: {EMAIL}\nشروط الاستخدام: {TERMS}\nسياسة الخصوصية: {PRIVACY}"

PLAY_EN_FULL = """🌸 Menopause Tracker - Flushes, Sleep and Mood in One Log

Menopause can feel confusing. This menopause tracker makes menopause simple: record your menopause symptoms step by step, one question per page, and read plain answers about what the guidance actually says. Perimenopause is the years of change before the last period, and menopause is twelve months after it. Over 45, the diagnosis is usually clinical, not a hormone blood test.

✅ Log hot flushes and night sweats with intensity and timing
✅ Track menopause sleep, mood, anxiety, brain fog and joint pain
✅ Read 96 menopause topics in clear colored blocks, Arabic and English
✅ Prepare 40 questions for your doctor from your own record
✅ Understand HRT, non-hormonal options, bone health and red flags

🔥 Menopause Symptoms, Explained Simply

The symptoms section covers the six problems that cause most distress, each with its first-line answer: hot flushes and night sweats, broken sleep, mood and anxiety, vaginal dryness and bladder symptoms, brain fog and joint pain. Every menopause topic is short, plain and honest about what helps and what does not.

✅ Hot flushes, night sweats and sleep that is usually a flush
✅ Mood, anxiety, energy and brain fog day by day
✅ 40 answers and myths, checklists and daily habits

💊 HRT Without the Scare Stories

The HRT section is plain and specific: oestrogen with a progestogen if you have a womb, transdermal often first choice, the absolute size of the breast cancer numbers, the yearly review, and why stopping suddenly on a scare story is a bad plan. Non-hormonal choices cover CBT, non-hormonal medicines, local oestrogen and the weak evidence behind supplements.

📋 A Record Your Doctor Can Read

Log flushes, sleep, mood, anxiety, brain fog, energy, joints and periods in about one minute. The summary is one page for the appointment, and it changes the conversation from opinion to evidence. Works offline. No account and no cloud: your entries stay on your phone, and you can edit or delete any entry.

Pro removes all ads and opens the full library and the detailed doctor sheet. Contains non-personalised ads. English and Arabic with full right-to-left layout and Latin digits.

This app records symptoms and explains published guidance. It is not a medical device, it does not diagnose and it does not prescribe. Seek urgent care for urgent signs.""" + FOOT_EN

PLAY_AR_FULL = """🌸 سجل سن اليأس - الهبات والنوم والمزاج في مكان واحد

سن اليأس قد يكون مربكاً. هذا التطبيق يجعل سن اليأس واضحاً: سجلي أعراض سن اليأس خطوة خطوة، سؤال واحد في كل صفحة، واقرئي إجابات واضحة عما تقوله الإرشادات فعلاً. مرحلة ما قبل انقطاع الطمث هي سنوات التغير قبل آخر دورة، وسن اليأس بعد اثني عشر شهراً منها. وبعد 45 يكون التشخيص غالباً سريرياً لا بتحليل هرمونات.

✅ سجلي الهبات الساخنة والتعرق الليلي بشدتها وتوقيتها
✅ تابعي النوم والمزاج والقلق وضباب الدماغ وألم المفاصل
✅ اقرئي 96 موضوعاً في بلوكات ملونة واضحة بالعربية والإنجليزية
✅ حضري 40 سؤالاً لطبيبك من سجلك نفسه
✅ افهمي العلاج الهرموني والخيارات غير الهرمونية وصحة العظام والعلامات الخطرة

🔥 أعراض سن اليأس بلغة بسيطة

قسم الأعراض يغطي المشكلات الست الأكثر إزعاجاً، ومع كل واحدة جوابها الأول: الهبات الساخنة والتعرق الليلي، والنوم المتقطع، والمزاج والقلق، وجفاف المهبل وأعراض المثانة، وضباب الدماغ وألم المفاصل. كل موضوع قصير وواضح وصريح عما يفيد وعما لا يفيد.

✅ الهبات والتعرق الليلي والنوم الذي هو غالباً هبة
✅ المزاج والقلق والطاقة وضباب الدماغ يوماً بيوم
✅ 40 إجابة وخرافة وقوائم تحقق وعادات يومية

💊 العلاج الهرموني دون قصص مخيفة

قسم العلاج الهرموني صريح ومحدد: إستروجين مع بروجستين إن كان الرحم موجوداً، والطريق الجلدي غالباً الخيار الأول، وحجم أرقام سرطان الثدي المطلق، والمراجعة السنوية، ولماذا التوقف المفاجئ بسبب خبر مخيف خطة سيئة. والخيارات غير الهرمونية تغطي العلاج المعرفي والأدوية غير الهرمونية والإستروجين الموضعي وضعف دليل المكملات.

📋 سجل يقرأه طبيبك

سجلي الهبات والنوم والمزاج والقلق وضباب الدماغ والطاقة والمفاصل والدورة في نحو دقيقة. الملخص صفحة واحدة للموعد، ويحوّل الحوار من رأي إلى دليل. يعمل دون إنترنت. لا حساب ولا سحابة: تسجيلاتك تبقى على هاتفك، ويمكنك تعديل أو حذف أي تسجيل.

برو يزيل كل الإعلانات ويفتح المكتبة كاملة وصفحة الطبيب المفصلة. يحتوي إعلانات غير مخصصة. بالعربية والإنجليزية مع دعم كامل للاتجاه من اليمين إلى اليسار وأرقام لاتينية.

يسجّل هذا التطبيق الأعراض ويشرح إرشادات منشورة. ليس جهازاً طبياً، ولا يشخّص ولا يوصف دواءً. اطلبي رعاية عاجلة عند العلامات الخطرة.""" + FOOT_AR

APPLE_EN = """Menopause & Perimenopause Log is a simple symptom record and a plain-language guide to what the guidance actually says.

Step by step, one question per page: log hot flushes, night sweats, sleep, mood, anxiety, brain fog, energy, joint pain and periods in about one minute. Edit or delete any entry at any time.

It starts with what is happening. Perimenopause is the years of change before the last period, menopause is twelve months after it, and over 45 the diagnosis is usually clinical rather than a hormone blood test.

The symptoms section covers the six problems that cause most distress, each with its first-line answer: hot flushes and night sweats, broken sleep, mood and anxiety, vaginal dryness and bladder symptoms, brain fog and joint pain.

The HRT section is plain and specific: oestrogen with a progestogen if you have a womb, transdermal often first choice, the absolute size of the breast cancer numbers, the yearly review, and why stopping suddenly on a scare story is a bad plan. The non-hormonal section covers CBT, non-hormonal medicines, local oestrogen, bone health and the weak evidence behind supplements.

A rich library in Arabic and English: 96 topics in colored blocks, 40 questions for your doctor, 40 answers and myths, checklists and daily habits. The summary is one page for the appointment, so the conversation changes from opinion to evidence.

Works offline. No account and no cloud: your entries stay on your phone. Contains non-personalised ads. Pro removes all ads and opens the full library and the detailed doctor sheet. English and Arabic with full right-to-left layout.

This app records symptoms and explains published guidance. It is not a medical device, it does not diagnose and it does not prescribe.""" + FOOT_EN

APPLE_AR = """سجل سن اليأس وانقطاع الطمث سجل بسيط للأعراض ودليل بلغة واضحة لما تقوله الإرشادات فعلاً.

خطوة خطوة، سؤال واحد في كل صفحة: سجلي الهبات الساخنة والتعرق الليلي والنوم والمزاج والقلق وضباب الدماغ والطاقة وألم المفاصل والدورة في نحو دقيقة. عدلي أو احذفي أي تسجيل في أي وقت.

يبدأ بما يحدث. مرحلة ما قبل انقطاع الطمث هي سنوات التغير قبل آخر دورة، وسن اليأس بعد اثني عشر شهراً منها، وبعد 45 يكون التشخيص غالباً سريرياً لا بتحليل هرمونات.

قسم الأعراض يغطي المشكلات الست الأكثر إزعاجاً، ومع كل واحدة جوابها الأول: الهبات الساخنة والتعرق الليلي، والنوم المتقطع، والمزاج والقلق، وجفاف المهبل وأعراض المثانة، وضباب الدماغ وألم المفاصل.

قسم العلاج الهرموني صريح ومحدد: إستروجين مع بروجستين إن كان الرحم موجوداً، والطريق الجلدي غالباً الخيار الأول، وحجم أرقام سرطان الثدي المطلق، والمراجعة السنوية، ولماذا التوقف المفاجئ بسبب خبر مخيف خطة سيئة. والقسم غير الهرموني يغطي العلاج المعرفي والأدوية غير الهرمونية والإستروجين الموضعي وصحة العظام وضعف دليل المكملات.

مكتبة غنية بالعربية والإنجليزية: 96 موضوعاً في بلوكات ملونة، و40 سؤالاً لطبيبك، و40 إجابة وخرافة، وقوائم تحقق وعادات يومية. الملخص صفحة واحدة للموعد، فيتحول الحوار من رأي إلى دليل.

يعمل دون إنترنت. لا حساب ولا سحابة: تسجيلاتك تبقى على هاتفك. يحتوي إعلانات غير مخصصة. برو يزيل كل الإعلانات ويفتح المكتبة كاملة وصفحة الطبيب المفصلة. بالعربية والإنجليزية مع دعم كامل للاتجاه من اليمين إلى اليسار.

يسجّل هذا التطبيق الأعراض ويشرح إرشادات منشورة. ليس جهازاً طبياً، ولا يشخّص ولا يوصف دواءً.""" + FOOT_AR

TEXTS = {
 "play": {
  "en-US": {"title": "Menopause & Perimenopause Log",
            "short": "Record flushes, sleep and mood, and understand what the guidance says about HRT.",
            "full": PLAY_EN_FULL,
            "notes": "🎉 Our First Release\n✅ Log menopause flushes, sleep, mood and anxiety step by step\n🌸 96 plain-language topics in Arabic and English\n💊 HRT and non-hormonal options explained simply\n📋 One-page summary to take to your doctor\n⭐ If the app helps you, a rating helps other women find it"},
  "ar": {"title": "سجل سن اليأس وانقطاع الطمث",
         "short": "سجلي الهبات والنوم والمزاج وافهمي ما تقوله الإرشادات عن الهرمونات البديلة.",
         "full": PLAY_AR_FULL,
         "notes": "🎉 إصدارنا الأول\n✅ سجلي الهبات والنوم والمزاج والقلق خطوة خطوة\n🌸 96 موضوعاً بلغة بسيطة بالعربية والإنجليزية\n💊 العلاج الهرموني والخيارات غير الهرمونية بشرح واضح\n📋 ملخص صفحة واحدة تأخذينه إلى طبيبك\n⭐ إن أفادك التطبيق فتقييمك يساعد نساء أخريات على إيجاده"},
 },
 "apple": {
  "en-US": {"name": "Menopause & Perimenopause Log", "subtitle": "Flushes, sleep and mood",
            "keywords": "hotflush,nightsweats,hrt,hormone,symptom,tracker,diary,women,health,anxiety,brainfog,doctor",
            "promo": "Record flushes, sleep and mood, and read what the guidance actually says about HRT, without the scare stories.",
            "desc": APPLE_EN,
            "whatsNew": "- Log flushes, night sweats, sleep, mood and anxiety step by step\n- 96 plain-language topics in Arabic and English\n- HRT and non-hormonal options explained simply\n- One-page summary to take to your doctor\n- If the app helps you, a rating helps other women find it"},
  "ar-SA": {"name": "سجل سن اليأس وانقطاع الطمث", "subtitle": "هبات ونوم ومزاج",
            "keywords": "هرمونات,تعرق,أرق,قلق,مفاصل,دورة,طبيب,أعراض,نساء,صحة,علاج,ذاكرة",
            "promo": "سجلي الهبات والنوم والمزاج، واقرئي ما تقوله الإرشادات فعلاً عن العلاج الهرموني، بعيداً عن قصص التخويف.",
            "desc": APPLE_AR,
            "whatsNew": "- سجلي الهبات والتعرق الليلي والنوم والمزاج والقلق خطوة خطوة\n- 96 موضوعاً بلغة بسيطة بالعربية والإنجليزية\n- العلاج الهرموني والخيارات غير الهرمونية بشرح واضح\n- ملخص صفحة واحدة تأخذينه إلى طبيبك\n- إن أفادك التطبيق فتقييمك يساعد نساء أخريات على إيجاده"},
 },
}

REVIEW_NOTES = """Menopause & Perimenopause Log - App Review notes

PURPOSE
A menopause and perimenopause symptom log in English and Arabic (Latin digits in both, full RTL for Arabic). Step by step, one question per page, the user logs hot flushes, night sweats, sleep, mood, anxiety, brain fog, energy, joint pain and periods in about one minute, then sees a one-page summary to take to a doctor appointment. A bundled library explains published guidance in plain language: 96 topics in colored blocks, 40 questions for the doctor, 40 answers and myths, checklists and daily habits, including HRT basics, non-hormonal options, bone health and red-flag signs.

AUDIENCE AND SAFETY POSITION
Adult women in perimenopause or menopause who want a clear record and plain explanations. This is not a medical device, not a diagnosis and not a treatment or prescription. The app and listing say so, urgent-sign content tells the user when to seek urgent care, and it is not affiliated with NICE or any clinic or health service. No medical claim is made for the app itself.

NO ACCOUNT / HOW TO ACCESS EVERYTHING
No sign-in, no account, no demo credentials. Everything opens on first launch after onboarding; all content is bundled and works offline. Entries stay on the device only, can be edited and deleted in the app, and nothing the user logs is sent to a server.

FREE AND PAID CONTENT
Free: symptom logging, the summary, and part of the library. Pro opens the full library and the detailed doctor sheet and removes all ads. A rewarded ad unlocks extra content for free users and its entry is visible before the free part runs out. To see the paywall, open a locked library topic or the Pro entry in Settings. Closing the first paywall shows a discount offer with its own real products and prices; closing that returns home. Restore Purchase is on the paywall and in Settings.

IN-APP PURCHASES (all unlock the same Pro entitlement)
- com.roidnet.menopausetracker.pro_monthly - auto-renewable subscription, USD 4.99 per month.
- com.roidnet.menopausetracker.pro_yearly - auto-renewable subscription, USD 29.99 per year.
- com.roidnet.menopausetracker.pro_lifetime - non-consumable, USD 59.99, permanent.
- com.roidnet.menopausetracker.pro_yearly_discount - auto-renewable subscription, USD 19.99 per year, shown only on the discount offer after the first paywall is closed.
- com.roidnet.menopausetracker.pro_lifetime_discount - non-consumable, USD 44.99, shown only on that discount offer, permanent.
Other territories use Apple's converted equivalent prices. Terms of Use (EULA) and the privacy policy are linked on the paywall, in Settings and at the end of every locale description.

EXTERNAL SERVICES
- RevenueCat (purchases_flutter) manages the Pro entitlement with an anonymous app user ID. No name, email or account ID is sent; the app has no accounts.
- Google AdMob (google_mobile_ads) serves banner, interstitial, app-open, native (labelled Ad) and rewarded ads to free users only; Pro removes all ads. All ad requests are non-personalized, UMP consent is shown where required, there is no ATT prompt and no tracking: PrivacyInfo.xcprivacy declares 9 data types, all Not Linked and Tracking No, NSPrivacyTracking=false, empty tracking domains.
- No analytics SDK, no crash-reporting SDK, no backend of ours receives user data.

REGIONAL DIFFERENCES AND DISTINCTNESS
The same content and features in every territory and both languages; only store prices vary. This app is distinct from our other health apps: its own menopause content, identity and step-by-step logging flow. Release is automatic after approval (AFTER_APPROVAL)."""

def log(*a):
    print(*a, flush=True)

# ---------------- AdMob (read-only) ----------------
def admob():
    log("=== ADMOB ===")
    cid = os.environ.get("ADMOB_CLIENT_ID", "")
    if not cid:
        log("ADMOB no credentials in env"); FAIL.append("admob creds"); return
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": cid, "client_secret": os.environ["ADMOB_CLIENT_SECRET"],
        "refresh_token": os.environ["ADMOB_REFRESH_TOKEN"],
        "grant_type": "refresh_token"}, timeout=60)
    log("ADMOB token", r.status_code)
    if r.status_code >= 400:
        FAIL.append("admob token"); return
    tok = r.json()["access_token"]
    def get(path):
        rr = requests.get("https://admob.googleapis.com" + path,
                          headers={"Authorization": "Bearer " + tok}, timeout=90)
        if rr.status_code == 429:
            log("429 HARD STOP admob"); sys.exit(3)
        return rr
    acc = get("/v1/accounts").json()["account"][0]["name"]
    def listall(kind, key):
        out, page = [], ""
        while True:
            q = "?pageSize=1000" + (("&pageToken=" + page) if page else "")
            d = get(f"/v1/{acc}/{kind}{q}").json()
            out += d.get(key, [])
            page = d.get("nextPageToken", "")
            if not page:
                return out
    apps = listall("apps", "apps")
    units = listall("adUnits", "adUnits")
    log("ADMOB totals apps", len(apps), "units", len(units))
    order = {"BANNER": 0, "INTERSTITIAL": 1, "REWARDED": 2, "NATIVE": 3, "APP_OPEN": 4}
    found = {}
    for a in apps:
        man = a.get("manualAppInfo") or {}
        name = a.get("displayName") or man.get("displayName") or ""
        linked = a.get("linkedAppInfo") or {}
        if name.strip().lower() != "menopausetracker" and PKG not in json.dumps(a):
            continue
        own = sorted([u for u in units if u.get("appId") == a.get("appId")],
                     key=lambda u: order.get(u.get("adFormat"), 99))
        found[a.get("platform")] = own
        log("ADMOB_APP platform", a.get("platform"), "appId", a.get("appId"),
            "name", repr(name), "approval", a.get("appApprovalState"),
            "linked", json.dumps(linked)[:300], "units", len(own))
        for u in own:
            log("ADMOB_UNIT", a.get("platform"), u.get("adFormat"),
                u.get("adUnitId"), repr(u.get("displayName")),
                ",".join(u.get("adTypes") or []))
    for plat in ("ANDROID", "IOS"):
        own = found.get(plat)
        if own is None:
            log("ADMOB_MISSING platform", plat); FAIL.append(f"admob {plat} missing")
        else:
            fmts = sorted(u.get("adFormat") for u in own)
            log("ADMOB_FORMATS", plat, fmts)
            if fmts != ["APP_OPEN", "BANNER", "INTERSTITIAL", "NATIVE", "REWARDED"]:
                FAIL.append(f"admob {plat} formats {fmts}")

# ---------------- Play ----------------
def play_session():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    raw = (os.environ.get("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON")
           or os.environ.get("FIREBASE_SA_JSON") or "")
    if not raw:
        return None
    creds = service_account.Credentials.from_service_account_info(
        json.loads(raw), scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(GReq())
    ps = requests.Session()
    ps.headers["Authorization"] = f"Bearer {creds.token}"
    return ps

def money(usd):
    return {"currencyCode": "USD", "units": usd.split(".")[0],
            "nanos": int(usd.split(".")[1]) * 10000000}

def us_price(cfgs):
    for c in cfgs or []:
        if c.get("regionCode") == "US":
            pr = c.get("price") or {}
            return f"{pr.get('currencyCode')} {pr.get('units')}.{int(pr.get('nanos', 0)) // 10000000:02d}"
    return None

def play():
    log("=== PLAY ===")
    ps = play_session()
    if ps is None:
        log("PLAY no SA secret"); FAIL.append("play creds"); return False
    B = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
    r = ps.post(f"{B}/edits", json={})
    log("PLAY_PROBE edits insert ->", r.status_code, r.text[:600] if r.status_code >= 400 else "")
    if r.status_code >= 400:
        log("PLAY_RECORD_ABSENT_OR_NO_ACCESS package", PKG)
        FAIL.append("play record absent")
        return False
    eid = r.json()["id"]
    def read_edit(tag, eid):
        rr = ps.get(f"{B}/edits/{eid}/listings")
        for li in rr.json().get("listings", []):
            full = li.get("fullDescription") or ""
            log(tag, "listing", li.get("language"), repr(li.get("title")),
                "shortLen", len(li.get("shortDescription") or ""), "fullLen", len(full),
                "terms", "app-terms" in full, "privacy", "app-privacy" in full,
                "support", EMAIL in full)
            for typ in ("icon", "featureGraphic", "phoneScreenshots",
                        "sevenInchScreenshots", "tenInchScreenshots"):
                ri = ps.get(f"{B}/edits/{eid}/listings/{li.get('language')}/{typ}")
                imgs = (ri.json().get("images") or []) if ri.status_code < 400 else []
                log(tag, "images", li.get("language"), typ, ri.status_code, len(imgs))
        rr = ps.get(f"{B}/edits/{eid}/details")
        log(tag, "details", rr.status_code, rr.text[:500])
        rr = ps.get(f"{B}/edits/{eid}/tracks")
        for tr in rr.json().get("tracks", []):
            for rel in tr.get("releases", []):
                log(tag, "track", tr.get("track"), rel.get("status"),
                    rel.get("versionCodes"), rel.get("name"),
                    [(n.get("language"), len(n.get("text") or ""))
                     for n in rel.get("releaseNotes", [])])
        rr = ps.get(f"{B}/edits/{eid}/bundles")
        log(tag, "bundles", rr.status_code,
            [b.get("versionCode") for b in (rr.json().get("bundles") or [])]
            if rr.status_code < 400 else rr.text[:300])
        rr = ps.get(f"{B}/edits/{eid}/apks")
        log(tag, "apks", rr.status_code,
            [b.get("versionCode") for b in (rr.json().get("apks") or [])]
            if rr.status_code < 400 else rr.text[:300])
    read_edit("PLAY_AUDIT", eid)
    ps.delete(f"{B}/edits/{eid}")

    def convert(usd):
        rr = ps.post(f"{B}/pricing:convertRegionPrices", json={"price": money(usd)})
        log("PLAY_CONVERT", usd, rr.status_code)
        if rr.status_code >= 400:
            return {}, {}
        d = rr.json()
        return d.get("convertedRegionPrices", {}), d.get("convertedOtherRegionsPrice", {})

    def products(tag):
        rr = ps.get(f"{B}/subscriptions", params={"pageSize": 50})
        log(tag, "subs list", rr.status_code)
        seen = {}
        for s_ in (rr.json().get("subscriptions", []) if rr.content else []):
            for bp in s_.get("basePlans", []):
                log(tag, "SUB", s_.get("productId"), bp.get("basePlanId"), bp.get("state"),
                    "US", us_price(bp.get("regionalConfigs")),
                    "regions", len(bp.get("regionalConfigs") or []),
                    "listings", [l.get("languageCode") for l in s_.get("listings", [])])
                seen[s_.get("productId")] = bp
        rr = ps.get(f"{B}/oneTimeProducts", params={"pageSize": 50})
        log(tag, "otp list", rr.status_code)
        for p_ in (rr.json().get("oneTimeProducts", []) if rr.content else []):
            for o in p_.get("purchaseOptions", []):
                log(tag, "OTP", p_.get("productId"), o.get("purchaseOptionId"), o.get("state"),
                    "US", us_price(o.get("regionalPricingAndAvailabilityConfigs")),
                    "regions", len(o.get("regionalPricingAndAvailabilityConfigs") or []),
                    "listings", [l.get("languageCode") for l in p_.get("listings", [])])
                seen[p_.get("productId")] = o
        return seen
    seen = products("PLAY_AUDIT")

    if APPLY:
        # products first (separate API, not a review submission)
        for pid, (kind, _per, usd, en, ar, bp, period) in PRODUCTS.items():
            if kind == "sub":
                rr = ps.get(f"{B}/subscriptions/{pid}")
                log("PLAY_SUB get", pid, rr.status_code)
                if rr.status_code == 404:
                    conv, other = convert(usd)
                    regional = [{"regionCode": rc, "newSubscriberAvailability": True,
                                 "price": (v.get("price") if isinstance(v, dict) and "price" in v else v)}
                                for rc, v in conv.items()]
                    if not any(x["regionCode"] == "US" for x in regional):
                        regional.append({"regionCode": "US", "newSubscriberAvailability": True,
                                         "price": money(usd)})
                    for x in regional:
                        if x["regionCode"] == "US":
                            x["price"] = money(usd)
                    body = {"packageName": PKG, "productId": pid,
                            "listings": [{"languageCode": "en-US", "title": en, "description": PDESC["en-US"]},
                                         {"languageCode": "ar", "title": ar, "description": PDESC["ar-SA"]}],
                            "basePlans": [{"basePlanId": bp,
                                           "autoRenewingBasePlanType": {
                                               "billingPeriodDuration": period,
                                               "gracePeriodDuration": "P3D",
                                               "resubscribeState": "RESUBSCRIBE_STATE_ACTIVE"},
                                           "regionalConfigs": regional,
                                           "otherRegionsConfig": {
                                               "usdPrice": (other or {}).get("usdPrice", money(usd)),
                                               "eurPrice": (other or {}).get("eurPrice",
                                                   {"currencyCode": "EUR", "units": str(int(float(usd) * 0.92)), "nanos": 0}),
                                               "newSubscriberAvailability": True}}]}
                    rr = ps.post(f"{B}/subscriptions",
                                 params={"productId": pid, "regionsVersion.version": "2026/01"}, json=body)
                    log("PLAY_SUB create", pid, rr.status_code, rr.text[:1000] if rr.status_code >= 400 else "")
                    if rr.status_code < 400:
                        r2 = ps.post(f"{B}/subscriptions/{pid}/basePlans/{bp}:activate", json={})
                        log("PLAY_SUB activate", pid, bp, r2.status_code, r2.text[:400] if r2.status_code >= 400 else "")
                    else:
                        FAIL.append(f"play sub create {pid}")
                elif rr.status_code < 400:
                    d = rr.json()
                    for b in d.get("basePlans", []):
                        if b.get("state") != "ACTIVE":
                            r2 = ps.post(f"{B}/subscriptions/{pid}/basePlans/{b['basePlanId']}:activate", json={})
                            log("PLAY_SUB activate existing", pid, b["basePlanId"], r2.status_code)
            else:
                rr = ps.get(f"{B}/oneTimeProducts/{pid}")
                log("PLAY_OTP get", pid, rr.status_code)
                if rr.status_code == 404:
                    conv, other = convert(usd)
                    regional = [{"regionCode": rc, "availability": "AVAILABLE",
                                 "price": (v.get("price") if isinstance(v, dict) and "price" in v else v)}
                                for rc, v in conv.items()]
                    if not any(x["regionCode"] == "US" for x in regional):
                        regional.append({"regionCode": "US", "availability": "AVAILABLE", "price": money(usd)})
                    for x in regional:
                        if x["regionCode"] == "US":
                            x["price"] = money(usd)
                    body = {"packageName": PKG, "productId": pid,
                            "listings": [{"languageCode": "en-US", "title": en, "description": PDESC["en-US"]},
                                         {"languageCode": "ar", "title": ar, "description": PDESC["ar-SA"]}],
                            "purchaseOptions": [{"purchaseOptionId": "buy",
                                                 "buyOption": {"legacyCompatible": True},
                                                 "regionalPricingAndAvailabilityConfigs": regional,
                                                 "newRegionsConfig": {
                                                     "usdPrice": (other or {}).get("usdPrice", money(usd)),
                                                     "eurPrice": (other or {}).get("eurPrice",
                                                         {"currencyCode": "EUR", "units": str(int(float(usd) * 0.92)), "nanos": 0}),
                                                     "availability": "AVAILABLE"}}]}
                    rr = ps.post(f"{B}/oneTimeProducts:batchUpdate", json={"requests": [{
                        "oneTimeProduct": body, "updateMask": "listings,purchaseOptions",
                        "regionsVersion": {"version": "2026/01"}, "allowMissing": True,
                        "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"}]})
                    log("PLAY_OTP create", pid, rr.status_code, rr.text[:1000] if rr.status_code >= 400 else "")
                    if rr.status_code < 400:
                        r2 = ps.post(f"{B}/oneTimeProducts/{pid}/purchaseOptions:batchUpdateStates",
                                     json={"requests": [{"activatePurchaseOptionRequest": {
                                         "packageName": PKG, "productId": pid,
                                         "purchaseOptionId": "buy"}}]})
                        log("PLAY_OTP activate", pid, r2.status_code, r2.text[:400] if r2.status_code >= 400 else "")
                    else:
                        FAIL.append(f"play otp create {pid}")
                elif rr.status_code < 400:
                    for o in rr.json().get("purchaseOptions", []):
                        if o.get("state") != "ACTIVE":
                            r2 = ps.post(f"{B}/oneTimeProducts/{pid}/purchaseOptions:batchUpdateStates",
                                         json={"requests": [{"activatePurchaseOptionRequest": {
                                             "packageName": PKG, "productId": pid,
                                             "purchaseOptionId": o["purchaseOptionId"]}}]})
                            log("PLAY_OTP activate existing", pid, o["purchaseOptionId"], r2.status_code)
        products("PLAY_AFTER_PRODUCTS")

        # listings + details, commit NOT sent for review only
        rr = ps.post(f"{B}/edits", json={})
        if rr.status_code < 400:
            eid = rr.json()["id"]
            for loc, t in TEXTS["play"].items():
                r2 = ps.put(f"{B}/edits/{eid}/listings/{loc}", json={
                    "language": loc, "title": t["title"],
                    "shortDescription": t["short"], "fullDescription": t["full"]})
                log("PLAY listing PUT", loc, r2.status_code, r2.text[:400] if r2.status_code >= 400 else "")
                if r2.status_code >= 400:
                    FAIL.append(f"play listing {loc}")
            r2 = ps.get(f"{B}/edits/{eid}/details")
            det = r2.json() if r2.status_code < 400 else {}
            det.update({"contactEmail": EMAIL, "contactWebsite": SITE,
                        "contactPhone": PHONE, "defaultLanguage": "en-US"})
            r2 = ps.put(f"{B}/edits/{eid}/details", json=det)
            log("PLAY details PUT", r2.status_code, r2.text[:400] if r2.status_code >= 400 else "")
            if r2.status_code >= 400:
                FAIL.append("play details")
            rr = ps.post(f"{B}/edits/{eid}:commit",
                         params={"changesNotSentForReview": "true"}, json={})
            log("PLAY commit changesNotSentForReview=true", rr.status_code,
                rr.text[:800] if rr.status_code >= 400 else "")
            if rr.status_code >= 400:
                # Never plain-commit: on a first-release app that auto-sends
                # for review, which this task forbids.
                ps.delete(f"{B}/edits/{eid}")
                log("PLAY edit deleted, listings NOT persisted (no-submit rule)")
                FAIL.append("play listings not persisted: commit-not-sent rejected")
            else:
                rr = ps.post(f"{B}/edits", json={})
                if rr.status_code < 400:
                    eid2 = rr.json()["id"]
                    read_edit("PLAY_AFTER", eid2)
                    ps.delete(f"{B}/edits/{eid2}")

        # Data Safety POST (write-only; 204 is evidence)
        url = ("https://raw.githubusercontent.com/RoidNet-Ai/roidnet-dashboard"
               "/main/apps/data-safety/menopausetracker.csv")
        rr = requests.get(url, timeout=60)
        log("DATA_SAFETY csv fetch", rr.status_code, len(rr.content))
        if rr.status_code < 400:
            rows = list(csv.DictReader(io.StringIO(rr.text)))
            types = [x["Response ID (machine readable)"] for x in rows
                     if "PSL_DATA_TYPES" in x["Question ID (machine readable)"]
                     and x["Response value"].strip().lower() == "true"]
            blank = [t for t in types if not any(
                x["Question ID (machine readable)"] ==
                f"PSL_DATA_USAGE_RESPONSES:{t}:PSL_DATA_USAGE_EPHEMERAL"
                and x["Response value"].strip() for x in rows)]
            log("DATA_SAFETY selected_types", types, "blank_ephemeral", len(blank), blank)
            if blank:
                FAIL.append("data safety blank ephemeral")
            else:
                rr = ps.post(f"{B}/dataSafety", json={"safetyLabels": rr.text})
                log("PLAY_DATA_SAFETY_POST", rr.status_code, rr.text[:600])
                if rr.status_code != 204:
                    FAIL.append(f"data safety {rr.status_code}")
        else:
            FAIL.append("data safety csv fetch")
    return True

# ---------------- Apple ----------------
ASC_API = "https://api.appstoreconnect.apple.com"
EDITABLE = {"PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED",
            "METADATA_REJECTED", "INVALID_BINARY", "WAITING_FOR_EXPORT_COMPLIANCE"}
def asc_token():
    import jwt
    now = int(time.time())
    key = os.environ["ASC_KEY_P8"].strip()
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now,
                       "exp": now + 900, "aud": "appstoreconnect-v1"},
                      key, algorithm="ES256",
                      headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})
def acall(method, path, body=None, quiet=False, **params):
    h = {"Authorization": "Bearer " + asc_token()}
    if body is not None:
        h["Content-Type"] = "application/json"
    r = requests.request(method, ASC_API + path, headers=h, params=params,
                         json=body, timeout=180)
    try:
        d = r.json() if r.content else {}
    except Exception:
        d = {"raw": r.text[:500]}
    if not quiet or r.status_code >= 300:
        log(method, path, "->", r.status_code)
    if r.status_code >= 300:
        log(json.dumps(d)[:2500])
    if r.status_code == 429:
        log("429 HARD STOP apple"); sys.exit(3)
    return r.status_code, d
def agetall(path, **params):
    out, url, first = [], path, True
    while url:
        if first:
            _, d = acall("GET", url, quiet=True, **params); first = False
        else:
            r = requests.get(url, headers={"Authorization": "Bearer " + asc_token()}, timeout=180)
            if r.status_code == 429:
                log("429 HARD STOP apple"); sys.exit(3)
            d = r.json() if r.content else {}
        out += d.get("data", []) if isinstance(d.get("data"), list) else []
        url = (d.get("links") or {}).get("next")
    return out
def sub_usa(sid):
    st, d = acall("GET", f"/v1/subscriptions/{sid}/prices", quiet=True,
                  **{"filter[territory]": "USA", "limit": 10,
                     "include": "subscriptionPricePoint"})
    inc = {i["id"]: i for i in d.get("included") or []}
    for row in d.get("data") or []:
        pp = (((row.get("relationships") or {}).get("subscriptionPricePoint") or {}).get("data") or {})
        if pp.get("id") in inc:
            return inc[pp["id"]]["attributes"].get("customerPrice")
    return None
def iap_usa(iid):
    st, d = acall("GET", f"/v2/inAppPurchases/{iid}/iapPriceSchedule", quiet=True)
    sched = d.get("data")
    if not sched:
        return None
    st, d = acall("GET", f"/v1/inAppPurchasePriceSchedules/{sched['id']}/manualPrices",
                  quiet=True, **{"limit": 50, "include": "inAppPurchasePricePoint,territory"})
    inc = {i["id"]: i for i in d.get("included") or []}
    for row in d.get("data") or []:
        terr = (((row.get("relationships") or {}).get("territory") or {}).get("data") or {}).get("id")
        pp = (((row.get("relationships") or {}).get("inAppPurchasePricePoint") or {}).get("data") or {}).get("id")
        if terr in (None, "USA") and pp in inc:
            return inc[pp]["attributes"].get("customerPrice")
    return None

def apple():
    log("=== APPLE ===")
    if not os.environ.get("ASC_KEY_P8"):
        log("APPLE no ASC key"); FAIL.append("asc creds"); return False
    apps = agetall("/v1/apps", **{"filter[bundleId]": PKG})
    log("APPLE apps for bundle", PKG, len(apps),
        [(a["id"], a["attributes"].get("name"), a["attributes"].get("primaryLocale")) for a in apps])
    if len(apps) != 1:
        FAIL.append(f"apple record count {len(apps)}")
        return False
    app = apps[0]["id"]
    def versions():
        out = []
        for v in agetall(f"/v1/apps/{app}/appStoreVersions",
                         **{"filter[platform]": "IOS", "limit": 20}):
            a = v["attributes"]
            log("APPLE_VERSION", a.get("versionString"), a.get("appStoreState"),
                "releaseType", a.get("releaseType"), "copyright", a.get("copyright"), v["id"])
            out.append(v)
        return out
    vers = versions()
    ver = next((v for v in vers if v["attributes"].get("appStoreState") in EDITABLE), None)
    # builds
    for b in agetall(f"/v1/apps/{app}/builds", **{"limit": 20}):
        a = b["attributes"]
        log("APPLE_BUILD", a.get("version"), a.get("processingState"),
            a.get("uploadedDate"), "expired", a.get("expired"), b["id"])
    def audit_meta(tag):
        st, d = acall("GET", f"/v1/apps/{app}", quiet=True)
        log(tag, "contentRights", (d.get("data") or {}).get("attributes", {}).get("contentRightsDeclaration"))
        for ai in agetall(f"/v1/apps/{app}/appInfos", **{"limit": 10}):
            _, c1 = acall("GET", f"/v1/appInfos/{ai['id']}/primaryCategory", quiet=True)
            _, c2 = acall("GET", f"/v1/appInfos/{ai['id']}/secondaryCategory", quiet=True)
            log(tag, "appInfo", ai["id"], ai["attributes"].get("state"),
                "cats", (c1.get("data") or {}).get("id"), (c2.get("data") or {}).get("id"))
            st, ard = acall("GET", f"/v1/appInfos/{ai['id']}/ageRatingDeclaration", quiet=True)
            log(tag, "ageRating", json.dumps((ard.get("data") or {}).get("attributes"))[:800])
            for l in agetall(f"/v1/appInfos/{ai['id']}/appInfoLocalizations", **{"limit": 50}):
                a = l["attributes"]
                log(tag, "infoLoc", a.get("locale"), repr(a.get("name")),
                    repr(a.get("subtitle")), a.get("privacyPolicyUrl"))
        if ver:
            for l in agetall(f"/v1/appStoreVersions/{ver['id']}/appStoreVersionLocalizations",
                             **{"limit": 50}):
                a = l["attributes"]
                log(tag, "vloc", a.get("locale"), "descLen", len(a.get("description") or ""),
                    "terms", "app-terms" in (a.get("description") or ""),
                    "privacy", "app-privacy" in (a.get("description") or ""),
                    "kwLen", len(a.get("keywords") or ""), repr(a.get("keywords")),
                    "support", a.get("supportUrl"), "marketing", a.get("marketingUrl"),
                    "promoLen", len(a.get("promotionalText") or ""))
                for s in agetall(f"/v1/appStoreVersionLocalizations/{l['id']}/appScreenshotSets",
                                 **{"limit": 50}):
                    shots = agetall(f"/v1/appScreenshotSets/{s['id']}/appScreenshots", **{"limit": 50})
                    complete = [x for x in shots if (x["attributes"].get("assetDeliveryState") or {}).get("state") == "COMPLETE"]
                    log(tag, "shots", a.get("locale"), s["attributes"].get("screenshotDisplayType"),
                        len(complete), "/", len(shots))
                for p in agetall(f"/v1/appStoreVersionLocalizations/{l['id']}/placements",
                                 **{"limit": 50}):
                    log(tag, "placement", a.get("locale"), p["attributes"].get("placementType"), p["id"])
            st, rd = acall("GET", f"/v1/appStoreVersions/{ver['id']}/appStoreReviewDetail", quiet=True)
            rda = (rd.get("data") or {}).get("attributes") or {}
            log(tag, "reviewDetail notes_len", len(rda.get("notes") or ""),
                rda.get("contactEmail"), rda.get("contactPhone"),
                "demoRequired", rda.get("demoAccountRequired"))
            st, bd = acall("GET", f"/v1/appStoreVersions/{ver['id']}/build", quiet=True)
            log(tag, "attachedBuild", (bd.get("data") or {}).get("id"),
                ((bd.get("data") or {}).get("attributes") or {}).get("version"))
        st, av = acall("GET", f"/v1/apps/{app}/appAvailabilityV2", quiet=True)
        if st < 300 and av.get("data"):
            tas = agetall(f"/v2/appAvailabilities/{av['data']['id']}/territoryAvailabilities",
                          **{"limit": 200})
            avail = [t for t in tas if (t.get("attributes") or {}).get("available")]
            log(tag, "availability total", len(tas), "available", len(avail),
                "newTerritories", av["data"]["attributes"].get("availableInNewTerritories"))
        else:
            log(tag, "availability MISSING", st)
        st, d = acall("GET", f"/v1/apps/{app}/appPriceSchedule", quiet=True)
        log(tag, "appPriceSchedule", st, (d.get("data") or {}).get("id"))
        for g in agetall(f"/v1/apps/{app}/subscriptionGroups", **{"limit": 50}):
            log(tag, "group", g["id"], g["attributes"].get("referenceName"))
            for s in agetall(f"/v1/subscriptionGroups/{g['id']}/subscriptions", **{"limit": 50}):
                log(tag, "SUB", s["attributes"].get("productId"), s["attributes"].get("state"),
                    s["attributes"].get("subscriptionPeriod"), "usa", sub_usa(s["id"]), s["id"])
        for i in agetall(f"/v1/apps/{app}/inAppPurchasesV2", **{"limit": 50}):
            log(tag, "IAP", i["attributes"].get("productId"), i["attributes"].get("state"),
                i["attributes"].get("inAppPurchaseType"), "usa", iap_usa(i["id"]), i["id"])
    audit_meta("APPLE_AUDIT")
    if not APPLY:
        return True

    terr = [t["id"] for t in agetall("/v1/territories", **{"limit": 200})]
    log("TERRITORIES total", len(terr))
    # version create/patch (preparation only)
    if ver is None and not vers:
        st, d = acall("POST", "/v1/appStoreVersions", {"data": {
            "type": "appStoreVersions",
            "attributes": {"platform": "IOS", "versionString": VERSION,
                           "releaseType": "AFTER_APPROVAL", "copyright": COPYRIGHT},
            "relationships": {"app": {"data": {"type": "apps", "id": app}}}}})
        log("APPLE_VERSION_CREATE", st)
        if st < 400:
            ver = d["data"]
        else:
            FAIL.append("apple version create")
    elif ver is not None:
        va = ver["attributes"]; attrs = {}
        if va.get("versionString") != VERSION:
            attrs["versionString"] = VERSION
        if va.get("releaseType") != "AFTER_APPROVAL":
            attrs["releaseType"] = "AFTER_APPROVAL"
        if va.get("copyright") != COPYRIGHT:
            attrs["copyright"] = COPYRIGHT
        if attrs:
            st, d = acall("PATCH", f"/v1/appStoreVersions/{ver['id']}",
                          {"data": {"type": "appStoreVersions", "id": ver["id"],
                                    "attributes": attrs}})
            log("APPLE_VERSION_PATCH", attrs, st)
            if st >= 400:
                FAIL.append("apple version patch")
    else:
        log("APPLE no editable version (in review/live); metadata writes skipped")
        FAIL.append("apple no editable version")
    # content rights
    st, d = acall("GET", f"/v1/apps/{app}", quiet=True)
    if (d.get("data") or {}).get("attributes", {}).get("contentRightsDeclaration") != "DOES_NOT_USE_THIRD_PARTY_CONTENT":
        st, d = acall("PATCH", f"/v1/apps/{app}", {"data": {"type": "apps", "id": app,
                      "attributes": {"contentRightsDeclaration": "DOES_NOT_USE_THIRD_PARTY_CONTENT"}}})
        log("CONTENT_RIGHTS patch", st)
    # app info: categories Health & Fitness / Lifestyle, age, locs
    for ai in agetall(f"/v1/apps/{app}/appInfos", **{"limit": 10}):
        _, c1 = acall("GET", f"/v1/appInfos/{ai['id']}/primaryCategory", quiet=True)
        _, c2 = acall("GET", f"/v1/appInfos/{ai['id']}/secondaryCategory", quiet=True)
        if (c1.get("data") or {}).get("id") != "HEALTH_AND_FITNESS" or \
           (c2.get("data") or {}).get("id") != "LIFESTYLE":
            st, d = acall("PATCH", f"/v1/appInfos/{ai['id']}", {"data": {
                "type": "appInfos", "id": ai["id"], "relationships": {
                    "primaryCategory": {"data": {"type": "appCategories", "id": "HEALTH_AND_FITNESS"}},
                    "secondaryCategory": {"data": {"type": "appCategories", "id": "LIFESTYLE"}}}}})
            log("CATEGORIES patch", st)
            if st >= 400:
                FAIL.append("apple categories")
        st, ard = acall("GET", f"/v1/appInfos/{ai['id']}/ageRatingDeclaration", quiet=True)
        decl = ard.get("data")
        if decl:
            want = {"advertising": True, "healthOrWellnessTopics": True,
                    "medicalOrTreatmentInformation": "INFREQUENT_OR_MILD",
                    "ageAssurance": False, "gambling": False, "lootBox": False,
                    "messagingAndChat": False, "parentalControls": False,
                    "sharedLocation": False, "socialMedia": False,
                    "socialMediaAgeRestricted": False, "unrestrictedWebAccess": False,
                    "userGeneratedContent": False}
            for k in ("alcoholTobaccoOrDrugUseOrReferences", "contests",
                      "datingAndRelationships", "gamblingSimulated", "gunsOrOtherWeapons",
                      "horrorOrFearThemes", "matureOrSuggestiveThemes",
                      "profanityOrCrudeHumor", "sexualContentGraphicAndNudity",
                      "sexualContentOrNudity", "violenceCartoonOrFantasy",
                      "violenceRealistic", "violenceRealisticProlongedGraphicOrSadistic"):
                want[k] = "NONE"
            attrs = {k: v for k, v in want.items() if k in decl["attributes"]}
            for attempt in range(12):
                st, d = acall("PATCH", f"/v1/ageRatingDeclarations/{decl['id']}",
                              {"data": {"type": "ageRatingDeclarations",
                                        "id": decl["id"], "attributes": attrs}})
                if st < 400:
                    break
                err = (d.get("errors") or [{}])[0]
                m = re.search(r"attribute '([^']+)'\. Expected a (BOOLEAN|STRING)",
                              err.get("detail") or "")
                if not m:
                    FAIL.append("apple age rating"); break
                attrs[m.group(1)] = False if m.group(2) == "BOOLEAN" else "NONE"
            log("AGE_RATING patch done", st)
        locs = {l["attributes"]["locale"]: l for l in
                agetall(f"/v1/appInfos/{ai['id']}/appInfoLocalizations", **{"limit": 50})}
        for loc, t in TEXTS["apple"].items():
            attrs = {"name": t["name"], "subtitle": t["subtitle"], "privacyPolicyUrl": PRIVACY}
            if loc in locs:
                st, d = acall("PATCH", f"/v1/appInfoLocalizations/{locs[loc]['id']}",
                              {"data": {"type": "appInfoLocalizations",
                                        "id": locs[loc]["id"], "attributes": attrs}})
                if st >= 400:
                    attrs2 = {k: v for k, v in attrs.items() if k != "name"}
                    st, d = acall("PATCH", f"/v1/appInfoLocalizations/{locs[loc]['id']}",
                                  {"data": {"type": "appInfoLocalizations",
                                            "id": locs[loc]["id"], "attributes": attrs2}})
                    log("APPINFO_LOC name kept existing", loc, st)
            else:
                st, d = acall("POST", "/v1/appInfoLocalizations", {"data": {
                    "type": "appInfoLocalizations", "attributes": dict(attrs, locale=loc),
                    "relationships": {"appInfo": {"data": {"type": "appInfos", "id": ai["id"]}}}}})
            log("APPINFO_LOC", loc, st)
            if st >= 400:
                FAIL.append(f"apple info loc {loc}")
    if ver:
        locs = {l["attributes"]["locale"]: l for l in
                agetall(f"/v1/appStoreVersions/{ver['id']}/appStoreVersionLocalizations",
                        **{"limit": 50})}
        for loc, t in TEXTS["apple"].items():
            attrs = {"description": t["desc"], "keywords": t["keywords"],
                     "promotionalText": t["promo"], "supportUrl": SITE,
                     "marketingUrl": SITE}
            if loc in locs:
                st, d = acall("PATCH", f"/v1/appStoreVersionLocalizations/{locs[loc]['id']}",
                              {"data": {"type": "appStoreVersionLocalizations",
                                        "id": locs[loc]["id"],
                                        "attributes": dict(attrs, whatsNew=t["whatsNew"])}})
                if st >= 400:
                    st, d = acall("PATCH", f"/v1/appStoreVersionLocalizations/{locs[loc]['id']}",
                                  {"data": {"type": "appStoreVersionLocalizations",
                                            "id": locs[loc]["id"], "attributes": attrs}})
                    log("VLOC whatsNew rejected, without", loc, st)
            else:
                st, d = acall("POST", "/v1/appStoreVersionLocalizations", {"data": {
                    "type": "appStoreVersionLocalizations",
                    "attributes": dict(attrs, locale=loc, whatsNew=t["whatsNew"]),
                    "relationships": {"appStoreVersion": {
                        "data": {"type": "appStoreVersions", "id": ver["id"]}}}}})
                if st >= 400:
                    st, d = acall("POST", "/v1/appStoreVersionLocalizations", {"data": {
                        "type": "appStoreVersionLocalizations",
                        "attributes": dict(attrs, locale=loc),
                        "relationships": {"appStoreVersion": {
                            "data": {"type": "appStoreVersions", "id": ver["id"]}}}}})
                    log("VLOC whatsNew rejected, created without", loc, st)
            log("VLOC", loc, st, "kwLen", len(t["keywords"]))
            if st >= 400:
                FAIL.append(f"apple vloc {loc}")
        # review detail
        st, rd = acall("GET", f"/v1/appStoreVersions/{ver['id']}/appStoreReviewDetail", quiet=True)
        data = rd.get("data")
        attrs = {"notes": REVIEW_NOTES, "contactFirstName": "Muhammad",
                 "contactLastName": "RoidNet", "contactEmail": EMAIL,
                 "contactPhone": PHONE, "demoAccountRequired": False}
        if data:
            for k in ("contactFirstName", "contactLastName"):
                if data["attributes"].get(k):
                    attrs[k] = data["attributes"][k]
            st, d = acall("PATCH", f"/v1/appStoreReviewDetails/{data['id']}",
                          {"data": {"type": "appStoreReviewDetails",
                                    "id": data["id"], "attributes": attrs}})
        else:
            st, d = acall("POST", "/v1/appStoreReviewDetails", {"data": {
                "type": "appStoreReviewDetails", "attributes": attrs,
                "relationships": {"appStoreVersion": {
                    "data": {"type": "appStoreVersions", "id": ver["id"]}}}}})
        log("REVIEW_DETAIL", st, "notes_len", len(REVIEW_NOTES))
        if st >= 400:
            FAIL.append("apple review detail")
    # availability 175
    st, av = acall("GET", f"/v1/apps/{app}/appAvailabilityV2", quiet=True)
    need_avail = True
    if st < 300 and av.get("data"):
        tas = agetall(f"/v2/appAvailabilities/{av['data']['id']}/territoryAvailabilities",
                      **{"limit": 200})
        avail = [t for t in tas if (t.get("attributes") or {}).get("available")]
        log("AVAILABILITY existing", len(avail), "/", len(tas))
        need_avail = len(avail) < len(terr)
    if need_avail:
        st, d = acall("POST", "/v2/appAvailabilities", {"data": {
            "type": "appAvailabilities",
            "attributes": {"availableInNewTerritories": True},
            "relationships": {"app": {"data": {"type": "apps", "id": app}},
                              "territoryAvailabilities": {"data": [
                                  {"type": "territoryAvailabilities", "id": "${ta%d}" % i}
                                  for i in range(len(terr))]}}},
            "included": [{"type": "territoryAvailabilities", "id": "${ta%d}" % i,
                          "attributes": {"available": True},
                          "relationships": {"territory": {
                              "data": {"type": "territories", "id": t}}}}
                         for i, t in enumerate(terr)]})
        log("AVAILABILITY create", st)
        if st >= 400:
            FAIL.append("apple availability")
    # free app price
    st, d = acall("GET", f"/v1/apps/{app}/appPriceSchedule", quiet=True)
    sched = (d.get("data") or {}).get("id")
    manual = agetall(f"/v1/appPriceSchedules/{sched}/manualPrices", **{"limit": 50}) if sched else []
    log("APP_PRICE_SCHEDULE", st, sched, "manual", len(manual))
    if not (sched and manual):
        pts = agetall(f"/v1/apps/{app}/appPricePoints",
                      **{"filter[territory]": "USA", "limit": 200})
        free = [p for p in pts if str(p["attributes"].get("customerPrice")) in ("0", "0.0", "0.00")]
        log("APP_PRICE_POINTS_USA", len(pts), "free", len(free))
        if free:
            st, d = acall("POST", "/v1/appPriceSchedules", {"data": {
                "type": "appPriceSchedules",
                "relationships": {"app": {"data": {"type": "apps", "id": app}},
                                  "baseTerritory": {"data": {"type": "territories", "id": "USA"}},
                                  "manualPrices": {"data": [{"type": "appPrices", "id": "${price1}"}]}}},
                "included": [{"type": "appPrices", "id": "${price1}",
                              "attributes": {"startDate": None},
                              "relationships": {
                                  "appPricePoint": {"data": {"type": "appPricePoints", "id": free[0]["id"]}},
                                  "territory": {"data": {"type": "territories", "id": "USA"}}}}]})
            log("APP_PRICE_SCHEDULE_CREATED", st)
            if st >= 400:
                FAIL.append("apple app price")
        else:
            FAIL.append("apple no free price point")
    # products
    groups = agetall(f"/v1/apps/{app}/subscriptionGroups", **{"limit": 50})
    if groups:
        group = groups[0]; log("GROUP existing", group["id"])
    else:
        st, d = acall("POST", "/v1/subscriptionGroups", {"data": {
            "type": "subscriptionGroups", "attributes": {"referenceName": "Pro"},
            "relationships": {"app": {"data": {"type": "apps", "id": app}}}}})
        log("GROUP create", st)
        if st >= 400:
            FAIL.append("apple group"); audit_meta("APPLE_AFTER"); return True
        group = d["data"]
    gid = group["id"]
    glocs = {l["attributes"]["locale"] for l in
             agetall(f"/v1/subscriptionGroups/{gid}/subscriptionGroupLocalizations", **{"limit": 50})}
    for loc, name in (("en-US", "Pro"), ("ar-SA", "برو")):
        if loc not in glocs:
            st, d = acall("POST", "/v1/subscriptionGroupLocalizations", {"data": {
                "type": "subscriptionGroupLocalizations",
                "attributes": {"locale": loc, "name": name},
                "relationships": {"subscriptionGroup": {
                    "data": {"type": "subscriptionGroups", "id": gid}}}}})
            log("GROUP_LOC", loc, st)
    subs = {s["attributes"]["productId"]: s for s in
            agetall(f"/v1/subscriptionGroups/{gid}/subscriptions", **{"limit": 50})}
    for pid, (kind, period, usd, en, ar, bp, _pp) in PRODUCTS.items():
        if kind != "sub":
            continue
        apid = f"{PKG}.{pid}"
        sub = subs.get(apid)
        if not sub:
            st, d = acall("POST", "/v1/subscriptions", {"data": {
                "type": "subscriptions",
                "attributes": {"name": en, "productId": apid,
                               "subscriptionPeriod": period, "groupLevel": 1,
                               "familySharable": False},
                "relationships": {"group": {"data": {"type": "subscriptionGroups", "id": gid}}}}})
            log("SUB_CREATE", apid, st)
            if st >= 400:
                FAIL.append(f"apple sub {pid}"); continue
            sub = d["data"]
        sid = sub["id"]
        locs = {l["attributes"]["locale"] for l in
                agetall(f"/v1/subscriptions/{sid}/subscriptionLocalizations", **{"limit": 50})}
        for loc, name in (("en-US", en), ("ar-SA", ar)):
            if loc not in locs:
                st, d = acall("POST", "/v1/subscriptionLocalizations", {"data": {
                    "type": "subscriptionLocalizations",
                    "attributes": {"locale": loc, "name": name, "description": PDESC[loc]},
                    "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sid}}}}})
                log("SUB_LOC", pid, loc, st)
        st, av = acall("GET", f"/v1/subscriptions/{sid}/subscriptionAvailability", quiet=True)
        need = True
        if av.get("data"):
            cur = agetall(f"/v1/subscriptionAvailabilities/{av['data']['id']}/availableTerritories",
                          **{"limit": 200})
            log("SUB_AVAIL", pid, len(cur)); need = len(cur) < len(terr)
        if need:
            st, d = acall("POST", "/v1/subscriptionAvailabilities", {"data": {
                "type": "subscriptionAvailabilities",
                "attributes": {"availableInNewTerritories": True},
                "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sid}},
                                  "availableTerritories": {"data": [
                                      {"type": "territories", "id": t} for t in terr]}}}})
            log("SUB_AVAIL_POST", pid, st)
        usa = sub_usa(sid)
        log("SUB_USA_PRICE", pid, usa, "plan", usd)
        if usa != usd:
            points = agetall(f"/v1/subscriptions/{sid}/pricePoints",
                             **{"filter[territory]": "USA", "limit": 200})
            point = next((p for p in points if p["attributes"].get("customerPrice") == usd), None)
            if point:
                st, d = acall("POST", "/v1/subscriptionPrices", {"data": {
                    "type": "subscriptionPrices",
                    "attributes": {"preserveCurrentPrice": False},
                    "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sid}},
                                      "subscriptionPricePoint": {
                                          "data": {"type": "subscriptionPricePoints", "id": point["id"]}}}}})
                log("SUB_PRICE_POST", pid, st)
                if st >= 400:
                    FAIL.append(f"apple sub price {pid}")
            else:
                FAIL.append(f"apple sub price point {pid}")
        rows = agetall(f"/v1/subscriptions/{sid}/prices",
                       **{"limit": 200, "include": "subscriptionPricePoint"})
        log("SUB_PRICE_ROWS", pid, len(rows), "usa_now", sub_usa(sid))
        if len(rows) < len(terr):
            points = agetall(f"/v1/subscriptions/{sid}/pricePoints",
                             **{"filter[territory]": "USA", "limit": 200})
            point = next((p for p in points if p["attributes"].get("customerPrice") == usd), None)
            if point:
                eq = agetall(f"/v1/subscriptionPricePoints/{point['id']}/equalizations",
                             **{"limit": 200})
                have = set()
                for row in rows:
                    ppid = (((row.get("relationships") or {}).get("subscriptionPricePoint") or {}).get("data") or {}).get("id")
                    if ppid:
                        have.add(ppid)
                done = 0
                for e in eq:
                    if e["id"] in have:
                        continue
                    st2, d2 = acall("POST", "/v1/subscriptionPrices", {"data": {
                        "type": "subscriptionPrices",
                        "attributes": {"preserveCurrentPrice": False},
                        "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sid}},
                                          "subscriptionPricePoint": {
                                              "data": {"type": "subscriptionPricePoints", "id": e["id"]}}}}},
                        quiet=True)
                    if st2 < 300:
                        done += 1
                    else:
                        log("SUB_EQUALIZE_FAIL", pid, st2, json.dumps(d2)[:300]); break
                    time.sleep(0.2)
                log("SUB_EQUALIZED", pid, done, "rows_now",
                    len(agetall(f"/v1/subscriptions/{sid}/prices", **{"limit": 200})))
    iaps = {i["attributes"]["productId"]: i for i in
            agetall(f"/v1/apps/{app}/inAppPurchasesV2", **{"limit": 50})}
    for pid, (kind, period, usd, en, ar, bp, _pp) in PRODUCTS.items():
        if kind != "iap":
            continue
        apid = f"{PKG}.{pid}"
        iap = iaps.get(apid)
        if not iap:
            st, d = acall("POST", "/v2/inAppPurchases", {"data": {
                "type": "inAppPurchases",
                "attributes": {"name": en, "productId": apid,
                               "inAppPurchaseType": "NON_CONSUMABLE",
                               "familySharable": False},
                "relationships": {"app": {"data": {"type": "apps", "id": app}}}}})
            log("IAP_CREATE", apid, st)
            if st >= 400:
                FAIL.append(f"apple iap {pid}"); continue
            iap = d["data"]
        iid = iap["id"]
        locs = {l["attributes"]["locale"] for l in
                agetall(f"/v2/inAppPurchases/{iid}/inAppPurchaseLocalizations", **{"limit": 50})}
        for loc, name in (("en-US", en), ("ar-SA", ar)):
            if loc not in locs:
                st, d = acall("POST", "/v1/inAppPurchaseLocalizations", {"data": {
                    "type": "inAppPurchaseLocalizations",
                    "attributes": {"locale": loc, "name": name, "description": PDESC[loc]},
                    "relationships": {"inAppPurchaseV2": {
                        "data": {"type": "inAppPurchases", "id": iid}}}}})
                log("IAP_LOC", pid, loc, st)
        st, av = acall("GET", f"/v2/inAppPurchases/{iid}/inAppPurchaseAvailability", quiet=True)
        need = True
        if av.get("data"):
            cur = agetall(f"/v1/inAppPurchaseAvailabilities/{av['data']['id']}/availableTerritories",
                          **{"limit": 200})
            log("IAP_AVAIL", pid, len(cur)); need = len(cur) < len(terr)
        if need:
            st, d = acall("POST", "/v1/inAppPurchaseAvailabilities", {"data": {
                "type": "inAppPurchaseAvailabilities",
                "attributes": {"availableInNewTerritories": True},
                "relationships": {"inAppPurchase": {"data": {"type": "inAppPurchases", "id": iid}},
                                  "availableTerritories": {"data": [
                                      {"type": "territories", "id": t} for t in terr]}}}})
            log("IAP_AVAIL_POST", pid, st)
        usa = iap_usa(iid)
        log("IAP_USA_PRICE", pid, usa, "plan", usd)
        if usa != usd:
            points = agetall(f"/v2/inAppPurchases/{iid}/pricePoints",
                             **{"filter[territory]": "USA", "limit": 200})
            point = next((p for p in points if p["attributes"].get("customerPrice") == usd), None)
            if point:
                st, d = acall("POST", "/v1/inAppPurchasePriceSchedules", {"data": {
                    "type": "inAppPurchasePriceSchedules",
                    "relationships": {"inAppPurchase": {"data": {"type": "inAppPurchases", "id": iid}},
                                      "baseTerritory": {"data": {"type": "territories", "id": "USA"}},
                                      "manualPrices": {"data": [
                                          {"type": "inAppPurchasePrices", "id": "${newprice}"}]}}},
                    "included": [{"type": "inAppPurchasePrices", "id": "${newprice}",
                                  "attributes": {"startDate": None},
                                  "relationships": {"inAppPurchasePricePoint": {
                                      "data": {"type": "inAppPurchasePricePoints", "id": point["id"]}}}}]})
                log("IAP_PRICE_POST", pid, st)
                if st >= 400:
                    FAIL.append(f"apple iap price {pid}")
            else:
                FAIL.append(f"apple iap price point {pid}")
        log("IAP_USA_PRICE after", pid, iap_usa(iid))
    versions()
    audit_meta("APPLE_AFTER")
    return True

# ---------------- RevenueCat ----------------
def revenuecat():
    log("=== REVENUECAT ===")
    key = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
    if not key:
        log("RC no key"); FAIL.append("rc creds"); return
    H = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
    def rc(method, path, body=None):
        r = requests.request(method, "https://api.revenuecat.com/v2" + path,
                             headers=H, json=body, timeout=120)
        try:
            d = r.json() if r.content else {}
        except Exception:
            d = {"raw": r.text[:400]}
        if r.status_code == 429:
            log("429 HARD STOP rc"); sys.exit(3)
        return r.status_code, d
    def items(path):
        out, url = [], path
        while url:
            st, d = rc("GET", url)
            if st >= 400:
                log("RC_ERR", url, st, json.dumps(d)[:400]); return out, st
            out += d.get("items", [])
            url = d.get("next_page")
            if url and url.startswith("https://api.revenuecat.com/v2"):
                url = url[len("https://api.revenuecat.com/v2"):]
        return out, 200
    projects, pst = items("/projects?limit=100")
    log("RC_PROJECTS total", len(projects), pst,
        [(p["id"], p.get("name")) for p in projects
         if p["id"] == RC_PROJECT or "menopause" in (p.get("name") or "").lower()])
    proj = next((p for p in projects if p["id"] == RC_PROJECT), None)
    if proj is None:
        proj = next((p for p in projects
                     if (p.get("name") or "").strip().lower() == "menopausetracker"), None)
        if proj:
            log("RC_PROJECT_ID_DIFFERS task", RC_PROJECT, "live", proj["id"], proj.get("name"))
    log("RC_PROJECT", proj and proj.get("id"), proj and proj.get("name"))
    if proj is None:
        FAIL.append("rc project"); return
    globals()["RC_PROJECT"] = proj["id"]
    apps, _ = items(f"/projects/{RC_PROJECT}/apps?limit=100")
    for a in apps:
        det = a.get(a["type"]) or {}
        log("RC_APP", a["type"], a["id"], a.get("name"),
            det.get("package_name") or det.get("bundle_id"),
            {k: v for k, v in det.items() if isinstance(v, bool)},
            "vendor_set", bool(det.get("app_store_connect_vendor_number")))
    def app_of(typ):
        return next((a for a in apps if a.get("type") == typ), None)
    if APPLY:
        for typ, name, extra in (
                ("play_store", "menopausetracker (Google Play)", {"play_store": {"package_name": PKG}}),
                ("app_store", "menopausetracker (App Store)", {"app_store": {"bundle_id": PKG}})):
            if not app_of(typ):
                st, d = rc("POST", f"/projects/{RC_PROJECT}/apps",
                           {"name": name, "type": typ, **extra})
                log("RC_APP_CREATE", typ, st, d.get("id"))
                if st < 400 and d.get("id"):
                    apps.append(d)
                else:
                    FAIL.append(f"rc app {typ}")
    play_app, apple_app = app_of("play_store"), app_of("app_store")
    if not play_app or not apple_app:
        log("RC apps missing play", bool(play_app), "apple", bool(apple_app))
        if APPLY:
            FAIL.append("rc apps missing")
        return
    for a, typ in ((play_app, "play_store"), (apple_app, "app_store")):
        det = a.get(typ) or {}
        ident = det.get("package_name") or det.get("bundle_id")
        if ident != PKG:
            log("RC identity mismatch", typ, ident); FAIL.append("rc identity"); return
    store_app = {"play_store": play_app, "app_store": apple_app}
    if APPLY:
        def pem(raw):
            raw = (raw or "").strip()
            if raw and "BEGIN" not in raw:
                raw = "-----BEGIN PRIVATE KEY-----\n" + raw + "\n-----END PRIVATE KEY-----"
            return raw
        det = apple_app.get("app_store") or {}
        body = {"bundle_id": PKG}
        if not det.get("app_store_connect_api_key_configured"):
            body.update({"app_store_connect_api_key": pem(os.environ.get("ASC_KEY_P8", "")),
                         "app_store_connect_api_key_id": os.environ.get("ASC_KEY_ID", ""),
                         "app_store_connect_api_key_issuer": os.environ.get("ASC_ISSUER_ID", "")})
        if not det.get("subscription_key_configured"):
            body.update({"subscription_private_key": pem(os.environ.get("ASC_SUBSCRIPTION_KEY_P8", "")),
                         "subscription_key_id": os.environ.get("ASC_SUBSCRIPTION_KEY_ID", "").strip(),
                         "subscription_key_issuer": os.environ.get("ASC_SUBSCRIPTION_ISSUER_ID", "").strip()})
        if not det.get("app_store_connect_vendor_number"):
            body["app_store_connect_vendor_number"] = "91129713"
        body = {k: v for k, v in body.items() if v}
        if len(body) > 1:
            log("RC_CREDENTIALS_IOS_PLAN", sorted(body))
            st, d = rc("POST", f"/projects/{RC_PROJECT}/apps/{apple_app['id']}",
                       {"app_store": body})
            log("RC_CREDENTIALS_IOS_PUSH", st, json.dumps(d)[:400] if st >= 400 else "")
            if st >= 400:
                FAIL.append("rc ios credentials")
            else:
                for env_name in ("production", "sandbox"):
                    st2, _ = rc("POST", f"/projects/{RC_PROJECT}/apps/{apple_app['id']}"
                                        "/actions/configure_app_store_server_notifications",
                                {"environment": env_name, "overwrite": False})
                    log("RC_ASN", env_name, st2)
        else:
            log("RC_CREDENTIALS_IOS_OK")
        det = play_app.get("play_store") or {}
        if not det.get("play_service_account_credentials_configured"):
            sa = (os.environ.get("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON")
                  or os.environ.get("FIREBASE_SA_JSON") or "").strip()
            log("RC_CREDENTIALS_PLAY_PLAN sa_present", bool(sa))
            if sa:
                st, d = rc("POST", f"/projects/{RC_PROJECT}/apps/{play_app['id']}",
                           {"play_store": {"package_name": PKG,
                                           "play_service_account_credentials_json": sa}})
                log("RC_CREDENTIALS_PLAY_PUSH", st, json.dumps(d)[:400] if st >= 400 else "")
                if st >= 400:
                    FAIL.append("rc play credentials")
            else:
                FAIL.append("rc play sa missing")
        else:
            log("RC_CREDENTIALS_PLAY_OK")
    # products: play pro_x:baseplan (subs) / pro_x (otp); apple bundle.pro_x
    rc_products = []
    for pid, (kind, _per, usd, en, ar, bp, _pp) in PRODUCTS.items():
        play_id = f"{pid}:{bp}" if kind == "sub" else pid
        rc_products.append((pid, kind, en, play_id))
    products, _ = items(f"/projects/{RC_PROJECT}/products?limit=100")
    def find(store, ident):
        return next((p for p in products if p.get("app_id") == store_app[store]["id"]
                     and p.get("store_identifier") == ident), None)
    created = {}
    for pid, kind, en, play_id in rc_products:
        for store in ("play_store", "app_store"):
            ident = play_id if store == "play_store" else f"{PKG}.{pid}"
            typ = "subscription" if kind == "sub" else (
                "one_time" if store == "play_store" else "non_consumable")
            prod = find(store, ident)
            if prod:
                log("RC_PRODUCT_EXISTS", store, ident, prod["id"], prod.get("type"), prod.get("state"))
                created[(store, pid)] = prod
            elif APPLY:
                st, d = rc("POST", f"/projects/{RC_PROJECT}/products",
                           {"store_identifier": ident, "app_id": store_app[store]["id"],
                            "type": typ, "display_name": en})
                log("RC_PRODUCT_CREATE", store, ident, typ, st, d.get("id"))
                if st < 400 and d.get("id"):
                    products.append(d); created[(store, pid)] = d
                else:
                    FAIL.append(f"rc product {store} {ident}")
            else:
                log("RC_PLAN_CREATE_PRODUCT", store, ident, typ)
    ents, _ = items(f"/projects/{RC_PROJECT}/entitlements?limit=100")
    ent = next((e for e in ents if e.get("lookup_key") == "pro"), None)
    log("RC_ENTITLEMENT", ent and ent["id"])
    if not ent and APPLY:
        st, d = rc("POST", f"/projects/{RC_PROJECT}/entitlements",
                   {"lookup_key": "pro", "display_name": "Pro"})
        log("RC_ENTITLEMENT_CREATE", st, d.get("id"))
        if st < 400:
            ent = d
        else:
            FAIL.append("rc entitlement")
    if APPLY and ent and created:
        attached, _ = items(f"/projects/{RC_PROJECT}/entitlements/{ent['id']}/products?limit=100")
        have = {p["id"] for p in attached}
        todo = [p for p in created.values() if p["id"] not in have]
        if todo:
            st, d = rc("POST", f"/projects/{RC_PROJECT}/entitlements/{ent['id']}/actions/attach_products",
                       {"product_ids": [p["id"] for p in todo]})
            log("RC_ENTITLEMENT_ATTACH", st, len(todo))
            if st >= 400:
                FAIL.append("rc entitlement attach")
        else:
            log("RC_ENTITLEMENT_ATTACH_OK")
    offerings_def = {
        "default": [("$rc_monthly", "pro_monthly"), ("$rc_annual", "pro_yearly"),
                    ("$rc_lifetime", "pro_lifetime")],
        "discount": [("yearly_discount", "pro_yearly_discount"),
                     ("lifetime_discount", "pro_lifetime_discount")],
    }
    offerings, _ = items(f"/projects/{RC_PROJECT}/offerings?limit=100")
    off_by_key = {o["lookup_key"]: o for o in offerings}
    for off_key, pkgs in offerings_def.items():
        off = off_by_key.get(off_key)
        if off:
            log("RC_OFFERING_EXISTS", off_key, off["id"], "current", off.get("is_current"))
        elif APPLY:
            st, d = rc("POST", f"/projects/{RC_PROJECT}/offerings",
                       {"lookup_key": off_key, "display_name": off_key.title()})
            log("RC_OFFERING_CREATE", off_key, st, d.get("id"))
            if st >= 400:
                FAIL.append(f"rc offering {off_key}"); continue
            off = d; off_by_key[off_key] = off
        else:
            log("RC_PLAN_CREATE_OFFERING", off_key); continue
        if APPLY and off_key == "default" and not off.get("is_current"):
            st, d = rc("POST", f"/projects/{RC_PROJECT}/offerings/{off['id']}",
                       {"is_current": True})
            log("RC_OFFERING_SET_CURRENT", st)
        existing_pkgs, _ = items(f"/projects/{RC_PROJECT}/offerings/{off['id']}/packages?limit=100")
        pkg_by_key = {p["lookup_key"]: p for p in existing_pkgs}
        for pos, (pkg_key, pid) in enumerate(pkgs, 1):
            pkg = pkg_by_key.get(pkg_key)
            if pkg:
                log("RC_PACKAGE_EXISTS", off_key, pkg_key, pkg["id"])
            elif APPLY:
                st, d = rc("POST", f"/projects/{RC_PROJECT}/offerings/{off['id']}/packages",
                           {"lookup_key": pkg_key,
                            "display_name": pkg_key.replace("$rc_", "").replace("_", " ").title(),
                            "position": pos})
                log("RC_PACKAGE_CREATE", off_key, pkg_key, st, d.get("id"))
                if st >= 400:
                    FAIL.append(f"rc package {off_key}/{pkg_key}"); continue
                pkg = d
            else:
                log("RC_PLAN_CREATE_PACKAGE", off_key, pkg_key); continue
            if not APPLY:
                continue
            want = [created[(s, pid)] for s in ("play_store", "app_store")
                    if (s, pid) in created]
            attached, _ = items(f"/projects/{RC_PROJECT}/packages/{pkg['id']}/products?limit=100")
            have_ids = {(p.get("product") or p).get("id") for p in attached}
            todo = [p for p in want if p["id"] not in have_ids]
            if todo:
                st, d = rc("POST", f"/projects/{RC_PROJECT}/packages/{pkg['id']}/actions/attach_products",
                           {"products": [{"product_id": p["id"],
                                          "eligibility_criteria": "all"} for p in todo]})
                log("RC_PACKAGE_ATTACH", off_key, pkg_key, st,
                    [p["store_identifier"] for p in todo])
                if st >= 400:
                    FAIL.append(f"rc package attach {off_key}/{pkg_key}")
            else:
                log("RC_PACKAGE_ATTACH_OK", off_key, pkg_key)
    if APPLY:
        # Replace superseded bare App Store products (pro_lifetime) with
        # bundle-prefixed IDs, as on the rest of the fleet.
        products_now, _ = items(f"/projects/{RC_PROJECT}/products?limit=100")
        old_bare = [p for p in products_now
                    if p.get("app_id") == apple_app["id"]
                    and p.get("store_identifier") in PRODUCTS]
        if old_bare and ent:
            st, d = rc("POST", f"/projects/{RC_PROJECT}/entitlements/{ent['id']}/actions/detach_products",
                       {"product_ids": [p["id"] for p in old_bare]})
            log("RC_OLD_BARE_ENTITLEMENT_DETACH", st, [p["store_identifier"] for p in old_bare])
        for off_key in offerings_def:
            off = off_by_key.get(off_key)
            if not off or not old_bare:
                continue
            pkgs_now, _ = items(f"/projects/{RC_PROJECT}/offerings/{off['id']}/packages?limit=100")
            for pkg in pkgs_now:
                st, d = rc("POST", f"/projects/{RC_PROJECT}/packages/{pkg['id']}/actions/detach_products",
                           {"product_ids": [p["id"] for p in old_bare]})
                log("RC_OLD_BARE_PACKAGE_DETACH", off_key, pkg.get("lookup_key"), st)
        for p in old_bare:
            st, d = rc("DELETE", f"/projects/{RC_PROJECT}/products/{p['id']}")
            log("RC_OLD_BARE_PRODUCT_DELETE", p["store_identifier"], st)
            if st >= 400:
                FAIL.append(f"rc bare delete {p['store_identifier']}")
    # read-back
    apps_now, _ = items(f"/projects/{RC_PROJECT}/apps?limit=100")
    store_of = {a["id"]: a["type"] for a in apps_now}
    for a in apps_now:
        det = a.get(a["type"]) or {}
        log("RC_AFTER_APP", a["type"], a["id"],
            det.get("package_name") or det.get("bundle_id"),
            {k: v for k, v in det.items() if isinstance(v, bool)},
            "vendor_set", bool(det.get("app_store_connect_vendor_number")))
        keys, kst = items(f"/projects/{RC_PROJECT}/apps/{a['id']}/public_api_keys?limit=100")
        log("RC_PUBLIC_KEYS", a["type"], kst,
            [(k.get("key") or "")[:12] + "..." if k.get("key") else k for k in keys])
    prods_now, _ = items(f"/projects/{RC_PROJECT}/products?limit=100")
    for p in sorted(prods_now, key=lambda x: (store_of.get(x.get("app_id")) or "",
                                              x.get("store_identifier") or "")):
        log("RC_AFTER_PRODUCT", store_of.get(p.get("app_id")), p.get("store_identifier"),
            p.get("type"), p.get("state"), p["id"])
    ents_now, _ = items(f"/projects/{RC_PROJECT}/entitlements?limit=100")
    for e in ents_now:
        attached, _ = items(f"/projects/{RC_PROJECT}/entitlements/{e['id']}/products?limit=100")
        log("RC_AFTER_ENTITLEMENT", e.get("lookup_key"), len(attached),
            sorted([store_of.get(p.get("app_id")), p.get("store_identifier")] for p in attached))
    offs_now, _ = items(f"/projects/{RC_PROJECT}/offerings?limit=100")
    byid = {p["id"]: p for p in prods_now}
    for o in offs_now:
        pkgs, _ = items(f"/projects/{RC_PROJECT}/offerings/{o['id']}/packages?limit=100")
        for pk in pkgs:
            attached, _ = items(f"/projects/{RC_PROJECT}/packages/{pk['id']}/products?limit=100")
            refs = []
            for p in attached:
                inner = p.get("product") or p
                prod = byid.get(inner.get("id"), inner)
                refs.append([store_of.get(prod.get("app_id")), prod.get("store_identifier")])
            log("RC_AFTER_OFFERING", o.get("lookup_key"), "current", o.get("is_current"),
                pk.get("lookup_key"), sorted(refs))

def main():
    log("MENO_MODE", MODE, "package", PKG, "version", VERSION)
    for name, fn in (("ADMOB", admob), ("PLAY", play), ("APPLE", apple), ("RC", revenuecat)):
        try:
            fn()
        except SystemExit:
            raise
        except Exception as e:
            log(name, "EXCEPTION", type(e).__name__, str(e)[:800])
            FAIL.append(f"{name} exception")
    log("MENO_STORE_PREPARE_DONE", MODE, "FAILURES", FAIL)
    return 1 if FAIL else 0

if __name__ == "__main__":
    sys.exit(main())
