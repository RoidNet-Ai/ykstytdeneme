#!/usr/bin/env python3
"""WhatsappSticker revive: inspect/apply/verify. Guarded to one package.
Muhammad confirmed ours 2026-12-31. API/CI only. No duplicate products."""
import copy, json, os, sys, urllib.parse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import regional_prices_standard as R

PKG = "com.roidnet.WhatsappSticker"
MODE = sys.argv[1] if len(sys.argv) > 1 else "inspect"
assert MODE in ("inspect", "apply", "verify")
PB = R.PB

def play_inspect(ptok):
    out = {}
    st, edit = R.http("POST", f"{PB}/{PKG}/edits", ptok, {})
    out["edit_status"] = st
    if st != 200:
        out["edit_error"] = str(edit)[:500]; return out
    eid = edit["id"]
    for name, path in [("details", f"/edits/{eid}/details"), ("listings", f"/edits/{eid}/listings"),
                       ("tracks", f"/edits/{eid}/tracks"), ("bundles", f"/edits/{eid}/bundles"),
                       ("apks", f"/edits/{eid}/apks")]:
        st, d = R.http("GET", f"{PB}/{PKG}{path}", ptok)
        out[name] = {"status": st, "data": d}
    # images per listing language
    imgs = {}
    for item in (out["listings"]["data"].get("listings") or []):
        lang = item.get("language")
        imgs[lang] = {}
        for typ in ("icon", "featureGraphic", "phoneScreenshots", "sevenInchScreenshots", "tenInchScreenshots"):
            st, d = R.http("GET", f"{PB}/{PKG}/edits/{eid}/listings/{lang}/{typ}", ptok)
            imgs[lang][typ] = {"status": st, "count": len(d.get("images") or [])}
    out["images"] = imgs
    R.http("DELETE", f"{PB}/{PKG}/edits/{eid}", ptok)
    subs, s1 = R.play_list(ptok, PKG, "subscriptions")
    otps, s2 = R.play_list(ptok, PKG, "oneTimeProducts")
    out["subs_status"], out["otps_status"] = s1, s2
    out["subscriptions"] = subs
    out["oneTimeProducts"] = otps
    return out

def summarize_play(p):
    d = (p.get("details") or {}).get("data") or {}
    print("PLAY details", json.dumps({k: d.get(k) for k in
          ("defaultLanguage", "contactEmail", "contactPhone", "contactWebsite")}, ensure_ascii=False))
    for item in ((p.get("listings") or {}).get("data") or {}).get("listings") or []:
        print("PLAY listing", item.get("language"), "| title:", item.get("title"),
              "| short:", item.get("shortDescription"), "| full_len:", len(item.get("fullDescription") or ""))
        print("PLAY full_begin", (item.get("fullDescription") or "")[:3000].replace("\n", " / "))
    for t in ((p.get("tracks") or {}).get("data") or {}).get("tracks") or []:
        print("PLAY track", t.get("track"), json.dumps(t.get("releases"), ensure_ascii=False)[:600])
    print("PLAY bundles", [b.get("versionCode") for b in ((p.get("bundles") or {}).get("data") or {}).get("bundles") or []])
    print("PLAY images", json.dumps(p.get("images"), ensure_ascii=False))
    for kind in ("subscriptions", "oneTimeProducts"):
        for prod in p.get(kind) or []:
            print("PLAY product", kind, json.dumps(prod, ensure_ascii=False)[:2500])

