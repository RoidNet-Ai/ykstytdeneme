#!/usr/bin/env python3
"""omar2-audit #94/#95 fix, guarded.
citation: Five->Eight title (Play+Apple), qualified privacy/network wording,
subscription disclosure with live Play US prices, Arabic short, ar product
listings (Play 6, Apple subs+IAPs).
coparenting: PDF/CSV export + on-device data wording, Arabic short,
ar product listings (Play 2, Apple IAPs).
Both Play production releases are draft: commit changesNotSentForReview=true,
never send/publish. Apple versions PREPARE_FOR_SUBMISSION: edit only, never
submit. No price/state changes: product purchaseOptions/basePlans compared.
429 hard stop via helper."""
import sys, json, copy, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
A = "https://api.appstoreconnect.apple.com/v1"
A2 = "https://api.appstoreconnect.apple.com/v2"
ptok = R.play_token(); assert ptok, "no play token"

AR_NAMES = {
    "pro_weekly": ("Pro أسبوعي", "يزيل الإعلانات ويرفع حد المصادر. يتجدد أسبوعيًا."),
    "pro_monthly": ("Pro شهري", "يزيل الإعلانات ويرفع حد المصادر. يتجدد شهريًا."),
    "pro_yearly": ("Pro سنوي", "يزيل الإعلانات ويرفع حد المصادر. يتجدد سنويًا."),
    "pro_yearly_discount": ("Pro سنوي - عرض", "يزيل الإعلانات ويرفع حد المصادر. يتجدد سنويًا."),
    "pro_lifetime": ("Pro مدى الحياة", "يزيل الإعلانات ويرفع الحد مدى الحياة."),
    "pro_lifetime_discount": ("Pro مدى الحياة - عرض", "يزيل الإعلانات ويرفع الحد مدى الحياة."),
}
EN_NAMES = {
    "pro_weekly": ("Pro Weekly", "Removes ads and lifts the source limit. Renews weekly."),
    "pro_monthly": ("Pro Monthly", "Removes ads and lifts the source limit. Renews monthly."),
    "pro_yearly": ("Pro Yearly", "Removes ads and lifts the source limit. Renews yearly."),
    "pro_yearly_discount": ("Pro Yearly Offer", "Removes ads and lifts the source limit. Renews yearly."),
    "pro_lifetime": ("Pro Lifetime", "Removes ads and lifts the limit for life."),
    "pro_lifetime_discount": ("Pro Lifetime Offer", "Removes ads and lifts the limit for life."),
}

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
    """Add ar listing to every sub/OTP missing it. Prices/states untouched."""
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
            merged = list(s.get("listings") or []) + [
                {"languageCode": "ar", "title": title, "description": desc}]
            rv = (s.get("regionsVersion") or {}).get("version", "2026/01")
            st, d = http("PATCH",
                         f"{PB}/{pkg}/subscriptions/{pid}?updateMask=listings"
                         f"&regionsVersion.version={rv}",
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
            p["listings"] = list(p.get("listings") or []) + [
                {"languageCode": "ar", "title": title, "description": desc}]
            st, d = http("POST", f"{PB}/{pkg}/oneTimeProducts:batchUpdate", ptok,
                         {"requests": [{"oneTimeProduct": p, "updateMask": "listings",
                                        "regionsVersion": p.get("regionsVersion"),
                                        "allowMissing": False}]})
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
        title, short, full = transform(lang, it.get("title") or "",
                                       it.get("shortDescription") or "",
                                       it.get("fullDescription") or "")
        assert len(title) <= 30 and len(short) <= 80 and len(full) <= 4000, (lang, len(title), len(short), len(full))
        print("PLAY_LISTING_PUT", pkg, lang, repr(title), len(short), len(full), flush=True)
        st, d = http("PUT", f"{PB}/{pkg}/edits/{eid}/listings/{lang}", ptok,
                     {"language": lang, "title": title,
                      "shortDescription": short, "fullDescription": full})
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
        print("PLAY_READBACK", pkg, it["language"], repr(it.get("title")),
              repr(it.get("shortDescription")), len(it.get("fullDescription") or ""), flush=True)
        check(it["language"], it.get("title") or "", it.get("shortDescription") or "",
              it.get("fullDescription") or "")
    st, tr2 = http("GET", f"{PB}/{pkg}/edits/{eid2}/tracks", ptok)
    prod2 = [t for t in tr2.get("tracks") or [] if t.get("track") == "production"][0]
    statuses2 = [r.get("status") for r in prod2.get("releases") or []]
    print("PLAY_TRACK_READBACK", pkg, statuses2, flush=True)
    assert statuses2 == ["draft"], statuses2
    http("DELETE", f"{PB}/{pkg}/edits/{eid2}", ptok)
    return True

# ---------- citation ----------
PKG = "com.roidnet.citation"
prices = play_products(PKG, AR_NAMES)
W, M, Y = prices["pro_weekly"], prices["pro_monthly"], prices["pro_yearly"]
assert W and M and Y, prices
print("CITATION_US_PRICES", W, M, Y, flush=True)

CIT_EN_OLD = "No account, no server, no analytics. The formatter and the library work offline; only a DOI or ISBN lookup touches the network."
CIT_EN_NEW = ("No account and no server for your sources, and no analytics of our own. "
              "The formatter and the library work offline. The network is used only for a DOI or ISBN lookup "
              "and for ads, including the rewarded video if you choose to watch it; the ad network handles its own data.")
CIT_AR_OLD = "لا حساب، ولا خادم، ولا تحليلات. المنسّق والمكتبة يعملان دون إنترنت، ولا يلمس الشبكة إلا البحث بالـ DOI أو الـ ISBN."
CIT_AR_NEW = ("لا حساب ولا خادم لمصادرك، ولا تحليلات خاصة بنا. يعمل المنسّق والمكتبة دون إنترنت، "
              "ولا تُستخدم الشبكة إلا للبحث بالـ DOI أو الـ ISBN وللإعلانات، ومنها فيديو المكافأة إن اخترت مشاهدته، "
              "وشبكة الإعلانات تدير بياناتها بنفسها.")
CIT_SUB_EN_PLAY = (f"\n\nSubscription: Pro is available for {W:.2f} USD per week, {M:.2f} USD per month or "
                   f"{Y:.2f} USD per year, or as a one-time lifetime purchase. Prices may vary by country. "
                   "A subscription renews automatically unless you cancel it in Google Play before the renewal date. "
                   "You can manage or cancel your subscription at any time in your Google Play account settings.")
CIT_SUB_AR_PLAY = (f"\n\nالاشتراك: تتوفر النسخة الكاملة بسعر {W:.2f} دولار أسبوعيًا أو {M:.2f} دولار شهريًا أو "
                   f"{Y:.2f} دولار سنويًا، أو بشراء واحد مدى الحياة، وقد تختلف الأسعار حسب البلد. "
                   "يتجدد الاشتراك تلقائيًا ما لم تلغه في Google Play قبل موعد التجديد. "
                   "يمكنك إدارة الاشتراك أو إلغاؤه في أي وقت من إعدادات حسابك في Google Play.")
CIT_SUB_EN_APPLE = ("\n\nSubscription: Pro is available as a weekly, monthly or yearly subscription, or as a "
                    "one-time lifetime purchase; the price is shown in the app before you buy and may vary by country. "
                    "A subscription renews automatically unless you cancel it at least 24 hours before the renewal date. "
                    "You can manage or cancel your subscription at any time in your Apple ID account settings.")
CIT_SUB_AR_APPLE = ("\n\nالاشتراك: تتوفر النسخة الكاملة باشتراك أسبوعي أو شهري أو سنوي، أو بشراء واحد مدى الحياة، "
                    "ويظهر السعر في التطبيق قبل الشراء وقد يختلف حسب البلد. "
                    "يتجدد الاشتراك تلقائيًا ما لم تلغه قبل موعد التجديد بـ24 ساعة على الأقل. "
                    "يمكنك إدارة الاشتراك أو إلغاؤه في أي وقت من إعدادات حساب Apple ID.")

def cit_transform(lang, title, short, full, apple=False):
    if lang.startswith("en"):
        title = "Citation Builder: Eight Styles"
        assert CIT_EN_OLD in full or CIT_EN_NEW in full, "citation EN privacy sentence not found"
        full = full.replace(CIT_EN_OLD, CIT_EN_NEW)
        full = full.replace("- Arabic and English, offline",
                            "- Arabic and English; the formatter works offline")
        sub = CIT_SUB_EN_APPLE if apple else CIT_SUB_EN_PLAY
        if "Subscription:" not in full:
            full = full.replace("\n\nFor support and inquiries:", sub + "\n\nFor support and inquiries:")
    else:
        short = "مرجع واستشهاد في المتن وقائمة مراجع، بثمانية أنماط جاهزة."
        assert CIT_AR_OLD in full or CIT_AR_NEW in full, "citation AR privacy sentence not found"
        full = full.replace(CIT_AR_OLD, CIT_AR_NEW)
        full = full.replace("- العربية والإنجليزية، دون إنترنت",
                            "- العربية والإنجليزية، والمنسّق يعمل دون إنترنت")
        sub = CIT_SUB_AR_APPLE if apple else CIT_SUB_AR_PLAY
        if "الاشتراك:" not in full:
            full = full.replace("\n\nللدعم والاستفسار:", sub + "\n\nللدعم والاستفسار:")
    return title, short, full

def cit_check(lang, title, short, full):
    assert "Five Styles" not in title and "only a DOI or ISBN lookup touches the network" not in full
    assert "ولا يلمس الشبكة إلا البحث" not in full
    if lang.startswith("en"):
        assert title == "Citation Builder: Eight Styles" and "eight styles" in full.lower()
        assert "rewarded video if you choose" in full and "Subscription:" in full
    else:
        assert "ثمانية" in title and len(short) >= 55
        assert "فيديو المكافأة إن اخترت" in full and "الاشتراك:" in full

cit_play = play_listing(PKG, lambda l, t, s, f: cit_transform(l, t, s, f), cit_check)
print("CITATION_PLAY_RESULT", cit_play, flush=True)

# ---------- coparenting ----------
PKG2 = "com.roidnet.coparenting"
co_ar = {k: ("Pro مدى الحياة" if k == "pro_lifetime" else "Pro مدى الحياة - عرض",
             "يزيل الإعلانات ويرفع حد السجلات مدى الحياة.") for k in
         ("pro_lifetime", "pro_lifetime_discount")}
play_products(PKG2, co_ar)

CO_EN_EXPORT_OLD = "The timeline exports as a file, which is what a mediator or a lawyer asks for and what nobody can reconstruct from messages six months later."
CO_EN_EXPORT_NEW = "The timeline exports as a PDF or CSV file, the kind of record a mediator or a lawyer asks for and nobody can reconstruct from messages six months later."
CO_EN_OFF_OLD = "Offline, no account, English and Arabic. It holds 20 records as it stands; the one-time Pro unlock removes the ads and lifts that limit."
CO_EN_OFF_NEW = ("Your records work offline, with no account, in English and Arabic. They stay on your phone and are "
                 "not sent to a server, because custody time, expenses and disagreements are not things to share. "
                 "The network is used only for ads. It holds 20 records as it stands; the one-time Pro unlock "
                 "removes the ads and lifts that limit.")
CO_AR_EXPORT_OLD = "يُصدَّر الخط الزمني ملفاً، وهو ما يطلبه الوسيط أو المحامي، وما لا يستطيع أحد إعادة تركيبه من الرسائل بعد ستة أشهر."
CO_AR_EXPORT_NEW = "يُصدَّر الخط الزمني ملف PDF أو CSV، وهو ما يطلبه الوسيط أو المحامي، وما لا يستطيع أحد إعادة بنائه من الرسائل بعد ستة أشهر."
CO_AR_OFF_OLD = "يعمل دون إنترنت، بلا حساب، بالعربية والإنجليزية. يحفظ 20 سجلاً كما هو، وفتح Pro لمرة واحدة يزيل الإعلانات ويرفع ذلك الحد."
CO_AR_OFF_NEW = ("تعمل سجلاتك دون إنترنت وبلا حساب، بالعربية والإنجليزية، وتبقى على هاتفك ولا تُرسَل إلى خادم، "
                 "لأن وقت الحضانة والمصاريف والخلافات ليست مما يُشارَك. ولا تُستخدم الشبكة إلا للإعلانات. "
                 "يحفظ 20 سجلاً كما هو، وفتح Pro لمرة واحدة يزيل الإعلانات ويرفع ذلك الحد.")

def co_transform(lang, title, short, full, apple=False):
    if lang.startswith("en"):
        assert CO_EN_EXPORT_OLD in full or CO_EN_EXPORT_NEW in full
        assert CO_EN_OFF_OLD in full or CO_EN_OFF_NEW in full
        full = full.replace(CO_EN_EXPORT_OLD, CO_EN_EXPORT_NEW).replace(CO_EN_OFF_OLD, CO_EN_OFF_NEW)
    else:
        short = "الجدول والتسليم والمصاريف المشتركة بين الوالدين في سجل واحد."
        assert CO_AR_EXPORT_OLD in full or CO_AR_EXPORT_NEW in full
        assert CO_AR_OFF_OLD in full or CO_AR_OFF_NEW in full
        full = full.replace(CO_AR_EXPORT_OLD, CO_AR_EXPORT_NEW).replace(CO_AR_OFF_OLD, CO_AR_OFF_NEW)
    return title, short, full

def co_check(lang, title, short, full):
    assert "PDF" in full and "CSV" in full, full
    if lang.startswith("en"):
        assert "stay on your phone" in full
    else:
        assert len(short) >= 58 and "تبقى على هاتفك" in full

co_play = play_listing(PKG2, lambda l, t, s, f: co_transform(l, t, s, f), co_check)
print("COPARENTING_PLAY_RESULT", co_play, flush=True)

# ---------- Apple ----------
atok = R.fresh_tok()

def apple_app(bundle):
    st, d = http("GET", f"{A}/apps?filter[bundleId]={bundle}&limit=5", atok)
    assert st == 200 and d.get("data"), (st, d)
    app = d["data"][0]
    assert (app.get("attributes") or {}).get("bundleId") == bundle
    return app["id"]

def apple_listing(bundle, transform, check, new_en_name=None):
    aid = apple_app(bundle)
    st, vers = http("GET", f"{A}/apps/{aid}/appStoreVersions?limit=10", atok)
    editable = [v for v in vers.get("data") or []
                if (v.get("attributes") or {}).get("appStoreState") == "PREPARE_FOR_SUBMISSION"]
    print("APPLE_VERSIONS", bundle,
          [((v.get("attributes") or {}).get("versionString"),
            (v.get("attributes") or {}).get("appStoreState")) for v in vers.get("data") or []],
          flush=True)
    assert len(editable) == 1, editable
    v = editable[0]
    st, locs = http("GET", f"{A}/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=20", atok)
    for loc in locs.get("data") or []:
        la = loc.get("attributes") or {}; lang = la.get("locale") or ""
        _, _, full = transform(lang, "", "", la.get("description") or "", apple=True)
        assert len(full) <= 4000, len(full)
        body = {"data": {"type": "appStoreVersionLocalizations", "id": loc["id"],
                         "attributes": {"description": full}}}
        st, d = http("PATCH", f"{A}/appStoreVersionLocalizations/{loc['id']}", atok, body)
        print("APPLE_VLOC_PATCH", bundle, lang, st, flush=True)
        assert st == 200, json.dumps(d, ensure_ascii=False)[:800]
    st, locs2 = http("GET", f"{A}/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=20", atok)
    for loc in locs2.get("data") or []:
        la = loc.get("attributes") or {}
        print("APPLE_VLOC_READBACK", bundle, la.get("locale"), len(la.get("description") or ""), flush=True)
        check(la.get("locale") or "", "", "", la.get("description") or "")
    if new_en_name:
        st, infos = http("GET", f"{A}/apps/{aid}/appInfos?limit=10", atok)
        for info in infos.get("data") or []:
            if (info.get("attributes") or {}).get("appStoreState") != "PREPARE_FOR_SUBMISSION":
                continue
            st, ilocs = http("GET", f"{A}/appInfos/{info['id']}/appInfoLocalizations?limit=20", atok)
            for loc in ilocs.get("data") or []:
                la = loc.get("attributes") or {}
                if la.get("locale") == "en-US" and la.get("name") != new_en_name:
                    body = {"data": {"type": "appInfoLocalizations", "id": loc["id"],
                                     "attributes": {"name": new_en_name}}}
                    st, d = http("PATCH", f"{A}/appInfoLocalizations/{loc['id']}", atok, body)
                    print("APPLE_NAME_PATCH", bundle, st, repr(new_en_name), flush=True)
                    assert st == 200, json.dumps(d, ensure_ascii=False)[:800]
            st, ilocs2 = http("GET", f"{A}/appInfos/{info['id']}/appInfoLocalizations?limit=20", atok)
            names = {((x.get("attributes") or {}).get("locale")):
                     ((x.get("attributes") or {}).get("name")) for x in ilocs2.get("data") or []}
            print("APPLE_NAMES_READBACK", bundle, names, flush=True)
            assert names.get("en-US") == new_en_name, names
    return aid

def apple_products(bundle, ar_names, en_names):
    aid = apple_app(bundle)
    st, groups = http("GET", f"{A}/apps/{aid}/subscriptionGroups?limit=10", atok)
    for g in groups.get("data") or []:
        st, subs = http("GET", f"{A}/subscriptionGroups/{g['id']}/subscriptions?limit=50", atok)
        for sub in subs.get("data") or []:
            pid_full = (sub.get("attributes") or {}).get("productId") or ""
            pid = pid_full.rsplit(".", 1)[-1] if pid_full.startswith(bundle + ".") else pid_full
            # discount ids keep full suffix after bundle
            pid = pid_full[len(bundle) + 1:] if pid_full.startswith(bundle + ".") else pid
            st, locs = http("GET", f"{A}/subscriptions/{sub['id']}/subscriptionLocalizations?limit=20", atok)
            have = {(x.get("attributes") or {}).get("locale") for x in locs.get("data") or []}
            print("APPLE_SUB_BEFORE", bundle, pid, sorted(have), flush=True)
            missing = [loc for loc in ("ar-SA", "en-US") if loc not in have and pid in ar_names]
            if missing:
                st, vers = http("GET", f"{A}/subscriptions/{sub['id']}/versions?limit=10", atok)
                vrows = vers.get("data") or []
                print("APPLE_SUB_VERSIONS", bundle, pid, st,
                      [(x["id"], (x.get("attributes") or {}).get("state")) for x in vrows], flush=True)
            for locale in missing:
                names = ar_names if locale == "ar-SA" else en_names
                name, desc = names[pid]
                rel = {"subscription": {"data": {"type": "subscriptions", "id": sub["id"]}}}
                body = {"data": {"type": "subscriptionLocalizations",
                                 "attributes": {"locale": locale, "name": name, "description": desc},
                                 "relationships": rel}}
                st, d = http("POST", f"{A}/subscriptionLocalizations", atok, body)
                print("APPLE_SUB_LOC_CREATE", bundle, pid, locale, st, flush=True)
                if st not in (200, 201):
                    print("APPLE_SUB_LOC_BLOCKED", bundle, pid, locale, st,
                          json.dumps(d, ensure_ascii=False)[:400], flush=True)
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
            print("APPLE_IAP_VERSIONS", bundle, pid, st,
                  [(x["id"], (x.get("attributes") or {}).get("state")) for x in vrows], flush=True)
            assert vrows, vers
            for locale in missing:
                names = ar_names if locale == "ar-SA" else en_names
                name, desc = names[pid]
                body = {"data": {"type": "inAppPurchaseLocalizations",
                                 "attributes": {"locale": locale, "name": name, "description": desc},
                                 "relationships": {"version": {
                                     "data": {"type": "inAppPurchaseVersions", "id": vrows[0]["id"]}}}}}
                st, d = http("POST", f"{A2}/inAppPurchaseLocalizations", atok, body)
                print("APPLE_IAP_LOC_CREATE", bundle, pid, locale, st, flush=True)
                if st not in (200, 201):
                    print("APPLE_IAP_LOC_BLOCKED", bundle, pid, locale, st,
                          json.dumps(d, ensure_ascii=False)[:400], flush=True)
        st, locs2 = http("GET", f"{A2}/inAppPurchases/{iap['id']}/inAppPurchaseLocalizations?limit=20", atok)
        have2 = sorted((x.get("attributes") or {}).get("locale") for x in locs2.get("data") or [])
        print("APPLE_IAP_READBACK", bundle, pid, have2, flush=True)
        assert "en-US" in have2, have2

apple_listing(PKG, cit_transform,
              lambda l, t, s, f: cit_check(l, "Citation Builder: Eight Styles" if l.startswith("en") else "ثمانية", "x" * 60, f),
              new_en_name="Citation Builder: Eight Styles")
apple_products(PKG, AR_NAMES, EN_NAMES)
print("CITATION_APPLE_OK", flush=True)

co_en = {k: ("Pro Lifetime" if k == "pro_lifetime" else "Pro Lifetime Offer",
             "Removes ads and lifts the record limit for life.") for k in co_ar}
apple_listing(PKG2, co_transform,
              lambda l, t, s, f: co_check(l, t, "x" * 60, f))
apple_products(PKG2, co_ar, co_en)
print("COPARENTING_APPLE_OK", flush=True)
print("FIX_OK", flush=True)
