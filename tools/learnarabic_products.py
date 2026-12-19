#!/usr/bin/env python3
"""learnarabic products audit: Play + Apple + RevenueCat (read-only).

Omar Work decisions omar2-audit issues 14/15 (products_mismatch): board says
Apple sells weekly, Play sells nothing. This tool only reads the live matrix
for com.roidnet.learnarabic and aborts on identity mismatch. It never
creates, deletes, reprices, submits, withdraws, or publishes anything.
Secrets come from CI env only and are never printed (booleans only).
"""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

PKG = "com.roidnet.learnarabic"
APPLE_APP = None  # discovered by bundleId, then identity-checked
RC_PROJECT = "proj07d65781"
ASC_KEY_ID = os.environ.get("ASC_KEY_ID", "XNCL6YSP92")
ASC_ISSUER_ID = os.environ.get(
    "ASC_ISSUER_ID", "b2ce6a35-e81a-49bf-8d70-71266b8ae739")
MODE = sys.argv[1] if len(sys.argv) > 1 else "state"
if MODE != "state":
    raise SystemExit("read-only tool: mode must be state")

# Code sells these five (lib/core/billing/billing.dart); weekly/remove_ads
# are probed too so an orphan store product is visible, not hidden.
PRODUCTS = {
    "pro_weekly": ("sub", "ONE_WEEK", "pro", "default", "$rc_weekly"),
    "pro_monthly": ("sub", "ONE_MONTH", "pro", "default", "$rc_monthly"),
    "pro_yearly": ("sub", "ONE_YEAR", "pro", "default", "$rc_annual"),
    "pro_yrdisc": ("sub", "ONE_YEAR", "pro", "welcome", "$rc_annual"),
    "pro_lifetime": ("iap", None, "pro", "default", "$rc_lifetime"),
    "pro_lifetime_discount": ("iap", None, "pro", "welcome", "$rc_lifetime"),
    "remove_ads": ("iap", None, "no_ads", "ad_removal", "$rc_lifetime"),
}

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



def main():
    global APPLE_APP
    log("MODE", MODE, "package", PKG, "rc_project", RC_PROJECT)
    log("SECRETS_PRESENT", {n: bool(os.environ.get(n, "").strip()) for n in (
        "ASC_KEY_P8", "REVENUECAT_DEV_KEY",
        "FIREBASE_SA_JSON", "GOOGLE_PLAY_SERVICE_ACCOUNT_JSON")})
    token = play_token()
    if token:
        play_read(token)
    else:
        log("PLAY no service account secret")
    atoken = asc_token()
    apps = asc_all(atoken, f"/v1/apps?filter[bundleId]={PKG}&limit=10")
    for a in apps:
        at = a.get("attributes") or {}
        log("ASC APP_CANDIDATE", a["id"], at.get("name"), at.get("bundleId"),
            at.get("sku"))
    exact = [a for a in apps
             if (a.get("attributes") or {}).get("bundleId") == PKG]
    if len(exact) != 1:
        raise SystemExit(f"ASC identity: {len(exact)} exact bundleId matches")
    APPLE_APP = exact[0]["id"]
    asc_describe(atoken, "ASC")
    if not RC_KEY:
        log("RC missing REVENUECAT_DEV_KEY")
    else:
        rc_describe("RC")
    log("RESULT done mode", MODE)


if __name__ == "__main__":
    main()
