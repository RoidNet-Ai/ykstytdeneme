#!/usr/bin/env python3
"""omar2-audit #79 follow-up live verify (read-only).
Play one-time products for com.roidnet.agecalculator.hijri, Apple IAPs,
RevenueCat projfff83319 products/offerings/packages/entitlements.
No writes anywhere."""
import json, os, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
PKG = "com.roidnet.agecalculator.hijri"

ptok = R.play_token(); assert ptok, "no play token"
st, d = http("GET", f"{PB}/{PKG}/oneTimeProducts?pageSize=100", ptok)
print("PLAY_OTP_HTTP", st, flush=True)
for p in (d.get("oneTimeProducts") or []):
    print("PLAY_OTP", p.get("productId"), json.dumps(
        {k: v for k, v in p.items() if k not in ("listings", "purchaseOptions")},
        ensure_ascii=False)[:600], flush=True)
    print(" PLAY_LISTINGS", [(l.get("languageCode"), l.get("title")) for l in p.get("listings") or []], flush=True)
    for po in p.get("purchaseOptions") or []:
        slim = {k: v for k, v in po.items() if k != "regionalPricingAndAvailabilityConfigs"}
        regs = po.get("regionalPricingAndAvailabilityConfigs") or []
        us = [c for c in regs if c.get("regionCode") == "US"]
        print(" PLAY_PO", json.dumps(slim, ensure_ascii=False)[:800],
              "n_regions", len(regs), "US", json.dumps(us, ensure_ascii=False)[:300], flush=True)
st, d = http("GET", f"{PB}/{PKG}/subscriptions?pageSize=100", ptok)
print("PLAY_SUBS_HTTP", st, "n", len(d.get("subscriptions") or []), flush=True)

# Apple
try:
    q = urllib.parse.quote(PKG)
    st, d = http("GET", f"{R.ASC}/v1/apps?filter[bundleId]={q}&limit=5", R.fresh_tok())
    apps = d.get("data") or []
    print("ASC_APPS_HTTP", st, [(a["id"], (a.get("attributes") or {}).get("name"),
          (a.get("attributes") or {}).get("bundleId")) for a in apps], flush=True)
    for a in apps:
        st, d = http("GET", f"{R.ASC}/v1/apps/{a['id']}/inAppPurchasesV2?limit=50", R.fresh_tok())
        print("ASC_IAP_HTTP", st, flush=True)
        for x in d.get("data") or []:
            at = x.get("attributes") or {}
            print(" ASC_IAP", x["id"], at.get("productId"), at.get("state"),
                  at.get("inAppPurchaseType"), at.get("name"), flush=True)
except Exception as e:
    print("ASC_ERROR", type(e).__name__, str(e)[:300], flush=True)

# RevenueCat
RC = "https://api.revenuecat.com/v2"
key = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
print("RC_KEY_PRESENT", bool(key), flush=True)
def rc_all(path):
    rows, url = [], path
    while url:
        st, d = http("GET", RC + url, key)
        if st >= 400:
            print("RC_HTTP_FAIL", st, url, json.dumps(d)[:400], flush=True)
            return rows, st
        rows += d.get("items", [])
        nxt = d.get("next_page")
        url = nxt.replace(RC, "") if nxt else None
    return rows, 200

PROJ = "projfff83319"
apps, _ = rc_all(f"/projects/{PROJ}/apps?limit=100")
for a in apps:
    print("RC_APP", json.dumps(a, ensure_ascii=False)[:600], flush=True)
prods, _ = rc_all(f"/projects/{PROJ}/products?limit=100")
for p in prods:
    print("RC_PRODUCT", json.dumps(p, ensure_ascii=False)[:900], flush=True)
ents, _ = rc_all(f"/projects/{PROJ}/entitlements?limit=100")
for e in ents:
    print("RC_ENT", json.dumps(e, ensure_ascii=False)[:600], flush=True)
    ep, _ = rc_all(f"/projects/{PROJ}/entitlements/{e['id']}/products?limit=100")
    print(" RC_ENT_PRODUCTS", e.get("lookup_key"), [x.get("id") for x in ep], flush=True)
offs, _ = rc_all(f"/projects/{PROJ}/offerings?limit=100")
for o in offs:
    print("RC_OFFERING", json.dumps(o, ensure_ascii=False)[:500], flush=True)
    pkgs, _ = rc_all(f"/projects/{PROJ}/offerings/{o['id']}/packages?limit=100")
    for pk in pkgs:
        print(" RC_PACKAGE", json.dumps(pk, ensure_ascii=False)[:900], flush=True)
print("AUDIT79_OK", flush=True)
