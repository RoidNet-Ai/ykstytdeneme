#!/usr/bin/env python3
"""omar2-audit #93: com.roidnet.currency.syria.usd listing fix.
Play ar+en-US rewrite (no crypto, no black-market wording, no keyword
stuffing, indicative-rates disclaimer, subscription disclosure with live
US prices), explicit send, read-back counts. Apple editable version
localizations fixed the same way when present. 429 = hard stop (helper)."""
import sys, time, json, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
PKG = "com.roidnet.currency.syria.usd"
assert PKG.startswith("com.roidnet.")
ptok = R.play_token(); assert ptok, "no play token"

# ---- live subscription prices (US) ----
st, subs = http("GET", f"{PB}/{PKG}/subscriptions?pageSize=50", ptok)
print("SUBS_GET", st, flush=True); assert st == 200, subs
prices = {}
for s in subs.get("subscriptions", []):
    for bp in s.get("basePlans", []):
        print("BASEPLAN", s.get("productId"), bp.get("basePlanId"), bp.get("state"), flush=True)
        for rc in bp.get("regionalConfigs", []):
            if rc.get("regionCode") == "US":
                p = rc["price"]; val = int(p.get("units", 0)) + int(p.get("nanos", 0)) / 1e9
                prices[bp["basePlanId"]] = val
                print("US_PRICE", bp["basePlanId"], val, p.get("currencyCode"), flush=True)
monthly = prices.get("premium-monthly-plan"); yearly = prices.get("premium-yearly-plan")
assert monthly and yearly, prices
M, Y = f"{monthly:.2f}", f"{yearly:.2f}"

EN = f"""Syrian Lira to USD Exchange

See the current market rate for the Syrian lira against the US dollar and other currencies, and convert amounts quickly.

What you can do:
- See rates for the US dollar, euro, Turkish lira, Jordanian dinar, Saudi riyal, UAE dirham and Egyptian pound.
- Convert between the Syrian lira and these currencies with a simple calculator.
- See gold prices for 24, 21 and 18 karat.
- Open the last rates you loaded when you have no internet connection.

Please note: the rates in this app are for guidance only. They can differ from the rate at a bank or exchange office, and they change during the day. This app does not give financial advice. Please check the rate with your bank or exchange office before you exchange money.

Subscription: an optional premium subscription is available for {M} USD per month or {Y} USD per year. Prices may vary by country. The subscription renews automatically unless you cancel it in Google Play before the renewal date. You can manage or cancel your subscription at any time in your Google Play account settings.

Contact: info@roidnet.com
Privacy Policy: https://roidnet.com/links/app-privacy.html
Terms of Use: https://roidnet.com/links/app-terms.html"""

AR = f"""سعر الليرة السورية مقابل الدولار

تابع سعر الليرة السورية في السوق مقابل الدولار الأمريكي وعملات أخرى، وحوّل المبالغ بسرعة وسهولة.

ماذا يمكنك أن تفعل:
- رؤية أسعار الدولار واليورو والليرة التركية والدينار الأردني والريال السعودي والدرهم الإماراتي والجنيه المصري.
- التحويل بين الليرة السورية وهذه العملات بحاسبة بسيطة.
- رؤية أسعار الذهب عيار 24 و21 و18.
- فتح آخر أسعار حمّلتها عند عدم وجود اتصال بالإنترنت.

تنبيه: الأسعار في هذا التطبيق للاسترشاد فقط. قد تختلف عن السعر عند البنك أو مكتب الصرافة، وتتغير خلال اليوم. هذا التطبيق لا يقدم نصيحة مالية. يرجى التأكد من السعر عند البنك أو مكتب الصرافة قبل تبديل أي مبلغ.

الاشتراك: يتوفر اشتراك مميز اختياري بسعر {M} دولار شهريًا أو {Y} دولار سنويًا، وقد تختلف الأسعار حسب البلد. يتجدد الاشتراك تلقائيًا ما لم تلغه في Google Play قبل موعد التجديد. يمكنك إدارة الاشتراك أو إلغاؤه في أي وقت من إعدادات حسابك في Google Play.

للتواصل: info@roidnet.com
سياسة الخصوصية: https://roidnet.com/links/app-privacy.html
شروط الاستخدام: https://roidnet.com/links/app-terms.html"""

BANNED = ["crypto", "pi coin", "black market", "السوق السوداء", "العملة السورية الجديدة", "العمله السوريه الجديده", "بيتكوين"]
for t in (EN, AR):
    low = t.lower()
    for b in BANNED: assert b not in low, b
    assert len(t) <= 4000

def open_edit():
    for a in range(6):
        st, edit = http("POST", f"{PB}/{PKG}/edits", ptok, {})
        if st == 200: return edit["id"]
        print("EDIT_OPEN_RETRY", st, a, flush=True); time.sleep(10)
    raise AssertionError(edit)

