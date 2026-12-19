#!/usr/bin/env python3
"""invoice products deep probe (guarded to com.roidnet.invoice).
Read-only: Play + Apple + RevenueCat product matrix. No secrets printed."""
import base64, json, os, sys, time, urllib.error, urllib.parse, urllib.request

PKG = "com.roidnet.invoice"
APPLE_ID = "6839984804"
RC_PROJECT = "projdf9a1ae8"
ASC = "https://api.appstoreconnect.apple.com/v1"
ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
MODE = sys.argv[1] if len(sys.argv) > 1 else "inspect"
assert MODE in ("inspect", "apply", "cleanup", "welcome_intro"), MODE

def http(method, url, headers=None, body=None):
    h = dict(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode(); h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return r.status, json.loads(raw or b"{}")
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try: return e.code, json.loads(raw)
        except Exception: return e.code, {"raw": raw[:300]}
    except Exception as e:
        return 0, {"error": str(e)[:200]}

def asc_jwt():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    key = os.environ["ASC_KEY_P8"]
    pem = key if "BEGIN" in key else "-----BEGIN PRIVATE KEY-----\n" + key + "\n-----END PRIVATE KEY-----"
    priv = serialization.load_pem_private_key(pem.encode(), None)
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
    head = b64(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
    pay = b64(json.dumps({"iss": ASC_ISSUER, "iat": int(time.time()), "exp": int(time.time()) + 900,
                          "aud": "appstoreconnect-v1"}).encode())
    der = priv.sign(f"{head}.{pay}".encode(), ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(der)
    return f"{head}.{pay}." + b64(r.to_bytes(32, "big") + s.to_bytes(32, "big"))

def money(m):
    if not m: return None
    return float(m.get("units") or 0) + (m.get("nanos") or 0) / 1e9

def play():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    creds = service_account.Credentials.from_service_account_info(
        json.loads(os.environ["PLAY_SA_JSON"]),
        scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(GReq())
    H = {"Authorization": "Bearer " + creds.token}
    base = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
    out = {}
    s, subs = http("GET", base + "/subscriptions?pageSize=100", H)
    out["subs_status"] = s; out["subscriptions"] = []
    for sub in ((subs or {}).get("subscriptions") or []):
        item = {"id": sub.get("productId"),
                "listings": [l.get("languageCode") for l in sub.get("listings") or []],
                "base_plans": []}
        for bp in sub.get("basePlans") or []:
            us = None; regions = 0
            for rc in bp.get("regionalConfigs") or []:
                regions += 1
                if rc.get("regionCode") == "US": us = money(rc.get("price"))
            offers = []
            so, olist = http("GET", f"{base}/subscriptions/{sub.get('productId')}/basePlans/{bp.get('basePlanId')}/offers?pageSize=50", H)
            for o in (olist or {}).get("subscriptionOffers") or bp.get("offers") or []:
                phases = []
                for ph in o.get("phases") or []:
                    pus = None
                    for rc in ph.get("regionalConfigs") or []:
                        if rc.get("regionCode") == "US":
                            pus = money((rc.get("price") or {})) if rc.get("price") else ("free" if rc.get("free") is not None else None)
                    phases.append({"duration": ph.get("duration"), "recurrence": ph.get("recurrenceCount"), "us": pus})
                offers.append({"id": o.get("offerId"), "state": o.get("state"), "phases": phases})
            item["base_plans"].append({"id": bp.get("basePlanId"), "state": bp.get("state"),
                "type": list((bp.get("autoRenewingBasePlanType") or bp.get("prepaidBasePlanType") or {}).keys()) if isinstance(bp.get("autoRenewingBasePlanType") or bp.get("prepaidBasePlanType"), dict) else None,
                "period": (bp.get("autoRenewingBasePlanType") or {}).get("billingPeriodDuration") if isinstance(bp.get("autoRenewingBasePlanType"), dict) else None,
                "us": us, "regions": regions, "offers": offers})
        out["subscriptions"].append(item)
    s, otp = http("GET", base + "/oneTimeProducts?pageSize=100", H)
    out["otp_status"] = s; out["one_time"] = []
    for p in ((otp or {}).get("oneTimeProducts") or []):
        item = {"id": p.get("productId"),
                "listings": [l.get("languageCode") for l in p.get("listings") or []],
                "options": []}
        for po in p.get("purchaseOptions") or []:
            us = None; regions = 0
            for rc in po.get("regionalConfigs") or []:
                regions += 1
                if rc.get("regionCode") == "US": us = money(rc.get("price"))
            # newer shape fallback
            for rc in po.get("regionalPricingAndAvailabilityConfigs") or []:
                regions += 1
                if rc.get("regionCode") == "US": us = money(rc.get("price"))
            item["options"].append({"id": po.get("purchaseOptionId"), "state": po.get("state"),
                                    "us": us, "regions": regions,
                                    "keys": sorted(po.keys())})
        out["one_time"].append(item)
    # legacy inappproducts via edit-less list endpoint
    s, iap = http("GET", base + "/inappproducts", H)
    out["legacy_iap_status"] = s
    out["legacy_iap"] = [{"sku": x.get("sku"), "status": x.get("status"),
                          "defaultPrice": x.get("defaultPrice")} for x in ((iap or {}).get("inappproduct") or [])]
    return out

def apple():
    H = {"Authorization": "Bearer " + asc_jwt()}
    out = {}
    s, app = http("GET", f"{ASC}/apps/{APPLE_ID}", H)
    a = ((app or {}).get("data") or {}).get("attributes") or {}
    out["app"] = {"status": s, "name": a.get("name"), "bundleId": a.get("bundleId"), "sku": a.get("sku")}
    s, vers = http("GET", f"{ASC}/apps/{APPLE_ID}/appStoreVersions?limit=10&include=build", H)
    builds = {b["id"]: (b.get("attributes") or {}) for b in (vers or {}).get("included") or []}
    out["versions"] = []
    for v in (vers or {}).get("data") or []:
        va = v.get("attributes") or {}
        bid = (((v.get("relationships") or {}).get("build") or {}).get("data") or {}).get("id")
        out["versions"].append({"version": va.get("versionString"), "state": va.get("appStoreState") or va.get("appVersionState"),
                                "releaseType": va.get("releaseType"),
                                "build": (builds.get(bid) or {}).get("version")})
    s, iaps = http("GET", f"{ASC}/apps/{APPLE_ID}/inAppPurchasesV2?limit=50", H)
    out["iap"] = []
    for p in (iaps or {}).get("data") or []:
        pa = p.get("attributes") or {}
        item = {"id": pa.get("productId"), "asc_id": p["id"], "state": pa.get("state"),
                "type": pa.get("inAppPurchaseType"), "name": pa.get("name"), "familySharable": pa.get("familySharable")}
        ASC2 = "https://api.appstoreconnect.apple.com/v2"
        s2, loc = http("GET", f"{ASC2}/inAppPurchases/{p['id']}/inAppPurchaseLocalizations?limit=50", H)
        item["loc_status"] = s2
        item["localizations"] = [{"locale": (l.get("attributes") or {}).get("locale"),
                                  "state": (l.get("attributes") or {}).get("state"),
                                  "name": (l.get("attributes") or {}).get("name")} for l in (loc or {}).get("data") or []]
        s3, sched = http("GET", f"{ASC2}/inAppPurchases/{p['id']}/iapPriceSchedule", H)
        item["price_schedule_status"] = s3
        item["us_price"] = None
        if s3 == 200 and (sched or {}).get("data"):
            sid = sched["data"]["id"]
            s3b, mp = http("GET", f"{ASC}/inAppPurchasePriceSchedules/{sid}/manualPrices?include=inAppPurchasePricePoint,territory&limit=200", H)
            item["manual_prices_status"] = s3b
            pts = {i["id"]: (i.get("attributes") or {}) for i in (mp or {}).get("included") or [] if i.get("type") == "inAppPurchasePricePoints"}
            terr = {i["id"]: (i.get("attributes") or {}) for i in (mp or {}).get("included") or [] if i.get("type") == "territories"}
            item["manual_price_count"] = len((mp or {}).get("data") or [])
            for x in (mp or {}).get("data") or []:
                rel = x.get("relationships") or {}
                ppid = (((rel.get("inAppPurchasePricePoint") or {}).get("data") or {}).get("id"))
                tid = (((rel.get("territory") or {}).get("data") or {}).get("id"))
                if tid == "USA" or (terr.get(tid) or {}).get("currency") == "USD":
                    item["us_price"] = (pts.get(ppid) or {}).get("customerPrice")
        s5, av = http("GET", f"{ASC2}/inAppPurchases/{p['id']}/inAppPurchaseAvailability", H)
        item["availability_status"] = s5
        item["available_all"] = (((av or {}).get("data") or {}).get("attributes") or {}).get("availableInAllTerritories")
        s6, shot = http("GET", f"{ASC2}/inAppPurchases/{p['id']}/appStoreReviewScreenshot", H)
        item["review_screenshot_status"] = s6
        item["review_screenshot"] = bool((shot or {}).get("data"))
        s7, vers = http("GET", f"{ASC2}/inAppPurchases/{p['id']}/versions?limit=10", H)
        item["versions"] = [{"state": (v.get("attributes") or {}).get("state")} for v in (vers or {}).get("data") or []]
        out["iap"].append(item)
    s, grp = http("GET", f"{ASC}/apps/{APPLE_ID}/subscriptionGroups?limit=50", H)
    out["groups"] = []
    for g in (grp or {}).get("data") or []:
        ga = g.get("attributes") or {}
        gitem = {"asc_id": g["id"], "name": ga.get("referenceName"), "subscriptions": []}
        s2, subs = http("GET", f"{ASC}/subscriptionGroups/{g['id']}/subscriptions?limit=50", H)
        for sub in (subs or {}).get("data") or []:
            sa = sub.get("attributes") or {}
            item = {"id": sa.get("productId"), "asc_id": sub["id"], "state": sa.get("state"),
                    "period": sa.get("subscriptionPeriod"), "name": sa.get("name"),
                    "familySharable": sa.get("familySharable"), "groupLevel": sa.get("groupLevel")}
            s3, pr = http("GET", f"{ASC}/subscriptions/{sub['id']}/prices?filter[territory]=USA&limit=10&include=subscriptionPricePoint", H)
            pts = {i["id"]: (i.get("attributes") or {}) for i in (pr or {}).get("included") or []}
            item["us_prices"] = []
            for x in (pr or {}).get("data") or []:
                xa = x.get("attributes") or {}
                ppid = (((x.get("relationships") or {}).get("subscriptionPricePoint") or {}).get("data") or {}).get("id")
                item["us_prices"].append({"customerPrice": (pts.get(ppid) or {}).get("customerPrice"),
                                          "startDate": xa.get("startDate"), "preserved": xa.get("preserved")})
            s4, loc = http("GET", f"{ASC}/subscriptions/{sub['id']}/subscriptionLocalizations?limit=50", H)
            item["localizations"] = [{"locale": (l.get("attributes") or {}).get("locale"),
                                      "state": (l.get("attributes") or {}).get("state")} for l in (loc or {}).get("data") or []]
            s5, intro = http("GET", f"{ASC}/subscriptions/{sub['id']}/introductoryOffers?limit=50", H)
            item["intro_offers_status"] = s5
            item["intro_offers"] = [{"duration": (x.get("attributes") or {}).get("duration"),
                                     "offerMode": (x.get("attributes") or {}).get("offerMode"),
                                     "numberOfPeriods": (x.get("attributes") or {}).get("numberOfPeriods")} for x in (intro or {}).get("data") or []]
            gitem["subscriptions"].append(item)
        out["groups"].append(gitem)
    return out

def rc():
    H = {"Authorization": "Bearer " + os.environ["REVENUECAT_DEV_KEY"]}
    B = "https://api.revenuecat.com/v2"
    out = {}
    s, proj = http("GET", f"{B}/projects/{RC_PROJECT}", H)
    out["project"] = {"status": s, "id": (proj or {}).get("id"), "name": (proj or {}).get("name")}
    s, apps = http("GET", f"{B}/projects/{RC_PROJECT}/apps?limit=50", H)
    out["apps"] = []
    for a in (apps or {}).get("items") or []:
        item = {"id": a.get("id"), "name": a.get("name"), "type": a.get("type")}
        if a.get("play_store"):
            ps = a["play_store"]
            item["package_name"] = ps.get("package_name")
            item["play_creds_configured"] = bool(ps.get("play_service_account_credentials_configured") or ps.get("service_account_credentials_configured"))
            item["play_keys"] = sorted(ps.keys())
        if a.get("app_store"):
            aps = a["app_store"]
            item["bundle_id"] = aps.get("bundle_id")
            item["asc_key_configured"] = bool(aps.get("app_store_connect_api_key_configured"))
            item["sub_key_configured"] = bool(aps.get("subscription_private_key_configured") or aps.get("app_store_connect_subscription_key_configured"))
            item["vendor_configured"] = bool(aps.get("app_store_connect_vendor_number_configured") or aps.get("app_store_connect_vendor_number"))
            item["appstore_keys"] = sorted(aps.keys())
            item["asc_key_configured"] = aps.get("app_store_connect_api_key_configured")
            item["sub_key_configured"] = aps.get("subscription_key_configured")
            item["vendor_number_set"] = bool(aps.get("app_store_connect_vendor_number"))
        out["apps"].append(item)
    s, prods = http("GET", f"{B}/projects/{RC_PROJECT}/products?limit=100", H)
    out["products_status"] = s
    out["products"] = [{"id": p.get("id"), "store_identifier": p.get("store_identifier"),
                        "app_id": p.get("app_id"), "type": p.get("type"),
                        "display_name": p.get("display_name")} for p in (prods or {}).get("items") or []]
    s, ents = http("GET", f"{B}/projects/{RC_PROJECT}/entitlements?limit=50", H)
    out["entitlements"] = []
    for e in (ents or {}).get("items") or []:
        s2, ep = http("GET", f"{B}/projects/{RC_PROJECT}/entitlements/{e['id']}/products?limit=100", H)
        out["entitlements"].append({"id": e.get("id"), "lookup_key": e.get("lookup_key"),
            "display_name": e.get("display_name"),
            "product_ids": [p.get("id") for p in (ep or {}).get("items") or []],
            "store_identifiers": [p.get("store_identifier") for p in (ep or {}).get("items") or []]})
    s, offs = http("GET", f"{B}/projects/{RC_PROJECT}/offerings?limit=50", H)
    out["offerings"] = []
    for o in (offs or {}).get("items") or []:
        s2, pkgs = http("GET", f"{B}/projects/{RC_PROJECT}/offerings/{o['id']}/packages?limit=50", H)
        plist = []
        for pk in (pkgs or {}).get("items") or []:
            s3, pp = http("GET", f"{B}/projects/{RC_PROJECT}/packages/{pk['id']}/products?limit=50", H)
            items = (pp or {}).get("items") or []
            plist.append({"id": pk.get("id"), "lookup_key": pk.get("lookup_key"),
                          "raw_keys": sorted(items[0].keys()) if items else [],
                          "product_ids": [(p.get("product") or p).get("id") for p in items],
                          "store_identifiers": [(p.get("product") or p).get("store_identifier") for p in items],
                          "eligibility": [p.get("eligibility_criteria") for p in items]})
        out["offerings"].append({"id": o.get("id"), "lookup_key": o.get("lookup_key"),
                                 "is_current": o.get("is_current"), "packages": plist})
    s, cust = http("GET", f"{B}/projects/{RC_PROJECT}/customers?limit=1", H)
    out["customers_probe"] = {"status": s, "has_items": bool((cust or {}).get("items")) if isinstance(cust, dict) else None}
    return out


def apply_fixes():
    out = {}
    # 1) RevenueCat iOS credentials (ASC API key + vendor number missing)
    H = {"Authorization": "Bearer " + os.environ["REVENUECAT_DEV_KEY"]}
    B = "https://api.revenuecat.com/v2"
    s, apps = http("GET", f"{B}/projects/{RC_PROJECT}/apps?limit=50", H)
    ios = [a for a in (apps or {}).get("items") or [] if a.get("type") == "app_store"]
    assert len(ios) == 1 and (ios[0].get("app_store") or {}).get("bundle_id") == PKG, "RC iOS app guard"
    app = ios[0]; aps = app.get("app_store") or {}
    before = {"asc_key": aps.get("app_store_connect_api_key_configured"),
              "sub_key": aps.get("subscription_key_configured"),
              "vendor_set": bool(aps.get("app_store_connect_vendor_number"))}
    out["rc_ios_before"] = before
    if not before["asc_key"] or not before["vendor_set"]:
        def pem(v):
            v = (v or "").strip()
            return v if "BEGIN" in v else "-----BEGIN PRIVATE KEY-----\n" + v + "\n-----END PRIVATE KEY-----"
        body = {"app_store": {
            "app_store_connect_api_key": pem(os.environ["ASC_KEY_P8"]),
            "app_store_connect_api_key_id": ASC_KEY_ID,
            "app_store_connect_api_key_issuer": ASC_ISSUER,
            "app_store_connect_vendor_number": "91129713"}}
        if os.environ.get("ASC_SUBSCRIPTION_KEY_P8"):
            body["app_store"].update({
                "subscription_private_key": pem(os.environ["ASC_SUBSCRIPTION_KEY_P8"]),
                "subscription_key_id": os.environ.get("ASC_SUBSCRIPTION_KEY_ID", ""),
                "subscription_key_issuer": os.environ.get("ASC_SUBSCRIPTION_ISSUER_ID", "")})
        s2, resp = http("POST", f"{B}/projects/{RC_PROJECT}/apps/{app['id']}", H, body)
        out["rc_ios_update_status"] = s2
        if s2 >= 400:
            out["rc_ios_update_error"] = json.dumps(resp)[:400]
    s, apps = http("GET", f"{B}/projects/{RC_PROJECT}/apps?limit=50", H)
    ios = [a for a in (apps or {}).get("items") or [] if a.get("type") == "app_store"][0]
    aps = ios.get("app_store") or {}
    out["rc_ios_after"] = {"asc_key": aps.get("app_store_connect_api_key_configured"),
                           "sub_key": aps.get("subscription_key_configured"),
                           "vendor_set": bool(aps.get("app_store_connect_vendor_number"))}
    # 2) Play free-trial offer on premium_yearly (Apple has 7-day free trial, Play had none)
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    creds = service_account.Credentials.from_service_account_info(
        json.loads(os.environ["PLAY_SA_JSON"]),
        scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(GReq())
    PH = {"Authorization": "Bearer " + creds.token}
    base = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
    pid = PKG + ".premium_yearly"
    s, sub = http("GET", f"{base}/subscriptions/{pid}", PH)
    assert s == 200 and sub.get("productId") == pid, f"Play guard {s}"
    bp = [b for b in sub.get("basePlans") or [] if b.get("basePlanId") == "yearly"][0]
    assert bp.get("state") == "ACTIVE"
    existing = bp.get("offers") or []
    out["play_trial_before"] = [{"id": o.get("offerId"), "state": o.get("state")} for o in existing]
    def has_free(o):
        for ph in o.get("phases") or []:
            for rc in ph.get("regionalConfigs") or []:
                if rc.get("free") is not None: return True
            if (ph.get("otherRegionsConfig") or {}).get("free") is not None: return True
        return False
    if not any(has_free(o) and o.get("state") == "ACTIVE" for o in existing):
        regions = [rc.get("regionCode") for rc in bp.get("regionalConfigs") or [] if rc.get("regionCode") and rc.get("newSubscriberAvailability")]
        excluded = []
        for attempt in range(12):
            offer = {"offerId": "free-trial", "basePlanId": "yearly", "productId": pid,
                     "state": "DRAFT",
                     "targeting": {"acquisitionRule": {"scope": {"thisSubscription": {}}}},
                     "regionalConfigs": [{"regionCode": r, "newSubscriberAvailability": True} for r in regions],
                     "phases": [{"duration": "P1W", "recurrenceCount": 1,
                                 "regionalConfigs": [{"regionCode": r, "free": {}} for r in regions]}]}
            s2, resp = http("POST", f"{base}/subscriptions/{pid}/basePlans/yearly/offers?offerId=free-trial&regionsVersion.version=2025%2F03", PH, offer)
            out["play_trial_create_status"] = s2
            if s2 < 400:
                break
            msg = json.dumps(resp)
            out["play_trial_create_error"] = msg[:600]
            import re as _re
            m = _re.search(r"Region code ([A-Z]{2}) is not billable", msg)
            if not m or m.group(1) not in regions:
                break
            excluded.append(m.group(1)); regions.remove(m.group(1))
        out["play_trial_excluded_regions"] = excluded
        out["play_trial_region_count"] = len(regions)
        if out.get("play_trial_create_status", 400) < 400:
            s3, resp3 = http("POST", f"{base}/subscriptions/{pid}/basePlans/yearly/offers/free-trial:activate", PH, {})
            out["play_trial_activate_status"] = s3
            if s3 >= 400:
                out["play_trial_activate_error"] = json.dumps(resp3)[:600]
    s, sub = http("GET", f"{base}/subscriptions/{pid}", PH)
    bp = [b for b in sub.get("basePlans") or [] if b.get("basePlanId") == "yearly"][0]
    out["play_trial_after"] = [{"id": o.get("offerId"), "state": o.get("state"),
        "phases": [{"duration": ph.get("duration"), "recurrence": ph.get("recurrenceCount"),
                    "free_regions": sum(1 for rc in ph.get("regionalConfigs") or [] if rc.get("free") is not None)}
                   for ph in o.get("phases") or []]} for o in bp.get("offers") or []]
    return out


def cleanup_duplicate():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    creds = service_account.Credentials.from_service_account_info(
        json.loads(os.environ["PLAY_SA_JSON"]),
        scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(GReq())
    PH = {"Authorization": "Bearer " + creds.token}
    base = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
    pid = PKG + ".premium_yearly"
    s, olist = http("GET", f"{base}/subscriptions/{pid}/basePlans/yearly/offers?pageSize=50", PH)
    offers = (olist or {}).get("subscriptionOffers") or []
    out = {"before": [{"id": o.get("offerId"), "state": o.get("state")} for o in offers]}
    orig = [o for o in offers if o.get("offerId") == "trial-7d" and o.get("state") == "ACTIVE"]
    dup = [o for o in offers if o.get("offerId") == "free-trial" and o.get("state") == "ACTIVE"]
    assert orig, "original trial-7d must be ACTIVE before deactivating duplicate"
    if dup:
        s2, resp = http("POST", f"{base}/subscriptions/{pid}/basePlans/yearly/offers/free-trial:deactivate", PH, {})
        out["deactivate_status"] = s2
        if s2 >= 400: out["deactivate_error"] = json.dumps(resp)[:400]
    s, olist = http("GET", f"{base}/subscriptions/{pid}/basePlans/yearly/offers?pageSize=50", PH)
    out["after"] = [{"id": o.get("offerId"), "state": o.get("state"),
                     "phases": [{"duration": ph.get("duration"), "recurrence": ph.get("recurrenceCount")} for ph in o.get("phases") or []]}
                    for o in (olist or {}).get("subscriptionOffers") or []]
    # welcome offer phase detail (discount proof)
    pidw = PKG + ".pro_yearly_welcome"
    s, olist = http("GET", f"{base}/subscriptions/{pidw}/basePlans/yearly/offers?pageSize=50", PH)
    out["welcome_offers"] = []
    for o in (olist or {}).get("subscriptionOffers") or []:
        phases = []
        for ph in o.get("phases") or []:
            us = None
            for rc in ph.get("regionalConfigs") or []:
                if rc.get("regionCode") == "US":
                    us = {k: rc.get(k) for k in ("price", "free", "relativeDiscount", "absoluteDiscount") if rc.get(k) is not None}
            phases.append({"duration": ph.get("duration"), "recurrence": ph.get("recurrenceCount"), "us": us})
        out["welcome_offers"].append({"id": o.get("offerId"), "state": o.get("state"), "phases": phases})
    return out


def welcome_intro():
    H = {"Authorization": "Bearer " + asc_jwt(), "Content-Type": "application/json"}
    s, grp = http("GET", f"{ASC}/apps/{APPLE_ID}/subscriptionGroups?limit=50", H)
    subs = {}
    for g in (grp or {}).get("data") or []:
        s2, sl = http("GET", f"{ASC}/subscriptionGroups/{g['id']}/subscriptions?limit=50", H)
        for sub in (sl or {}).get("data") or []:
            subs[(sub.get("attributes") or {}).get("productId")] = sub["id"]
    wid = subs[PKG + ".pro_yearly_welcome"]; yid = subs[PKG + ".premium_yearly"]
    out = {"welcome_asc_id": wid}
    s, intro = http("GET", f"{ASC}/subscriptions/{wid}/introductoryOffers?limit=200&include=territory", H)
    out["welcome_intro_before"] = len((intro or {}).get("data") or [])
    existing_terrs = set()
    for x in (intro or {}).get("data") or []:
        tid = ((((x.get("relationships") or {}).get("territory") or {}).get("data") or {}).get("id"))
        if tid: existing_terrs.add(tid)
    out["existing_territories"] = sorted(existing_terrs)
    s, yintro = http("GET", f"{ASC}/subscriptions/{yid}/introductoryOffers?limit=200&include=territory", H)
    terrs = []
    for x in (yintro or {}).get("data") or []:
        tid = ((((x.get("relationships") or {}).get("territory") or {}).get("data") or {}).get("id"))
        if tid and tid not in terrs: terrs.append(tid)
    out["territories_from_yearly_trial"] = terrs
    s, pr = http("GET", f"{ASC}/subscriptions/{wid}/prices?limit=200&include=subscriptionPricePoint,territory", H)
    pts = {i["id"]: (i.get("attributes") or {}) for i in (pr or {}).get("included") or [] if i.get("type") == "subscriptionPricePoints"}
    prices = {}
    for x in (pr or {}).get("data") or []:
        rel = x.get("relationships") or {}
        ppid = (((rel.get("subscriptionPricePoint") or {}).get("data") or {}).get("id"))
        tid = (((rel.get("territory") or {}).get("data") or {}).get("id"))
        if tid and ppid in pts:
            prices[tid] = float(pts[ppid].get("customerPrice") or 0)
    out["welcome_price_territories"] = sorted(prices.keys())
    out["welcome_us_price"] = prices.get("USA")
    created = []
    for tid in [t for t in terrs if t not in existing_terrs]:
        target = prices.get(tid)
        if not target:
            created.append({"territory": tid, "skip": "no welcome price"}); continue
        half = target / 2
        s2, pp = http("GET", f"{ASC}/subscriptions/{wid}/pricePoints?filter[territory]={tid}&limit=200", H)
        cand = []
        for x in (pp or {}).get("data") or []:
            cp = float((x.get("attributes") or {}).get("customerPrice") or 0)
            cand.append((abs(cp - half), cp, x["id"]))
        if not cand:
            created.append({"territory": tid, "skip": f"no price points {s2}"}); continue
        cand.sort(); _, cp, ppid = cand[0]
        body = {"data": {"type": "subscriptionIntroductoryOffers",
                "attributes": {"duration": "ONE_YEAR", "offerMode": "PAY_UP_FRONT", "numberOfPeriods": 1},
                "relationships": {
                    "subscription": {"data": {"type": "subscriptions", "id": wid}},
                    "territory": {"data": {"type": "territories", "id": tid}},
                    "subscriptionPricePoint": {"data": {"type": "subscriptionPricePoints", "id": ppid}}}}}
        s3, resp = http("POST", f"{ASC}/subscriptionIntroductoryOffers", H, body)
        entry = {"territory": tid, "price": cp, "status": s3}
        if s3 >= 400:
            entry["error"] = json.dumps(resp)[:300]
            created.append(entry)
            fails = [c for c in created if c.get("status", 0) >= 400]
            if len(fails) >= 3:
                break
        else:
            created.append(entry)
    out["created"] = created
    s, intro = http("GET", f"{ASC}/subscriptions/{wid}/introductoryOffers?limit=200", H)
    out["welcome_intro_after"] = len((intro or {}).get("data") or [])
    return out

if MODE == "welcome_intro":
    print("WELCOME_INTRO", json.dumps(welcome_intro(), ensure_ascii=False))
if MODE == "cleanup":
    print("CLEANUP", json.dumps(cleanup_duplicate(), ensure_ascii=False))
if MODE == "apply":
    print("APPLY", json.dumps(apply_fixes(), ensure_ascii=False))
print("PLAY", json.dumps(play(), ensure_ascii=False))
print("APPLE", json.dumps(apple(), ensure_ascii=False))
print("RC", json.dumps(rc(), ensure_ascii=False))
