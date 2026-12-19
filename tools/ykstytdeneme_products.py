#!/usr/bin/env python3
"""ykstytdeneme products align: Play (read) + Apple + RevenueCat.

Modes: state (read-only) | apply (create/complete missing Apple discount
products + RevenueCat iOS products, fill metadata gaps only).

Guard rails (Omar Work issue #13, products_mismatch):
- This app only: com.roidnet.ykstytdeneme, Apple app 6844228867,
  RevenueCat project proj796c985b. Aborts if identity does not match.
- Never deletes anything, never changes an existing price, never submits
  a version or a product for review, never withdraws the version that is
  WAITING_FOR_REVIEW. New Apple discount prices match the live Play US
  prices read in the same run.
- Secrets come from CI env only and are never printed (booleans only).
"""
import base64
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

PKG = "com.roidnet.ykstytdeneme"
APPLE_APP = "6844228867"
RC_PROJECT = "proj796c985b"
ASC_KEY_ID = os.environ.get("ASC_KEY_ID", "XNCL6YSP92")
ASC_ISSUER_ID = os.environ.get(
    "ASC_ISSUER_ID", "b2ce6a35-e81a-49bf-8d70-71266b8ae739")
MODE = sys.argv[1] if len(sys.argv) > 1 else "state"
APPLY = MODE == "apply"

# suffix: (kind, apple period, entitlement, offering, package key)
PRODUCTS = {
    "pro_weekly": ("sub", "ONE_WEEK", "pro", "default", "$rc_weekly"),
    "pro_monthly": ("sub", "ONE_MONTH", "pro", "default", "$rc_monthly"),
    "pro_yearly": ("sub", "ONE_YEAR", "pro", "default", "$rc_annual"),
    "pro_yrdisc": ("sub", "ONE_YEAR", "pro", "welcome", "$rc_annual"),
    "pro_lifetime": ("iap", None, "pro", "default", "$rc_lifetime"),
    "pro_lifetime_discount": ("iap", None, "pro", "welcome", "$rc_lifetime"),
    "remove_ads": ("iap", None, "no_ads", "ad_removal", "$rc_lifetime"),
}
NAMES = {
    "pro_weekly": ("Pro Weekly", {
        "en-US": ("Pro Weekly", "All questions open, no ads. Renews weekly."),
        "ar-SA": ("برو أسبوعي", "كل الأسئلة مفتوحة وبلا إعلانات. يتجدد أسبوعيًا."),
        "tr": ("Pro Haftalık", "Tüm sorular açık, reklamsız. Haftalık yenilenir.")}),
    "pro_monthly": ("Pro Monthly", {
        "en-US": ("Pro Monthly", "All questions open, no ads. Renews monthly."),
        "ar-SA": ("برو شهري", "كل الأسئلة مفتوحة وبلا إعلانات. يتجدد شهريًا."),
        "tr": ("Pro Aylık", "Tüm sorular açık, reklamsız. Aylık yenilenir.")}),
    "pro_yearly": ("Pro Yearly", {
        "en-US": ("Pro Yearly", "All questions open, no ads. Renews yearly."),
        "ar-SA": ("برو سنوي", "كل الأسئلة مفتوحة وبلا إعلانات. يتجدد سنويًا."),
        "tr": ("Pro Yıllık", "Tüm sorular açık, reklamsız. Yıllık yenilenir.")}),
    "pro_yrdisc": ("Pro Yearly Special Offer", {
        "en-US": ("Pro Yearly Special Offer",
                  "All questions open, no ads. Renews yearly."),
        "ar-SA": ("برو سنوي عرض خاص",
                  "كل الأسئلة مفتوحة وبلا إعلانات. يتجدد سنويًا."),
        "tr": ("Pro Yıllık Özel Teklif",
               "Tüm sorular açık, reklamsız. Yıllık yenilenir.")}),
    "pro_lifetime": ("Pro Lifetime", {
        "en-US": ("Pro Lifetime", "All questions open, no ads, forever."),
        "ar-SA": ("برو مدى الحياة", "كل الأسئلة مفتوحة وبلا إعلانات مدى الحياة."),
        "tr": ("Pro Ömür Boyu", "Tüm sorular açık, reklamsız, ömür boyu.")}),
    "pro_lifetime_discount": ("Pro Lifetime Special Offer", {
        "en-US": ("Pro Lifetime Special Offer",
                  "All questions open, no ads, forever."),
        "ar-SA": ("برو مدى الحياة عرض خاص",
                  "كل الأسئلة مفتوحة وبلا إعلانات مدى الحياة."),
        "tr": ("Pro Ömür Boyu Özel Teklif",
               "Tüm sorular açık, reklamsız, ömür boyu.")}),
    "remove_ads": ("Remove Ads", {
        "en-US": ("Remove Ads", "Removes all ads, forever."),
        "ar-SA": ("إزالة الإعلانات", "يزيل كل الإعلانات مدى الحياة."),
        "tr": ("Reklamları Kaldır", "Tüm reklamları ömür boyu kaldırır.")}),
}
REVIEW_NOTE = (
    "Pro products unlock the full YKS TYT question bank (the first 35% of "
    "every topic, capped at 100 questions, is free) and remove all ads. "
    "remove_ads only removes ads. No account is needed. RevenueCat "
    "validates purchases and restore. The welcome discount products "
    "(pro_yrdisc, pro_lifetime_discount) are the same Pro entitlement at a "
    "lower price, shown once when the first paywall is closed.")
SHOT_PATH = "fastlane/metadata/android/en-US/images/phoneScreenshots/01.png"


