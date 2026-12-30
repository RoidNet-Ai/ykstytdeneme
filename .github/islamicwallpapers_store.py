#!/usr/bin/env python3
"""islamicwallpapers listing/product fix (omar2-audit #38). Guarded to one app.
Modes: inspect (read-only) | apply (Play+Apple listing texts, remove-ads product
create if missing) | verify (read-only read-back).
Never touches ads code, never submits/withdraws an Apple version, never creates
a RevenueCat project (app uses direct in_app_purchase, no RC SDK in code).
Play listing edit is committed with changesNotSentForReview=false (explicit send).
"""
import base64, json, os, sys, time, urllib.error, urllib.parse, urllib.request

PKG = "com.roidnet.islamicwallpapers"
MODE = sys.argv[1] if len(sys.argv) > 1 else "inspect"
assert MODE in ("inspect", "apply", "verify"), MODE
ASC = "https://api.appstoreconnect.apple.com"
ASC_KEY_ID = os.environ.get("ASC_KEY_ID", "XNCL6YSP92")
ASC_ISSUER_ID = os.environ.get("ASC_ISSUER_ID", "b2ce6a35-e81a-49bf-8d70-71266b8ae739")

def http(method, url, token=None, body=None, headers=None):
    h = dict(headers or {})
    if token: h["Authorization"] = "Bearer " + token
    data = None
    if body is not None:
        data = json.dumps(body).encode(); h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            b = r.read()
            return r.status, (json.loads(b or b"{}") if b else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        if e.code == 429:
            print("THROTTLE 429", url.split("?")[0]); raise SystemExit(2)
        try: return e.code, json.loads(raw or "{}")
        except Exception: return e.code, {"raw": raw[:800]}

def b64url(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()

def asc_token():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    now = int(time.time())
    header = b64url(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
    claim = b64url(json.dumps({"iss": ASC_ISSUER_ID, "iat": now, "exp": now + 1200,
                               "aud": "appstoreconnect-v1"}).encode())
    pem = os.environ["ASC_KEY_P8"].strip()
    if "BEGIN" not in pem:
        pem = "-----BEGIN PRIVATE KEY-----\n" + pem + "\n-----END PRIVATE KEY-----"
    key = serialization.load_pem_private_key(pem.encode(), None)
    der = key.sign(f"{header}.{claim}".encode(), ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(der)
    sig = r.to_bytes(32, "big") + s.to_bytes(32, "big")
    return f"{header}.{claim}.{b64url(sig)}"

def play_token():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    raw = os.environ.get("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON") or os.environ.get("FIREBASE_SA_JSON")
    creds = service_account.Credentials.from_service_account_info(
        json.loads(raw), scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(GReq())
    return creds.token

PLAY = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + PKG
PLAY2 = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + PKG

# ---------------------------------------------------------------- Play read
def play_read(pt):
    st, edit = http("POST", PLAY + "/edits", pt, {})
    print("PLAY_EDIT_INSERT", st); assert st == 200, edit
    eid = edit["id"]
    try:
        st, d = http("GET", f"{PLAY}/edits/{eid}/details", pt)
        print("PLAY_DETAILS", st, json.dumps(d, ensure_ascii=False)[:600])
        st, d = http("GET", f"{PLAY}/edits/{eid}/listings", pt)
        print("PLAY_LISTINGS_STATUS", st)
        for item in d.get("listings") or []:
            print("=== PLAY LISTING", item.get("language"))
            print("TITLE:", item.get("title"))
            print("SHORT:", item.get("shortDescription"))
            print("FULL:\n" + (item.get("fullDescription") or ""))
            print("=== END PLAY LISTING", item.get("language"))
        st, d = http("GET", f"{PLAY}/edits/{eid}/tracks", pt)
        for t in d.get("tracks") or []:
            for rel in t.get("releases") or []:
                print("PLAY_TRACK", t.get("track"), rel.get("name"), rel.get("status"),
                      rel.get("versionCodes"))
    finally:
        st, _ = http("DELETE", f"{PLAY}/edits/{eid}", pt)
        print("PLAY_READ_EDIT_DELETED", st)
    st, d = http("GET", PLAY + "/subscriptions", pt)
    print("PLAY_SUBSCRIPTIONS", st)
    for s in d.get("subscriptions") or []:
        print(" PLAY_SUB", s.get("productId"))
        for bp in s.get("basePlans") or []:
            us = [c for c in bp.get("regionalConfigs") or [] if c.get("regionCode") == "US"]
            print("   basePlan", bp.get("basePlanId"), bp.get("state"),
                  json.dumps(us, ensure_ascii=False)[:300])
    st, d = http("GET", PLAY + "/oneTimeProducts", pt)
    print("PLAY_ONETIME", st, json.dumps(d, ensure_ascii=False)[:2000])

# ---------------------------------------------------------------- Apple read
def apple_read(at):
    st, d = http("GET", ASC + "/v1/apps?filter[bundleId]=" + PKG, at)
    print("ASC_APP", st)
    assert st == 200 and d.get("data"), d
    app = d["data"][0]; app_id = app["id"]
    print("ASC_APP_ID", app_id, app["attributes"].get("name"),
          app["attributes"].get("primaryLocale"))
    st, d = http("GET", f"{ASC}/v1/apps/{app_id}/appStoreVersions?limit=5", at)
    versions = d.get("data") or []
    for v in versions:
        a = v["attributes"]
        print("ASC_VERSION", v["id"], a.get("versionString"), a.get("appStoreState"),
              a.get("releaseType"), a.get("createdDate"))
    for v in versions[:2]:
        st, d = http("GET", f"{ASC}/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=20", at)
        for loc in d.get("data") or []:
            a = loc["attributes"]
            print("=== ASC LOC", v["attributes"].get("versionString"), a.get("locale"), loc["id"])
            print("DESC:\n" + (a.get("description") or ""))
            print("PROMO:", a.get("promotionalText"))
            print("KEYWORDS:", a.get("keywords"))
            print("SUPPORT:", a.get("supportUrl"), "MARKETING:", a.get("marketingUrl"))
            print("=== END ASC LOC", a.get("locale"))
    st, d = http("GET", f"{ASC}/v1/apps/{app_id}/inAppPurchasesV2?limit=200", at)
    print("ASC_IAP_LIST", st)
    for i in d.get("data") or []:
        a = i["attributes"]
        print(" ASC_IAP", i["id"], a.get("productId"), a.get("name"), a.get("state"),
              a.get("inAppPurchaseType"))
    st, d = http("GET", f"{ASC}/v1/apps/{app_id}/subscriptionGroups?limit=20", at)
    for g in d.get("data") or []:
        st2, d2 = http("GET", f"{ASC}/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50", at)
        for s in d2.get("data") or []:
            a = s["attributes"]
            print(" ASC_SUB", s["id"], a.get("productId"), a.get("name"), a.get("state"),
                  a.get("subscriptionPeriod"))
            st3, d3 = http("GET", f"{ASC}/v1/subscriptions/{s['id']}/prices?filter[territory]=USA&include=subscriptionPricePoint&limit=5", at)
            pts = {x["id"]: x["attributes"].get("customerPrice") for x in d3.get("included") or []}
            print("   USA prices", st3, [pts.get((p.get("relationships") or {}).get("subscriptionPricePoint", {}).get("data", {}).get("id")) for p in d3.get("data") or []])
    return app_id, versions

# ---------------------------------------------------------------- RC read
def rc_read():
    key = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
    if not key:
        print("RC no key in env"); return
    st, d = http("GET", "https://api.revenuecat.com/v2/projects?limit=100", key)
    print("RC_PROJECTS", st, "count", len(d.get("items") or []))
    for p in d.get("items") or []:
        name = (p.get("name") or "")
        if "islamic" in name.lower() or "wallpaper" in name.lower():
            print(" RC_MATCH", p.get("id"), name)
            st2, d2 = http("GET", f"https://api.revenuecat.com/v2/projects/{p['id']}/apps?limit=20", key)
            for a in d2.get("items") or []:
                print("  RC_APP", a.get("id"), a.get("name"), a.get("type"),
                      (a.get("app_store") or {}).get("bundle_id"),
                      (a.get("play_store") or {}).get("package_name"))
            st3, d3 = http("GET", f"https://api.revenuecat.com/v2/projects/{p['id']}/products?limit=100", key)
            for pr in d3.get("items") or []:
                print("  RC_PRODUCT", pr.get("id"), pr.get("store_identifier"), pr.get("type"))

if MODE in ("inspect", "verify"):
    pt = play_token(); play_read(pt)
    at = asc_token(); apple_read(at)
    rc_read()
    print("DONE", MODE)
