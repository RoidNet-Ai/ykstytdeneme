#!/usr/bin/env python3
"""dgsprep products matrix audit/apply. Play + Apple + RevenueCat, API only.
Identity-guarded to com.roidnet.dgsprep / Apple 6844226780 / RC proj0e000530.
Never submits, publishes, withdraws, deletes, or changes an existing price.
Apply only creates/completes the two discount products missing on Apple and
links them in RevenueCat (entitlement pro + welcome offering)."""
import base64, hashlib, json, os, sys, time
import requests

MODE = sys.argv[1] if len(sys.argv) > 1 else "audit"
APPLY = MODE == "apply"
PKG = "com.roidnet.dgsprep"
APPLE_APP = "6844226780"
RC_PID = "proj0e000530"
BASE_IDS = ["pro_weekly", "pro_monthly", "pro_yearly", "pro_lifetime"]
DISC_IDS = ["pro_yrdisc", "pro_lifetime_discount"]
ALL_IDS = BASE_IDS + DISC_IDS
def log(*a): print(*a, flush=True)
log("DGS_MODE", MODE)

# ---------------- Play ----------------
play_prices = {}
play_prices_tr = {}
def play():
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    raw = os.environ.get("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON") or os.environ["FIREBASE_SA_JSON"]
    creds = service_account.Credentials.from_service_account_info(
        json.loads(raw), scopes=["https://www.googleapis.com/auth/androidpublisher"])
    s = AuthorizedSession(creds)
    B = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
    def money(p):
        return round(float(p.get("units", 0)) + p.get("nanos", 0) / 1e9, 2) if p else None
    def reg(configs):
        out = {}
        for rc in configs or []:
            if rc.get("regionCode") in ("US", "TR", "DE") and rc.get("price"):
                out[rc["regionCode"]] = money(rc["price"])
        return out
    r = s.get(f"{B}/subscriptions?pageSize=100"); log("DGS_PLAY subs list", r.status_code)
    for sub in (r.json().get("subscriptions") or []) if r.ok else []:
        pid = sub.get("productId")
        for bp in sub.get("basePlans") or []:
            prices = reg(bp.get("regionalConfigs"))
            if "US" in prices: play_prices[pid] = prices["US"]
            if "TR" in prices: play_prices_tr[pid] = prices["TR"]
            log("DGS_PLAY sub", pid, "plan", bp.get("basePlanId"), "state", bp.get("state"),
                "prices", prices, "regions", len(bp.get("regionalConfigs") or []),
                "listings", [(l.get("languageCode"), l.get("title")) for l in sub.get("listings") or []])
    r = s.get(f"{B}/oneTimeProducts?pageSize=100"); log("DGS_PLAY otp list", r.status_code)
    for p in (r.json().get("oneTimeProducts") or []) if r.ok else []:
        pid = p.get("productId")
        for po in p.get("purchaseOptions") or []:
            prices = reg(po.get("regionalPricingAndAvailabilityConfigs"))
            if "US" in prices: play_prices[pid] = prices["US"]
            if "TR" in prices: play_prices_tr[pid] = prices["TR"]
            log("DGS_PLAY otp", pid, "option", po.get("purchaseOptionId"), "state", po.get("state"),
                "prices", prices, "regions", len(po.get("regionalPricingAndAvailabilityConfigs") or []),
                "newRegions", {k: money(v) for k, v in (po.get("newRegionsConfig") or {}).items() if isinstance(v, dict)},
                "listings", [(l.get("languageCode"), l.get("title")) for l in p.get("listings") or []])
    log("DGS_PLAY_US_PRICES", json.dumps(play_prices))

# ---------------- Apple ----------------
ASC = "https://api.appstoreconnect.apple.com"
def asc_token():
    import jwt
    now = int(time.time())
    return jwt.encode({"iss": "b2ce6a35-e81a-49bf-8d70-71266b8ae739", "iat": now,
                       "exp": now + 900, "aud": "appstoreconnect-v1"},
                      os.environ["ASC_KEY_P8"].strip(), algorithm="ES256",
                      headers={"kid": "XNCL6YSP92", "typ": "JWT"})
def call(m, path, body=None, **params):
    h = {"Authorization": "Bearer " + asc_token()}
    if body is not None: h["Content-Type"] = "application/json"
    url = path if path.startswith("http") else ASC + path
    r = requests.request(m, url, headers=h, params=params or None,
                         data=None if body is None else json.dumps(body), timeout=180)
    try: d = r.json() if r.content else {}
    except Exception: d = {"raw": r.text[:400]}
    if r.status_code >= 400:
        log("DGS_ASC_ERR", m, path, r.status_code, json.dumps(d.get("errors") or d)[:600])
    return r.status_code, d
def getall(path, **params):
    out, url, first = [], path, True
    while url:
        if first:
            _, d = call("GET", url, **params); first = False
        else:
            _, d = call("GET", url)
        out += d.get("data", []) if isinstance(d.get("data"), list) else []
        url = (d.get("links") or {}).get("next")
    return out

