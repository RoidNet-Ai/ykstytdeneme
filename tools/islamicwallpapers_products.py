#!/usr/bin/env python3
"""islamicwallpapers: no remove-ads product; weekly+monthly+yearly premium.
Muhammad 2026-12-31: subscription features = remove ads + unlock premium images.
Reuse existing monthly/yearly IDs, rename/edit their listings. Weekly: repurpose
an existing unused subscription if one exists, else create one weekly product.
Deactivate remove_ads (created 2026-12-30, never purchasable in app) both stores,
unlink from RevenueCat entitlement/offering. Never touch waiting Apple version
or Play release. Modes: audit | apply | verify. 429 = hard stop.
"""
import base64, hashlib, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from collections import Counter

PKG = "com.roidnet.islamicwallpapers"
MODE = sys.argv[1] if len(sys.argv) > 1 else "audit"
assert MODE in ("audit", "apply", "verify"), MODE
ASC = "https://api.appstoreconnect.apple.com"
PLAY = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + PKG
RC = "https://api.revenuecat.com/v2"
REMOVE_ADS = "com.roidnet.islamicwallpapers.remove_ads"
WEEKLY_PLAY = "roidnet.wallpaper.weekly"
WEEKLY_PLAY_PLAN = "premium-weekly-plan"
WEEKLY_APPLE = "com.roidnet.islamicwallpapers.premium_weekly"
MONTHLY_PLAY, MONTHLY_PLAN = "roidnet.wallpaper.monthly", "premium-monthly-plan"
YEARLY_PLAY, YEARLY_PLAN = "roidnet.wallpaper.yearly", "premium-yearly-plan"
MONTHLY_APPLE = "com.roidnet.islamicwallpapers.premium_monthly"
YEARLY_APPLE = "com.roidnet.islamicwallpapers.premium_yearly"
PRICES = {"weekly": 0.99, "monthly": 1.99, "yearly": 14.99}
# Play subscription listing: title<=? benefits each <=40 chars
PLAY_LISTINGS = {
 "weekly": [
  {"languageCode": "en-US", "title": "Premium Weekly",
   "benefits": ["No ads", "All premium wallpapers unlocked"],
   "description": "Weekly Premium: no ads and all premium wallpapers unlocked."},
  {"languageCode": "ar", "title": "المميز أسبوعي",
   "benefits": ["بدون إعلانات", "كل الصور المميزة مفتوحة"],
   "description": "اشتراك أسبوعي: بدون إعلانات، وكل الصور المميزة مفتوحة."}],
 "monthly": [
  {"languageCode": "en-US", "title": "Premium Monthly",
   "benefits": ["No ads", "All premium wallpapers unlocked"],
   "description": "Monthly Premium: no ads and all premium wallpapers unlocked."},
  {"languageCode": "ar", "title": "المميز شهري",
   "benefits": ["بدون إعلانات", "كل الصور المميزة مفتوحة"],
   "description": "اشتراك شهري: بدون إعلانات، وكل الصور المميزة مفتوحة."}],
 "yearly": [
  {"languageCode": "en-US", "title": "Premium Yearly",
   "benefits": ["No ads", "All premium wallpapers unlocked"],
   "description": "Yearly Premium: no ads and all premium wallpapers unlocked."},
  {"languageCode": "ar", "title": "المميز سنوي",
   "benefits": ["بدون إعلانات", "كل الصور المميزة مفتوحة"],
   "description": "اشتراك سنوي: بدون إعلانات، وكل الصور المميزة مفتوحة."}],
}
APPLE_LOCS = {
 "weekly": [("en-US", "Premium Weekly", "No ads. All premium wallpapers unlocked."),
            ("ar-SA", "المميز أسبوعي", "بدون إعلانات. كل الصور المميزة مفتوحة.")],
 "monthly": [("en-US", "Premium Monthly", "No ads. All premium wallpapers unlocked."),
             ("ar-SA", "المميز شهري", "بدون إعلانات. كل الصور المميزة مفتوحة.")],
 "yearly": [("en-US", "Premium Yearly", "No ads. All premium wallpapers unlocked."),
            ("ar-SA", "المميز سنوي", "بدون إعلانات. كل الصور المميزة مفتوحة.")],
}
PLAY_FULL = {
 "ar": ("الاشتراك في النسخة المميزة يزيل الإعلانات ويفتح كل الصور المميزة. "
        "يمكنك الاشتراك أسبوعيًا أو شهريًا أو سنويًا، وإلغاء الاشتراك في أي وقت من إعدادات المتجر."),
 "en-US": ("Premium removes ads and unlocks all premium wallpapers. "
           "Choose weekly, monthly or yearly, and cancel anytime in your store settings."),
}

