#!/usr/bin/env python3
"""Guarded remove-ads product setup for nusuk.hajj.omra only.
Muhammad decision 2026-12-21: one lifetime remove-ads purchase, small
price, no content locked, no subscriptions. Never submits/publishes.
"""
import os, sys, time
sys.path.insert(0, "tools")
import fleet_products_resume as F

PKG = "com.roidnet.nusuk.hajj.omra"
SUF = "remove_ads_lifetime"
PRICE = 4.99
MODE = sys.argv[1] if len(sys.argv) > 1 else "state"
APPLY = MODE == "apply"


def play_apply(play, otps):
    pid = F.play_pid(PKG, SUF)
    if pid in otps:
        F.log("PLAY_OTP_EXISTS", pid); return
    conv, other = play.convert(PRICE)
    regional = [{"regionCode": rc,
                 "price": (p.get("price") if isinstance(p, dict) and "price" in p else p),
                 "availability": "AVAILABLE"} for rc, p in conv.items()]
    if not any(x["regionCode"] == "US" for x in regional):
        regional.append({"regionCode": "US", "price": F.money(PRICE),
                         "availability": "AVAILABLE"})
    body = {"packageName": PKG, "productId": pid,
            "listings": [
                {"languageCode": "ar", "title": "إزالة الإعلانات مدى الحياة",
                 "description": "ادفع مرة واحدة وتختفي كل الإعلانات من التطبيق للأبد. كل المحتوى مفتوح للجميع بدون شراء."},
                {"languageCode": "en-US", "title": "Remove Ads for Life",
                 "description": "Pay once and all ads disappear from the app forever. All content stays open to everyone without buying."}],
            "purchaseOptions": [{
                "purchaseOptionId": "buy",
                "buyOption": {"legacyCompatible": True},
                "regionalPricingAndAvailabilityConfigs": regional,
                "newRegionsConfig": {
                    "usdPrice": (other or {}).get("usdPrice", F.money(PRICE)),
                    "eurPrice": (other or {}).get("eurPrice", F.money(round(PRICE * 0.92, 2), "EUR")),
                    "availability": "AVAILABLE"}}]}
    st, _ = play.call("POST", "/oneTimeProducts:batchUpdate",
                      {"requests": [{"oneTimeProduct": body,
                                     "updateMask": "listings,purchaseOptions",
                                     "regionsVersion": {"version": "2026/01"},
                                     "allowMissing": True,
                                     "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"}]})
    F.log("PLAY_CREATE_OTP", pid, st, "US", F.fmt(PRICE))
    if st < 400:
        st2, _ = play.call("POST", f"/oneTimeProducts/{pid}/purchaseOptions:batchUpdateStates",
                           {"requests": [{"activatePurchaseOptionRequest": {
                               "packageName": PKG, "productId": pid,
                               "purchaseOptionId": "buy"}}]})
        F.log("PLAY_ACTIVATE_OTP", pid, st2)