def sub_usa(sid):
    rows, points, url = [], {}, f"/v1/subscriptions/{sid}/prices"
    first = True
    while url:
        if first:
            _, d = call("GET", url, include="subscriptionPricePoint,territory", limit=200); first = False
        else:
            _, d = call("GET", url)
        rows += d.get("data", [])
        points.update({i["id"]: i for i in d.get("included", []) if i["type"] == "subscriptionPricePoints"})
        url = (d.get("links") or {}).get("next")
    usa, future = None, []
    tur = None
    for pr in rows:
        rel = pr.get("relationships", {})
        terr = (rel.get("territory", {}).get("data") or {}).get("id")
        if terr == "TUR":
            pp = points.get((rel.get("subscriptionPricePoint", {}).get("data") or {}).get("id"), {})
            if not (pr.get("attributes") or {}).get("startDate"):
                tur = (pp.get("attributes") or {}).get("customerPrice")
        if terr == "USA":
            pp = points.get((rel.get("subscriptionPricePoint", {}).get("data") or {}).get("id"), {})
            price = (pp.get("attributes") or {}).get("customerPrice")
            start = (pr.get("attributes") or {}).get("startDate")
            if start: future.append((start, price))
            else: usa = price
    return usa, len(rows), future, tur

def iap_prices(iid):
    st, d = call("GET", f"/v2/inAppPurchases/{iid}/iapPriceSchedule", include="manualPrices,baseTerritory")
    out = []
    if d.get("data"):
        _, dp = call("GET", f"/v1/inAppPurchasePriceSchedules/{d['data']['id']}/manualPrices",
                     include="inAppPurchasePricePoint,territory", limit=200)
        terr = {i["id"]: i for i in dp.get("included", []) if i["type"] == "territories"}
        pts = {i["id"]: i for i in dp.get("included", []) if i["type"] == "inAppPurchasePricePoints"}
        for pr in dp.get("data", []):
            rel = pr.get("relationships", {})
            t = (rel.get("territory", {}).get("data") or {}).get("id")
            pp = pts.get((rel.get("inAppPurchasePricePoint", {}).get("data") or {}).get("id"), {})
            out.append((t, (pp.get("attributes") or {}).get("customerPrice"),
                        (pr.get("attributes") or {}).get("startDate")))
    return out

def describe_apple(tag):
    st, d = call("GET", f"/v1/apps?filter[bundleId]={PKG}&limit=5")
    apps = d.get("data", [])
    log(tag, "apps", [(a["id"], a["attributes"].get("name"), a["attributes"].get("bundleId")) for a in apps])
    assert len(apps) == 1 and apps[0]["id"] == APPLE_APP, "identity guard: Apple app mismatch"
    for v in getall(f"/v1/apps/{APPLE_APP}/appStoreVersions", limit=10):
        a = v["attributes"]
        log(tag, "version", v["id"], a.get("versionString"), a.get("appStoreState"), a.get("releaseType"))
    groups = getall(f"/v1/apps/{APPLE_APP}/subscriptionGroups", limit=50)
    subs = {}
    for g in groups:
        log(tag, "group", g["id"], g["attributes"].get("referenceName"),
            "locs", [(l["attributes"].get("locale"), l["attributes"].get("name"))
                     for l in getall(f"/v1/subscriptionGroups/{g['id']}/subscriptionGroupLocalizations", limit=50)])
        for s in getall(f"/v1/subscriptionGroups/{g['id']}/subscriptions", limit=50):
            a = s["attributes"]; subs[a.get("productId")] = (g["id"], s)
            usa, rows, future, tur = sub_usa(s["id"])
            locs = getall(f"/v1/subscriptions/{s['id']}/subscriptionLocalizations", limit=50)
            st2, av = call("GET", f"/v1/subscriptions/{s['id']}/subscriptionAvailability")
            terr_n = 0
            if av.get("data"):
                terr_n = len(getall(f"/v1/subscriptionAvailabilities/{av['data']['id']}/availableTerritories", limit=200))
            st3, shot = call("GET", f"/v1/subscriptions/{s['id']}/appStoreReviewScreenshot")
            log(tag, "sub", a.get("productId"), s["id"], a.get("state"), a.get("subscriptionPeriod"),
                "USA", usa, "TUR", tur, "priceRows", rows, "future", future,
                "locs", [(l["attributes"].get("locale"), l["attributes"].get("name"),
                          len(l["attributes"].get("description") or "")) for l in locs],
                "terr", terr_n, "reviewShot", bool(shot.get("data")), "reviewNote", bool(a.get("reviewNote")))
    for suffix in ALL_IDS:
        if f"{PKG}.{suffix}" not in subs:
            log(tag, "sub MISSING", f"{PKG}.{suffix}")
    # TUR price tiers near discount targets, from an existing yearly sub + lifetime iap
    ysub = subs.get(f"{PKG}.pro_yearly")
    if ysub:
        pts = getall(f"/v1/subscriptions/{ysub[1]['id']}/pricePoints",
                     **{"filter[territory]": "TUR", "limit": 200})
        vals = sorted(float(p["attributes"]["customerPrice"]) for p in pts
                      if p["attributes"].get("customerPrice"))
        log(tag, "sub TUR tiers near 1000", [v for v in vals if 700 <= v <= 1600])
    iaps = {}
    for ver in ("inAppPurchasesV2", "inAppPurchases"):
        for x in getall(f"/v1/apps/{APPLE_APP}/{ver}", limit=50):
            a = x["attributes"]
            if ver == "inAppPurchases":
                log(tag, "iap-v1-shadow", a.get("productId"), x["id"], a.get("state"), a.get("inAppPurchaseType"))
                continue
            iaps.setdefault(a.get("productId"), x)
            locs = getall(f"/v2/inAppPurchases/{x['id']}/inAppPurchaseLocalizations", limit=50)
            st2, av = call("GET", f"/v2/inAppPurchases/{x['id']}/inAppPurchaseAvailability")
            terr_n = 0
            if av.get("data"):
                terr_n = len(getall(f"/v1/inAppPurchaseAvailabilities/{av['data']['id']}/availableTerritories", limit=200))
            st3, shot = call("GET", f"/v2/inAppPurchases/{x['id']}/appStoreReviewScreenshot")
            prices = iap_prices(x["id"])
            usa = [p for p in prices if p[0] == "USA"]
            log(tag, "iap", ver, a.get("productId"), x["id"], a.get("state"), a.get("inAppPurchaseType"),
                "USA", usa, "allPrices", prices[:5], "priceRows", len(prices),
                "locs", [(l["attributes"].get("locale"), l["attributes"].get("name"),
                          len(l["attributes"].get("description") or "")) for l in locs],
                "terr", terr_n, "reviewShot", bool(shot.get("data")), "reviewNote", bool(a.get("reviewNote")))
    for suffix in ALL_IDS:
        if f"{PKG}.{suffix}" not in iaps and f"{PKG}.{suffix}" not in subs:
            log(tag, "product MISSING everywhere", f"{PKG}.{suffix}")
    return groups, subs, iaps