def apple_inspect():
    tok = R.fresh_tok()
    st, d = R.http("GET", f"{R.ASC}/v1/apps?filter[bundleId]={urllib.parse.quote(PKG)}&limit=10", tok)
    print("APPLE apps_status", st, "count", len(d.get("data") or []))
    for app in d.get("data") or []:
        aid = app["id"]; at = app.get("attributes") or {}
        print("APPLE app", aid, at.get("bundleId"), at.get("name"), at.get("primaryLocale"))
        vers, _, vst = R.asc_all(tok, f"/v1/apps/{aid}/appStoreVersions?limit=10")
        for v in vers:
            va = v.get("attributes") or {}
            print("APPLE version", va.get("versionString"), va.get("appStoreState"), va.get("releaseType"), va.get("platform"))
            locs, _, _ = R.asc_all(tok, f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50")
            for loc in locs:
                la = loc.get("attributes") or {}
                print("APPLE loc", la.get("locale"), "| desc_len", len(la.get("description") or ""),
                      "| keywords", la.get("keywords"), "| support", la.get("supportUrl"))
        iaps, _, ist = R.asc_all(tok, f"/v1/apps/{aid}/inAppPurchasesV2?limit=50")
        print("APPLE iaps_status", ist)
        for x in iaps:
            xa = x.get("attributes") or {}
            print("APPLE iap", xa.get("productId"), xa.get("name"), xa.get("state"), xa.get("inAppPurchaseType"))
        groups, _, gst = R.asc_all(tok, f"/v1/apps/{aid}/subscriptionGroups?limit=50")
        print("APPLE sub_groups", gst, len(groups))
        for g in groups:
            subs, _, _ = R.asc_all(tok, f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50")
            for s in subs:
                sa = s.get("attributes") or {}
                print("APPLE sub", sa.get("productId"), sa.get("name"), sa.get("state"), sa.get("subscriptionPeriod"))

def admob_inspect():
    import collections, urllib.request, urllib.error
    from datetime import date, timedelta, datetime, timezone
    data = urllib.parse.urlencode({"client_id": os.environ["ADMOB_CLIENT_ID"].strip(),
        "client_secret": os.environ["ADMOB_CLIENT_SECRET"].strip(),
        "refresh_token": os.environ["ADMOB_REFRESH_TOKEN"].strip(),
        "grant_type": "refresh_token"}).encode()
    tok = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", data=data, timeout=60))["access_token"]
    def http(m, url, body=None):
        r = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, method=m,
            headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=180) as x:
                return x.status, json.loads(x.read() or b"{}")
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            try: return e.code, json.loads(raw)
            except Exception: return e.code, {"raw": raw[:500]}
    s, d = http("GET", "https://admob.googleapis.com/v1/accounts")
    acc = d["account"][0]["name"]; cur = d["account"][0].get("currencyCode")
    def listall(k, key):
        out, page = [], ""
        while True:
            q = "?pageSize=1000" + (("&pageToken=" + urllib.parse.quote(page)) if page else "")
            s, d = http("GET", f"https://admob.googleapis.com/v1/{acc}/{k}{q}")
            assert s == 200, (k, s, d)
            out += d.get(key, []); page = d.get("nextPageToken", "")
            if not page: return out
    apps = listall("apps", "apps"); units = listall("adUnits", "adUnits")
    byapp = collections.defaultdict(list)
    for u in units: byapp[u.get("appId")].append(u)
    mine = []
    for a in apps:
        lnk = a.get("linkedAppInfo") or {}; man = a.get("manualAppInfo") or {}
        sid = lnk.get("appStoreId") or ""
        name = a.get("displayName") or lnk.get("displayName") or man.get("displayName") or ""
        if sid == PKG or "sticker" in name.lower() or "ملصق" in name:
            mine.append(a)
            print("ADMOB app", a.get("platform"), name, sid, a.get("appApprovalState"),
                  "linked", bool(lnk), "units", len(byapp[a["appId"]]),
                  dict(collections.Counter(u.get("adFormat") for u in byapp[a["appId"]])))
    if not mine:
        print("ADMOB no matching app record"); return
    ids = {a["appId"] for a in mine}
    today = datetime.now(timezone.utc).date(); end = today - timedelta(days=1)
    def dt(x): return {"year": x.year, "month": x.month, "day": x.day}
    for days in (7, 28):
        d0 = end - timedelta(days=days - 1)
        spec = {"dateRange": {"startDate": dt(d0), "endDate": dt(end)},
                "dimensions": ["APP", "FORMAT"],
                "metrics": ["ESTIMATED_EARNINGS", "IMPRESSIONS", "CLICKS", "AD_REQUESTS", "MATCHED_REQUESTS"],
                "localizationSettings": {"currencyCode": cur or "TRY", "languageCode": "en-US"}}
        s, stream = http("POST", f"https://admob.googleapis.com/v1/{acc}/networkReport:generate", {"reportSpec": spec})
        print(f"ADMOB report{days} status={s} window={d0}..{end}")
        if s == 200 and isinstance(stream, list):
            for item in stream:
                row = item.get("row") if isinstance(item, dict) else None
                if not row: continue
                dv, mv = row["dimensionValues"], row["metricValues"]
                if dv["APP"]["value"] not in ids: continue
                def mic(k): return int(mv[k].get("microsValue", 0)) / 1e6 if k in mv else 0
                def integ(k): return int(mv[k].get("integerValue", 0)) if k in mv else 0
                req, mat, imp = integ("AD_REQUESTS"), integ("MATCHED_REQUESTS"), integ("IMPRESSIONS")
                print("ADMOB row", days, dv["FORMAT"]["value"], "earn", round(mic("ESTIMATED_EARNINGS"), 2),
                      "req", req, "matched", mat, "imp", imp, "clicks", integ("CLICKS"),
                      "req_per_imp", round(req / imp, 1) if imp else None,
                      "match_rate", round(mat / req * 100, 1) if req else None,
                      "show_rate", round(imp / mat * 100, 1) if mat else None)

def rc_inspect():
    key = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
    if not key:
        print("RC no key"); return
    def rc_all(path):
        out, url = [], path
        while url:
            st, data = R.http("GET", "https://api.revenuecat.com/v2" + url, key)
            if st >= 400: return out, st
            out += data.get("items", [])
            nxt = data.get("next_page")
            url = nxt.replace("https://api.revenuecat.com/v2", "") if nxt else None
        return out, 200
    projects, st = rc_all("/projects?limit=100")
    print("RC projects", st, len(projects))
    found = 0
    for p in projects:
        apps, _ = rc_all(f"/projects/{p['id']}/apps?limit=100")
        for a in apps:
            det = a.get("app_store") or a.get("play_store") or {}
            ident = det.get("bundle_id") or det.get("package_name")
            if ident == PKG:
                found += 1
                print("RC match", p["id"], p.get("name"), a.get("type"), a["id"])
                prods, _ = rc_all(f"/projects/{p['id']}/products?limit=100")
                for x in prods:
                    print("RC product", x.get("store_identifier"), x.get("type"), x.get("state"))
    print("RC matches", found)

AR_FULL = """🌟 ملصقات واتساب وستيكرات عربية جاهزة للإضافة إلى محادثاتك في واتساب

ملصقات واتساب وستيكرات عربية تساعدك تعبر عن كلامك بصورة سريعة في المحادثة. افتح التطبيق، اختر حزمة الملصقات التي تعجبك، وأضفها إلى واتساب، ثم استخدم ملصقات واتساب وستيكرات عربية في كلامك اليومي مع العائلة والأصدقاء.

✅ ملصقات واتساب عربية جاهزة للإضافة
✅ ستيكرات واتساب بتصاميم متنوعة
✅ حزم ملصقات منظمة يسهل تصفحها
✅ إضافة الحزمة إلى واتساب بخطوات بسيطة
✅ ملصقات عربية دينية ورمضانية وللعائلة والأطفال
✅ ملصقات حب وأحرف وأرقام وملصقات مضحكة

💬 كيف تستخدم ملصقات واتساب؟
افتح التطبيق وتصفح حزم الملصقات. اختر الحزمة التي تعجبك واضغط زر الإضافة إلى واتساب. بعد الإضافة افتح أي محادثة في واتساب، واختر الملصقات من لوحة الملصقات، وأرسل الملصق الذي تريده.

🎨 ستيكرات عربية لكل محادثة
ستيكرات واتساب العربية تضيف معنى سريعا لكلامك، سواء في التحية أو الرد أو التعبير عن شعورك. تصفح الحزم واختر ما يناسب كلامك، وأضف ملصقات واتساب جديدة متى أردت.

✨ إزالة جميع الإعلانات
يمكنك شراء إزالة جميع الإعلانات من داخل التطبيق، حتى تستخدم ملصقات واتساب وستيكرات عربية براحتك.

📲 حمّل ملصقات واتساب وستيكرات عربية الآن، وأضف أول حزمة ملصقات إلى محادثاتك.

شروط الاستخدام (EULA): https://roidnet.com/links/app-terms.html
سياسة الخصوصية: https://roidnet.com/links/app-privacy.html
للدعم والاستفسارات: info@roidnet.com"""

EN_FULL = """🌟 WhatsApp stickers and Arabic sticker packs ready to add to your chats

WhatsApp stickers and Arabic sticker packs help you say it with a picture. Open the app, choose a sticker pack you like, add it to WhatsApp, and use WhatsApp stickers in your daily chats with family and friends.

✅ Arabic WhatsApp stickers ready to add
✅ WhatsApp sticker packs with varied designs
✅ Organized sticker packs that are easy to browse
✅ Add a pack to WhatsApp in simple steps
✅ Arabic religious, Ramadan, family and kids stickers
✅ Love, letters, numbers and funny stickers

💬 How to use WhatsApp stickers
Open the app and browse the sticker packs. Choose the pack you like and tap the add to WhatsApp button. Then open any WhatsApp chat, pick stickers from the sticker tray, and send the sticker you want.

🎨 Arabic stickers for every chat
Arabic WhatsApp stickers add quick meaning to your words, in greetings, replies, and feelings. Browse the packs, choose what fits your chat, and add new WhatsApp stickers whenever you like.

✨ Remove all ads
You can purchase Remove all ads inside the app, so you can use WhatsApp stickers and Arabic sticker packs in comfort.

📲 Download WhatsApp stickers and Arabic sticker packs now, and add your first sticker pack to your chats.

Terms of Use (EULA): https://roidnet.com/links/app-terms.html
Privacy Policy: https://roidnet.com/links/app-privacy.html
For support and inquiries: info@roidnet.com"""

LISTINGS = {
    "ar": {"language": "ar", "title": "ملصقات واتساب وستيكرات جاهزة",
           "shortDescription": "ملصقات واتساب وستيكرات عربية جاهزة، اختر حزمة وأضفها إلى محادثاتك",
           "fullDescription": AR_FULL},
    "en-US": {"language": "en-US", "title": "WhatsApp Stickers Arabic Packs",
              "shortDescription": "Arabic WhatsApp stickers and sticker packs, add packs to your chats",
              "fullDescription": EN_FULL},
}


def copy_images(ptok, eid):
    """Copy existing ar store images to en-US so the new locale is complete."""
    import urllib.request
    for typ in ("icon", "featureGraphic", "phoneScreenshots", "sevenInchScreenshots", "tenInchScreenshots"):
        st, d = R.http("GET", f"{PB}/{PKG}/edits/{eid}/listings/ar/{typ}", ptok)
        imgs = d.get("images") or []
        st2, d2 = R.http("GET", f"{PB}/{PKG}/edits/{eid}/listings/en-US/{typ}", ptok)
        have = len(d2.get("images") or [])
        print("IMAGE copy", typ, "ar", len(imgs), "en_have", have)
        if have >= len(imgs) or not imgs:
            continue
        for img in imgs:
            url = img.get("url")
            if not url:
                continue
            base = url.split("=")[0]
            raw = urllib.request.urlopen(base + "=w2048-h2048", timeout=60).read()
            print("IMAGE src", typ, len(raw), raw[:4])
            up = (f"https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/"
                  f"{PKG}/edits/{eid}/listings/en-US/{typ}?uploadType=media")
            req = urllib.request.Request(up, data=raw, method="POST",
                headers={"Authorization": "Bearer " + ptok, "Content-Type": "image/png" if raw[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"})
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    print("IMAGE upload", typ, r.status, len(raw))
            except Exception as e:
                body = ""
                try: body = e.read().decode("utf-8", "replace")[:400]
                except Exception: pass
                print("IMAGE upload failed", typ, type(e).__name__, body.replace(chr(10)," ")[:350])

def apply_play(ptok):
    for lang, item in LISTINGS.items():
        assert len(item["title"]) <= 30, (lang, len(item["title"]))
        assert len(item["shortDescription"]) <= 80, (lang, len(item["shortDescription"]))
        assert len(item["fullDescription"]) <= 4000, (lang, len(item["fullDescription"]))
        print("LISTING lengths", lang, len(item["title"]), len(item["shortDescription"]), len(item["fullDescription"]))
    st, edit = R.http("POST", f"{PB}/{PKG}/edits", ptok, {})
    print("EDIT", st); assert st == 200, edit
    eid = edit["id"]
    st, details = R.http("GET", f"{PB}/{PKG}/edits/{eid}/details", ptok)
    print("DETAILS before", st, json.dumps(details, ensure_ascii=False)[:500])
    details = dict(details)
    details["contactEmail"] = "info@roidnet.com"
    details["contactWebsite"] = "https://roidnet.com"
    details["contactPhone"] = "+905510185488"
    st, d = R.http("PUT", f"{PB}/{PKG}/edits/{eid}/details", ptok, details)
    print("DETAILS_PUT", st, json.dumps(d, ensure_ascii=False)[:500]); assert st == 200, d
    for lang, item in LISTINGS.items():
        st, d = R.http("PUT", f"{PB}/{PKG}/edits/{eid}/listings/{lang}", ptok, item)
        print("LISTING_PUT", lang, st, d.get("title") if st == 200 else str(d)[:500])
        assert st == 200, d
    copy_images(ptok, eid)
    st, d = R.http("POST", f"{PB}/{PKG}/edits/{eid}:validate", ptok, {})
    print("VALIDATE", st, "" if st == 200 else str(d)[:800])
    if st != 200:
        R.http("DELETE", f"{PB}/{PKG}/edits/{eid}", ptok)
        raise SystemExit("validate failed, edit deleted, nothing sent")
    st, d = R.http("POST", f"{PB}/{PKG}/edits/{eid}:commit?changesNotSentForReview=false", ptok, {})
    print("COMMIT_SEND", st, d.get("id") if st == 200 else str(d)[:800])
    if st != 200:
        # try omit param (auto-send apps)
        st2, d2 = R.http("POST", f"{PB}/{PKG}/edits/{eid}:commit", ptok, {})
        print("COMMIT_OMIT", st2, d2.get("id") if st2 == 200 else str(d2)[:800])
        if st2 != 200:
            st3, d3 = R.http("POST", f"{PB}/{PKG}/edits/{eid}:commit?changesNotSentForReview=true", ptok, {})
            print("COMMIT_SAVE_UNSENT", st3, d3.get("id") if st3 == 200 else str(d3)[:800])
            print("SEND_BLOCKED console press needed")

def apply_prices(ptok):
    """Standard regional conversion for existing products only, USD base unchanged."""
    otps, s2 = R.play_list(ptok, PKG, "oneTimeProducts")
    print("PRICE otps", s2, len(otps))
    for prod in otps:
        pid = prod.get("productId")
        nd = copy.deepcopy(prod); diffs = 0; usd = None
        for po in nd.get("purchaseOptions") or []:
            cfgs = po.get("regionalPricingAndAvailabilityConfigs") or []
            us = next((c for c in cfgs if c.get("regionCode") == "US"), None)
            if not us or not us.get("price"): continue
            usd = R.val(us["price"]); conv = R.convert(ptok, PKG, usd)
            if not conv:
                print("PRICE convert failed", pid, usd); continue
            converted = conv.get("convertedRegionPrices") or {}
            for cfg in cfgs:
                rc = cfg["regionCode"]
                target = R.money(usd) if rc == "US" else (converted.get(rc) or {}).get("price")
                if target and not R.same_price(cfg.get("price"), target):
                    diffs += 1; cfg["price"] = target
            other = conv.get("convertedOtherRegionsPrice") or {}
            if po.get("otherRegionsPricingAndAvailabilityConfig") is not None and other.get("usdPrice"):
                cur = po["otherRegionsPricingAndAvailabilityConfig"]
                for k in ("usdPrice", "eurPrice"):
                    if other.get(k) and not R.same_price(cur.get(k), other[k]):
                        diffs += 1; cur[k] = other[k]
        for po in nd.get("purchaseOptions") or []:
            po.pop("state", None)
        nd["listings"] = [
            {"languageCode": "ar", "title": "إزالة جميع الإعلانات",
             "description": "إزالة جميع الإعلانات من التطبيق."},
            {"languageCode": "en-US", "title": "Remove all ads",
             "description": "Remove all ads from the app."}]
        print("PRICE product", pid, "usd", usd, "diff_regions", diffs)
        if MODE == "apply":
            st, d = R.http("POST", f"{PB}/{PKG}/oneTimeProducts:batchUpdate", ptok,
                {"requests": [{"oneTimeProduct": nd, "updateMask": "purchaseOptions,listings",
                               "regionsVersion": prod.get("regionsVersion"), "allowMissing": False,
                               "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"}]})
            print("PRICE batchUpdate", pid, st, str(d)[:800])

ptok = R.play_token()
assert ptok, "no play token"
print("MODE", MODE, "PKG", PKG)
p = play_inspect(ptok)
summarize_play(p)
apple_inspect()
admob_inspect()
rc_inspect()
apply_prices(ptok)
if MODE == "apply":
    apply_play(ptok)
    print("=== READBACK ===")
    p2 = play_inspect(ptok)
    summarize_play(p2)
    apply_prices(ptok)
print("DONE", MODE)
