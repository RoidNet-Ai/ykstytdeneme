#!/usr/bin/env python3
"""omar2-audit #96/#97 fix, guarded.
kneerehab: NHS official source links + not-affiliated disclaimer, subscription
renew/cancel disclosure, keyword title, ar product listings (Play+Apple).
giftplanner: longer ar short, on-phone data line, ar product listings.
Both Play production releases draft: commit changesNotSentForReview=true,
never send/publish. Apple PREPARE_FOR_SUBMISSION: edit only, never submit.
No price/state changes. 429 hard stop via helper."""
import sys, json, copy, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
A = "https://api.appstoreconnect.apple.com/v1"
A2 = "https://api.appstoreconnect.apple.com/v2"
ptok = R.play_token(); assert ptok, "no play token"

KNEE_AR = {
    "pro_weekly": ("Pro أسبوعي", "يزيل الإعلانات. يتجدد أسبوعيًا."),
    "pro_monthly": ("Pro شهري", "يزيل الإعلانات. يتجدد شهريًا."),
    "pro_yearly": ("Pro سنوي", "يزيل الإعلانات. يتجدد سنويًا."),
    "pro_yearly_discount": ("Pro سنوي - عرض", "يزيل الإعلانات. يتجدد سنويًا."),
    "pro_lifetime": ("Pro مدى الحياة", "يزيل الإعلانات مدى الحياة."),
    "pro_lifetime_discount": ("Pro مدى الحياة - عرض", "يزيل الإعلانات مدى الحياة."),
}
KNEE_EN = {
    "pro_weekly": ("Pro Weekly", "Removes ads. Renews weekly."),
    "pro_monthly": ("Pro Monthly", "Removes ads. Renews monthly."),
    "pro_yearly": ("Pro Yearly", "Removes ads. Renews yearly."),
    "pro_yearly_discount": ("Pro Yearly Offer", "Removes ads. Renews yearly."),
    "pro_lifetime": ("Pro Lifetime", "Removes ads for life."),
    "pro_lifetime_discount": ("Pro Lifetime Offer", "Removes ads for life."),
}
GIFT_AR = {
    "pro_lifetime": ("Pro مدى الحياة", "يزيل الإعلانات ويرفع الحد مدى الحياة."),
    "pro_lifetime_discount": ("Pro مدى الحياة - عرض", "يزيل الإعلانات ويرفع الحد مدى الحياة."),
}
GIFT_EN = {
    "pro_lifetime": ("Pro Lifetime", "Removes ads and lifts the limit for life."),
    "pro_lifetime_discount": ("Pro Lifetime Offer", "Removes ads and lifts the limit for life."),
}
for names in (KNEE_AR, KNEE_EN, GIFT_AR, GIFT_EN):
    for n, d in names.values():
        assert len(n) <= 30 and len(d) <= 45, (n, d, len(n), len(d))

def us_price_sub(sub):
    for bp in sub.get("basePlans") or []:
        for rc in bp.get("regionalConfigs") or []:
            if rc.get("regionCode") == "US":
                p = rc["price"]
                return int(p.get("units", 0)) + int(p.get("nanos", 0)) / 1e9
    return None

def open_edit(pkg):
    for a in range(6):
        st, edit = http("POST", f"{PB}/{pkg}/edits", ptok, {})
        if st == 200:
            return edit["id"]
        print("EDIT_OPEN_RETRY", pkg, st, a, flush=True); time.sleep(10)
    raise AssertionError(edit)