# ---- apply helpers (create/complete only; no price change on existing) ----
NOTE = ("Unlocks all DGS practice questions and mock exams and removes ads. "
        "Free tier stays open without purchase; no account or demo login needed.")
SUB_LOCS = {
    "pro_weekly": {"en-US": ("Pro Weekly", "All questions and mock exams, no ads, for 1 week."),
                   "ar-SA": ("برو أسبوعي", "كل الأسئلة بلا إعلانات لمدة أسبوع."),
                   "tr": ("Pro Haftalık", "Tüm sorular ve deneme sınavları, reklamsız, 1 hafta.")},
    "pro_monthly": {"en-US": ("Pro Monthly", "All questions and mock exams, no ads, for 1 month."),
                    "ar-SA": ("برو شهري", "كل الأسئلة بلا إعلانات لمدة شهر."),
                    "tr": ("Pro Aylık", "Tüm sorular ve deneme sınavları, reklamsız, 1 ay.")},
    "pro_yearly": {"en-US": ("Pro Yearly", "All questions and mock exams, no ads, for 1 year."),
                   "ar-SA": ("برو سنوي", "كل الأسئلة بلا إعلانات لمدة سنة."),
                   "tr": ("Pro Yıllık", "Tüm sorular ve deneme sınavları, reklamsız, 1 yıl.")},
    "pro_yrdisc": {"en-US": ("Pro Yearly Special Offer", "All questions and mock exams, no ads, for 1 year."),
                   "ar-SA": ("برو سنوي عرض خاص", "كل الأسئلة بلا إعلانات لمدة سنة."),
                   "tr": ("Pro Yıllık Özel Teklif", "Tüm sorular ve deneme sınavları, reklamsız, 1 yıl.")},
}
IAP_LOCS = {
    "pro_lifetime": {"en-US": ("Pro Lifetime", "All questions and mock exams, no ads, forever."),
                     "ar-SA": ("برو مدى الحياة", "كل الأسئلة بلا إعلانات مدى الحياة."),
                     "tr": ("Pro Ömür Boyu", "Tüm sorular ve deneme sınavları, reklamsız, ömür boyu.")},
    "pro_lifetime_discount": {"en-US": ("Pro Lifetime Special Offer", "All questions and mock exams, no ads, forever."),
                              "ar-SA": ("برو مدى الحياة عرض خاص", "كل الأسئلة بلا إعلانات مدى الحياة."),
                              "tr": ("Pro Ömür Boyu Özel Teklif", "Tüm sorular ve deneme sınavları, reklamsız, ömür boyu.")},
}
def territories():
    return [t["id"] for t in getall("/v1/territories", limit=200)]