def apple_apply(asc, info):
    pid = F.play_pid(PKG, SUF)
    entry = info["iaps"].get(pid)
    if entry is None:
        st, data = asc.call("POST", "/v2/inAppPurchases",
                            {"data": {"type": "inAppPurchases", "attributes": {
                                "name": "Remove Ads Lifetime",
                                "productId": pid,
                                "inAppPurchaseType": "NON_CONSUMABLE",
                                "reviewNote": "One-time purchase that removes all ads forever. All Hajj and Umrah content is fully free for everyone; nothing is locked. No account needed. RevenueCat validates purchase and restore. The remove-ads entry is in Settings and on the home screen."},
                                "relationships": {"app": {"data": {"type": "apps", "id": info["id"]}}}}})
        F.log("ASC_CREATE_IAP", pid, st)
        if st >= 400:
            return
        info = asc.read_app(PKG)
        entry = info["iaps"].get(pid)
        if entry is None:
            F.log("ASC_IAP_NOT_FOUND_AFTER_CREATE"); return
    iid = entry["obj"]["id"]
    have = {l["attributes"].get("locale") for l in entry["locs"]}
    want = {"ar-SA": ("إزالة الإعلانات مدى الحياة",
                      "ادفع مرة واحدة وتختفي كل الإعلانات للأبد. كل المحتوى مفتوح للجميع."),
            "en-US": ("Remove Ads for Life",
                      "Pay once and all ads disappear forever. All content stays open to everyone.")}
    if any(loc not in have for loc in want):
        vers = []
        for _ in range(6):
            vers = asc.all(f"/v2/inAppPurchases/{iid}/versions?limit=10")
            if vers:
                break
            time.sleep(10)
        if not vers:
            st, data = asc.call("POST", "/v1/inAppPurchaseVersions",
                                {"data": {"type": "inAppPurchaseVersions",
                                          "relationships": {"inAppPurchase": {"data": {
                                              "type": "inAppPurchases", "id": iid}}}}})
            F.log("ASC_IAP_VERSION_CREATE", st)
            if st < 400:
                vers = [data["data"]]
        F.log("ASC_IAP_VERSIONS", [(v["id"], v["attributes"].get("state")) for v in vers])
        for locale, (name, desc) in want.items():
            if locale in have or not vers:
                continue
            st, _ = asc.call("POST", "/v2/inAppPurchaseLocalizations",
                             {"data": {"type": "inAppPurchaseLocalizations",
                                       "attributes": {"locale": locale, "name": name,
                                                      "description": desc},
                                       "relationships": {"version": {"data": {
                                           "type": "inAppPurchaseVersions",
                                           "id": vers[0]["id"]}}}}})
            F.log("ASC_IAP_LOC", locale, st)
    if not entry["avail"]:
        territories = [t["id"] for t in asc.all("/v1/territories?limit=200")]
        st, _ = asc.call("POST", "/v1/inAppPurchaseAvailabilities",
                         {"data": {"type": "inAppPurchaseAvailabilities",
                                   "attributes": {"availableInNewTerritories": True},
                                   "relationships": {
                                       "inAppPurchase": {"data": {"type": "inAppPurchases", "id": iid}},
                                       "availableTerritories": {"data": [
                                           {"type": "territories", "id": t} for t in territories]}}}})
        F.log("ASC_IAP_AVAIL", st, len(territories))
    usa = next((p for t, p in entry["prices"] if t == "USA"), None)
    if usa is None:
        pp = None
        for p in asc.all(f"/v2/inAppPurchases/{iid}/pricePoints?filter[territory]=USA&limit=200"):
            if p["attributes"].get("customerPrice") == F.fmt(PRICE):
                pp = p["id"]; break
        F.log("ASC_IAP_PRICE_POINT", F.fmt(PRICE), pp)
        if pp:
            st, _ = asc.call("POST", "/v1/inAppPurchasePriceSchedules",
                             {"data": {"type": "inAppPurchasePriceSchedules",
                                       "relationships": {
                                           "inAppPurchase": {"data": {"type": "inAppPurchases", "id": iid}},
                                           "baseTerritory": {"data": {"type": "territories", "id": "USA"}},
                                           "manualPrices": {"data": [{"type": "inAppPurchasePrices", "id": "${price1}"}]}}},
                              "included": [{"type": "inAppPurchasePrices", "id": "${price1}",
                                            "attributes": {"startDate": None},
                                            "relationships": {
                                                "inAppPurchasePricePoint": {"data": {"type": "inAppPurchasePricePoints", "id": pp}},
                                                "territory": {"data": {"type": "territories", "id": "USA"}}}}]})
            F.log("ASC_IAP_PRICE_SCHEDULE", st)
    F.log("ASC_IAP_REVIEW_SHOT", "present" if entry.get("shot") else "MISSING_DEFERRED_TO_APK_SCREENSHOT")

