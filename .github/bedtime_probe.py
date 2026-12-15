#!/usr/bin/env python3
"""Read-only live probe: Play + ASC + RevenueCat for com.roidnet.bedtimestories."""
import os, json, time, sys
import requests

PKG = "com.roidnet.bedtimestories"
print("SECRET_PRESENT", {n: bool(os.environ.get(n)) for n in
      ["PLAY_SA_JSON","ASC_KEY_P8","REVENUECAT_DEV_KEY"]})

# ---------------- Google Play ----------------
def play():
    print("=== PLAY ===")
    sa = os.environ.get("PLAY_SA_JSON","")
    if not sa: print("PLAY no SA secret"); return
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    creds = service_account.Credentials.from_service_account_info(
        json.loads(sa), scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(GReq())
    h = {"Authorization": f"Bearer {creds.token}"}
    base = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
    r = requests.post(f"{base}/edits", headers=h, json={}, timeout=60)
    print("PLAY edits.insert", r.status_code, r.text[:400] if r.status_code>=400 else "")
    if r.status_code >= 400: return
    edit = r.json()["id"]
    try:
        def g(path):
            rr = requests.get(f"{base}/edits/{edit}{path}", headers=h, timeout=60)
            print(f"PLAY GET {path}", rr.status_code)
            return rr.json() if rr.status_code < 400 else {"_err": rr.text[:300]}
        det = g("/details"); print("PLAY details", json.dumps(det)[:600])
        tr = g("/tracks")
        for t in tr.get("tracks", []):
            print("PLAY track", t.get("track"),
                  [(rel.get("name"), rel.get("status"), rel.get("versionCodes")) for rel in t.get("releases",[])])
        li = g("/listings")
        for l in li.get("listings", []):
            print("PLAY listing", l.get("language"), repr(l.get("title")),
                  "short", len(l.get("shortDescription") or ""), "full", len(l.get("fullDescription") or ""))
            for img in ["icon","featureGraphic","phoneScreenshots","sevenInchScreenshots","tenInchScreenshots","tvBanner"]:
                im = g(f"/listings/{l.get('language')}/{img}")
                print("PLAY images", l.get("language"), img, len(im.get("images",[])))
        # products (outside edit)
        for path in [f"/subscriptions", f"/inappproducts"]:
            rr = requests.get(base+path, headers=h, timeout=60)
            print("PLAY GET", path, rr.status_code)
            if rr.status_code < 400:
                d = rr.json()
                items = d.get("subscriptions") or d.get("inappproduct") or []
                for it in items: print("PLAY product", json.dumps(it)[:900])
                if not items: print("PLAY product none", json.dumps(d)[:300])
            else: print("PLAY product err", rr.text[:300])
        # one-time products v3 monetization endpoint
        rr = requests.get(f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}/monetization/onetimeproducts",
                          headers=h, timeout=60)
        print("PLAY GET monetization/onetimeproducts", rr.status_code, rr.text[:1200])
    finally:
        rr = requests.delete(f"{base}/edits/{edit}", headers=h, timeout=60)
        print("PLAY edits.delete", rr.status_code)