def sub_price_point(sid, amount, territory="TUR"):
    url = f"/v1/subscriptions/{sid}/pricePoints"
    first = True
    while url:
        if first:
            _, d = call("GET", url, **{"filter[territory]": territory, "include": "territory", "limit": 200}); first = False
        else:
            _, d = call("GET", url)
        for p in d.get("data", []):
            terr = ((p.get("relationships", {}).get("territory", {}).get("data") or {}).get("id"))
            cp = p["attributes"].get("customerPrice")
            if cp is not None and abs(float(cp) - float(amount)) < 0.001 and terr == territory:
                return p["id"]
        url = (d.get("links") or {}).get("next")
    return None

def set_sub_price(sid, amount, territory="TUR"):
    pp = sub_price_point(sid, amount, territory)
    if not pp:
        log("DGS_APPLY sub price point NOT FOUND", sid, amount, territory); return False
    attrs = {"startDate": None, "preserveCurrentPrice": False}
    st, d = call("POST", "/v1/subscriptionPrices",
                 {"data": {"type": "subscriptionPrices", "attributes": attrs,
                           "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sid}},
                                             "subscriptionPricePoint": {"data": {"type": "subscriptionPricePoints", "id": pp}},
                                             "territory": {"data": {"type": "territories", "id": territory}}}}})
    log("DGS_APPLY sub price", territory, sid, amount, st)
    if st >= 400: return False
    _, d = call("GET", f"/v1/subscriptionPricePoints/{pp}/equalizations", include="territory", limit=200)
    failed = 0
    for e in d.get("data", []):
        terr = ((e.get("relationships", {}).get("territory", {}).get("data") or {}).get("id")) \
            or e.get("attributes", {}).get("territory")
        if not terr:
            failed += 1; continue
        st2, _ = call("POST", "/v1/subscriptionPrices",
                      {"data": {"type": "subscriptionPrices", "attributes": attrs,
                                "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sid}},
                                                  "subscriptionPricePoint": {"data": {"type": "subscriptionPricePoints", "id": e["id"]}},
                                                  "territory": {"data": {"type": "territories", "id": terr}}}}})
        if st2 >= 400 and st2 != 409: failed += 1
    log("DGS_APPLY sub prices equalized", sid, "failed", failed)
    return failed == 0