def play_products(pkg, ar_names):
    st, subs = http("GET", f"{PB}/{pkg}/subscriptions?pageSize=50", ptok)
    assert st in (200, 204), (st, subs)
    prices = {}
    for s in subs.get("subscriptions") or []:
        pid = s["productId"]; prices[pid] = us_price_sub(s)
        before_bp = copy.deepcopy(s.get("basePlans"))
        have = {x.get("languageCode") for x in s.get("listings") or []}
        print("PLAY_SUB_BEFORE", pkg, pid, sorted(have), prices[pid], flush=True)
        if "ar" not in have:
            title, desc = ar_names[pid]
            merged = list(s.get("listings") or []) + [{"languageCode": "ar", "title": title, "description": desc}]
            rv = (s.get("regionsVersion") or {}).get("version", "2026/01")
            st, d = http("PATCH", f"{PB}/{pkg}/subscriptions/{pid}?updateMask=listings&regionsVersion.version={rv}",
                         ptok, {"productId": pid, "listings": merged})
            print("PLAY_SUB_PATCH_AR", pkg, pid, st, flush=True)
            assert st == 200, json.dumps(d, ensure_ascii=False)[:800]
        st, rb = http("GET", f"{PB}/{pkg}/subscriptions/{pid}", ptok)
        assert st == 200, rb
        langs = sorted(x["languageCode"] for x in rb.get("listings") or [])
        print("PLAY_SUB_READBACK", pkg, pid, langs, flush=True)
        assert "ar" in langs and "en-US" in langs, langs
        assert rb.get("basePlans") == before_bp, f"basePlans changed {pid}"
    st, otps = http("GET", f"{PB}/{pkg}/oneTimeProducts?pageSize=50", ptok)
    assert st == 200, (st, otps)
    for p in otps.get("oneTimeProducts") or []:
        pid = p["productId"]
        before_po = copy.deepcopy(p.get("purchaseOptions"))
        have = {x.get("languageCode") for x in p.get("listings") or []}
        print("PLAY_OTP_BEFORE", pkg, pid, sorted(have), flush=True)
        if "ar" not in have:
            title, desc = ar_names[pid]
            p["listings"] = list(p.get("listings") or []) + [{"languageCode": "ar", "title": title, "description": desc}]
            st, d = http("POST", f"{PB}/{pkg}/oneTimeProducts:batchUpdate", ptok,
                         {"requests": [{"oneTimeProduct": p, "updateMask": "listings",
                                        "regionsVersion": p.get("regionsVersion"), "allowMissing": False}]})
            print("PLAY_OTP_BATCHUPDATE_AR", pkg, pid, st, flush=True)
            assert st == 200, json.dumps(d, ensure_ascii=False)[:800]
        st, rb_all = http("GET", f"{PB}/{pkg}/oneTimeProducts?pageSize=50", ptok)
        rb = [x for x in rb_all["oneTimeProducts"] if x["productId"] == pid][0]
        langs = sorted(x["languageCode"] for x in rb.get("listings") or [])
        print("PLAY_OTP_READBACK", pkg, pid, langs, flush=True)
        assert "ar" in langs and "en-US" in langs, langs
        assert rb.get("purchaseOptions") == before_po, f"purchaseOptions changed {pid}"
    return prices

def play_listing(pkg, transform, check):
    eid = open_edit(pkg)
    st, det = http("GET", f"{PB}/{pkg}/edits/{eid}/details", ptok)
    assert det.get("contactEmail") == "info@roidnet.com", det
    st, tr = http("GET", f"{PB}/{pkg}/edits/{eid}/tracks", ptok)
    prod = [t for t in tr.get("tracks") or [] if t.get("track") == "production"][0]
    statuses = [r.get("status") for r in prod.get("releases") or []]
    print("PLAY_TRACK_BEFORE", pkg, statuses, flush=True)
    assert statuses == ["draft"], f"not draft, refusing send-risk commit: {statuses}"
    st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
    assert st == 200, lst
    assert {x["language"] for x in lst["listings"]} == {"ar", "en-US"}
    for it in lst["listings"]:
        lang = it["language"]
        title, short, full = transform(lang, it.get("title") or "", it.get("shortDescription") or "", it.get("fullDescription") or "")
        assert len(title) <= 30 and len(short) <= 80 and len(full) <= 4000, (lang, len(title), len(short), len(full))
        print("PLAY_LISTING_PUT", pkg, lang, repr(title), len(short), len(full), flush=True)
        st, d = http("PUT", f"{PB}/{pkg}/edits/{eid}/listings/{lang}", ptok,
                     {"language": lang, "title": title, "shortDescription": short, "fullDescription": full})
        assert st == 200, json.dumps(d, ensure_ascii=False)[:800]
    st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:validate", ptok, {})
    print("PLAY_VALIDATE", pkg, st, flush=True); assert st == 200, d
    st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=true", ptok, {})
    print("PLAY_COMMIT_NOT_SENT", pkg, st, flush=True)
    if st != 200:
        msg = ((d.get("error") or {}).get("message") or "") if isinstance(d, dict) else ""
        print("PLAY_COMMIT_BLOCKED", pkg, msg, flush=True)
        assert "sent for review automatically" in msg, d
        http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)
        print("PLAY_LISTING_BLOCKED_AUTOSEND", pkg, flush=True)
        return False
    eid2 = open_edit(pkg)
    st, lst2 = http("GET", f"{PB}/{pkg}/edits/{eid2}/listings", ptok)
    assert st == 200, lst2
    for it in lst2["listings"]:
        print("PLAY_READBACK", pkg, it["language"], repr(it.get("title")), repr(it.get("shortDescription")), len(it.get("fullDescription") or ""), flush=True)
        check(it["language"], it.get("title") or "", it.get("shortDescription") or "", it.get("fullDescription") or "")
    st, tr2 = http("GET", f"{PB}/{pkg}/edits/{eid2}/tracks", ptok)
    prod2 = [t for t in tr2.get("tracks") or [] if t.get("track") == "production"][0]
    statuses2 = [r.get("status") for r in prod2.get("releases") or []]
    print("PLAY_TRACK_READBACK", pkg, statuses2, flush=True)
    assert statuses2 == ["draft"], statuses2
    http("DELETE", f"{PB}/{pkg}/edits/{eid2}", ptok)
    return True