eid = open_edit()
st, det = http("GET", f"{PB}/{PKG}/edits/{eid}/details", ptok)
print("DETAILS", st, det.get("contactEmail"), det.get("contactWebsite"), det.get("contactPhone"), flush=True)
assert det.get("contactEmail") == "info@roidnet.com", det
st, lst = http("GET", f"{PB}/{PKG}/edits/{eid}/listings", ptok); assert st == 200, lst
langs = [it["language"] for it in lst.get("listings") or []]
print("PLAY_LANGS", langs, flush=True)
assert set(langs) == {"ar", "en-US"}, langs
SHORT = {"ar": "سعر الليرة السورية مقابل الدولار والذهب، مع حاسبة تحويل بسيطة.",
         "en-US": "Syrian lira rates against the dollar and gold, with a simple converter."}
for it in lst["listings"]:
    lang = it["language"]; full = AR if lang == "ar" else EN
    short = it.get("shortDescription") or ""
    print("BEFORE", lang, "title=", it.get("title"), "short_len=", len(short),
          "crypto=", (it.get("fullDescription") or "").lower().count("crypto"),
          "black=", (it.get("fullDescription") or "").lower().count("black market") + (it.get("fullDescription") or "").count("السوق السوداء"), flush=True)
    if any(b in short.lower() for b in BANNED) or not short:
        short = SHORT[lang]
    assert len(it.get("title") or "") <= 30 and len(short) <= 80
    st, d = http("PUT", f"{PB}/{PKG}/edits/{eid}/listings/{lang}", ptok,
                 {"language": lang, "title": it.get("title"), "shortDescription": short, "fullDescription": full})
    print("PUT", lang, st, flush=True); assert st == 200, d
st, d = http("POST", f"{PB}/{PKG}/edits/{eid}:validate", ptok, {})
print("VALIDATE", st, flush=True); assert st == 200, d
for a in range(6):
    st, d = http("POST", f"{PB}/{PKG}/edits/{eid}:commit?changesNotSentForReview=false", ptok, {})
    print("COMMIT_SEND", st, a, flush=True)
    if st == 200: break
    time.sleep(15)
assert st == 200, d

# independent read-back
eid2 = open_edit()
st, lst2 = http("GET", f"{PB}/{PKG}/edits/{eid2}/listings", ptok); assert st == 200
for it in lst2.get("listings") or []:
    f = it.get("fullDescription") or ""; low = f.lower()
    counts = {"crypto": low.count("crypto"), "pi_coin": low.count("pi coin"),
              "black_market": low.count("black market"), "black_ar": f.count("السوق السوداء"),
              "subscription": low.count("subscription"), "sub_ar": f.count("اشتراك"),
              "price_m": f.count(M), "price_y": f.count(Y), "len": len(f)}
    print("READBACK", it["language"], counts, "short=", it.get("shortDescription"), flush=True)
    assert counts["crypto"] == 0 and counts["pi_coin"] == 0 and counts["black_market"] == 0 and counts["black_ar"] == 0
    assert (counts["subscription"] > 0 or counts["sub_ar"] > 0) and counts["price_m"] > 0 and counts["price_y"] > 0
http("DELETE", f"{PB}/{PKG}/edits/{eid2}", ptok)
print("PLAY_FIX_OK", flush=True)