def review_shot_bytes():
    # Reuse an existing COMPLETE en-US store screenshot asset (public CDN image).
    for v in getall(f"/v1/apps/{APPLE_APP}/appStoreVersions", limit=10):
        for l in getall(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations", limit=50):
            if l["attributes"].get("locale") != "en-US": continue
            for st_ in getall(f"/v1/appStoreVersionLocalizations/{l['id']}/appScreenshotSets", limit=50):
                for sh in getall(f"/v1/appScreenshotSets/{st_['id']}/appScreenshots", limit=50):
                    ia = sh["attributes"].get("imageAsset") or {}
                    if ia.get("templateUrl"):
                        url = ia["templateUrl"].replace("{w}", str(ia.get("width") or 1290)) \
                            .replace("{h}", str(ia.get("height") or 2796)).replace("{f}", "png")
                        r = requests.get(url, timeout=180)
                        log("DGS_APPLY review shot source", r.status_code, len(r.content))
                        if r.ok and len(r.content) > 10000:
                            return r.content
    return None

def upload_parts(ops, raw):
    for op in ops or []:
        headers = {h["name"]: h["value"] for h in op.get("requestHeaders", [])}
        chunk = raw[op["offset"]:op["offset"] + op["length"]]
        r = requests.request(op["method"], op["url"], headers=headers, data=chunk, timeout=180)
        log("DGS_APPLY upload part", r.status_code)

def complete_sub(sid, suffix, usd):
    if suffix in SUB_LOCS:
        locs = getall(f"/v1/subscriptions/{sid}/subscriptionLocalizations", limit=50)
        have = {l["attributes"].get("locale") for l in locs}
        for loc, (name, desc) in SUB_LOCS[suffix].items():
            if loc not in have:
                st, _ = call("POST", "/v1/subscriptionLocalizations",
                             {"data": {"type": "subscriptionLocalizations",
                                       "attributes": {"locale": loc, "name": name, "description": desc},
                                       "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sid}}}}})
                log("DGS_APPLY sub loc", suffix, loc, st)
    st, av = call("GET", f"/v1/subscriptions/{sid}/subscriptionAvailability")
    if st >= 400 or not av.get("data"):
        terrs = territories()
        st, _ = call("POST", "/v1/subscriptionAvailabilities",
                     {"data": {"type": "subscriptionAvailabilities",
                               "attributes": {"availableInNewTerritories": True},
                               "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sid}},
                                                 "availableTerritories": {"data": [{"type": "territories", "id": t} for t in terrs]}}}})
        log("DGS_APPLY sub availability", suffix, st, len(terrs))
    # Fill a missing territory (174/175 leaves a sub MISSING_METADATA).
    st, av = call("GET", f"/v1/subscriptions/{sid}/subscriptionAvailability")
    if av.get("data"):
        have_t = {t["id"] for t in getall(
            f"/v1/subscriptionAvailabilities/{av['data']['id']}/availableTerritories", limit=200)}
        missing_t = [t for t in territories() if t not in have_t]
        log("DGS_APPLY sub territories", suffix, len(have_t), "missing", missing_t)
        if missing_t:
            st, _ = call("PATCH", f"/v1/subscriptionAvailabilities/{av['data']['id']}",
                         {"data": {"type": "subscriptionAvailabilities", "id": av["data"]["id"],
                                   "attributes": {"availableInNewTerritories": True},
                                   "relationships": {"availableTerritories": {"data": [
                                       {"type": "territories", "id": t}
                                       for t in sorted(have_t | set(missing_t))]}}}})
            log("DGS_APPLY sub availability patch", suffix, st)
            # price row for each missing territory from TUR equalizations
            tur_pp = sub_price_point(sid, {"pro_weekly": 99.99, "pro_monthly": 199.99,
                                           "pro_yearly": 1499.99, "pro_yrdisc": 1000.0}.get(suffix, 0), "TUR") \
                if suffix in ("pro_weekly", "pro_monthly", "pro_yearly", "pro_yrdisc") else None
            if tur_pp:
                _, d = call("GET", f"/v1/subscriptionPricePoints/{tur_pp}/equalizations",
                            include="territory", limit=200)
                for e in d.get("data", []):
                    terr = ((e.get("relationships", {}).get("territory", {}).get("data") or {}).get("id")) \
                        or e.get("attributes", {}).get("territory")
                    if terr in missing_t:
                        st2, _ = call("POST", "/v1/subscriptionPrices",
                                      {"data": {"type": "subscriptionPrices",
                                                "attributes": {"startDate": None, "preserveCurrentPrice": False},
                                                "relationships": {
                                                    "subscription": {"data": {"type": "subscriptions", "id": sid}},
                                                    "subscriptionPricePoint": {"data": {"type": "subscriptionPricePoints", "id": e["id"]}},
                                                    "territory": {"data": {"type": "territories", "id": terr}}}}})
                        log("DGS_APPLY sub missing-terr price", suffix, terr, st2)
    usa, rows, _, tur = sub_usa(sid)
    if rows == 0 and usd:
        set_sub_price(sid, usd, "TUR")
    else:
        log("DGS_APPLY sub price kept", suffix, "USA", usa, "TUR", tur, "rows", rows)
    st, shot = call("GET", f"/v1/subscriptions/{sid}/appStoreReviewScreenshot")
    if not (st < 400 and shot.get("data")):
        raw = review_shot_bytes()
        if raw:
            st, d = call("POST", "/v1/subscriptionAppStoreReviewScreenshots",
                         {"data": {"type": "subscriptionAppStoreReviewScreenshots",
                                   "attributes": {"fileName": "01.png", "fileSize": len(raw)},
                                   "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sid}}}}})
            log("DGS_APPLY sub review shot create", suffix, st)
            if st < 400:
                upload_parts(d["data"]["attributes"].get("uploadOperations"), raw)
                st, _ = call("PATCH", f"/v1/subscriptionAppStoreReviewScreenshots/{d['data']['id']}",
                             {"data": {"type": "subscriptionAppStoreReviewScreenshots", "id": d["data"]["id"],
                                       "attributes": {"uploaded": True,
                                                      "sourceFileChecksum": hashlib.md5(raw).hexdigest()}}})
                log("DGS_APPLY sub review shot commit", suffix, st)

def complete_iap(iid, suffix, usd):
    call("PATCH", f"/v2/inAppPurchases/{iid}",
         {"data": {"type": "inAppPurchases", "id": iid, "attributes": {"reviewNote": NOTE}}})
    vers = []
    for _ in range(12):
        vers = getall(f"/v2/inAppPurchases/{iid}/versions", limit=10)
        if vers: break
        time.sleep(15)
    log("DGS_APPLY iap versions", suffix, [(v["id"], v["attributes"].get("state")) for v in vers])
    if suffix in IAP_LOCS:
        locs = getall(f"/v2/inAppPurchases/{iid}/inAppPurchaseLocalizations", limit=50)
        have = {l["attributes"].get("locale") for l in locs}
        for loc, (name, desc) in IAP_LOCS[suffix].items():
            if loc not in have and vers:
                st, _ = call("POST", "/v2/inAppPurchaseLocalizations",
                             {"data": {"type": "inAppPurchaseLocalizations",
                                       "attributes": {"locale": loc, "name": name, "description": desc},
                                       "relationships": {"version": {"data": {"type": "inAppPurchaseVersions", "id": vers[0]["id"]}}}}})
                log("DGS_APPLY iap loc", suffix, loc, st)
    st, av = call("GET", f"/v2/inAppPurchases/{iid}/inAppPurchaseAvailability")
    if st >= 400 or not av.get("data"):
        terrs = territories()
        st, _ = call("POST", "/v1/inAppPurchaseAvailabilities",
                     {"data": {"type": "inAppPurchaseAvailabilities",
                               "attributes": {"availableInNewTerritories": True},
                               "relationships": {"inAppPurchase": {"data": {"type": "inAppPurchases", "id": iid}},
                                                 "availableTerritories": {"data": [{"type": "territories", "id": t} for t in terrs]}}}})
        log("DGS_APPLY iap availability", suffix, st, len(terrs))
    prices = iap_prices(iid)
    if not prices and usd:
        target = float(usd)
        ppid = None
        url, first = f"/v2/inAppPurchases/{iid}/pricePoints", True
        while url and not ppid:
            if first:
                _, d = call("GET", url, **{"filter[territory]": "TUR", "limit": 200}); first = False
            else:
                _, d = call("GET", url)
            for p in d.get("data", []):
                cp = p["attributes"].get("customerPrice")
                if cp is not None and abs(float(cp) - target) < 0.001:
                    ppid = p["id"]; break
            url = (d.get("links") or {}).get("next")
        log("DGS_APPLY iap price point TUR", suffix, target, bool(ppid))
        if ppid:
            st, _ = call("POST", "/v1/inAppPurchasePriceSchedules",
                         {"data": {"type": "inAppPurchasePriceSchedules",
                                   "relationships": {"inAppPurchase": {"data": {"type": "inAppPurchases", "id": iid}},
                                                     "baseTerritory": {"data": {"type": "territories", "id": "TUR"}},
                                                     "manualPrices": {"data": [{"type": "inAppPurchasePrices", "id": "${price1}"}]}}},
                          "included": [{"type": "inAppPurchasePrices", "id": "${price1}",
                                        "attributes": {"startDate": None},
                                        "relationships": {"inAppPurchasePricePoint": {"data": {"type": "inAppPurchasePricePoints", "id": ppid}},
                                                          "territory": {"data": {"type": "territories", "id": "TUR"}}}}]})
            log("DGS_APPLY iap price schedule", suffix, st)
    else:
        log("DGS_APPLY iap price kept", suffix, prices)
    st, shot = call("GET", f"/v2/inAppPurchases/{iid}/appStoreReviewScreenshot")
    if not (st < 400 and shot.get("data")):
        raw = review_shot_bytes()
        if raw:
            st, d = call("POST", "/v1/inAppPurchaseAppStoreReviewScreenshots",
                         {"data": {"type": "inAppPurchaseAppStoreReviewScreenshots",
                                   "attributes": {"fileName": "01.png", "fileSize": len(raw)},
                                   "relationships": {"inAppPurchaseV2": {"data": {"type": "inAppPurchases", "id": iid}}}}})
            log("DGS_APPLY iap review shot create", suffix, st)
            if st < 400:
                upload_parts(d["data"]["attributes"].get("uploadOperations"), raw)
                st, _ = call("PATCH", f"/v1/inAppPurchaseAppStoreReviewScreenshots/{d['data']['id']}",
                             {"data": {"type": "inAppPurchaseAppStoreReviewScreenshots", "id": d["data"]["id"],
                                       "attributes": {"uploaded": True,
                                                      "sourceFileChecksum": hashlib.md5(raw).hexdigest()}}})
                log("DGS_APPLY iap review shot commit", suffix, st)

def apple():
    groups, subs, iaps = describe_apple("DGS_ASC_BEFORE")
    if not APPLY:
        return
    assert groups, "no subscription group"
    gid = groups[0]["id"]
    glocs = getall(f"/v1/subscriptionGroups/{gid}/subscriptionGroupLocalizations", limit=50)
    have_g = {l["attributes"].get("locale") for l in glocs}
    for loc, name in (("en-US", "Pro"), ("ar-SA", "برو"), ("tr", "Pro")):
        if loc not in have_g:
            st, _ = call("POST", "/v1/subscriptionGroupLocalizations",
                         {"data": {"type": "subscriptionGroupLocalizations",
                                   "attributes": {"locale": loc, "name": name},
                                   "relationships": {"subscriptionGroup": {"data": {"type": "subscriptionGroups", "id": gid}}}}})
            log("DGS_APPLY group loc", loc, st)
    for suffix in ("pro_weekly", "pro_monthly", "pro_yearly"):
        pid0 = f"{PKG}.{suffix}"
        if pid0 in subs:
            complete_sub(subs[pid0][1]["id"], suffix, None)
    if f"{PKG}.pro_lifetime" in iaps:
        complete_iap(iaps[f"{PKG}.pro_lifetime"]["id"], "pro_lifetime", None)
    # create missing discount subscription
    pid = f"{PKG}.pro_yrdisc"
    if pid not in subs:
        st, d = call("POST", "/v1/subscriptions",
                     {"data": {"type": "subscriptions",
                               "attributes": {"name": "Pro Yearly Special Offer", "productId": pid,
                                              "subscriptionPeriod": "ONE_YEAR", "familySharable": False,
                                              "reviewNote": NOTE},
                               "relationships": {"group": {"data": {"type": "subscriptionGroups", "id": gid}}}}})
        log("DGS_APPLY sub create", pid, st, d.get("data", {}).get("id"))
        if st < 400:
            subs[pid] = (gid, d["data"])
    if pid in subs:
        complete_sub(subs[pid][1]["id"], "pro_yrdisc", play_prices_tr.get(pid))
    # create missing discount lifetime IAP
    pid = f"{PKG}.pro_lifetime_discount"
    if pid not in iaps:
        st, d = call("POST", "/v2/inAppPurchases",
                     {"data": {"type": "inAppPurchases",
                               "attributes": {"name": "Pro Lifetime Special Offer", "productId": pid,
                                              "inAppPurchaseType": "NON_CONSUMABLE", "familySharable": False,
                                              "reviewNote": NOTE},
                               "relationships": {"app": {"data": {"type": "apps", "id": APPLE_APP}}}}})
        log("DGS_APPLY iap create", pid, st, d.get("data", {}).get("id"))
        if st < 400:
            iaps[pid] = d["data"]
    if pid in iaps:
        complete_iap(iaps[pid]["id"], "pro_lifetime_discount", play_prices_tr.get(pid))
    describe_apple("DGS_ASC_AFTER")

# ---------------- RevenueCat ----------------
def revenuecat():
    key = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
    if not key:
        log("DGS_RC_NO_KEY"); return
    H = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
    B = "https://api.revenuecat.com"
    def rcall(m, path, body=None):
        r = requests.request(m, B + path, headers=H, json=body, timeout=90)
        if r.status_code >= 400:
            log("DGS_RC_ERR", m, path, r.status_code, r.text[:400])
        try: return r.status_code, (r.json() if r.content else {})
        except Exception: return r.status_code, {}
    def items(path):
        out, url = [], path
        while url:
            st, d = rcall("GET", url)
            if st >= 400: break
            out += d.get("items", [])
            nxt = d.get("next_page")
            url = nxt.replace(B, "") if nxt else None
        return out
    projects = items("/v2/projects?limit=100")
    proj = next((x for x in projects if x.get("id") == RC_PID), None)
    log("DGS_RC project", proj and proj.get("id"), proj and proj.get("name"), "total", len(projects))
    assert proj, "identity guard: RC project not found"
    apps = items(f"/v2/projects/{RC_PID}/apps?limit=100")
    for a in apps:
        flags = {f"{s}.{k}": v for s in ("play_store", "app_store")
                 for k, v in (a.get(s) or {}).items() if isinstance(v, bool)}
        ident = (a.get("play_store") or {}).get("package_name") or (a.get("app_store") or {}).get("bundle_id")
        log("DGS_RC app", a["id"], a.get("type"), a.get("name"), ident, flags)
    apple_app = next((a for a in apps if a.get("type") == "app_store"
                      and (a.get("app_store") or {}).get("bundle_id") == PKG), None)
    play_app = next((a for a in apps if a.get("type") == "play_store"
                     and (a.get("play_store") or {}).get("package_name") == PKG), None)
    assert apple_app and play_app, "identity guard: RC apps mismatch"
    st, cust = rcall("GET", f"/v2/projects/{RC_PID}/customers?limit=1")
    log("DGS_RC customers probe", st, "items", len(cust.get("items", [])) if isinstance(cust, dict) else None)
    def describe(tag):
        products = items(f"/v2/projects/{RC_PID}/products?limit=100")
        log(tag, "products", [(p.get("store_identifier"), p.get("type"), p["id"], p.get("app_id")) for p in products])
        ents = items(f"/v2/projects/{RC_PID}/entitlements?limit=100")
        for e in ents:
            eps = items(f"/v2/projects/{RC_PID}/entitlements/{e['id']}/products?limit=100")
            log(tag, "entitlement", e.get("lookup_key"), e["id"],
                [(x.get("store_identifier"), x.get("app_id")) for x in eps])
        by_id = {p["id"]: p for p in products}
        offerings = items(f"/v2/projects/{RC_PID}/offerings?limit=100")
        for o in offerings:
            for x in items(f"/v2/projects/{RC_PID}/offerings/{o['id']}/packages?limit=100"):
                attached = items(f"/v2/projects/{RC_PID}/packages/{x['id']}/products?limit=100")
                log(tag, "offering", o.get("lookup_key"), "current", o.get("is_current"),
                    "package", x.get("lookup_key"), x["id"],
                    [(by_id.get((pp.get("product") or {}).get("id")) or {}).get("store_identifier")
                     for pp in attached])
        return products, ents, offerings
    products, ents, offerings = describe("DGS_RC_BEFORE")
    if not APPLY:
        return
    by_key = {(p.get("app_id"), p.get("store_identifier")): p for p in products}
    wanted = [(apple_app["id"], f"{PKG}.pro_yrdisc", "subscription", "Pro Yearly Special Offer"),
              (apple_app["id"], f"{PKG}.pro_lifetime_discount", "non_consumable", "Pro Lifetime Special Offer")]
    for app_id, store_id, typ, name in wanted:
        if (app_id, store_id) not in by_key:
            st, d = rcall("POST", f"/v2/projects/{RC_PID}/products",
                          {"store_identifier": store_id, "app_id": app_id, "type": typ, "display_name": name})
            log("DGS_RC create product", store_id, st, d.get("id"))
    products, ents, offerings = describe("DGS_RC_MID")
    by_key = {(p.get("app_id"), p.get("store_identifier")): p for p in products}
    ent = next((e for e in ents if e.get("lookup_key") == "pro"), None)
    new_ids = [by_key[(a, s)]["id"] for a, s, _, _ in wanted if (a, s) in by_key]
    if ent and new_ids:
        st, _ = rcall("POST", f"/v2/projects/{RC_PID}/entitlements/{ent['id']}/actions/attach_products",
                      {"product_ids": new_ids})
        log("DGS_RC entitlement attach", st, new_ids)
    # Attach each new Apple discount product to the welcome package that already
    # holds the matching Play discount product (annual -> yrdisc, lifetime -> lifetime_discount).
    play_disc = {f"{PKG}.pro_yrdisc:yearly": f"{PKG}.pro_yrdisc",
                 f"{PKG}.pro_lifetime_discount": f"{PKG}.pro_lifetime_discount"}
    by_id = {p["id"]: p for p in products}
    welcome = next((o for o in offerings if o.get("lookup_key") == "welcome"), None)
    if welcome:
        for x in items(f"/v2/projects/{RC_PID}/offerings/{welcome['id']}/packages?limit=100"):
            attached = items(f"/v2/projects/{RC_PID}/packages/{x['id']}/products?limit=100")
            store_ids = [(by_id.get((pp.get("product") or {}).get("id")) or {}).get("store_identifier")
                         for pp in attached]
            attached_keys = {((by_id.get((pp.get("product") or {}).get("id")) or {}).get("app_id"),
                              (by_id.get((pp.get("product") or {}).get("id")) or {}).get("store_identifier"))
                             for pp in attached}
            for play_id, apple_id in play_disc.items():
                if play_id in store_ids and (apple_app["id"], apple_id) not in attached_keys:
                    prod = by_key.get((apple_app["id"], apple_id))
                    if prod:
                        st, _ = rcall("POST", f"/v2/projects/{RC_PID}/packages/{x['id']}/actions/attach_products",
                                      {"products": [{"product_id": prod["id"], "eligibility_criteria": "all"}]})
                        log("DGS_RC welcome attach", x.get("lookup_key"), apple_id, st)
    # Store credentials: push only what RevenueCat reports unconfigured.
    apple_flags = apple_app.get("app_store") or {}
    if not (apple_flags.get("app_store_connect_api_key_configured")
            and apple_flags.get("subscription_key_configured")):
        body = {"app_store": {
            "bundle_id": PKG,
            "app_store_connect_api_key": os.environ.get("ASC_KEY_P8", "").strip(),
            "app_store_connect_api_key_id": "XNCL6YSP92",
            "app_store_connect_api_key_issuer": "b2ce6a35-e81a-49bf-8d70-71266b8ae739",
            "subscription_private_key": os.environ.get("ASC_SUBSCRIPTION_KEY_P8", "").strip(),
            "subscription_key_id": os.environ.get("ASC_SUBSCRIPTION_KEY_ID", "").strip(),
            "subscription_key_issuer": os.environ.get("ASC_SUBSCRIPTION_ISSUER_ID", "").strip(),
            "app_store_connect_vendor_number": "91129713"}}
        body["app_store"] = {k: v for k, v in body["app_store"].items() if v}
        log("DGS_RC credential fields", sorted(body["app_store"]))
        st, _ = rcall("POST", f"/v2/projects/{RC_PID}/apps/{apple_app['id']}", body)
        log("DGS_RC credentials iOS push", st)
        for env_name in ("production", "sandbox"):
            st, _ = rcall("POST", f"/v2/projects/{RC_PID}/apps/{apple_app['id']}"
                          "/actions/configure_app_store_server_notifications",
                          {"environment": env_name, "overwrite": False})
            log("DGS_RC ASN", env_name, st)
        apps2 = items(f"/v2/projects/{RC_PID}/apps?limit=100")
        for a in apps2:
            flags = {f"{s}.{k}": v for s in ("play_store", "app_store")
                     for k, v in (a.get(s) or {}).items() if isinstance(v, bool)}
            log("DGS_RC_AFTER app", a["id"], a.get("type"), flags)
    describe("DGS_RC_AFTER")

for name, fn in (("play", play), ("apple", apple), ("revenuecat", revenuecat)):
    try:
        fn()
    except Exception as e:
        import traceback; traceback.print_exc()
        log("DGS_SECTION_FAILED", name, repr(e)[:300])
log("DGS_DONE", MODE)