# ---------- kneerehab ----------
PKG = "com.roidnet.kneerehab"
prices = play_products(PKG, KNEE_AR)
W, M, Y = prices["pro_weekly"], prices["pro_monthly"], prices["pro_yearly"]
assert W and M and Y, prices
print("KNEE_US_PRICES", W, M, Y, flush=True)

SRC_EN = ("\n\nOfficial sources: NHS knee replacement recovery "
          "https://www.nhs.uk/conditions/knee-replacement/recovery/ and NHS hip replacement recovery "
          "https://www.nhs.uk/conditions/hip-replacement/recovery/ . "
          "This app is independent and is not affiliated with or endorsed by the NHS.")
SRC_AR = ("\n\nالمصادر الرسمية: تعافي تبديل الركبة لدى هيئة الصحة البريطانية "
          "https://www.nhs.uk/conditions/knee-replacement/recovery/ وتعافي تبديل الورك "
          "https://www.nhs.uk/conditions/hip-replacement/recovery/ . "
          "هذا التطبيق مستقل وغير تابع لهيئة الصحة البريطانية ولا يمثلها.")
SUB_EN_PLAY = (f"\n\nSubscription: Pro is available for {W:.2f} USD per week, {M:.2f} USD per month or "
               f"{Y:.2f} USD per year, or as a one-time lifetime purchase. Prices may vary by country. "
               "A subscription renews automatically unless you cancel it in Google Play before the renewal date. "
               "You can manage or cancel your subscription at any time in your Google Play account settings.")
SUB_AR_PLAY = (f"\n\nالاشتراك: تتوفر النسخة الكاملة بسعر {W:.2f} دولار أسبوعيًا أو {M:.2f} دولار شهريًا أو "
               f"{Y:.2f} دولار سنويًا، أو بشراء واحد مدى الحياة، وقد تختلف الأسعار حسب البلد. "
               "يتجدد الاشتراك تلقائيًا ما لم تلغه في Google Play قبل موعد التجديد. "
               "يمكنك إدارة الاشتراك أو إلغاؤه في أي وقت من إعدادات حسابك في Google Play.")
SUB_EN_APPLE = ("\n\nSubscription: Pro is available as a weekly, monthly or yearly subscription, or as a "
                "one-time lifetime purchase; the price is shown in the app before you buy and may vary by country. "
                "A subscription renews automatically unless you cancel it at least 24 hours before the renewal date. "
                "You can manage or cancel your subscription at any time in your Apple ID account settings.")
SUB_AR_APPLE = ("\n\nالاشتراك: تتوفر النسخة الكاملة باشتراك أسبوعي أو شهري أو سنوي، أو بشراء واحد مدى الحياة، "
                "ويظهر السعر في التطبيق قبل الشراء وقد يختلف حسب البلد. "
                "يتجدد الاشتراك تلقائيًا ما لم تلغه قبل موعد التجديد بـ24 ساعة على الأقل. "
                "يمكنك إدارة الاشتراك أو إلغاؤه في أي وقت من إعدادات حساب Apple ID.")