def rc_apply():
    pid = F.play_pid(PKG, SUF)
    rc_map = F.rc_discover([PKG])
    if PKG in rc_map:
        proj, apps = rc_map[PKG]
    else:
        st, proj = F.rc_call("POST", "/projects", {"name": "nusuk.hajj.omra"})
        F.log("RC_PROJECT_CREATE", st, proj.get("id"))
        if st >= 400:
            return
        apps = []
        for typ, det in [("play_store", {"package_name": PKG}),
                         ("app_store", {"bundle_id": PKG})]:
            st, app = F.rc_call("POST", f"/projects/{proj['id']}/apps",
                                {"name": "nusuk.hajj.omra", "type": typ, typ: det})
            F.log("RC_APP_CREATE", typ, st, app.get("id"))
            if st < 400:
                apps.append(app)
    proj_id = proj["id"]
    by_type = {a["type"]: a for a in apps}
    prod_ids = []
    existing = {(p.get("app_id"), p.get("store_identifier")): p
                for p in F.rc_items(f"/projects/{proj_id}/products?limit=100")}
    for typ in ("play_store", "app_store"):
        app = by_type.get(typ)
        if not app:
            continue
        prod = existing.get((app["id"], pid))
        if prod is None:
            st, prod = F.rc_call("POST", f"/projects/{proj_id}/products",
                                 {"store_identifier": pid, "app_id": app["id"],
                                  "type": "non_consumable",
                                  "display_name": "Remove Ads for Life"})
            F.log("RC_PRODUCT_CREATE", typ, pid, st)
            if st >= 400:
                continue
        prod_ids.append(prod["id"])
    ents = {e.get("lookup_key"): e for e in F.rc_items(f"/projects/{proj_id}/entitlements?limit=100")}
    if "pro" not in ents:
        st, ent = F.rc_call("POST", f"/projects/{proj_id}/entitlements",
                            {"lookup_key": "pro", "display_name": "Pro"})
        F.log("RC_ENTITLEMENT_CREATE", st)
        if st < 400:
            ents["pro"] = ent
    if "pro" in ents and prod_ids:
        st, _ = F.rc_call("POST", f"/projects/{proj_id}/entitlements/{ents['pro']['id']}/actions/attach_products",
                          {"product_ids": sorted(set(prod_ids))})
        F.log("RC_ENTITLEMENT_ATTACH", st, len(set(prod_ids)))
    offerings = {o.get("lookup_key"): o for o in F.rc_items(f"/projects/{proj_id}/offerings?limit=100")}
    if "default" not in offerings:
        st, off = F.rc_call("POST", f"/projects/{proj_id}/offerings",
                            {"lookup_key": "default", "display_name": "Default"})
        F.log("RC_OFFERING_CREATE", st)
        if st < 400:
            offerings["default"] = off
    off = offerings.get("default")
    if off:
        if not off.get("is_current"):
            st, _ = F.rc_call("POST", f"/projects/{proj_id}/offerings/{off['id']}", {"is_current": True})
            F.log("RC_OFFERING_CURRENT", st)
        pkgs = F.rc_items(f"/projects/{proj_id}/offerings/{off['id']}/packages?limit=100")
        pkg = next((p for p in pkgs if p.get("lookup_key") == "$rc_lifetime"), None)
        if pkg is None:
            st, pkg = F.rc_call("POST", f"/projects/{proj_id}/offerings/{off['id']}/packages",
                                {"lookup_key": "$rc_lifetime", "display_name": "Lifetime", "position": 1})
            F.log("RC_PACKAGE_CREATE", st)
            if st >= 400:
                pkg = None
        if pkg and prod_ids:
            st, _ = F.rc_call("POST", f"/projects/{proj_id}/packages/{pkg['id']}/actions/attach_products",
                              {"products": [{"product_id": i, "eligibility_criteria": "all"}
                                            for i in sorted(set(prod_ids))]})
            F.log("RC_PACKAGE_ATTACH", st)
    # credentials + public keys read-back
    for typ, app in by_type.items():
        det = app.get(typ) or {}
        if typ == "play_store" and not det.get("play_service_account_credentials_configured"):
            sa = os.environ.get("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON", "").strip()
            if sa:
                st, _ = F.rc_call("POST", f"/projects/{proj_id}/apps/{app['id']}",
                                  {"play_store": {"package_name": PKG,
                                                  "play_service_account_credentials_json": sa}})
                F.log("RC_CREDENTIALS_PLAY_PUSH", st)
        if typ == "app_store" and not all(det.get(k) for k in
                ("app_store_connect_api_key_configured", "subscription_key_configured")):
            body = {"bundle_id": PKG,
                    "app_store_connect_api_key": os.environ.get("ASC_KEY_P8", "").strip(),
                    "app_store_connect_api_key_id": F.ASC_KEY_ID,
                    "app_store_connect_api_key_issuer": F.ASC_ISSUER_ID,
                    "subscription_private_key": os.environ.get("ASC_SUBSCRIPTION_KEY_P8", "").strip(),
                    "subscription_key_id": os.environ.get("ASC_SUBSCRIPTION_KEY_ID", "").strip(),
                    "subscription_key_issuer": os.environ.get("ASC_SUBSCRIPTION_ISSUER_ID", "").strip(),
                    "app_store_connect_vendor_number": "91129713"}
            body = {k: v for k, v in body.items() if v}
            st, _ = F.rc_call("POST", f"/projects/{proj_id}/apps/{app['id']}", {"app_store": body})
            F.log("RC_CREDENTIALS_IOS_PUSH", st)
    for typ, app in by_type.items():
        for suffix in ("public_api_keys", "api_keys"):
            st, data = F.rc_call("GET", f"/projects/{proj_id}/apps/{app['id']}/{suffix}")
            F.log("RC_KEYS_ENDPOINT", typ, suffix, st,
                  [sorted(i.keys()) for i in data.get("items", [])] if isinstance(data, dict) else type(data).__name__)
            for i in (data.get("items") or []) if isinstance(data, dict) else []:
                for k in ("key", "api_key", "public_api_key", "value"):
                    if i.get(k):
                        F.log("RC_PUBLIC_KEY", typ, i[k])
    apps2 = F.rc_items(f"/projects/{proj_id}/apps?limit=100")
    for a in apps2:
        F.log("RC_APP_KEYS", a.get("type"), sorted(a.keys()))
        for k in ("api_key", "public_api_key", "sdk_api_key"):
            if a.get(k):
                F.log("RC_PUBLIC_KEY", a.get("type"), a[k])
    F.rc_read(PKG, proj, apps2)