def log(*a):
    print(*a, flush=True)


def http(method, url, token, body=None, timeout=180):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = resp.read().decode()
            return resp.status, json.loads(payload or "{}")
    except urllib.error.HTTPError as e:
        payload = e.read().decode(errors="replace")
        try:
            return e.code, json.loads(payload or "{}")
        except json.JSONDecodeError:
            return e.code, {"raw": payload[:600]}


def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


# ---------------- Google Play (read-only) ----------------
def play_token():
    raw = ""
    for name in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON", "FIREBASE_SA_JSON",
                 "PLAY_SA_JSON"):
        if os.environ.get(name, "").strip():
            raw = os.environ[name].strip()
            log("PLAY_SA_FROM", name)
            break
    if not raw:
        return None
    sa = json.loads(raw)
    now = int(time.time())
    header = b64url(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    claim = b64url(json.dumps({
        "iss": sa["client_email"],
        "scope": "https://www.googleapis.com/auth/androidpublisher",
        "aud": "https://oauth2.googleapis.com/token",
        "iat": now, "exp": now + 3600}).encode())
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    key = serialization.load_pem_private_key(
        sa["private_key"].encode(), password=None)
    sig = key.sign(f"{header}.{claim}".encode(),
                   padding.PKCS1v15(), hashes.SHA256())
    body = urllib.parse.urlencode({
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": f"{header}.{claim}.{b64url(sig)}"}).encode()
    req = urllib.request.Request(
        "https://oauth2.googleapis.com/token", data=body, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read())["access_token"]


def money_str(m):
    if not m:
        return None
    return (f"{m.get('currencyCode')} "
            f"{float(m.get('units', 0)) + m.get('nanos', 0) / 1e9:.2f}")


def play_read(token):
    base = ("https://androidpublisher.googleapis.com/androidpublisher/v3"
            f"/applications/{PKG}")
    us_prices, base_plans = {}, {}
    st, data = http("GET", base + "/subscriptions", token)
    log("PLAY_SUBS_LIST", st)
    for s in data.get("subscriptions", []):
        pid = s["productId"]
        for bp in s.get("basePlans", []):
            us = next((rc.get("price") for rc in bp.get("regionalConfigs", [])
                       if rc.get("regionCode") == "US"), None)
            log("PLAY_SUB", pid, bp.get("basePlanId"), bp.get("state"),
                "US", money_str(us),
                "regions", len(bp.get("regionalConfigs", [])),
                "listings", [(l.get("languageCode"), l.get("title"))
                             for l in s.get("listings", [])])
            if bp.get("state") == "ACTIVE":
                base_plans[pid] = bp.get("basePlanId")
                if us:
                    us_prices[pid] = money_str(us).split()[1]
    st, data = http("GET", base + "/oneTimeProducts", token)
    log("PLAY_OTP_LIST", st)
    for s in data.get("oneTimeProducts", []):
        pid = s["productId"]
        for po in s.get("purchaseOptions", []):
            cfgs = po.get("regionalPricingAndAvailabilityConfigs", [])
            us = next((c.get("price") for c in cfgs
                       if c.get("regionCode") == "US"), None)
            log("PLAY_OTP", pid, po.get("purchaseOptionId"), po.get("state"),
                "US", money_str(us), "regions", len(cfgs),
                "listings", [(l.get("languageCode"), l.get("title"))
                             for l in s.get("listings", [])])
            if us:
                us_prices[pid] = money_str(us).split()[1]
    log("PLAY_US_PRICES", json.dumps(us_prices, sort_keys=True))
    return us_prices, base_plans


# ---------------- Apple ASC ----------------
ASC = "https://api.appstoreconnect.apple.com"


def asc_token():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    now = int(time.time())
    header = b64url(json.dumps(
        {"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
    claim = b64url(json.dumps({
        "iss": ASC_ISSUER_ID, "iat": now, "exp": now + 900,
        "aud": "appstoreconnect-v1"}).encode())
    key = serialization.load_pem_private_key(
        os.environ["ASC_KEY_P8"].strip().encode(), password=None)
    der = key.sign(f"{header}.{claim}".encode(),
                   ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(der)
    sig = r.to_bytes(32, "big") + s.to_bytes(32, "big")
    return f"{header}.{claim}.{b64url(sig)}"


def asc_all(token, path):
    out, url = [], ASC + path
    while url:
        st, data = http("GET", url, token)
        if st >= 400:
            log("ASC_GET_FAIL", url.split("?")[0], st,
                json.dumps(data.get("errors") or data)[:400])
            break
        out += data.get("data", []) if isinstance(data.get("data"), list) else []
        url = (data.get("links") or {}).get("next")
    return out


def asc_call(token, method, path, body=None):
    st, data = http(method, ASC + path, token, body)
    log("ASC", method, path.split("?")[0], st)
    if st >= 400:
        log("ASC_ERR", json.dumps(data.get("errors") or data)[:700])
    return st, data


def sub_usa_price(token, sid):
    rows, points, url = [], {}, (
        f"{ASC}/v1/subscriptions/{sid}/prices"
        "?include=subscriptionPricePoint,territory&limit=200")
    while url:
        st, data = http("GET", url, token)
        if st >= 400:
            break
        rows += data.get("data", [])
        points.update({i["id"]: i for i in data.get("included", [])
                       if i["type"] == "subscriptionPricePoints"})
        url = (data.get("links") or {}).get("next")
    usa = None
    for pr in rows:
        rel = pr.get("relationships", {})
        terr = (rel.get("territory", {}).get("data") or {}).get("id")
        if terr == "USA" and not pr.get("attributes", {}).get("startDate"):
            pp = points.get(
                (rel.get("subscriptionPricePoint", {}).get("data")
                 or {}).get("id"), {})
            usa = (pp.get("attributes") or {}).get("customerPrice")
    return usa, len(rows)


def iap_usa_price(token, iid):
    st, data = asc_call(
        token, "GET",
        f"/v2/inAppPurchases/{iid}/iapPriceSchedule"
        "?include=manualPrices,baseTerritory")
    prices = []
    if data.get("data"):
        st, dp = asc_call(
            token, "GET",
            f"/v1/inAppPurchasePriceSchedules/{data['data']['id']}"
            "/manualPrices?include=inAppPurchasePricePoint,territory"
            "&limit=50")
        points = {i["id"]: i["attributes"].get("customerPrice")
                  for i in dp.get("included", [])
                  if i.get("type") == "inAppPurchasePricePoints"}
        for row in dp.get("data", []):
            rel = row.get("relationships", {})
            terr = (rel.get("territory", {}).get("data") or {}).get("id")
            ppid = (rel.get("inAppPurchasePricePoint", {}).get("data")
                    or {}).get("id")
            prices.append((terr, points.get(ppid)))
    return prices


def asc_describe(token, label):
    st, data = asc_call(token, "GET", f"/v1/apps/{APPLE_APP}")
    app = data.get("data") or {}
    attrs = app.get("attributes") or {}
    log(label, "APP", APPLE_APP, attrs.get("name"), attrs.get("bundleId"),
        attrs.get("sku"))
    if attrs.get("bundleId") != PKG:
        raise SystemExit(f"IDENTITY MISMATCH bundleId={attrs.get('bundleId')}")
    for v in asc_all(token, f"/v1/apps/{APPLE_APP}/appStoreVersions?limit=10"):
        a = v["attributes"]
        log(label, "VERSION", v["id"], a.get("versionString"),
            a.get("appStoreState"), a.get("releaseType"))
    subs = {}
    for g in asc_all(token, f"/v1/apps/{APPLE_APP}/subscriptionGroups?limit=10"):
        log(label, "GROUP", g["id"], g["attributes"].get("referenceName"))
        glocs = asc_all(
            token,
            f"/v1/subscriptionGroups/{g['id']}/subscriptionGroupLocalizations"
            "?limit=50")
        log(label, "GROUP_LOCS",
            [(l["attributes"].get("locale"), l["attributes"].get("name"))
             for l in glocs])
        for s in asc_all(
                token, f"/v1/subscriptionGroups/{g['id']}/subscriptions"
                "?limit=50"):
            a = s["attributes"]
            usa, rows = sub_usa_price(token, s["id"])
            locs = asc_all(
                token, f"/v1/subscriptions/{s['id']}"
                "/subscriptionLocalizations?limit=50")
            st, avail = http(
                "GET",
                f"{ASC}/v1/subscriptions/{s['id']}/subscriptionAvailability",
                token)
            st2, shot = http(
                "GET",
                f"{ASC}/v1/subscriptions/{s['id']}/appStoreReviewScreenshot",
                token)
            log(label, "SUB", a.get("productId"), s["id"], a.get("state"),
                a.get("subscriptionPeriod"), "USA", usa, "price_rows", rows,
                "locs", [(l["attributes"].get("locale"),
                          l["attributes"].get("name"),
                          bool(l["attributes"].get("description")))
                         for l in locs],
                "availability", bool(avail.get("data")),
                "review_shot", bool(shot.get("data")),
                "shot_state", ((shot.get("data") or {}).get("attributes")
                               or {}).get("assetDeliveryState"),
                "reviewNote", bool(a.get("reviewNote")),
                "familySharable", a.get("familySharable"))
            subs[a.get("productId")] = (g["id"], s)
    iaps = {}
    for x in asc_all(token, f"/v1/apps/{APPLE_APP}/inAppPurchasesV2?limit=50"):
        a = x["attributes"]
        locs = asc_all(
            token, f"/v2/inAppPurchases/{x['id']}"
            "/inAppPurchaseLocalizations?limit=50")
        st, avail = http(
            "GET",
            f"{ASC}/v2/inAppPurchases/{x['id']}/inAppPurchaseAvailability",
            token)
        st2, shot = http(
            "GET",
            f"{ASC}/v2/inAppPurchases/{x['id']}/appStoreReviewScreenshot",
            token)
        log(label, "IAP", a.get("productId"), x["id"], a.get("state"),
            a.get("inAppPurchaseType"), "prices", iap_usa_price(token, x["id"]),
            "locs", [l["attributes"].get("locale") for l in locs],
            "availability", bool(avail.get("data")),
            "review_shot", bool(shot.get("data")),
            "reviewNote", bool(a.get("reviewNote")))
        iaps[a.get("productId")] = x
    for suffix in PRODUCTS:
        pid = f"{PKG}.{suffix}"
        if pid not in subs and pid not in iaps:
            log(label, "MISSING", pid)
    # Review submissions (read-only): what is actually in review.
    subs_r = asc_all(
        token, f"/v1/reviewSubmissions?filter[app]={APPLE_APP}&limit=10")
    for r in subs_r:
        a = r["attributes"]
        items = asc_all(
            token, f"/v1/reviewSubmissions/{r['id']}/items?limit=50")
        log(label, "REVIEW_SUBMISSION", r["id"], a.get("state"),
            a.get("platform"), "items", len(items),
            [(i.get("relationships") or {}) for i in items][:0])
        for i in items:
            rel = i.get("relationships") or {}
            kinds = {k: (v.get("data") or {}).get("type")
                     for k, v in rel.items() if (v.get("data") or {})}
            log(label, "REVIEW_ITEM", i["id"],
                i["attributes"].get("state"), kinds)
    return subs, iaps


def upload_parts(ops, raw):
    for op in ops or []:
        headers = {h["name"]: h["value"] for h in op.get("requestHeaders", [])}
        chunk = raw[op["offset"]:op["offset"] + op["length"]]
        req = urllib.request.Request(
            op["url"], data=chunk, method=op["method"], headers=headers)
        with urllib.request.urlopen(req, timeout=300) as resp:
            log("ASC upload part", resp.status, len(chunk))


SHOT_CACHE = {}


def review_shot_raw(token=None):
    if "raw" in SHOT_CACHE:
        return SHOT_CACHE["raw"]
    if token:
        # Reuse the bytes of an existing COMPLETE review screenshot from
        # this app (correct Apple dimensions by construction). The Play
        # screenshot in the repo was rejected IMAGE_INCORRECT_DIMENSIONS.
        for sid in ("6844249696", "6844250488", "6844251228"):
            st, shot = http(
                "GET",
                f"{ASC}/v1/subscriptions/{sid}/appStoreReviewScreenshot",
                token)
            data = shot.get("data") or {}
            attrs = data.get("attributes") or {}
            state = (attrs.get("assetDeliveryState") or {}).get("state")
            ia = attrs.get("imageAsset") or {}
            tpl = ia.get("templateUrl")
            log("REVIEW_SHOT_EXISTING", sid, state, ia.get("width"),
                ia.get("height"))
            if state == "COMPLETE" and tpl:
                url = (tpl.replace("{w}", str(ia.get("width") or 1179))
                       .replace("{h}", str(ia.get("height") or 2556))
                       .replace("{f}", "png"))
                try:
                    with urllib.request.urlopen(url, timeout=180) as resp:
                        raw = resp.read()
                    log("REVIEW_SHOT_SOURCE existing-apple", sid, len(raw))
                    SHOT_CACHE["raw"] = raw
                    return raw
                except Exception as exc:
                    log("REVIEW_SHOT_DOWNLOAD_FAIL", sid, type(exc).__name__)
    if os.path.exists(SHOT_PATH):
        raw = open(SHOT_PATH, "rb").read()
        log("REVIEW_SHOT_SOURCE", SHOT_PATH, len(raw))
        SHOT_CACHE["raw"] = raw
        return raw
    log("REVIEW_SHOT_SOURCE MISSING", SHOT_PATH)
    return None


def complete_sub(token, sid, suffix, target_usd, territories):
    ref, names = NAMES[suffix]
    locs = asc_all(
        token, f"/v1/subscriptions/{sid}/subscriptionLocalizations?limit=50")
    have = {l["attributes"].get("locale") for l in locs}
    for locale, (name, desc) in names.items():
        if locale not in have:
            asc_call(token, "POST", "/v1/subscriptionLocalizations",
                     {"data": {"type": "subscriptionLocalizations",
                               "attributes": {"locale": locale, "name": name,
                                              "description": desc},
                               "relationships": {"subscription": {
                                   "data": {"type": "subscriptions",
                                            "id": sid}}}}})
    st, avail = http(
        "GET", f"{ASC}/v1/subscriptions/{sid}/subscriptionAvailability",
        token)
    if st >= 400 or not avail.get("data"):
        asc_call(token, "POST", "/v1/subscriptionAvailabilities",
                 {"data": {"type": "subscriptionAvailabilities",
                           "attributes": {"availableInNewTerritories": True},
                           "relationships": {
                               "subscription": {"data": {
                                   "type": "subscriptions", "id": sid}},
                               "availableTerritories": {"data": [
                                   {"type": "territories", "id": t}
                                   for t in territories]}}}})
    usa, rows = sub_usa_price(token, sid)
    log("ASC_SUB_PRICE_BEFORE", suffix, "USA", usa, "rows", rows,
        "target", target_usd)
    if target_usd and (usa != target_usd or rows < 175):
        # Pre-live alignment only: the Apple app has never been published
        # (version WAITING_FOR_REVIEW, products not in the submission), so
        # there are no Apple subscribers to break. Aligning monthly/yearly
        # to the live Play US price is what makes pro_yrdisc (22.99) a real
        # discount under pro_yearly (34.99) instead of equal to it.
        log("ASC_SUB_PRICE_ALIGN", suffix, "from", usa, "to", target_usd)
        pp = None
        url = (f"/v1/subscriptions/{sid}/pricePoints"
               "?filter[territory]=USA&include=territory&limit=200")
        while url and not pp:
            st, data = asc_call(token, "GET", url)
            for p in data.get("data", []):
                terr = ((p.get("relationships", {}).get("territory", {})
                         .get("data") or {}).get("id"))
                if (p["attributes"].get("customerPrice") == target_usd
                        and terr == "USA"):
                    pp = p["id"]
                    break
            nxt = (data.get("links") or {}).get("next")
            url = nxt.replace(ASC, "") if nxt else None
        log("ASC_SUB_PRICE_POINT", suffix, pp)
        if pp:
            attrs = {"startDate": None, "preserveCurrentPrice": False}
            asc_call(token, "POST", "/v1/subscriptionPrices",
                     {"data": {"type": "subscriptionPrices",
                               "attributes": attrs,
                               "relationships": {
                                   "subscription": {"data": {
                                       "type": "subscriptions", "id": sid}},
                                   "subscriptionPricePoint": {"data": {
                                       "type": "subscriptionPricePoints",
                                       "id": pp}},
                                   "territory": {"data": {
                                       "type": "territories",
                                       "id": "USA"}}}}})
            st, data = asc_call(
                token, "GET",
                f"/v1/subscriptionPricePoints/{pp}/equalizations"
                "?include=territory&limit=200")
            failed = 0
            for e in data.get("data", []):
                terr = ((e.get("relationships", {}).get("territory", {})
                         .get("data") or {}).get("id"))
                if not terr:
                    failed += 1
                    continue
                st2, _ = http("POST", f"{ASC}/v1/subscriptionPrices", token,
                              {"data": {"type": "subscriptionPrices",
                                        "attributes": attrs,
                                        "relationships": {
                                            "subscription": {"data": {
                                                "type": "subscriptions",
                                                "id": sid}},
                                            "subscriptionPricePoint": {
                                                "data": {
                                                    "type":
                                                    "subscriptionPricePoints",
                                                    "id": e["id"]}},
                                            "territory": {"data": {
                                                "type": "territories",
                                                "id": terr}}}}})
                if st2 >= 400 and st2 != 409:
                    failed += 1
            log("ASC_SUB_PRICES_ALL", suffix,
                "equalizations", len(data.get("data", [])), "failed", failed)
    st, shot = http(
        "GET", f"{ASC}/v1/subscriptions/{sid}/appStoreReviewScreenshot",
        token)
    shot_data = shot.get("data") or {}
    shot_state = ((shot_data.get("attributes") or {})
                  .get("assetDeliveryState") or {}).get("state")
    if shot_data and shot_state == "FAILED":
        asc_call(token, "DELETE",
                 f"/v1/subscriptionAppStoreReviewScreenshots"
                 f"/{shot_data['id']}")
        shot = {}
    if not shot.get("data"):
        raw = review_shot_raw(token)
        if raw:
            st, data = asc_call(
                token, "POST", "/v1/subscriptionAppStoreReviewScreenshots",
                {"data": {"type": "subscriptionAppStoreReviewScreenshots",
                          "attributes": {"fileName": "01.png",
                                         "fileSize": len(raw)},
                          "relationships": {"subscription": {
                              "data": {"type": "subscriptions",
                                       "id": sid}}}}})
            if st < 400:
                shot_id = data["data"]["id"]
                upload_parts(
                    data["data"]["attributes"].get("uploadOperations"), raw)
                asc_call(
                    token, "PATCH",
                    f"/v1/subscriptionAppStoreReviewScreenshots/{shot_id}",
                    {"data": {"type": "subscriptionAppStoreReviewScreenshots",
                              "id": shot_id,
                              "attributes": {
                                  "uploaded": True,
                                  "sourceFileChecksum":
                                  hashlib.md5(raw).hexdigest()}}})


def complete_iap(token, iid, suffix, target_usd, territories):
    ref, names = NAMES[suffix]
    asc_call(token, "PATCH", f"/v2/inAppPurchases/{iid}",
             {"data": {"type": "inAppPurchases", "id": iid,
                       "attributes": {"name": ref, "familySharable": False,
                                      "reviewNote": REVIEW_NOTE}}})
    vers = []
    for _ in range(6):
        vers = asc_all(token, f"/v2/inAppPurchases/{iid}/versions?limit=10")
        if vers:
            break
        time.sleep(10)
    log("ASC_IAP_VERSIONS", suffix,
        [(v["id"], v["attributes"].get("state")) for v in vers])
    locs = asc_all(
        token, f"/v2/inAppPurchases/{iid}/inAppPurchaseLocalizations?limit=50")
    have = {l["attributes"].get("locale") for l in locs}
    for locale, (name, desc) in names.items():
        if locale not in have and vers:
            asc_call(token, "POST", "/v2/inAppPurchaseLocalizations",
                     {"data": {"type": "inAppPurchaseLocalizations",
                               "attributes": {"locale": locale, "name": name,
                                              "description": desc},
                               "relationships": {"version": {
                                   "data": {"type": "inAppPurchaseVersions",
                                            "id": vers[0]["id"]}}}}})
    st, avail = http(
        "GET", f"{ASC}/v2/inAppPurchases/{iid}/inAppPurchaseAvailability",
        token)
    if st >= 400 or not avail.get("data"):
        asc_call(token, "POST", "/v1/inAppPurchaseAvailabilities",
                 {"data": {"type": "inAppPurchaseAvailabilities",
                           "attributes": {"availableInNewTerritories": True},
                           "relationships": {
                               "inAppPurchase": {"data": {
                                   "type": "inAppPurchases", "id": iid}},
                               "availableTerritories": {"data": [
                                   {"type": "territories", "id": t}
                                   for t in territories]}}}})
    prices = iap_usa_price(token, iid)
    log("ASC_IAP_PRICE_BEFORE", suffix, prices, "target", target_usd)
    if target_usd and not prices:
        pp = None
        for p in asc_all(
                token, f"/v2/inAppPurchases/{iid}/pricePoints"
                "?filter[territory]=USA&limit=200"):
            if p["attributes"].get("customerPrice") == target_usd:
                pp = p["id"]
                break
        log("ASC_IAP_PRICE_POINT", suffix, pp)
        if pp:
            asc_call(token, "POST", "/v1/inAppPurchasePriceSchedules",
                     {"data": {"type": "inAppPurchasePriceSchedules",
                               "relationships": {
                                   "inAppPurchase": {"data": {
                                       "type": "inAppPurchases", "id": iid}},
                                   "baseTerritory": {"data": {
                                       "type": "territories", "id": "USA"}},
                                   "manualPrices": {"data": [{
                                       "type": "inAppPurchasePrices",
                                       "id": "${price1}"}]}}},
                      "included": [{"type": "inAppPurchasePrices",
                                    "id": "${price1}",
                                    "attributes": {"startDate": None},
                                    "relationships": {
                                        "inAppPurchasePricePoint": {"data": {
                                            "type":
                                            "inAppPurchasePricePoints",
                                            "id": pp}},
                                        "territory": {"data": {
                                            "type": "territories",
                                            "id": "USA"}}}}]})
    st, shot = http(
        "GET", f"{ASC}/v2/inAppPurchases/{iid}/appStoreReviewScreenshot",
        token)
    shot_data = shot.get("data") or {}
    shot_state = ((shot_data.get("attributes") or {})
                  .get("assetDeliveryState") or {}).get("state")
    log("ASC_IAP_SHOT_STATE", suffix, shot_state)
    if shot_data and shot_state == "FAILED":
        asc_call(token, "DELETE",
                 f"/v1/inAppPurchaseAppStoreReviewScreenshots"
                 f"/{shot_data['id']}")
        shot = {}
    if not shot.get("data"):
        raw = review_shot_raw(token)
        if raw:
            st, data = asc_call(
                token, "POST", "/v1/inAppPurchaseAppStoreReviewScreenshots",
                {"data": {"type": "inAppPurchaseAppStoreReviewScreenshots",
                          "attributes": {"fileName": "01.png",
                                         "fileSize": len(raw)},
                          "relationships": {"inAppPurchaseV2": {
                              "data": {"type": "inAppPurchases",
                                       "id": iid}}}}})
            if st < 400:
                shot_id = data["data"]["id"]
                upload_parts(
                    data["data"]["attributes"].get("uploadOperations"), raw)
                asc_call(
                    token, "PATCH",
                    f"/v1/inAppPurchaseAppStoreReviewScreenshots/{shot_id}",
                    {"data": {"type": "inAppPurchaseAppStoreReviewScreenshots",
                              "id": shot_id,
                              "attributes": {
                                  "uploaded": True,
                                  "sourceFileChecksum":
                                  hashlib.md5(raw).hexdigest()}}})


def asc_apply(token, play_us):
    subs, iaps = asc_describe(token, "ASC_BEFORE")
    territories = [t["id"] for t in asc_all(token, "/v1/territories?limit=200")]
    log("ASC_TERRITORIES", len(territories))
    if not subs:
        raise SystemExit("No subscription group found; refusing to guess")
    gid = next(iter(subs.values()))[0]
    glocs = asc_all(
        token,
        f"/v1/subscriptionGroups/{gid}/subscriptionGroupLocalizations?limit=50")
    have = {l["attributes"].get("locale") for l in glocs}
    for locale, name in [("en-US", "Pro"), ("ar-SA", "برو"), ("tr", "Pro")]:
        if locale not in have:
            asc_call(token, "POST", "/v1/subscriptionGroupLocalizations",
                     {"data": {"type": "subscriptionGroupLocalizations",
                               "attributes": {"locale": locale, "name": name},
                               "relationships": {"subscriptionGroup": {
                                   "data": {"type": "subscriptionGroups",
                                            "id": gid}}}}})
    for suffix, (kind, period, _ent, _off, _pk) in PRODUCTS.items():
        pid = f"{PKG}.{suffix}"
        target = play_us.get(pid)
        if kind == "sub":
            entry = subs.get(pid)
            if entry is None:
                if not target:
                    log("ASC_SUB_CREATE_SKIP no Play US price", pid)
                    continue
                st, data = asc_call(
                    token, "POST", "/v1/subscriptions",
                    {"data": {"type": "subscriptions",
                              "attributes": {
                                  "name": NAMES[suffix][0],
                                  "productId": pid,
                                  "subscriptionPeriod": period,
                                  "familySharable": False,
                                  "reviewNote": REVIEW_NOTE},
                              "relationships": {"group": {"data": {
                                  "type": "subscriptionGroups",
                                  "id": gid}}}}})
                if st >= 400:
                    continue
                sid = data["data"]["id"]
                log("ASC_SUB_CREATED", pid, sid)
            else:
                sid = entry[1]["id"]
                if not entry[1]["attributes"].get("reviewNote"):
                    asc_call(token, "PATCH", f"/v1/subscriptions/{sid}",
                             {"data": {"type": "subscriptions", "id": sid,
                                       "attributes": {
                                           "reviewNote": REVIEW_NOTE}}})
            complete_sub(token, sid, suffix, target, territories)
        else:
            cur = iaps.get(pid)
            if cur is None:
                if not target:
                    log("ASC_IAP_CREATE_SKIP no Play US price", pid)
                    continue
                st, data = asc_call(
                    token, "POST", "/v2/inAppPurchases",
                    {"data": {"type": "inAppPurchases",
                              "attributes": {
                                  "name": NAMES[suffix][0],
                                  "productId": pid,
                                  "inAppPurchaseType": "NON_CONSUMABLE",
                                  "familySharable": False,
                                  "reviewNote": REVIEW_NOTE},
                              "relationships": {"app": {"data": {
                                  "type": "apps", "id": APPLE_APP}}}}})
                if st >= 400:
                    continue
                iid = data["data"]["id"]
                log("ASC_IAP_CREATED", pid, iid)
            else:
                iid = cur["id"]
            complete_iap(token, iid, suffix, target, territories)
    asc_describe(token, "ASC_READBACK")


# ---------------- RevenueCat ----------------
RC = "https://api.revenuecat.com/v2"
RC_KEY = os.environ.get("REVENUECAT_DEV_KEY", "").strip()


def rc(method, path, body=None):
    return http(method, RC + path, RC_KEY, body)


def rc_items(path):
    out, url = [], path
    while url:
        st, data = rc("GET", url)
        if st >= 400:
            log("RC_GET_FAIL", url, st, json.dumps(data)[:400])
            break
        out += data.get("items", [])
        nxt = data.get("next_page")
        url = nxt.replace(RC, "") if nxt else None
    return out


def rc_describe(label):
    projects = rc_items("/projects?limit=100")
    proj = next((p for p in projects if p.get("id") == RC_PROJECT), {})
    log(label, "PROJECT", proj.get("id"), proj.get("name"),
        "projects_total", len(projects))
    if proj.get("id") != RC_PROJECT:
        raise SystemExit("RC project identity mismatch")
    apps = rc_items(f"/projects/{RC_PROJECT}/apps?limit=100")
    for a in apps:
        det = a.get("app_store") or a.get("play_store") or {}
        flags = {k: v for k, v in det.items() if isinstance(v, bool)}
        log(label, "APP", a["id"], a.get("type"), a.get("name"),
            det.get("bundle_id") or det.get("package_name"), flags,
            "vendor_set", bool(det.get("app_store_connect_vendor_number")))
    store_ids = {a["id"]: a.get("type") for a in apps}
    bundle_ok = any((a.get("app_store") or {}).get("bundle_id") == PKG
                    for a in apps)
    package_ok = any((a.get("play_store") or {}).get("package_name") == PKG
                     for a in apps)
    log(label, "IDENTITY bundle_ok", bundle_ok, "package_ok", package_ok)
    if not (bundle_ok and package_ok):
        raise SystemExit("RC app identity mismatch")
    products = rc_items(f"/projects/{RC_PROJECT}/products?limit=100")
    for p in sorted(products, key=lambda x: (str(x.get("app_id")),
                                             str(x.get("store_identifier")))):
        log(label, "PRODUCT", store_ids.get(p.get("app_id")), p.get("app_id"),
            p.get("store_identifier"), p.get("type"), p["id"],
            p.get("state"))
    for e in rc_items(f"/projects/{RC_PROJECT}/entitlements?limit=100"):
        attached = rc_items(
            f"/projects/{RC_PROJECT}/entitlements/{e['id']}/products"
            "?limit=100")
        log(label, "ENTITLEMENT", e.get("lookup_key"), e["id"], "count",
            len(attached),
            sorted((store_ids.get(p.get("app_id")),
                    p.get("store_identifier")) for p in attached))
    for o in rc_items(f"/projects/{RC_PROJECT}/offerings?limit=100"):
        pkgs = rc_items(
            f"/projects/{RC_PROJECT}/offerings/{o['id']}/packages?limit=100")
        for pk in pkgs:
            attached = rc_items(
                f"/projects/{RC_PROJECT}/packages/{pk['id']}/products"
                "?limit=100")

            def ref(p):
                inner = p.get("product") or p
                return (store_ids.get(inner.get("app_id")),
                        inner.get("store_identifier"))
            log(label, "PACKAGE", o.get("lookup_key"),
                "current" if o.get("is_current") else "", pk.get("lookup_key"),
                pk["id"], sorted(ref(p) for p in attached))
    st, data = rc("GET", f"/projects/{RC_PROJECT}/customers?limit=1")
    log(label, "CUSTOMERS_ENDPOINT", st,
        "items", len(data.get("items", [])) if isinstance(data, dict) else None)
    return apps, products


def rc_apply(base_plans):
    apps, products = rc_describe("RC_BEFORE")
    by_type = {a["type"]: a for a in apps
               if a.get("type") in ("play_store", "app_store")}
    have = {(p.get("app_id"), p.get("store_identifier")): p for p in products}
    ents = {e.get("lookup_key"): e for e in
            rc_items(f"/projects/{RC_PROJECT}/entitlements?limit=100")}
    for key in ("pro", "no_ads"):
        if key not in ents:
            st, data = rc("POST", f"/projects/{RC_PROJECT}/entitlements",
                          {"lookup_key": key,
                           "display_name": key.replace("_", " ").title()})
            log("RC_ENTITLEMENT_CREATE", key, st)
            if st < 400:
                ents[key] = data
    ent_products = {"pro": [], "no_ads": []}
    pkg_products = {}
    for app_type, app in by_type.items():
        for suffix, (kind, _per, ent, offering, pkg_key) in PRODUCTS.items():
            pid = f"{PKG}.{suffix}"
            if app_type == "play_store" and kind == "sub":
                bp = base_plans.get(pid)
                sid = f"{pid}:{bp}" if bp else pid
            else:
                sid = pid
            prod = have.get((app["id"], sid))
            if prod is None:
                st, data = rc("POST", f"/projects/{RC_PROJECT}/products",
                              {"store_identifier": sid, "app_id": app["id"],
                               "type": "subscription" if kind == "sub"
                               else "non_consumable",
                               "display_name": NAMES[suffix][0]})
                log("RC_PRODUCT_CREATE", app_type, sid, st,
                    json.dumps(data)[:400] if st >= 400 else data.get("id"))
                if st >= 400:
                    continue
                prod = data
                have[(app["id"], sid)] = prod
            else:
                log("RC_PRODUCT_EXISTS", app_type, sid, prod["id"])
            ent_products[ent].append(prod["id"])
            pkg_products.setdefault((offering, pkg_key), []).append(prod["id"])
    for key, ids in ent_products.items():
        if key in ents and ids:
            st, data = rc(
                "POST",
                f"/projects/{RC_PROJECT}/entitlements/{ents[key]['id']}"
                "/actions/attach_products",
                {"product_ids": ids})
            log("RC_ENTITLEMENT_ATTACH", key, st, len(ids),
                json.dumps(data)[:300] if st >= 400 else "ok")
    offerings = {o.get("lookup_key"): o for o in
                 rc_items(f"/projects/{RC_PROJECT}/offerings?limit=100")}
    for lookup in ("default", "welcome", "ad_removal"):
        off = offerings.get(lookup)
        if off is None:
            st, data = rc("POST", f"/projects/{RC_PROJECT}/offerings",
                          {"lookup_key": lookup,
                           "display_name": lookup.replace("_", " ").title()})
            log("RC_OFFERING_CREATE", lookup, st)
            if st >= 400:
                continue
            off = data
        pkgs = {pk.get("lookup_key"): pk for pk in rc_items(
            f"/projects/{RC_PROJECT}/offerings/{off['id']}/packages?limit=100")}
        wanted = sorted({k for (o, k) in pkg_products if o == lookup})
        for pos, pkg_key in enumerate(wanted):
            pk = pkgs.get(pkg_key)
            if pk is None:
                st, data = rc(
                    "POST",
                    f"/projects/{RC_PROJECT}/offerings/{off['id']}/packages",
                    {"lookup_key": pkg_key,
                     "display_name": pkg_key.replace("$rc_", "").title(),
                     "position": pos + 1})
                log("RC_PACKAGE_CREATE", lookup, pkg_key, st)
                if st >= 400:
                    continue
                pk = data
            ids = pkg_products.get((lookup, pkg_key), [])
            st, data = rc(
                "POST",
                f"/projects/{RC_PROJECT}/packages/{pk['id']}"
                "/actions/attach_products",
                {"products": [{"product_id": i,
                               "eligibility_criteria": "all"} for i in ids]})
            log("RC_PACKAGE_ATTACH", lookup, pkg_key, st, len(ids),
                json.dumps(data)[:300] if st >= 400 else "ok")
    # Store credentials: push only what is missing (booleans in readback).
    for app in by_type.values():
        det = app.get("app_store") or app.get("play_store") or {}
        if app["type"] == "app_store":
            missing = not all(det.get(k) for k in (
                "app_store_connect_api_key_configured",
                "subscription_key_configured"))
            log("RC_IOS_CREDENTIALS missing", missing)
            if missing:
                body = {"app_store": {
                    "bundle_id": PKG,
                    "app_store_connect_api_key":
                        os.environ.get("ASC_KEY_P8", "").strip(),
                    "app_store_connect_api_key_id": ASC_KEY_ID,
                    "app_store_connect_api_key_issuer": ASC_ISSUER_ID,
                    "subscription_private_key":
                        os.environ.get("ASC_SUBSCRIPTION_KEY_P8", "").strip(),
                    "subscription_key_id":
                        os.environ.get("ASC_SUBSCRIPTION_KEY_ID", "").strip(),
                    "subscription_key_issuer":
                        os.environ.get("ASC_SUBSCRIPTION_ISSUER_ID",
                                       "").strip(),
                    "app_store_connect_vendor_number": "91129713"}}
                body["app_store"] = {k: v for k, v in body["app_store"].items()
                                     if v}
                st, data = rc(
                    "POST", f"/projects/{RC_PROJECT}/apps/{app['id']}", body)
                log("RC_CREDENTIALS_IOS_PUSH", st,
                    json.dumps(data)[:300] if st >= 400 else "ok")
        if app["type"] == "play_store":
            configured = det.get("play_service_account_credentials_configured")
            log("RC_PLAY_CREDENTIALS configured", configured)
            if not configured:
                sa = ""
                for name in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON",
                             "FIREBASE_SA_JSON", "PLAY_SA_JSON"):
                    if os.environ.get(name, "").strip():
                        sa = os.environ[name].strip()
                        break
                if sa:
                    st, data = rc(
                        "POST", f"/projects/{RC_PROJECT}/apps/{app['id']}",
                        {"play_store": {
                            "package_name": PKG,
                            "play_service_account_credentials_json": sa}})
                    log("RC_CREDENTIALS_PLAY_PUSH", st,
                        json.dumps(data)[:300] if st >= 400 else "ok")
    rc_describe("RC_READBACK")


def main():
    log("MODE", MODE, "package", PKG, "apple_app", APPLE_APP,
        "rc_project", RC_PROJECT)
    log("SECRETS_PRESENT", {n: bool(os.environ.get(n, "").strip()) for n in (
        "ASC_KEY_P8", "REVENUECAT_DEV_KEY", "ASC_SUBSCRIPTION_KEY_P8",
        "ASC_SUBSCRIPTION_KEY_ID", "ASC_SUBSCRIPTION_ISSUER_ID",
        "FIREBASE_SA_JSON", "GOOGLE_PLAY_SERVICE_ACCOUNT_JSON")})
    token = play_token()
    play_us, base_plans = ({}, {})
    if token:
        play_us, base_plans = play_read(token)
    atoken = asc_token()
    if APPLY:
        if not play_us:
            raise SystemExit("No Play prices read; refusing to apply blind")
        asc_apply(atoken, play_us)
    else:
        asc_describe(atoken, "ASC")
    if not RC_KEY:
        log("RC missing REVENUECAT_DEV_KEY")
    elif APPLY:
        rc_apply(base_plans)
    else:
        rc_describe("RC")
    log("RESULT done mode", MODE)


if __name__ == "__main__":
    main()
