#!/usr/bin/env python3
"""omar2-audit #94/#95 read-only live audit + learnarabic decision 14 state.
Play listings/tracks/products, Apple app/version/product localizations.
No writes anywhere. 429 hard stop via helper."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
A = "https://api.appstoreconnect.apple.com/v1"
ptok = R.play_token(); assert ptok, "no play token"

def money(p):
    return f"{int(p.get('units',0))+int(p.get('nanos',0))/1e9:.2f}{p.get('currencyCode','')}"

for pkg in ("com.roidnet.citation", "com.roidnet.coparenting"):
    assert pkg.startswith("com.roidnet.")
    print(f"\n=== PLAY {pkg} ===", flush=True)
    st, edit = http("POST", f"{PB}/{pkg}/edits", ptok, {})
    print("EDIT_OPEN", st, flush=True); assert st == 200, edit
    eid = edit["id"]
    st, det = http("GET", f"{PB}/{pkg}/edits/{eid}/details", ptok)
    print("DETAILS", st, det.get("defaultLanguage"), det.get("contactEmail"),
          det.get("contactWebsite"), det.get("contactPhone"), flush=True)
    st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
    print("LISTINGS", st, flush=True)
    for it in lst.get("listings") or []:
        print("LISTING", it["language"], "title=", repr(it.get("title")),
              "title_len=", len(it.get("title") or ""),
              "short=", repr(it.get("shortDescription")),
              "short_len=", len(it.get("shortDescription") or ""),
              "full_len=", len(it.get("fullDescription") or ""), flush=True)
        print("FULL_BEGIN", it["language"], flush=True)
        print(it.get("fullDescription") or "", flush=True)
        print("FULL_END", it["language"], flush=True)
    st, tr = http("GET", f"{PB}/{pkg}/edits/{eid}/tracks", ptok)
    for t in tr.get("tracks") or []:
        for rel in t.get("releases") or []:
            print("TRACK", t.get("track"), rel.get("name"), rel.get("status"),
                  rel.get("versionCodes"), flush=True)
    http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)
    st, subs = http("GET", f"{PB}/{pkg}/subscriptions?pageSize=50", ptok)
    print("SUBS", st, len(subs.get("subscriptions") or []), flush=True)
    for s in subs.get("subscriptions") or []:
        print("SUB", s.get("productId"),
              "listings=", [(x.get("languageCode"), x.get("title")) for x in s.get("listings") or []],
              "basePlans=", [(b.get("basePlanId"), b.get("state"),
                              [money(c["price"]) for c in b.get("regionalConfigs") or []
                               if c.get("regionCode") in ("US", "TR")])
                             for b in s.get("basePlans") or []], flush=True)
    st, otps = http("GET", f"{PB}/{pkg}/oneTimeProducts?pageSize=50", ptok)
    print("OTPS", st, len(otps.get("oneTimeProducts") or []), flush=True)
    for p in otps.get("oneTimeProducts") or []:
        print("OTP", p.get("productId"),
              "listings=", [(x.get("languageCode"), x.get("title")) for x in p.get("listings") or []],
              "options=", [(o.get("purchaseOptionId"), o.get("state"),
                            [money(c["price"]) for c in (o.get("regionalPricingAndAvailabilityConfigs") or [])
                             if c.get("regionCode") in ("US", "TR")])
                           for o in p.get("purchaseOptions") or []], flush=True)

atok = R.fresh_tok()
for bundle in ("com.roidnet.citation", "com.roidnet.coparenting", "com.roidnet.learnarabic"):
    print(f"\n=== APPLE {bundle} ===", flush=True)
    st, d = http("GET", f"{A}/apps?filter[bundleId]={bundle}&limit=5", atok)
    apps = d.get("data") or []
    print("APP", st, [(x["id"], (x.get("attributes") or {}).get("name"),
                       (x.get("attributes") or {}).get("bundleId")) for x in apps], flush=True)
    if not apps:
        continue
    aid = apps[0]["id"]
    st, vers = http("GET", f"{A}/apps/{aid}/appStoreVersions?limit=10", atok)
    for v in vers.get("data") or []:
        va = v.get("attributes") or {}
        print("VERSION", va.get("versionString"), va.get("appStoreState"),
              va.get("releaseType"), v["id"], flush=True)
        st, locs = http("GET", f"{A}/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=20", atok)
        for loc in locs.get("data") or []:
            la = loc.get("attributes") or {}
            desc = la.get("description") or ""
            print("VLOC", la.get("locale"), "desc_len=", len(desc),
                  "five=", desc.lower().count("five"), "eight=", desc.lower().count("eight"),
                  "analytics=", desc.lower().count("analytics"),
                  "subscription=", desc.lower().count("subscription") + desc.count("اشتراك"),
                  "pdf=", desc.lower().count("pdf"), "csv=", desc.lower().count("csv"), flush=True)
    st, infos = http("GET", f"{A}/apps/{aid}/appInfos?limit=10", atok)
    for info in infos.get("data") or []:
        ia = info.get("attributes") or {}
        print("APPINFO", ia.get("appStoreState"), info["id"], flush=True)
        st, locs = http("GET", f"{A}/appInfos/{info['id']}/appInfoLocalizations?limit=20", atok)
        for loc in locs.get("data") or []:
            la = loc.get("attributes") or {}
            print("ILOC", la.get("locale"), repr(la.get("name")), repr(la.get("subtitle")), flush=True)
    st, groups = http("GET", f"{A}/apps/{aid}/subscriptionGroups?limit=10", atok)
    for g in groups.get("data") or []:
        st, subs = http("GET", f"{A}/subscriptionGroups/{g['id']}/subscriptions?limit=50", atok)
        for sub in subs.get("data") or []:
            sa = sub.get("attributes") or {}
            st, locs = http("GET", f"{A}/subscriptions/{sub['id']}/subscriptionLocalizations?limit=20", atok)
            print("APPLE_SUB", sa.get("productId"), sa.get("state"), sa.get("subscriptionPeriod"),
                  "locs=", [((x.get("attributes") or {}).get("locale"),
                             (x.get("attributes") or {}).get("name")) for x in locs.get("data") or []],
                  flush=True)
    st, iaps = http("GET", f"{A}/apps/{aid}/inAppPurchasesV2?limit=50", atok)
    print("IAPS", st, len(iaps.get("data") or []), flush=True)
    for iap in iaps.get("data") or []:
        ia = iap.get("attributes") or {}
        st, locs = http("GET", f"{A}/inAppPurchasesV2/{iap['id']}/inAppPurchaseLocalizations?limit=20", atok)
        print("APPLE_IAP", ia.get("productId"), ia.get("state"),
              "locs=", [((x.get("attributes") or {}).get("locale"),
                         (x.get("attributes") or {}).get("name")) for x in locs.get("data") or []],
              flush=True)
print("\nAUDIT_OK", flush=True)