def http(m, url, token=None, body=None):
    h = {}
    if token: h["Authorization"] = "Bearer " + token
    data = json.dumps(body).encode() if body is not None else None
    if data: h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=m, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            b = r.read()
            return r.status, (json.loads(b or b"{}") if b else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        if e.code == 429:
            print("THROTTLE429 hard stop", url.split("?")[0]); raise SystemExit(2)
        try: return e.code, json.loads(raw or "{}")
        except Exception: return e.code, {"raw": raw[:800]}

def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def asc_token():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    now = int(time.time())
    header = b64u(json.dumps({"alg": "ES256", "kid": os.environ.get("ASC_KEY_ID", "XNCL6YSP92"), "typ": "JWT"}).encode())
    claim = b64u(json.dumps({"iss": os.environ.get("ASC_ISSUER_ID", "b2ce6a35-e81a-49bf-8d70-71266b8ae739"),
                             "iat": now, "exp": now + 1200, "aud": "appstoreconnect-v1"}).encode())
    pem = os.environ["ASC_KEY_P8"].strip()
    if "BEGIN" not in pem: pem = "-----BEGIN PRIVATE KEY-----\n" + pem + "\n-----END PRIVATE KEY-----"
    key = serialization.load_pem_private_key(pem.encode(), None)
    der = key.sign(f"{header}.{claim}".encode(), ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(der)
    return f"{header}.{claim}.{b64u(r.to_bytes(32,'big') + s.to_bytes(32,'big'))}"

def play_token():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as G
    raw = os.environ.get("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON") or os.environ["FIREBASE_SA_JSON"]
    c = service_account.Credentials.from_service_account_info(
        json.loads(raw), scopes=["https://www.googleapis.com/auth/androidpublisher"])
    c.refresh(G()); return c.token

def money(v): return {"currencyCode": "USD", "units": str(int(v)), "nanos": int(round((v - int(v)) * 1e9))}
def val(p): return round(float(p.get("units") or 0) + (p.get("nanos") or 0) / 1e9, 6) if p else None

# ---------------- Play ----------------
def play_state(pt):
    st, d = http("GET", PLAY + "/subscriptions", pt); print("PLAY_SUBS_HTTP", st)
    subs = d.get("subscriptions") or []
    for s in subs:
        print("PLAY_SUB", s.get("productId"), "listings",
              [(l.get("languageCode"), l.get("title")) for l in s.get("listings") or []])
        for bp in s.get("basePlans") or []:
            us = [c for c in bp.get("regionalConfigs") or [] if c.get("regionCode") == "US"]
            print("  PLAN", bp.get("basePlanId"), bp.get("state"),
                  (bp.get("autoRenewingBasePlanType") or {}).get("billingPeriodDuration"),
                  "US", val((us[0] or {}).get("price")) if us else None,
                  "regions", len(bp.get("regionalConfigs") or []),
                  "offers", len(bp.get("offers") or []))
    st, d = http("GET", PLAY + "/oneTimeProducts", pt); print("PLAY_ONETIME_HTTP", st)
    ots = d.get("oneTimeProducts") or []
    for p in ots:
        for o in p.get("purchaseOptions") or []:
            us = [c for c in o.get("regionalPricingAndAvailabilityConfigs") or [] if c.get("regionCode") == "US"]
            print("PLAY_OT", p.get("productId"), o.get("purchaseOptionId"), o.get("state"),
                  "US", val((us[0] or {}).get("price")) if us else None)
    return subs, ots

def play_converted(pt, usd):
    st, conv = http("POST", PLAY + "/pricing:convertRegionPrices", pt, {"price": money(usd)})
    print("PLAY_CONVERT", usd, st, len(conv.get("convertedRegionPrices") or {}))
    assert st == 200, conv
    configs = []
    for region, info in (conv.get("convertedRegionPrices") or {}).items():
        configs.append({"regionCode": region, "price": info.get("price") or info,
                        "newSubscriberAvailability": True})
    if not any(c["regionCode"] == "US" for c in configs):
        configs.append({"regionCode": "US", "price": money(usd), "newSubscriberAvailability": True})
    other = conv.get("convertedOtherRegionsPrice") or {}
    return configs, {"usdPrice": other.get("usdPrice", money(usd)),
                     "eurPrice": other.get("eurPrice", money(usd)),
                     "newSubscriberAvailability": True}

def play_apply(pt):
    subs, ots = play_state(pt)
    by_id = {s.get("productId"): s for s in subs}
    # weekly reuse check: any subscription not monthly/yearly with a P1W plan, or inactive
    weekly_id, weekly_plan = None, None
    for s in subs:
        if s.get("productId") in (MONTHLY_PLAY, YEARLY_PLAY): continue
        for bp in s.get("basePlans") or []:
            dur = (bp.get("autoRenewingBasePlanType") or {}).get("billingPeriodDuration")
            if dur == "P1W":
                weekly_id, weekly_plan = s.get("productId"), bp.get("basePlanId")
                print("PLAY_WEEKLY_REUSE", weekly_id, weekly_plan, bp.get("state"))
    if not weekly_id:
        print("PLAY_WEEKLY_NONE_EXISTING create", WEEKLY_PLAY)
        weekly_id, weekly_plan = WEEKLY_PLAY, WEEKLY_PLAY_PLAN
    # upsert weekly/monthly/yearly listings; create weekly base plan only if absent
    targets = [("weekly", weekly_id, weekly_plan, "P1W"),
               ("monthly", MONTHLY_PLAY, MONTHLY_PLAN, "P1M"),
               ("yearly", YEARLY_PLAY, YEARLY_PLAN, "P1Y")]
    for key, pid, plan, dur in targets:
        existing = by_id.get(pid)
        plans = {bp.get("basePlanId"): bp for bp in (existing or {}).get("basePlans") or []}
        if key == "weekly" and plan not in plans:
            configs, other = play_converted(pt, PRICES["weekly"])
            body = {"packageName": PKG, "productId": pid, "listings": PLAY_LISTINGS[key],
                    "basePlans": [{"basePlanId": plan,
                                   "autoRenewingBasePlanType": {"billingPeriodDuration": dur,
                                                                "gracePeriodDuration": "P3D",
                                                                "resubscribeState": "RESUBSCRIBE_STATE_ACTIVE"},
                                   "regionalConfigs": configs, "otherRegionsConfig": other}]}
            st, d = http("POST", PLAY + "/subscriptions:batchUpdate", pt,
                         {"requests": [{"subscription": body, "updateMask": "listings,basePlans",
                                        "regionsVersion": {"version": "2026/01"}, "allowMissing": True,
                                        "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"}]})
            print("PLAY_WEEKLY_CREATE", st, json.dumps(d, ensure_ascii=False)[:600]); assert st == 200, d
            st, d = http("POST", f"{PLAY}/subscriptions/{pid}/basePlans:batchUpdateStates", pt,
                         {"requests": [{"activateBasePlanRequest": {"packageName": PKG, "productId": pid,
                                                                     "basePlanId": plan}}]})
            print("PLAY_WEEKLY_ACTIVATE", st, json.dumps(d)[:400]); assert st == 200, d
        else:
            # rename/edit listings on the existing product itself; plans/prices untouched
            st, d = http("POST", PLAY + "/subscriptions:batchUpdate", pt,
                         {"requests": [{"subscription": {"packageName": PKG, "productId": pid,
                                                         "listings": PLAY_LISTINGS[key]},
                                        "updateMask": "listings",
                                        "regionsVersion": {"version": "2026/01"}, "allowMissing": False,
                                        "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"}]})
            print("PLAY_LISTINGS_EDIT", key, pid, st, json.dumps(d, ensure_ascii=False)[:400])
            assert st == 200, d
            if key == "weekly":
                bp = plans.get(plan) or {}
                if bp.get("state") != "ACTIVE":
                    st, d = http("POST", f"{PLAY}/subscriptions/{pid}/basePlans:batchUpdateStates", pt,
                                 {"requests": [{"activateBasePlanRequest": {"packageName": PKG, "productId": pid,
                                                                             "basePlanId": plan}}]})
                    print("PLAY_WEEKLY_REACTIVATE", st, json.dumps(d)[:400])
    # deactivate remove_ads purchase option (preserve product record + any buyers)
    for p in ots:
        if p.get("productId") != REMOVE_ADS: continue
        for o in p.get("purchaseOptions") or []:
            if o.get("state") == "ACTIVE":
                st, d = http("POST", f"{PLAY}/oneTimeProducts/{REMOVE_ADS}/purchaseOptions:batchUpdateStates", pt,
                             {"requests": [{"deactivatePurchaseOptionRequest": {
                                 "packageName": PKG, "productId": REMOVE_ADS,
                                 "purchaseOptionId": o.get("purchaseOptionId")}}]})
                print("PLAY_REMOVE_ADS_DEACTIVATE", o.get("purchaseOptionId"), st, json.dumps(d)[:500])
                assert st == 200, d
            else:
                print("PLAY_REMOVE_ADS_ALREADY_INACTIVE", o.get("purchaseOptionId"), o.get("state"))
    # listing full description: state features + periods, no remove-ads product
    st, edit = http("POST", PLAY + "/edits", pt, {}); assert st == 200, edit
    eid = edit["id"]
    st, d = http("GET", f"{PLAY}/edits/{eid}/listings", pt)
    for item in d.get("listings") or []:
        lang = item.get("language")
        if lang not in PLAY_FULL: continue
        full = item.get("fullDescription") or ""
        # replace any premium line with the canonical feature line
        lines = [ln for ln in full.split("\n")
                 if "بريميوم يزيل" not in ln and "Premium removes" not in ln
                 and "النسخة المميزة يزيل" not in ln and "Choose weekly" not in ln
                 and "إزالة الإعلانات" not in ln and "Remove Ads" not in ln]
        # insert before support line
        idx = next((i for i, ln in enumerate(lines) if ln.startswith("للدعم") or ln.startswith("Support")), len(lines))
        lines.insert(idx, PLAY_FULL[lang]); lines.insert(idx + 1, "")
        item["fullDescription"] = "\n".join(lines).strip() + "\n"
        st2, d2 = http("PUT", f"{PLAY}/edits/{eid}/listings/{lang}", pt, item)
        print("PLAY_FULLDESC_PUT", lang, st2); assert st2 == 200, d2
    st, d = http("POST", f"{PLAY}/edits/{eid}:validate", pt, {}); print("PLAY_VALIDATE", st); assert st == 200, d
    st, d = http("POST", f"{PLAY}/edits/{eid}:commit?changesNotSentForReview=false", pt, {})
    print("PLAY_COMMIT_SEND", st, json.dumps(d)[:400]); assert st == 200, d
    return weekly_id, weekly_plan

# ---------------- Apple ----------------
def asc_all(at, path):
    out, url = [], ASC + path
    while url:
        st, d = http("GET", url, at)
        if st >= 400: print("ASC_GET_FAIL", st, url.split("?")[0], json.dumps(d)[:300]); return out, st
        out += d.get("data") or []
        url = ((d.get("links") or {}).get("next"))
    return out, 200

def apple_state(at):
    st, d = http("GET", ASC + "/v1/apps?filter[bundleId]=" + PKG, at)
    assert st == 200 and d.get("data"), d
    app_id = d["data"][0]["id"]; print("ASC_APP_ID", app_id)
    versions, _ = asc_all(at, f"/v1/apps/{app_id}/appStoreVersions?limit=5")
    for v in versions:
        a = v["attributes"]; print("ASC_VERSION", a.get("versionString"), a.get("appStoreState"), a.get("releaseType"))
    groups, _ = asc_all(at, f"/v1/apps/{app_id}/subscriptionGroups?limit=50")
    subs = []
    for g in groups:
        print("ASC_GROUP", g["id"], (g.get("attributes") or {}).get("referenceName"))
        gs, _ = asc_all(at, f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50")
        for s in gs:
            a = s["attributes"]; s["_group"] = g["id"]; subs.append(s)
            locs, _ = asc_all(at, f"/v1/subscriptions/{s['id']}/subscriptionLocalizations?limit=50")
            print("ASC_SUB", s["id"], a.get("productId"), a.get("name"), a.get("state"),
                  a.get("subscriptionPeriod"), "locs",
                  [(l["attributes"].get("locale"), l["attributes"].get("name"),
                    l["attributes"].get("state"), l["attributes"].get("description")) for l in locs])
            s["_locs"] = locs
            st4, shot = http("GET", f"{ASC}/v1/subscriptions/{s['id']}/appStoreReviewScreenshot", at)
            sd = shot.get("data") or {}
            print("  REVIEW_SHOT", st4, sd.get("id"),
                  ((sd.get("attributes") or {}).get("assetDeliveryState") or {}).get("state"))
            prices, _ = asc_all(at, f"/v1/subscriptions/{s['id']}/prices?include=subscriptionPricePoint,territory&limit=200")
            usa = [r for r in prices if (((r.get("relationships") or {}).get("territory") or {}).get("data") or {}).get("id") == "USA"]
            print("  PRICE_ROWS", len(prices), "USA_ROWS", len(usa),
                  [(r.get("attributes") or {}).get("startDate") for r in usa])
    iaps, _ = asc_all(at, f"/v1/apps/{app_id}/inAppPurchasesV2?limit=200")
    for i in iaps:
        a = i["attributes"]
        print("ASC_IAP", i["id"], a.get("productId"), a.get("name"), a.get("state"), a.get("inAppPurchaseType"))
        st2, av = http("GET", f"{ASC}/v2/inAppPurchases/{i['id']}/inAppPurchaseAvailability", at)
        terr = (((av.get("data") or {}).get("relationships") or {}).get("availableTerritories") or {}).get("data") or []
        print("  AVAILABILITY_HTTP", st2, "territories", len(terr))
        i["_avail_http"] = st2; i["_avail_terr"] = len(terr)
    return app_id, groups, subs, iaps

def apple_set_sub_price(at, sub_id, usd):
    pts, _ = asc_all(at, f"/v1/subscriptions/{sub_id}/pricePoints?filter[territory]=USA&limit=200")
    point = next((p for p in pts if str((p.get("attributes") or {}).get("customerPrice")) == f"{usd:.2f}"), None)
    print("ASC_PRICE_POINT", sub_id, usd, bool(point))
    assert point, pts[:2]
    eq, _ = asc_all(at, f"/v1/subscriptionPricePoints/{point['id']}/equalizations?limit=200&include=territory")
    target = {}
    for e in eq:
        t = (e.get("attributes") or {}).get("territory") or \
            ((((e.get("relationships") or {}).get("territory") or {}).get("data") or {}).get("id"))
        if not t:
            try:
                pad = "=" * (-len(e["id"]) % 4)
                t = json.loads(base64.urlsafe_b64decode(e["id"] + pad)).get("t")
            except Exception: t = None
        if t: target[t] = e["id"]
    target["USA"] = point["id"]
    print("ASC_EQUALIZED_TERRITORIES", len(target))
    # delete existing future/current rows that differ, then create missing
    rows, _ = asc_all(at, f"/v1/subscriptions/{sub_id}/prices?include=subscriptionPricePoint,territory&limit=200")
    have = {}
    for row in rows:
        rel = row.get("relationships") or {}
        t = (((rel.get("territory") or {}).get("data") or {}).get("id"))
        ppid = (((rel.get("subscriptionPricePoint") or {}).get("data") or {}).get("id"))
        if t: have.setdefault(t, []).append((row["id"], ppid, (row.get("attributes") or {}).get("startDate")))
    created = deleted = 0
    for t, ppid in sorted(target.items()):
        if any(p == ppid for _, p, _ in have.get(t, [])): continue
        for row_id, _, _ in have.get(t, []):
            st, d = http("DELETE", f"{ASC}/v1/subscriptionPrices/{row_id}", at)
            print("ASC_PRICE_DELETE", t, st); deleted += 1
        st, d = http("POST", ASC + "/v1/subscriptionPrices", at, {"data": {
            "type": "subscriptionPrices", "attributes": {"preserveCurrentPrice": False},
            "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sub_id}},
                              "subscriptionPricePoint": {"data": {"type": "subscriptionPricePoints", "id": ppid}},
                              "territory": {"data": {"type": "territories", "id": t}}}}})
        if st not in (200, 201): print("ASC_PRICE_CREATE_FAIL", t, st, json.dumps(d)[:400])
        else: created += 1
    print("ASC_PRICE_SET_DONE created", created, "deleted", deleted)

def apple_upsert_locs(at, sub, key):
    locs = {}
    for l in sub.get("_locs") or []:
        loc = l["attributes"].get("locale")
        if loc not in locs or l["attributes"].get("state") != "APPROVED":
            locs[loc] = l
    for locale, name, desc in APPLE_LOCS[key]:
        if locale in locs:
            lid = locs[locale]["id"]
            st, d = http("PATCH", f"{ASC}/v1/subscriptionLocalizations/{lid}", at,
                         {"data": {"type": "subscriptionLocalizations", "id": lid,
                                   "attributes": {"name": name, "description": desc}}})
            print("ASC_LOC_EDIT", key, locale, st, "" if st == 200 else json.dumps(d)[:400])
            if st == 409:
                st, d = http("POST", ASC + "/v1/subscriptionLocalizations", at,
                             {"data": {"type": "subscriptionLocalizations",
                                       "attributes": {"locale": locale, "name": name, "description": desc},
                                       "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sub["id"]}}}}})
                print("ASC_LOC_NEW_VERSION", key, locale, st, "" if st in (200, 201) else json.dumps(d)[:400])
        else:
            st, d = http("POST", ASC + "/v1/subscriptionLocalizations", at,
                         {"data": {"type": "subscriptionLocalizations",
                                   "attributes": {"locale": locale, "name": name, "description": desc},
                                   "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sub["id"]}}}}})
            print("ASC_LOC_CREATE", key, locale, st, "" if st in (200, 201) else json.dumps(d)[:400])

def apple_ensure_review_shot(at, weekly, monthly):
    st, d = http("GET", f"{ASC}/v1/subscriptions/{weekly['id']}/appStoreReviewScreenshot", at)
    shot = d.get("data") or {}
    state = ((shot.get("attributes") or {}).get("assetDeliveryState") or {}).get("state")
    print("ASC_WEEKLY_SHOT_EXISTING", st, shot.get("id"), state)
    if state == "COMPLETE": return
    if shot.get("id"):
        st, d = http("DELETE", f"{ASC}/v1/subscriptionAppStoreReviewScreenshots/{shot['id']}", at)
        print("ASC_WEEKLY_SHOT_DELETE_INCOMPLETE", st)
    st, d = http("GET", f"{ASC}/v1/subscriptions/{monthly['id']}/appStoreReviewScreenshot", at)
    asset = ((d.get("data") or {}).get("attributes") or {}).get("imageAsset") or {}
    url = (asset.get("templateUrl") or "").replace("{w}", str(asset.get("width") or 1290)) \
        .replace("{h}", str(asset.get("height") or 2796)).replace("{f}", "jpg")
    print("ASC_MONTHLY_SHOT_SOURCE", st, bool(url), asset.get("width"), asset.get("height"))
    assert url
    with urllib.request.urlopen(url, timeout=90) as r: data = r.read()
    print("ASC_SHOT_BYTES", len(data))
    st, d = http("POST", ASC + "/v1/subscriptionAppStoreReviewScreenshots", at, {"data": {
        "type": "subscriptionAppStoreReviewScreenshots",
        "attributes": {"fileName": "premium-weekly.jpg", "fileSize": len(data)},
        "relationships": {"subscription": {"data": {"type": "subscriptions", "id": weekly["id"]}}}}})
    print("ASC_WEEKLY_SHOT_RESERVE", st, json.dumps(d)[:400]); assert st in (200, 201), d
    shot = d["data"]
    for op in (shot.get("attributes") or {}).get("uploadOperations") or []:
        off, ln = op["offset"], op["length"]
        headers = {h["name"]: h["value"] for h in op.get("requestHeaders") or []}
        req = urllib.request.Request(op["url"], data=data[off:off+ln], method=op["method"], headers=headers)
        with urllib.request.urlopen(req, timeout=120) as r: print("ASC_SHOT_CHUNK", off, ln, r.status)
    st, d = http("PATCH", f"{ASC}/v1/subscriptionAppStoreReviewScreenshots/{shot['id']}", at, {"data": {
        "type": "subscriptionAppStoreReviewScreenshots", "id": shot["id"],
        "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(data).hexdigest()}}})
    print("ASC_WEEKLY_SHOT_COMMIT", st, json.dumps(d)[:400]); assert st == 200, d
    for i in range(12):
        time.sleep(5)
        st, d = http("GET", f"{ASC}/v1/subscriptions/{weekly['id']}/appStoreReviewScreenshot", at)
        state = (((d.get("data") or {}).get("attributes") or {}).get("assetDeliveryState") or {}).get("state")
        print("ASC_WEEKLY_SHOT_POLL", i, state)
        if state in ("COMPLETE", "FAILED"): break

def apple_apply(at):
    app_id, groups, subs, iaps = apple_state(at)
    by_pid = {s["attributes"].get("productId"): s for s in subs}
    assert MONTHLY_APPLE in by_pid and YEARLY_APPLE in by_pid, list(by_pid)
    group_id = by_pid[MONTHLY_APPLE]["_group"]
    # weekly reuse: existing ONE_WEEK sub not monthly/yearly
    weekly = None
    for s in subs:
        a = s["attributes"]
        if a.get("productId") in (MONTHLY_APPLE, YEARLY_APPLE): continue
        if a.get("subscriptionPeriod") == "ONE_WEEK":
            weekly = s; print("ASC_WEEKLY_REUSE", a.get("productId"), a.get("state")); break
    if weekly is None:
        print("ASC_WEEKLY_NONE_EXISTING create", WEEKLY_APPLE)
        st, d = http("POST", ASC + "/v1/subscriptions", at, {"data": {
            "type": "subscriptions",
            "attributes": {"name": "Premium Weekly", "productId": WEEKLY_APPLE,
                           "subscriptionPeriod": "ONE_WEEK", "familySharable": False,
                           "reviewNote": "Weekly Premium subscription: removes all ads and unlocks all "
                                         "premium wallpapers. It appears on the premium screen next to "
                                         "monthly and yearly. No account is needed."},
            "relationships": {"group": {"data": {"type": "subscriptionGroups", "id": group_id}}}}})
        print("ASC_WEEKLY_CREATE", st, json.dumps(d)[:600]); assert st in (200, 201), d
        weekly = d["data"]; weekly["_locs"] = []; weekly["_group"] = group_id
        # availability all territories
        terr, _ = asc_all(at, "/v1/territories?limit=200")
        st, d = http("POST", ASC + "/v1/subscriptionAvailabilities", at, {"data": {
            "type": "subscriptionAvailabilities",
            "attributes": {"availableInNewTerritories": True},
            "relationships": {"subscription": {"data": {"type": "subscriptions", "id": weekly["id"]}},
                              "availableTerritories": {"data": [{"type": "territories", "id": t["id"]} for t in terr]}}}})
        print("ASC_WEEKLY_AVAILABILITY", st, len(terr), "" if st in (200, 201) else json.dumps(d)[:500])
    apple_set_sub_price(at, weekly["id"], PRICES["weekly"])
    # rename/edit localizations on existing products themselves
    apple_upsert_locs(at, weekly, "weekly")
    apple_upsert_locs(at, by_pid[MONTHLY_APPLE], "monthly")
    apple_upsert_locs(at, by_pid[YEARLY_APPLE], "yearly")
    apple_ensure_review_shot(at, weekly, by_pid[MONTHLY_APPLE])
    # remove_ads: take off sale = availability with zero territories. Never delete record.
    for i in iaps:
        if i["attributes"].get("productId") != REMOVE_ADS: continue
        st, d = http("POST", ASC + "/v1/inAppPurchaseAvailabilities", at, {"data": {
            "type": "inAppPurchaseAvailabilities",
            "attributes": {"availableInNewTerritories": False},
            "relationships": {"inAppPurchase": {"data": {"type": "inAppPurchases", "id": i["id"]}},
                              "availableTerritories": {"data": []}}}})
        print("ASC_REMOVE_ADS_OFF_SALE", st, "" if st in (200, 201) else json.dumps(d)[:600])
        if st not in (200, 201):
            # try PATCH existing availability
            st2, av = http("GET", f"{ASC}/v2/inAppPurchases/{i['id']}/inAppPurchaseAvailability", at)
            avid = (av.get("data") or {}).get("id")
            print("ASC_REMOVE_ADS_AVAIL_READ", st2, avid)
            if avid:
                st3, d3 = http("PATCH", f"{ASC}/v1/inAppPurchaseAvailabilities/{avid}", at, {"data": {
                    "type": "inAppPurchaseAvailabilities", "id": avid,
                    "attributes": {"availableInNewTerritories": False},
                    "relationships": {"availableTerritories": {"data": []}}}})
                print("ASC_REMOVE_ADS_OFF_SALE_PATCH", st3, json.dumps(d3)[:600])
    return weekly["attributes"].get("productId")

# ---------------- RevenueCat ----------------
def rc_items(key, path):
    out, url = [], path
    while url:
        st, d = http("GET", RC + url, key)
        if st >= 400: print("RC_GET_FAIL", url, st, json.dumps(d)[:300]); break
        out += d.get("items") or []
        nxt = d.get("next_page"); url = nxt.replace(RC, "") if nxt else None
    return out

def rc_state(key):
    pid = None
    for p in rc_items(key, "/projects?limit=100"):
        for a in rc_items(key, f"/projects/{p['id']}/apps?limit=100"):
            det = a.get("app_store") or a.get("play_store") or {}
            if det.get("bundle_id") == PKG or det.get("package_name") == PKG:
                pid = p["id"]; print("RC_PROJECT", pid, p.get("name"))
    if not pid:
        print("RC_PROJECT_NONE"); return None
    apps = rc_items(key, f"/projects/{pid}/apps?limit=100")
    types = {a["id"]: a.get("type") for a in apps}
    prods = rc_items(key, f"/projects/{pid}/products?limit=100")
    for p in prods:
        print("RC_PRODUCT", types.get(p.get("app_id")), p.get("store_identifier"), p.get("type"), p["id"], p.get("state"))
    for e in rc_items(key, f"/projects/{pid}/entitlements?limit=100"):
        att = rc_items(key, f"/projects/{pid}/entitlements/{e['id']}/products?limit=100")
        print("RC_ENT", e.get("lookup_key"), e["id"],
              sorted((types.get(x.get("app_id")), x.get("store_identifier")) for x in att))
    for o in rc_items(key, f"/projects/{pid}/offerings?limit=100"):
        for pk in rc_items(key, f"/projects/{pid}/offerings/{o['id']}/packages?limit=100"):
            att = rc_items(key, f"/projects/{pid}/packages/{pk['id']}/products?limit=100")
            def ref(x):
                i = x.get("product") or x; return (types.get(i.get("app_id")), i.get("store_identifier"))
            print("RC_PKG", o.get("lookup_key"), "current" if o.get("is_current") else "",
                  pk.get("lookup_key"), pk["id"], sorted(ref(x) for x in att))
    cust = rc_items(key, f"/projects/{pid}/customers?limit=100")
    print("RC_CUSTOMERS", len(cust))
    subs_c, purch_c, active_c = Counter(), Counter(), Counter()
    for c in cust[:200]:
        cid = c.get("id")
        if not cid: continue
        st, d = http("GET", f"{RC}/projects/{pid}/customers/{cid}/subscriptions?limit=100", key)
        for s in (d.get("items") or []) if st < 400 else []:
            subs_c[(s.get("product_id") or s.get("store_identifier") or "?", s.get("status") or "?")] += 1
        st, d = http("GET", f"{RC}/projects/{pid}/customers/{cid}/purchases?limit=100", key)
        if st < 400:
            for s in d.get("items") or []:
                purch_c[(s.get("product_id") or s.get("store_identifier") or "?", s.get("status") or "?")] += 1
        st, d = http("GET", f"{RC}/projects/{pid}/customers/{cid}/active_entitlements?limit=100", key)
        for e in (d.get("items") or []) if st < 400 else []:
            active_c[e.get("lookup_key") or e.get("entitlement_id") or "?"] += 1
    print("RC_CUST_SUBS", dict(subs_c)); print("RC_CUST_PURCHASES", dict(purch_c))
    print("RC_ACTIVE_ENT", dict(active_c))
    return pid

def rc_apply(key, weekly_play_id, weekly_play_plan, weekly_apple_id):
    pid = rc_state(key); assert pid
    apps = rc_items(key, f"/projects/{pid}/apps?limit=100")
    app_by = {}
    for a in apps:
        det = a.get("app_store") or a.get("play_store") or {}
        if det.get("bundle_id") == PKG or det.get("package_name") == PKG:
            app_by[a.get("type")] = a
    desired = [("play_store", f"{weekly_play_id}:{weekly_play_plan}", "$rc_weekly"),
               ("play_store", f"{MONTHLY_PLAY}:{MONTHLY_PLAN}", "$rc_monthly"),
               ("play_store", f"{YEARLY_PLAY}:{YEARLY_PLAN}", "$rc_annual"),
               ("app_store", weekly_apple_id, "$rc_weekly"),
               ("app_store", MONTHLY_APPLE, "$rc_monthly"),
               ("app_store", YEARLY_APPLE, "$rc_annual")]
    prods = rc_items(key, f"/projects/{pid}/products?limit=100")
    prod_by = {}
    for typ, sid, lookup in desired:
        aid = app_by[typ]["id"]
        ex = [p for p in prods if p.get("app_id") == aid and p.get("store_identifier") == sid]
        if ex:
            prod_by[(typ, sid)] = ex[0]; print("RC_PRODUCT_EXISTS", typ, sid); continue
        st, d = http("POST", f"{RC}/projects/{pid}/products", key,
                     {"store_identifier": sid, "app_id": aid, "type": "subscription"})
        print("RC_CREATE_PRODUCT", typ, sid, st, json.dumps(d)[:400])
        assert st in (200, 201), d
        prod_by[(typ, sid)] = d; prods.append(d)
    # entitlement pro: attach desired, detach remove_ads
    ents = rc_items(key, f"/projects/{pid}/entitlements?limit=100")
    ent = next(e for e in ents if e.get("lookup_key") == "pro")
    att = rc_items(key, f"/projects/{pid}/entitlements/{ent['id']}/products?limit=100")
    att_ids = {x["id"] for x in att}
    remove_ids = [p["id"] for p in prods if REMOVE_ADS in (p.get("store_identifier") or "")]
    detach = [i for i in remove_ids if i in att_ids]
    if detach:
        st, d = http("POST", f"{RC}/projects/{pid}/entitlements/{ent['id']}/actions/detach_products", key,
                     {"product_ids": detach})
        print("RC_DETACH_ENT_REMOVE_ADS", st, json.dumps(d)[:400])
    missing = [p["id"] for p in prod_by.values() if p["id"] not in att_ids]
    if missing:
        st, d = http("POST", f"{RC}/projects/{pid}/entitlements/{ent['id']}/actions/attach_products", key,
                     {"product_ids": missing})
        print("RC_ATTACH_ENT", st, json.dumps(d)[:400]); assert st in (200, 201), d
    # offering default packages
    offs = rc_items(key, f"/projects/{pid}/offerings?limit=100")
    off = next(o for o in offs if o.get("lookup_key") == "default")
    pkgs = rc_items(key, f"/projects/{pid}/offerings/{off['id']}/packages?limit=100")
    for lookup in sorted({d[2] for d in desired}):
        pk = next((x for x in pkgs if x.get("lookup_key") == lookup), None)
        if not pk:
            st, d = http("POST", f"{RC}/projects/{pid}/offerings/{off['id']}/packages", key,
                         {"lookup_key": lookup, "display_name": lookup})
            print("RC_CREATE_PKG", lookup, st, json.dumps(d)[:300]); assert st in (200, 201), d
            pk = d; pkgs.append(d)
        att = rc_items(key, f"/projects/{pid}/packages/{pk['id']}/products?limit=100")
        att_ids = {(x.get("product") or x)["id"] for x in att}
        want = [prod_by[(t, s)]["id"] for t, s, l in desired if l == lookup]
        miss = [i for i in want if i not in att_ids]
        if miss:
            st, d = http("POST", f"{RC}/projects/{pid}/packages/{pk['id']}/actions/attach_products", key,
                         {"products": [{"product_id": i, "eligibility_criteria": "all"} for i in miss]})
            print("RC_ATTACH_PKG", lookup, st, json.dumps(d)[:400]); assert st in (200, 201), d
    # remove_ads package: detach its products, then delete package if empty
    for pk in pkgs:
        att = rc_items(key, f"/projects/{pid}/packages/{pk['id']}/products?limit=100")
        ids = [(x.get("product") or x)["id"] for x in att
               if REMOVE_ADS in ((x.get("product") or x).get("store_identifier") or "")]
        if ids:
            st, d = http("POST", f"{RC}/projects/{pid}/packages/{pk['id']}/actions/detach_products", key,
                         {"product_ids": ids})
            print("RC_DETACH_PKG_REMOVE_ADS", pk.get("lookup_key"), st, json.dumps(d)[:400])
            if st not in (200, 201):
                st, d = http("POST", f"{RC}/projects/{pid}/packages/{pk['id']}/actions/detach_products", key,
                             {"products": [{"product_id": i} for i in ids]})
                print("RC_DETACH_PKG_REMOVE_ADS_ALT", st, json.dumps(d)[:400])
    # archive remove_ads RC products if API allows (state), else leave detached
    for p in prods:
        if REMOVE_ADS in (p.get("store_identifier") or ""):
            st, d = http("POST", f"{RC}/projects/{pid}/products/{p['id']}", key, {"state": "archived"})
            print("RC_ARCHIVE_REMOVE_ADS", p.get("store_identifier"), st, json.dumps(d)[:300])

pt = play_token(); at = asc_token(); key = os.environ["REVENUECAT_DEV_KEY"].strip()
if MODE == "apply":
    wp_id, wp_plan = play_apply(pt)
    wa_id = apple_apply(at)
    rc_apply(key, wp_id, wp_plan, wa_id)
    print("APPLY_DONE weekly_play", wp_id, wp_plan, "weekly_apple", wa_id)
else:
    play_state(pt); apple_state(at); rc_state(key)
print("DONE", MODE)