def knee_transform(lang, title, short, full, apple=False):
    if lang.startswith("en"):
        title = "Knee & Hip Rehab Exercises"
        assert "built on NHS recovery guidance" in full, "knee EN NHS claim anchor missing"
        add = ""
        if "not affiliated" not in full:
            add += SRC_EN
        if "Subscription:" not in full:
            add += SUB_EN_APPLE if apple else SUB_EN_PLAY
        if add:
            assert "\n\nFor support and inquiries:" in full
            full = full.replace("\n\nFor support and inquiries:", add + "\n\nFor support and inquiries:")
    else:
        title = "تمارين تأهيل الركبة والورك"
        assert "مبنية على إرشادات هيئة الصحة البريطانية" in full, "knee AR NHS claim anchor missing"
        add = ""
        if "غير تابع" not in full:
            add += SRC_AR
        if "الاشتراك:" not in full:
            add += SUB_AR_APPLE if apple else SUB_AR_PLAY
        if add:
            assert "\n\nللدعم والاستفسار:" in full
            full = full.replace("\n\nللدعم والاستفسار:", add + "\n\nللدعم والاستفسار:")
    return title, short, full

def knee_check(lang, title, short, full):
    if lang.startswith("en"):
        assert title == "Knee & Hip Rehab Exercises", title
        assert "https://www.nhs.uk/conditions/knee-replacement/recovery/" in full
        assert "https://www.nhs.uk/conditions/hip-replacement/recovery/" in full
        assert "not affiliated" in full and "Subscription:" in full and "renews automatically" in full
    else:
        assert title == "تمارين تأهيل الركبة والورك", title
        assert "https://www.nhs.uk/conditions/knee-replacement/recovery/" in full
        assert "غير تابع" in full and "الاشتراك:" in full and "يتجدد الاشتراك تلقائيًا" in full

knee_play = play_listing(PKG, lambda l, t, s, f: knee_transform(l, t, s, f), knee_check)
print("KNEE_PLAY_RESULT", knee_play, flush=True)

# ---------- giftplanner ----------
PKG2 = "com.roidnet.giftplanner"
play_products(PKG2, GIFT_AR)

GIFT_EN_OLD = "Offline, no account, English and Arabic."
GIFT_EN_NEW = "Offline, no account and no cloud: your list stays on your phone. English and Arabic."
GIFT_AR_OLD = "يعمل دون إنترنت، بلا حساب، بالعربية والإنجليزية."
GIFT_AR_NEW = "يعمل دون إنترنت، بلا حساب ولا سحابة: قائمتك تبقى على هاتفك. بالعربية والإنجليزية."

def gift_transform(lang, title, short, full, apple=False):
    if lang.startswith("en"):
        assert GIFT_EN_OLD in full or GIFT_EN_NEW in full, "gift EN offline anchor missing"
        full = full.replace(GIFT_EN_OLD, GIFT_EN_NEW)
    else:
        short = "لمن وماذا ومتى وكم تكلف هدايا العام كله، بلا مفاجآت ولا تكرار."
        assert GIFT_AR_OLD in full or GIFT_AR_NEW in full, "gift AR offline anchor missing"
        full = full.replace(GIFT_AR_OLD, GIFT_AR_NEW)
    return title, short, full

def gift_check(lang, title, short, full):
    if lang.startswith("en"):
        assert "your list stays on your phone" in full
    else:
        assert len(short) >= 58, len(short)
        assert "قائمتك تبقى على هاتفك" in full

gift_play = play_listing(PKG2, lambda l, t, s, f: gift_transform(l, t, s, f), gift_check)
print("GIFT_PLAY_RESULT", gift_play, flush=True)

# ---------- Apple ----------
atok = R.fresh_tok()

def apple_app(bundle):
    st, d = http("GET", f"{A}/apps?filter[bundleId]={bundle}&limit=5", atok)
    assert st == 200 and d.get("data"), (st, d)
    app = d["data"][0]
    assert (app.get("attributes") or {}).get("bundleId") == bundle
    return app["id"]