# ---------------- App Store Connect ----------------
def apple():
    print("=== APPLE ===")
    key = os.environ.get("ASC_KEY_P8","")
    if not key: print("ASC no key secret"); return
    if "BEGIN" not in key:
        key = "-----BEGIN PRIVATE KEY-----\n" + key.strip() + "\n-----END PRIVATE KEY-----\n"
    import jwt
    now = int(time.time())
    tok = jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now+900,
                      "aud": "appstoreconnect-v1"}, key, algorithm="ES256",
                     headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})
    h = {"Authorization": f"Bearer {tok}"}
    ASC = "https://api.appstoreconnect.apple.com"
    def g(path, **params):
        rr = requests.get(ASC+path, headers=h, params=params, timeout=60)
        print("ASC GET", path, rr.status_code)
        if rr.status_code >= 400: print("ASC err", rr.text[:400])
        return rr.json() if rr.status_code < 400 else {}
    d = g("/v1/apps", **{"filter[bundleId]": PKG, "limit": 10})
    apps = d.get("data", [])
    print("ASC apps found", len(apps))
    for a in apps:
        print("ASC app", a["id"], json.dumps(a.get("attributes",{}))[:500])
    if not apps: return
    aid = apps[0]["id"]
    av = g(f"/v1/apps/{aid}/appAvailabilityV2")
    print("ASC availability", json.dumps(av.get("data",{}).get("attributes",{}))[:400])
    terr = g(f"/v1/apps/{aid}/appAvailabilityV2/territoryAvailabilities", limit=200)
    td = terr.get("data",[])
    print("ASC territories", len(td), "available",
          sum(1 for t in td if t.get("attributes",{}).get("available")))
    vs = g(f"/v1/apps/{aid}/appStoreVersions", limit=20)
    for v in vs.get("data", []):
        at = v.get("attributes",{})
        print("ASC version", v["id"], at.get("versionString"), at.get("appStoreState") or at.get("appVersionState"),
              "releaseType", at.get("releaseType"), "platform", at.get("platform"))
        b = g(f"/v1/appStoreVersions/{v['id']}/build")
        print("ASC version build", json.dumps((b.get("data") or {}).get("attributes",{}))[:300])
        rd = g(f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail")
        rat = (rd.get("data") or {}).get("attributes",{})
        print("ASC reviewDetail notes_len", len(rat.get("notes") or ""),
              "contact", bool(rat.get("contactEmail")), "demo", rat.get("demoAccountRequired"))
        locs = g(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations", limit=20)
        for loc in locs.get("data", []):
            la = loc.get("attributes",{})
            desc = la.get("description") or ""
            print("ASC loc", la.get("locale"), "title", repr(la.get("title") if "title" in la else None),
                  "subtitle", repr(la.get("subtitle")), "desc_len", len(desc),
                  "terms_link", "app-terms" in desc, "privacy_link", "app-privacy" in desc,
                  "keywords_len", len(la.get("keywords") or ""))
            ss = g(f"/v1/appStoreVersionLocalizations/{loc['id']}/appScreenshotSets", limit=20)
            for sset in ss.get("data", []):
                shots = g(f"/v1/appScreenshotSets/{sset['id']}/appScreenshots", limit=20)
                print("ASC screenshots", la.get("locale"),
                      sset.get("attributes",{}).get("screenshotDisplayType"),
                      len(shots.get("data",[])),
                      [x.get("attributes",{}).get("assetDeliveryState",{}).get("state") for x in shots.get("data",[])])
    builds = g("/v1/builds", **{"filter[app]": aid, "limit": 10, "sort": "-uploadedDate"})
    for b in builds.get("data", []):
        print("ASC build", b["id"], json.dumps(b.get("attributes",{}))[:350])
    iaps = g(f"/v1/apps/{aid}/inAppPurchasesV2", limit=50)
    for i in iaps.get("data", []):
        print("ASC iap", i["id"], json.dumps(i.get("attributes",{}))[:400])
        pr = g(f"/v2/inAppPurchases/{i['id']}/iapPriceSchedule")
        print("ASC iap priceSchedule", json.dumps(pr)[:600])
    groups = g(f"/v1/apps/{aid}/subscriptionGroups", limit=20)
    for gr in groups.get("data", []):
        print("ASC subGroup", gr["id"], json.dumps(gr.get("attributes",{}))[:300])
        subs = g(f"/v1/subscriptionGroups/{gr['id']}/subscriptions", limit=50)
        for s in subs.get("data", []):
            print("ASC subscription", s["id"], json.dumps(s.get("attributes",{}))[:450])
            pr = g(f"/v1/subscriptions/{s['id']}/prices", limit=50)
            print("ASC sub prices", json.dumps(pr.get("data",[]))[:800])
    infos = g(f"/v1/apps/{aid}/appInfos", limit=10)
    for info in infos.get("data", []):
        print("ASC appInfo", info["id"], json.dumps(info.get("attributes",{}))[:300])
        locs = g(f"/v1/appInfos/{info['id']}/appInfoLocalizations", limit=20)
        for loc in locs.get("data", []):
            print("ASC appInfoLoc", json.dumps(loc.get("attributes",{}))[:400])

# ---------------- RevenueCat ----------------
def rc():
    print("=== REVENUECAT ===")
    key = os.environ.get("REVENUECAT_DEV_KEY","")
    if not key: print("RC no dev key secret in this repo"); return
    h = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    base = "https://api.revenuecat.com/v2"
    def g(path):
        rr = requests.get(base+path, headers=h, timeout=60)
        print("RC GET", path, rr.status_code)
        if rr.status_code >= 400: print("RC err", rr.text[:400])
        return rr.json() if rr.status_code < 400 else {}
    projs = g("/projects?limit=100").get("items", [])
    print("RC projects", len(projs))
    match = [p for p in projs if "bedtime" in (p.get("name") or "").lower() or p.get("id")=="proj887309d9"]
    for p in match: print("RC project match", p.get("id"), repr(p.get("name")))
    if not match:
        print("RC project names sample", [p.get("name") for p in projs][:60]); return
    pid = match[0]["id"]
    for a in g(f"/projects/{pid}/apps?limit=50").get("items", []):
        print("RC app", json.dumps(a)[:900])
    for pr in g(f"/projects/{pid}/products?limit=100").get("items", []):
        print("RC product", json.dumps(pr)[:700])
    for e in g(f"/projects/{pid}/entitlements?limit=50").get("items", []):
        print("RC entitlement", json.dumps(e)[:500])
        eps = g(f"/projects/{pid}/entitlements/{e['id']}/products?limit=50")
        print("RC entitlement products", [x.get("store_identifier") or x.get("id") for x in eps.get("items",[])])
    for o in g(f"/projects/{pid}/offerings?limit=50").get("items", []):
        print("RC offering", json.dumps(o)[:500])
        pkgs = g(f"/projects/{pid}/offerings/{o['id']}/packages?limit=50")
        for pk in pkgs.get("items", []):
            print("RC package", json.dumps(pk)[:700])

for fn in (play, apple, rc):
    try: fn()
    except Exception as e: print(fn.__name__, "EXCEPTION", type(e).__name__, str(e)[:400])
print("PROBE_DONE")
