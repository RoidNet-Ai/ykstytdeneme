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
assert MODE in ("inspect",), MODE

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
            for o in bp.get("offers") or []:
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
        s2, loc = http("GET", f"{ASC}/inAppPurchases/{p['id']}/inAppPurchaseLocalizations?limit=50", H)
        item["localizations"] = [{"locale": (l.get("attributes") or {}).get("locale"),
                                  "state": (l.get("attributes") or {}).get("state")} for l in (loc or {}).get("data") or []]
        s3, sched = http("GET", f"{ASC}/inAppPurchases/{p['id']}/iapPriceSchedule?include=manualPrices,automaticPrices,baseTerritory", H)
        item["price_schedule_status"] = s3
        prices = []
        for inc in (sched or {}).get("included") or []:
            ia = inc.get("attributes") or {}
            if inc.get("type") in ("inAppPurchasePrices", "inAppPurchasePrice"):
                prices.append({"type": inc.get("type"), "startDate": ia.get("startDate"), "endDate": ia.get("endDate")})
        item["price_entries"] = prices
        item["sched_included_types"] = sorted({i.get("type") for i in (sched or {}).get("included") or []})
        for label, url in [("v1", f"{ASC}/inAppPurchases/{p['id']}"),
                           ("v2", f"{ASC}/inAppPurchasesV2/{p['id']}"),
                           ("loc_v2", f"{ASC}/inAppPurchasesV2/{p['id']}/inAppPurchaseLocalizations?limit=50"),
                           ("sched_v2", f"{ASC}/inAppPurchasesV2/{p['id']}/iapPriceSchedule"),
                           ("avail", f"{ASC}/inAppPurchases/{p['id']}/inAppPurchaseAvailability"),
                           ("images", f"{ASC}/inAppPurchases/{p['id']}/images?limit=10"),
                           ("review_screenshot", f"{ASC}/inAppPurchases/{p['id']}/appStoreReviewScreenshot")]:
            sx, dx = http("GET", url, H)
            entry = {"status": sx}
            if isinstance(dx, dict):
                if dx.get("data") is not None:
                    dd = dx["data"]
                    entry["count"] = len(dd) if isinstance(dd, list) else 1
                    if isinstance(dd, dict):
                        entry["attrs"] = {k: v for k, v in (dd.get("attributes") or {}).items() if k in ("productId","state","name","inAppPurchaseType","availableInAllTerritories")}
                        entry["rel_keys"] = sorted((dd.get("relationships") or {}).keys())
                if dx.get("errors"):
                    entry["error"] = (dx["errors"][0].get("code"), dx["errors"][0].get("detail","")[:160])
            item[label] = entry
        s4, pp = http("GET", f"{ASC}/inAppPurchasePricePoints?filter[inAppPurchase]={p['id']}&filter[territory]=USA&limit=5", H)
        item["price_points_status"] = s4
        item["us_price_points"] = [(x.get("attributes") or {}).get("customerPrice") for x in (pp or {}).get("data") or []]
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

print("PLAY", json.dumps(play(), ensure_ascii=False))
print("APPLE", json.dumps(apple(), ensure_ascii=False))
print("RC", json.dumps(rc(), ensure_ascii=False))
