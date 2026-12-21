#!/usr/bin/env python3
# mileagetracker store/AdMob/RevenueCat audit + prepare (no review submission).
# MODE=audit read-only; MODE=apply prepares listings/products/DataSafety/review notes.
import os, sys, json, time, traceback, urllib.request, urllib.error, urllib.parse, collections
MODE = os.environ.get("MODE", "audit")
APPLY = MODE == "apply"
PKG = "com.roidnet.mileagetracker"
def log(*a): print(*a, flush=True)
def http(method, url, headers=None, data=None, raw=False):
    body = None
    h = dict(headers or {})
    if data is not None:
        if raw: body = data if isinstance(data, bytes) else data.encode()
        else:
            body = json.dumps(data).encode(); h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=body, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            txt = r.read().decode("utf-8", "replace")
            return r.status, (json.loads(txt) if txt.strip() else {})
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        try: return e.code, json.loads(txt)
        except Exception: return e.code, {"raw": txt[:600]}

# ---------- AdMob ----------
def admob():
    data = urllib.parse.urlencode({
        "client_id": os.environ["ADMOB_CLIENT_ID"], "client_secret": os.environ["ADMOB_CLIENT_SECRET"],
        "refresh_token": os.environ["ADMOB_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    tok = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", data=data))["access_token"]
    H = {"Authorization": "Bearer " + tok}
    def get(path): return http("GET", "https://admob.googleapis.com" + path, H)
    s, accs = get("/v1/accounts"); acc = accs["account"][0]["name"]
    def listall(kind, key):
        out, page = [], ""
        while True:
            q = "?pageSize=1000" + (("&pageToken=" + urllib.parse.quote(page)) if page else "")
            s, d = get(f"/v1/{acc}/{kind}{q}")
            if s != 200: log("ADMOB_LIST_FAIL", kind, s, json.dumps(d)[:300]); return out
            out += d.get(key, []); page = d.get("nextPageToken", "")
            if not page: return out
    apps = listall("apps", "apps"); units = listall("adUnits", "adUnits")
    byapp = collections.defaultdict(list)
    for u in units: byapp[u.get("appId")].append(u)
    log("ADMOB_TOTAL apps", len(apps), "units", len(units))
    mine = []
    for a in apps:
        man = a.get("manualAppInfo") or {}; lnk = a.get("linkedAppInfo") or {}
        name = (a.get("displayName") or man.get("displayName") or lnk.get("displayName") or "")
        if "mileagetracker" in name.lower() or "mileage tracker" in name.lower() or lnk.get("appStoreId") == PKG:
            mine.append(a)
            own = sorted(byapp.get(a["appId"], []), key=lambda u: u.get("adFormat") or "")
            log("ADMOB_APP platform", a.get("platform"), "name", repr(name), "appId", a.get("appId"),
                "approval", a.get("appApprovalState"), "linked", lnk.get("appStoreId"), "units", len(own),
                "formats", [u.get("adFormat") for u in own])
            for u in own:
                log("ADMOB_UNIT platform", a.get("platform"), "format", u.get("adFormat"),
                    "adUnitId", u.get("adUnitId"), "name", repr(u.get("displayName")))
    log("ADMOB_MINE count", len(mine), "units", sum(len(byapp.get(a["appId"], [])) for a in mine))

# ---------- Play ----------
def play_token():
    from google.oauth2 import service_account
    import google.auth.transport.requests as gr
    info = json.loads(os.environ["PLAY_SA_JSON"])
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(gr.Request())
    return creds.token
def play():
    tok = play_token(); H = {"Authorization": "Bearer " + tok}
    base = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
    s, d = http("POST", base + "/edits", H, {})
    log("PLAY_EDIT_INSERT", s, json.dumps(d)[:300] if s != 200 else d.get("id"))
    if s != 200: return
    eid = d["id"]
    for label, path in [("details", f"/edits/{eid}/details"), ("listings", f"/edits/{eid}/listings"),
                        ("tracks", f"/edits/{eid}/tracks"), ("bundles", f"/edits/{eid}/bundles"),
                        ("apks", f"/edits/{eid}/apks")]:
        s, d = http("GET", base + path, H)
        log("PLAY", label, s, json.dumps(d)[:1500])
    # monetization products
    for label, path in [("subscriptions", "/subscriptions?pageSize=100"),
                        ("onetimeproducts", "/oneTimeProducts?pageSize=100")]:
        s, d = http("GET", "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/"
                    + PKG + path, H)
        log("PLAY", label, s, json.dumps(d)[:2500])
    http("DELETE", base + f"/edits/{eid}", H)

# ---------- ASC ----------
def asc_token():
    import jwt
    now = int(time.time())
    return jwt.encode({"iss": "b2ce6a35-e81a-49bf-8d70-71266b8ae739", "iat": now, "exp": now + 1200,
                       "aud": "appstoreconnect-v1"},
                      os.environ["ASC_KEY_P8"], algorithm="ES256",
                      headers={"kid": "XNCL6YSP92", "typ": "JWT"})
def asc():
    H = {"Authorization": "Bearer " + asc_token()}
    B = "https://api.appstoreconnect.apple.com"
    s, d = http("GET", B + f"/v1/apps?filter[bundleId]={PKG}&limit=10", H)
    log("ASC_APPS", s, json.dumps(d)[:1200])
    if s != 200 or not d.get("data"): return
    app = d["data"][0]; aid = app["id"]
    log("ASC_APP id", aid, "name", app["attributes"].get("name"), "bundle", app["attributes"].get("bundleId"),
        "sku", app["attributes"].get("sku"), "locale", app["attributes"].get("primaryLocale"))
    for label, path in [
        ("versions", f"/v1/apps/{aid}/appStoreVersions?limit=10"),
        ("infos", f"/v1/apps/{aid}/appInfos?limit=10"),
        ("iap", f"/v1/apps/{aid}/inAppPurchasesV2?limit=50"),
        ("subgroups", f"/v1/apps/{aid}/subscriptionGroups?limit=10"),
        ("availability", f"/v1/apps/{aid}/appAvailabilityV2"),
        ("ageRating", f"/v1/apps/{aid}/ageRatingDeclaration"),
    ]:
        s, d = http("GET", B + path, H)
        log("ASC", label, s, json.dumps(d)[:2000])

# ---------- RevenueCat ----------
def revenuecat():
    key = os.environ.get("REVENUECAT_DEV_KEY", "")
    H = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
    B = "https://api.revenuecat.com/v2"
    s, d = http("GET", B + "/projects?limit=100", H)
    log("RC_PROJECTS", s, "count", len(d.get("items", [])) if s == 200 else json.dumps(d)[:400])
    if s != 200: return
    for p in d.get("items", []):
        if "mileage" in (p.get("name") or "").lower():
            log("RC_PROJECT", p.get("id"), repr(p.get("name")))
            for label, path in [("apps", f"/projects/{p['id']}/apps?limit=50"),
                                ("products", f"/projects/{p['id']}/products?limit=100"),
                                ("entitlements", f"/projects/{p['id']}/entitlements?limit=50"),
                                ("offerings", f"/projects/{p['id']}/offerings?limit=50")]:
                s2, d2 = http("GET", B + path, H)
                log("RC", label, s2, json.dumps(d2)[:2500])

for name, fn in (("ADMOB", admob), ("PLAY", play), ("ASC", asc), ("RC", revenuecat)):
    log(f"===== {name} =====")
    try: fn()
    except Exception:
        log(name + "_EXCEPTION"); traceback.print_exc()
log("MILEAGE_PREPARE_DONE", MODE)
