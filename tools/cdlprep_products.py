#!/usr/bin/env python3
"""cdlprep products matrix: Play + Apple + RevenueCat. audit=read-only.
apply is added only for proven gaps; never deletes, never submits a version,
never changes a live price unless the audit proves it is the mismatch fix.
Prints ids/states/prices only, never secrets or customer identifiers."""
import base64, json, os, sys, time, urllib.error, urllib.parse, urllib.request

PKG = "com.roidnet.cdlprep"
ASC_BASE = "https://api.appstoreconnect.apple.com"
ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER_ID = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
MODE = sys.argv[1] if len(sys.argv) > 1 else "audit"


def http(method, url, token=None, body=None):
    h = {}
    data = None
    if token:
        h["Authorization"] = "Bearer " + token
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}
    except Exception as e:
        return 0, {"error": type(e).__name__}


def money(m):
    if not m:
        return None
    return float(m.get("units") or 0) + (m.get("nanos") or 0) / 1e9


# ---------------- Play ----------------
def play_token():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    raw = ""
    for name in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON", "FIREBASE_SA_JSON"):
        if os.environ.get(name, "").strip():
            raw = os.environ[name]
            print("PLAY_SA_FROM", name)
            break
    if not raw:
        print("PLAY missing service account secret")
        return None
    creds = service_account.Credentials.from_service_account_info(
        json.loads(raw),
        scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(GReq())
    return creds.token


def play_describe(token, label="PLAY"):
    base = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
    st, edit = http("POST", base + "/edits", token, {})
    print(label, "EDIT_CREATE", st)
    if st < 400 and edit.get("id"):
        eid = edit["id"]
        st, tracks = http("GET", f"{base}/edits/{eid}/tracks", token)
        for t in tracks.get("tracks", []):
            print(label, "TRACK", t.get("track"),
                  [(r.get("status"), r.get("versionCodes"), r.get("name"))
                   for r in t.get("releases", [])])
        st, det = http("GET", f"{base}/edits/{eid}/details", token)
        print(label, "DETAILS", st, det.get("defaultLanguage"),
              det.get("contactEmail"), det.get("contactWebsite"))
        http("DELETE", f"{base}/edits/{eid}", token)
    st, subs = http("GET", base + "/subscriptions?pageSize=100", token)
    print(label, "SUBS_STATUS", st)
    for s in subs.get("subscriptions", []):
        bps = []
        for bp in s.get("basePlans", []):
            us = None
            for rc in bp.get("regionalConfigs", []):
                if rc.get("regionCode") == "US":
                    us = money(rc.get("price"))
            bps.append((bp.get("basePlanId"), bp.get("state"), us,
                        len(bp.get("regionalConfigs", []))))
        print(label, "SUB", s.get("productId"), bps,
              "listings", [l.get("languageCode") for l in s.get("listings", [])],
              "offers", sum(len(bp.get("offers", [])) for bp in s.get("basePlans", [])))
    st, otp = http("GET", base + "/oneTimeProducts?pageSize=100", token)
    print(label, "OTP_STATUS", st)
    for p in otp.get("oneTimeProducts", []):
        opts = []
        for po in p.get("purchaseOptions", []):
            us = None
            cfgs = (po.get("regionalPricingAndAvailabilityConfigs")
                    or po.get("regionalConfigs") or [])
            for rc in cfgs:
                if rc.get("regionCode") == "US":
                    us = money(rc.get("price"))
            opts.append((po.get("purchaseOptionId"), po.get("state"), us,
                         len(cfgs), po.get("buyOption") is not None,
                         po.get("rentOption") is not None))
        print(label, "OTP", p.get("productId"), opts,
              "listings", [l.get("languageCode") for l in p.get("listings", [])],
              "tax", p.get("taxAndComplianceSettings"))


# ---------------- ASC ----------------
def b64url(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def asc_token():
    key = os.environ.get("ASC_KEY_P8", "").strip()
    if not key:
        print("ASC missing ASC_KEY_P8")
        return None
    if "BEGIN" not in key:
        key = "-----BEGIN PRIVATE KEY-----\n" + key + "\n-----END PRIVATE KEY-----\n"
    now = int(time.time())
    header = b64url(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
    claim = b64url(json.dumps({"iss": ASC_ISSUER_ID, "iat": now, "exp": now + 1200,
                               "aud": "appstoreconnect-v1"}).encode())
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    priv = serialization.load_pem_private_key(key.encode(), password=None)
    der = priv.sign(f"{header}.{claim}".encode(), ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(der)
    return f"{header}.{claim}.{b64url(r.to_bytes(32,'big') + s.to_bytes(32,'big'))}"


def asc_all(token, path):
    out, inc, url = [], [], ASC_BASE + path
    while url:
        st, data = http("GET", url, token)
        if st >= 400:
            print("ASC_GET_FAILED", st, url.split("?")[0], json.dumps(data)[:300])
            break
        out += data.get("data", [])
        inc += data.get("included", [])
        url = (data.get("links") or {}).get("next")
    return out, inc


def asc_describe(token, label="ASC"):
    st, data = http("GET", f"{ASC_BASE}/v1/apps?filter[bundleId]={PKG}", token)
    apps = data.get("data", [])
    print(label, "APP", st, [(a["id"], a["attributes"].get("name"),
          a["attributes"].get("bundleId"), a["attributes"].get("sku"),
          a["attributes"].get("primaryLocale")) for a in apps])
    if not apps:
        return None
    aid = apps[0]["id"]
    versions, inc = asc_all(token, f"/v1/apps/{aid}/appStoreVersions?limit=10&include=build")
    builds = {i["id"]: i["attributes"] for i in inc if i["type"] == "builds"}
    for v in versions:
        a = v["attributes"]
        bid = (((v.get("relationships") or {}).get("build") or {}).get("data") or {}).get("id")
        b = builds.get(bid, {})
        print(label, "VERSION", v["id"], a.get("versionString"),
              a.get("appStoreState"), a.get("releaseType"), a.get("platform"),
              "build", b.get("version"), b.get("processingState"))
    st, subs = http("GET", f"{ASC_BASE}/v1/reviewSubmissions?filter[app]={aid}&limit=20", token)
    print(label, "REVIEW_SUBMISSIONS", st,
          [(s["id"], s["attributes"].get("state"), s["attributes"].get("platform"))
           for s in subs.get("data", [])])
    st, av = http("GET", f"{ASC_BASE}/v1/apps/{aid}/appAvailabilityV2"
                  "?include=territoryAvailabilities", token)
    if st < 400 and av.get("data"):
        rel = (av["data"].get("relationships") or {}).get("territoryAvailabilities") or {}
        tids = [t.get("id") for t in (rel.get("data") or [])]
        inc_av = {i["id"]: i["attributes"] for i in av.get("included", [])
                  if i["type"] == "territoryAvailabilities"}
        avail_yes = [t for t in tids if inc_av.get(t, {}).get("available")]
        print(label, "APP_AVAILABILITY", st, "territories", len(tids),
              "available", len(avail_yes), avail_yes[:20],
              av["data"].get("attributes"))
    else:
        print(label, "APP_AVAILABILITY", st, bool(av.get("data")))
    for sub_id in [s["id"] for s in subs.get("data", [])]:
        items, _ = asc_all(token, f"/v1/reviewSubmissions/{sub_id}/items?limit=50")
        print(label, "REVIEW_ITEMS", sub_id,
              [(i["id"], i["attributes"].get("state"),
                {k: ((v or {}).get("data") or {}).get("id")
                 for k, v in (i.get("relationships") or {}).items()
                 if (v or {}).get("data")}) for i in items])
    groups, _ = asc_all(token, f"/v1/apps/{aid}/subscriptionGroups?limit=50")
    for g in groups:
        print(label, "SUB_GROUP", g["id"], g["attributes"].get("referenceName"))
        subs2, _ = asc_all(token, f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50")
        for s in subs2:
            a = s["attributes"]
            print(label, "SUB", a.get("productId"), s["id"], a.get("state"),
                  a.get("subscriptionPeriod"), "reviewNote", bool(a.get("reviewNote")))
    iaps, _ = asc_all(token, f"/v1/apps/{aid}/inAppPurchasesV2?limit=50")
    for p in iaps:
        a = p["attributes"]
        locs, _ = asc_all(token, f"/v2/inAppPurchases/{p['id']}/inAppPurchaseLocalizations?limit=50")
        st, sched = http("GET", f"{ASC_BASE}/v2/inAppPurchases/{p['id']}/iapPriceSchedule"
                         "?include=manualPrices,baseTerritory", token)
        prices = []
        if st < 400 and sched.get("data"):
            sid = sched["data"]["id"]
            rows, inc2 = asc_all(token, f"/v1/inAppPurchasePriceSchedules/{sid}/manualPrices"
                                 "?include=inAppPurchasePricePoint,territory&limit=200")
            pts = {i["id"]: i["attributes"] for i in inc2
                   if i["type"] == "inAppPurchasePricePoints"}
            for row in rows:
                rel = row.get("relationships", {})
                terr = ((rel.get("territory") or {}).get("data") or {}).get("id")
                pp = pts.get(((rel.get("inAppPurchasePricePoint") or {}).get("data") or {}).get("id"), {})
                if terr in ("USA", None):
                    prices.append((terr, pp.get("customerPrice"), pp.get("proceeds")))
            print(label, "IAP_PRICE_ROWS", a.get("productId"), len(rows), "usa", prices)
        else:
            print(label, "IAP_PRICE_SCHEDULE", a.get("productId"), st, bool(sched.get("data")))
        st, avail = http("GET", f"{ASC_BASE}/v2/inAppPurchases/{p['id']}/inAppPurchaseAvailability"
                         "?include=availableTerritories", token)
        terr_count = None
        terr_ids = []
        if st < 400 and avail.get("data"):
            rel = (avail["data"].get("relationships") or {}).get("availableTerritories") or {}
            terr_ids = [t.get("id") for t in (rel.get("data") or [])]
            terr_count = len(terr_ids)
            print(label, "IAP_TERRITORIES", a.get("productId"), terr_ids,
                  "newTerritories", avail["data"].get("attributes"))
        st2, shot = http("GET", f"{ASC_BASE}/v2/inAppPurchases/{p['id']}/appStoreReviewScreenshot", token)
        print(label, "IAP", a.get("productId"), p["id"], a.get("state"),
              a.get("inAppPurchaseType"), "name", a.get("name"),
              "familySharable", a.get("familySharable"),
              "reviewNote", bool(a.get("reviewNote")),
              "locs", [(l["attributes"].get("locale"), l["attributes"].get("name"),
                        l["attributes"].get("state")) for l in locs],
              "territories", terr_count, "avail_status", st,
              "reviewShot", st2, bool(shot.get("data")))
    return aid


# ---------------- RevenueCat ----------------
RC_BASE = "https://api.revenuecat.com/v2"
RC_KEY = os.environ.get("REVENUECAT_DEV_KEY", "").strip()


def rc(method, path, body=None):
    return http(method, RC_BASE + path, RC_KEY, body)


def rc_all(path):
    out, url = [], path
    while url:
        st, data = rc("GET", url)
        if st >= 400:
            print("RC_GET_FAILED", st, url.split("?")[0], json.dumps(data)[:300])
            return out, st
        out += data.get("items", [])
        nxt = data.get("next_page")
        url = nxt.replace(RC_BASE, "") if nxt else None
    return out, 200


def rc_describe_project(project, label="RC"):
    pid = project["id"]
    print(label, "PROJECT", pid, project.get("name"))
    apps, _ = rc_all(f"/projects/{pid}/apps?limit=100")
    for a in apps:
        det = a.get("app_store") or a.get("play_store") or {}
        flags = {k: v for k, v in det.items()
                 if isinstance(v, bool) or k.endswith("vendor_number")}
        print(label, "APP", a["id"], a.get("type"), a.get("name"),
              det.get("bundle_id") or det.get("package_name"), flags)
    products, _ = rc_all(f"/projects/{pid}/products?limit=100")
    for p in products:
        print(label, "PRODUCT", p.get("app_id"), p.get("store_identifier"),
              p.get("type"), p["id"], p.get("state"), p.get("display_name"))
    ents, _ = rc_all(f"/projects/{pid}/entitlements?limit=100")
    for e in ents:
        attached, _ = rc_all(f"/projects/{pid}/entitlements/{e['id']}/products?limit=100")
        print(label, "ENTITLEMENT", e.get("lookup_key"), e["id"], e.get("display_name"),
              "products", [(p.get("app_id"), p.get("store_identifier")) for p in attached])
    offs, _ = rc_all(f"/projects/{pid}/offerings?limit=100")
    for o in offs:
        pkgs, _ = rc_all(f"/projects/{pid}/offerings/{o['id']}/packages?limit=100")
        print(label, "OFFERING", o.get("lookup_key"), o["id"],
              "current", o.get("is_current"), "packages", len(pkgs))
        for pk in pkgs:
            attached, _ = rc_all(f"/projects/{pid}/packages/{pk['id']}/products?limit=100")
            refs = []
            for p in attached:
                inner = p.get("product") or p
                refs.append((inner.get("app_id"),
                             inner.get("store_identifier") or p.get("product_id"),
                             p.get("eligibility_criteria")))
            print(label, "PACKAGE", o.get("lookup_key"), pk.get("lookup_key"),
                  pk["id"], "position", pk.get("position"), "products", refs)
    # Customer presence only: count, never identifiers.
    st, data = rc("GET", f"/projects/{pid}/customers?limit=1")
    print(label, "CUSTOMERS_ENDPOINT", st,
          "has_items", bool(data.get("items")) if isinstance(data, dict) else None)
    st, data = rc("GET", f"/projects/{pid}/metrics/overview")
    if st < 400 and isinstance(data, dict):
        print(label, "METRICS_OVERVIEW", st,
              [(m.get("id"), m.get("value")) for m in data.get("metrics", [])])
    else:
        print(label, "METRICS_OVERVIEW", st)
    return apps, products, ents, offs


def rc_describe(label="RC"):
    if not RC_KEY:
        print(label, "missing REVENUECAT_DEV_KEY in this repo scope")
        return []
    projects, _ = rc_all("/projects?limit=100")
    print(label, "PROJECTS_COUNT", len(projects))
    named = [p for p in projects if "cdl" in (p.get("name") or "").lower()]
    print(label, "PROJECTS_NAME_MATCH", [(p["id"], p.get("name")) for p in named])
    matched = []
    for p in named:
        apps, _ = rc_all(f"/projects/{p['id']}/apps?limit=100")
        pkgs = [((a.get("app_store") or {}).get("bundle_id")
                 or (a.get("play_store") or {}).get("package_name")) for a in apps]
        print(label, "NAME_MATCH_APPS", p["id"], pkgs)
        matched.append(p)
    if not matched:
        # Scan every project's apps for our package/bundle (identity proof).
        for p in projects:
            apps, _ = rc_all(f"/projects/{p['id']}/apps?limit=100")
            for a in apps:
                det = a.get("app_store") or a.get("play_store") or {}
                if PKG in (det.get("bundle_id"), det.get("package_name")):
                    print(label, "PACKAGE_MATCH", p["id"], p.get("name"), a["id"], a.get("type"))
                    if p not in matched:
                        matched.append(p)
    for p in matched:
        rc_describe_project(p, label)
    return matched


def rc_apply():
    """Proven gaps only: (1) RC iOS app missing ASC API key + vendor number,
    (2) RC iOS access_90day product exists but is not attached to the pro
    entitlement. No deletions, no package change (the default package sells
    access_90day_nr on iOS, which is the non-renewing product in review),
    no price change, no store submission."""
    projects, _ = rc_all("/projects?limit=100")
    project = next((p for p in projects
                    if p["id"] == "proj46023a32"
                    and "cdl" in (p.get("name") or "").lower()), None)
    if project is None:
        print("APPLY_ABORT project proj46023a32 not found by id+name")
        return
    pid = project["id"]
    apps, _ = rc_all(f"/projects/{pid}/apps?limit=100")
    ios = next((a for a in apps if a.get("type") == "app_store"
                and (a.get("app_store") or {}).get("bundle_id") == PKG), None)
    play = next((a for a in apps if a.get("type") == "play_store"
                 and (a.get("play_store") or {}).get("package_name") == PKG), None)
    if not ios or not play:
        print("APPLY_ABORT identity apps missing", bool(ios), bool(play))
        return
    print("APPLY_IDENTITY_OK", pid, ios["id"], play["id"])
    body = {"app_store": {
        "bundle_id": PKG,
        "app_store_connect_api_key": os.environ.get("ASC_KEY_P8", "").strip(),
        "app_store_connect_api_key_id": ASC_KEY_ID,
        "app_store_connect_api_key_issuer": ASC_ISSUER_ID,
        "subscription_private_key": os.environ.get("ASC_SUBSCRIPTION_KEY_P8", "").strip(),
        "subscription_key_id": os.environ.get("ASC_SUBSCRIPTION_KEY_ID", "").strip(),
        "subscription_key_issuer": os.environ.get("ASC_SUBSCRIPTION_ISSUER_ID", "").strip(),
        "app_store_connect_vendor_number": "91129713"}}
    body["app_store"] = {k: v for k, v in body["app_store"].items() if v}
    print("APPLY_RC_IOS_CREDENTIAL_FIELDS", sorted(body["app_store"]))
    st, data = rc("POST", f"/projects/{pid}/apps/{ios['id']}", body)
    print("APPLY_RC_CREDENTIALS_IOS", st,
          json.dumps(data)[:400] if st >= 400 else "ok")
    for env_name in ("production", "sandbox"):
        st, data = rc("POST",
                      f"/projects/{pid}/apps/{ios['id']}"
                      "/actions/configure_app_store_server_notifications",
                      {"environment": env_name, "overwrite": False})
        print("APPLY_RC_ASN", env_name, st,
              json.dumps(data)[:300] if st >= 400 else "ok")
    ents, _ = rc_all(f"/projects/{pid}/entitlements?limit=100")
    ent = next((e for e in ents if e.get("lookup_key") == "pro"), None)
    products, _ = rc_all(f"/projects/{pid}/products?limit=100")
    orphan = next((p for p in products
                   if p.get("app_id") == ios["id"]
                   and p.get("store_identifier") == PKG + ".access_90day"), None)
    if ent and orphan:
        attached, _ = rc_all(f"/projects/{pid}/entitlements/{ent['id']}/products?limit=100")
        if any(p["id"] == orphan["id"] for p in attached):
            print("APPLY_ENTITLEMENT_ALREADY_ATTACHED", orphan["id"])
        else:
            st, data = rc("POST",
                          f"/projects/{pid}/entitlements/{ent['id']}"
                          "/actions/attach_products",
                          {"product_ids": [orphan["id"]]})
            print("APPLY_ENTITLEMENT_ATTACH", orphan["id"], st,
                  json.dumps(data)[:400] if st >= 400 else "ok")
    else:
        print("APPLY_ENTITLEMENT_SKIP", bool(ent), bool(orphan))


def main():
    print("MODE", MODE, "package", PKG)
    token = play_token()
    if token:
        play_describe(token)
    token = asc_token()
    if token:
        asc_describe(token)
    if MODE == "apply":
        rc_apply()
        rc_describe("RC_READBACK")
    else:
        rc_describe()
    print("RESULT done mode", MODE)


if __name__ == "__main__":
    main()