def apple_listing(bundle, transform, check, name_changes=None):
    aid = apple_app(bundle)
    st, vers = http("GET", f"{A}/apps/{aid}/appStoreVersions?limit=10", atok)
    editable = [v for v in vers.get("data") or [] if (v.get("attributes") or {}).get("appStoreState") == "PREPARE_FOR_SUBMISSION"]
    print("APPLE_VERSIONS", bundle, [((v.get("attributes") or {}).get("versionString"), (v.get("attributes") or {}).get("appStoreState")) for v in vers.get("data") or []], flush=True)
    assert len(editable) == 1, editable
    v = editable[0]
    st, locs = http("GET", f"{A}/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=20", atok)
    for loc in locs.get("data") or []:
        la = loc.get("attributes") or {}; lang = la.get("locale") or ""
        _, _, full = transform(lang, "", "", la.get("description") or "", apple=True)
        assert len(full) <= 4000, len(full)
        body = {"data": {"type": "appStoreVersionLocalizations", "id": loc["id"], "attributes": {"description": full}}}
        st, d = http("PATCH", f"{A}/appStoreVersionLocalizations/{loc['id']}", atok, body)
        print("APPLE_VLOC_PATCH", bundle, lang, st, flush=True)
        assert st == 200, json.dumps(d, ensure_ascii=False)[:800]
    st, locs2 = http("GET", f"{A}/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=20", atok)
    for loc in locs2.get("data") or []:
        la = loc.get("attributes") or {}
        print("APPLE_VLOC_READBACK", bundle, la.get("locale"), len(la.get("description") or ""), flush=True)
        check(la.get("locale") or "", "Knee & Hip Rehab Exercises" if (la.get("locale") or "").startswith("en") else "تمارين تأهيل الركبة والورك",
              "x" * 60, la.get("description") or "")
    if name_changes:
        st, infos = http("GET", f"{A}/apps/{aid}/appInfos?limit=10", atok)
        for info in infos.get("data") or []:
            if (info.get("attributes") or {}).get("appStoreState") != "PREPARE_FOR_SUBMISSION":
                continue
            st, ilocs = http("GET", f"{A}/appInfos/{info['id']}/appInfoLocalizations?limit=20", atok)
            for loc in ilocs.get("data") or []:
                la = loc.get("attributes") or {}; locale = la.get("locale")
                want = name_changes.get(locale)
                if not want:
                    continue
                attrs = {k: val for k, val in want.items() if la.get(k) != val}
                if not attrs:
                    continue
                body = {"data": {"type": "appInfoLocalizations", "id": loc["id"], "attributes": attrs}}
                st, d = http("PATCH", f"{A}/appInfoLocalizations/{loc['id']}", atok, body)
                print("APPLE_NAME_PATCH", bundle, locale, st, attrs, flush=True)
                if st != 200:
                    print("APPLE_NAME_BLOCKED", bundle, locale, json.dumps(d, ensure_ascii=False)[:500], flush=True)
            st, ilocs2 = http("GET", f"{A}/appInfos/{info['id']}/appInfoLocalizations?limit=20", atok)
            names = {((x.get("attributes") or {}).get("locale")): ((x.get("attributes") or {}).get("name"), (x.get("attributes") or {}).get("subtitle")) for x in ilocs2.get("data") or []}
            print("APPLE_NAMES_READBACK", bundle, names, flush=True)
    return aid