def main():
    ptoken = F.play_token()
    play = F.Play(ptoken, PKG)
    live = play.production_live()
    F.log("PLAY_LIVE", PKG, live)
    subs, otps = play.read()
    F.log("PLAY_SUBS", sorted(subs), "OTPS", sorted(otps))
    pid = F.play_pid(PKG, SUF)
    us, _ = play.us_price(subs, otps, SUF)
    F.log("PLAY_REMOVE_ADS", pid, "exists", pid in otps, "us", F.fmt(us))
    asc = F.Asc(F.asc_token())
    info = asc.read_app(PKG)
    F.log("ASC_APP_EXISTS", info is not None)
    if info:
        F.log("ASC_LIVE", info.get("live"), "IAPS", sorted(info["iaps"].keys()))
        e = info["iaps"].get(pid)
        if e:
            F.log("ASC_REMOVE_ADS", e["obj"]["attributes"].get("state"),
                  e.get("prices"))
    rc_map = F.rc_discover([PKG]) if F.RC_KEY else {}
    F.log("RC_FOUND", PKG in rc_map)
    if PKG in rc_map:
        proj, apps = rc_map[PKG]
        F.log("RC_PROJECT", proj["id"], proj.get("name"))
        F.rc_read(PKG, proj, apps)
    else:
        projects = F.rc_items("/projects?limit=100") if F.RC_KEY else []
        named = [(p["id"], p.get("name")) for p in projects
                 if "nusuk" in str(p.get("name", "")).lower()]
        F.log("RC_PROJECTS_NAMED_NUSUK", named)
    if not APPLY:
        F.log("RESULT state done"); return
    play_apply(play, otps)
    subs2, otps2 = play.read()
    us2, _ = play.us_price(subs2, otps2, SUF)
    F.log("PLAY_REMOVE_ADS_AFTER", pid, "exists", pid in otps2, "us", F.fmt(us2))
    if info:
        apple_apply(asc, info)
        info2 = asc.read_app(PKG)
        e2 = (info2 or {}).get("iaps", {}).get(pid)
        F.log("ASC_REMOVE_ADS_AFTER", bool(e2),
              e2["obj"]["attributes"].get("state") if e2 else None,
              e2.get("prices") if e2 else None)
    rc_apply()
    F.log("RESULT apply done")
if __name__ == "__main__":
    main()