# ---- Apple: editable version localizations ----
try:
    atok = R.fresh_tok(); A = "https://api.appstoreconnect.apple.com/v1"
    st, d = http("GET", f"{A}/apps?filter[bundleId]={PKG}&limit=5", atok)
    app = (d.get("data") or [{}])[0]; aid = app.get("id")
    print("APPLE_APP", st, aid, (app.get("attributes") or {}).get("bundleId"), flush=True)
    assert (app.get("attributes") or {}).get("bundleId") == PKG
    # apple subscription US prices (best effort, real values only)
    am = ay = None
    st, groups = http("GET", f"{A}/apps/{aid}/subscriptionGroups?limit=10", atok)
    for g in groups.get("data", []):
        st, subs2 = http("GET", f"{A}/subscriptionGroups/{g['id']}/subscriptions?limit=50", atok)
        for sub in subs2.get("data", []):
            at = sub.get("attributes") or {}
            st, pr = http("GET", f"{A}/subscriptions/{sub['id']}/prices?filter[territory]=USA&include=subscriptionPricePoint&limit=20", atok)
            inc = {x["id"]: x for x in pr.get("included", [])}
            vals = []
            for row in pr.get("data", []):
                pp = ((row.get("relationships") or {}).get("subscriptionPricePoint") or {}).get("data") or {}
                node = inc.get(pp.get("id"), {})
                cp = (node.get("attributes") or {}).get("customerPrice")
                if cp: vals.append(cp)
            print("APPLE_SUB", at.get("productId"), at.get("subscriptionPeriod"), "prices_status", st, "usa", vals, flush=True)
            if vals:
                if at.get("subscriptionPeriod") == "ONE_MONTH": am = vals[0]
                if at.get("subscriptionPeriod") == "ONE_YEAR": ay = vals[0]
    print("APPLE_PRICES", am, ay, flush=True)
    if am and ay:
        sub_en = f"Subscription: an optional premium subscription is available for {float(am):.2f} USD per month or {float(ay):.2f} USD per year. Prices may vary by country. The subscription renews automatically unless you cancel it at least 24 hours before the renewal date. You can manage or cancel your subscription at any time in your Apple ID account settings."
        sub_ar = f"الاشتراك: يتوفر اشتراك مميز اختياري بسعر {float(am):.2f} دولار شهريًا أو {float(ay):.2f} دولار سنويًا، وقد تختلف الأسعار حسب البلد. يتجدد الاشتراك تلقائيًا ما لم تلغه قبل موعد التجديد بـ24 ساعة على الأقل. يمكنك إدارة الاشتراك أو إلغاؤه في أي وقت من إعدادات حساب Apple ID."
    else:
        sub_en = "Subscription: an optional premium subscription is available; the price is shown in the app before you buy. The subscription renews automatically unless you cancel it at least 24 hours before the renewal date. You can manage or cancel your subscription at any time in your Apple ID account settings."
        sub_ar = "الاشتراك: يتوفر اشتراك مميز اختياري، ويظهر السعر في التطبيق قبل الشراء. يتجدد الاشتراك تلقائيًا ما لم تلغه قبل موعد التجديد بـ24 ساعة على الأقل. يمكنك إدارة الاشتراك أو إلغاؤه في أي وقت من إعدادات حساب Apple ID."
    def apple_text(lang):
        base = AR if lang.startswith("ar") else EN
        # swap Play subscription paragraph for Apple one
        base = re.sub(r"(Subscription:|الاشتراك:).*?(?=\n\n(?:Contact:|للتواصل:))",
                      (sub_ar if lang.startswith("ar") else sub_en) + "\n", base, flags=re.S)
        return base
    st, vers = http("GET", f"{A}/apps/{aid}/appStoreVersions?limit=10", atok)
    editable = {"PREPARE_FOR_SUBMISSION", "REJECTED", "DEVELOPER_REJECTED", "METADATA_REJECTED", "INVALID_BINARY"}
    for v in vers.get("data", []):
        va = v.get("attributes") or {}
        print("APPLE_VERSION", va.get("versionString"), va.get("appStoreState"), v["id"], flush=True)
        if va.get("appStoreState") not in editable:
            continue
        st, locs = http("GET", f"{A}/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=20", atok)
        for loc in locs.get("data", []):
            la = loc.get("attributes") or {}; lang = la.get("locale") or ""
            desc = la.get("description") or ""
            print("APPLE_LOC_BEFORE", lang, "crypto=", desc.lower().count("crypto"),
                  "black=", desc.lower().count("black market") + desc.count("السوق السوداء"),
                  "sub=", desc.lower().count("subscription") + desc.count("اشتراك"), flush=True)
            new_desc = apple_text(lang)
            kw = ",".join([k for k in (la.get("keywords") or "").split(",") if k.strip().lower() not in ("coin", "crypto")])
            body = {"data": {"type": "appStoreVersionLocalizations", "id": loc["id"],
                             "attributes": {"description": new_desc, "keywords": kw}}}
            st, d = http("PATCH", f"{A}/appStoreVersionLocalizations/{loc['id']}", atok, body)
            print("APPLE_PATCH", lang, st, flush=True); assert st == 200, json.dumps(d)[:600]
        # read-back
        st, locs2 = http("GET", f"{A}/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=20", atok)
        for loc in locs2.get("data", []):
            la = loc.get("attributes") or {}; desc = la.get("description") or ""
            counts = {"crypto": desc.lower().count("crypto"), "black": desc.lower().count("black market") + desc.count("السوق السوداء"),
                      "sub": desc.lower().count("subscription") + desc.count("اشتراك")}
            print("APPLE_READBACK", la.get("locale"), counts, "kw=", la.get("keywords"), flush=True)
            assert counts["crypto"] == 0 and counts["black"] == 0 and counts["sub"] > 0
        print("APPLE_FIX_OK", va.get("versionString"), va.get("appStoreState"), flush=True)
except AssertionError:
    raise
except Exception as e:
    print("APPLE_ERROR", repr(e)[:500], flush=True)
    raise
print("FIX_OK", flush=True)