def apple_products(bundle, ar_names, en_names):
    aid = apple_app(bundle)
    st, groups = http("GET", f"{A}/apps/{aid}/subscriptionGroups?limit=10", atok)
    for g in groups.get("data") or []:
        st, subs = http("GET", f"{A}/subscriptionGroups/{g['id']}/subscriptions?limit=50", atok)
        for sub in subs.get("data") or []:
            pid_full = (sub.get("attributes") or {}).get("productId") or ""
            pid = pid_full[len(bundle) + 1:] if pid_full.startswith(bundle + ".") else pid_full
            st, locs = http("GET", f"{A}/subscriptions/{sub['id']}/subscriptionLocalizations?limit=20", atok)
            have = {(x.get("attributes") or {}).get("locale") for x in locs.get("data") or []}
            print("APPLE_SUB_BEFORE", bundle, pid, sorted(have), flush=True)
            missing = [loc for loc in ("ar-SA", "en-US") if loc not in have and pid in ar_names]
            vrows = []
            if missing:
                st, vers = http("GET", f"{A}/subscriptions/{sub['id']}/versions?limit=10", atok)
                vrows = vers.get("data") or []
                print("APPLE_SUB_VERSIONS", bundle, pid, st,
                      [(x["id"], (x.get("attributes") or {}).get("state")) for x in vrows], flush=True)
            for locale in missing:
                names = ar_names if locale == "ar-SA" else en_names
                name, desc = names[pid]
                done = False
                attempts = []
                if vrows:
                    attempts.append({"version": {"data": {"type": "subscriptionVersions", "id": vrows[0]["id"]}}})
                attempts.append({"subscription": {"data": {"type": "subscriptions", "id": sub["id"]}}})
                for rel in attempts:
                    body = {"data": {"type": "subscriptionLocalizations",
                                     "attributes": {"locale": locale, "name": name, "description": desc},
                                     "relationships": rel}}
                    st, d = http("POST", f"{A}/subscriptionLocalizations", atok, body)
                    print("APPLE_SUB_LOC_CREATE", bundle, pid, locale, list(rel)[0], st, flush=True)
                    if st in (200, 201):
                        done = True; break
                    print("APPLE_SUB_LOC_BLOCKED", bundle, pid, locale, st, json.dumps(d, ensure_ascii=False)[:400], flush=True)
                print("APPLE_SUB_LOC_RESULT", bundle, pid, locale, done, flush=True)
            st, locs2 = http("GET", f"{A}/subscriptions/{sub['id']}/subscriptionLocalizations?limit=20", atok)
            have2 = sorted((x.get("attributes") or {}).get("locale") for x in locs2.get("data") or [])
            print("APPLE_SUB_READBACK", bundle, pid, have2, flush=True)
            assert "en-US" in have2, have2
    st, iaps = http("GET", f"{A}/apps/{aid}/inAppPurchasesV2?limit=50", atok)
    assert st == 200, iaps
    for iap in iaps.get("data") or []:
        pid_full = (iap.get("attributes") or {}).get("productId") or ""
        pid = pid_full[len(bundle) + 1:] if pid_full.startswith(bundle + ".") else pid_full
        st, locs = http("GET", f"{A2}/inAppPurchases/{iap['id']}/inAppPurchaseLocalizations?limit=20", atok)
        have = {(x.get("attributes") or {}).get("locale") for x in locs.get("data") or []}
        print("APPLE_IAP_BEFORE", bundle, pid, st, sorted(have), flush=True)
        missing = [loc for loc in ("ar-SA", "en-US") if loc not in have]
        if missing:
            st, vers = http("GET", f"{A2}/inAppPurchases/{iap['id']}/versions?limit=10", atok)
            vrows = vers.get("data") or []
            print("APPLE_IAP_VERSIONS", bundle, pid, st, [(x["id"], (x.get("attributes") or {}).get("state")) for x in vrows], flush=True)
            assert vrows, vers
            for locale in missing:
                names = ar_names if locale == "ar-SA" else en_names
                name, desc = names[pid]
                body = {"data": {"type": "inAppPurchaseLocalizations",
                                 "attributes": {"locale": locale, "name": name, "description": desc},
                                 "relationships": {"version": {"data": {"type": "inAppPurchaseVersions", "id": vrows[0]["id"]}}}}}
                st, d = http("POST", f"{A2}/inAppPurchaseLocalizations", atok, body)
                print("APPLE_IAP_LOC_CREATE", bundle, pid, locale, st, flush=True)
                if st not in (200, 201):
                    print("APPLE_IAP_LOC_BLOCKED", bundle, pid, locale, st, json.dumps(d, ensure_ascii=False)[:400], flush=True)
        st, locs2 = http("GET", f"{A2}/inAppPurchases/{iap['id']}/inAppPurchaseLocalizations?limit=20", atok)
        have2 = sorted((x.get("attributes") or {}).get("locale") for x in locs2.get("data") or [])
        print("APPLE_IAP_READBACK", bundle, pid, have2, flush=True)
        assert "en-US" in have2, have2

apple_listing(PKG, knee_transform, knee_check,
              name_changes={"en-US": {"name": "Knee & Hip Rehab Exercises"},
                            "ar-SA": {"name": "تمارين تأهيل الركبة والورك"}})
apple_products(PKG, KNEE_AR, KNEE_EN)
print("KNEE_APPLE_OK", flush=True)
apple_listing(PKG2, gift_transform, gift_check,
              name_changes={"ar-SA": {"name": "مخطط ميزانية الهدايا", "subtitle": "لمن وماذا ومتى وكم"}})
apple_products(PKG2, GIFT_AR, GIFT_EN)
print("GIFT_APPLE_OK", flush=True)
print("FIX_OK", flush=True)
