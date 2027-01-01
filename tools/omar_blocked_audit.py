#!/usr/bin/env python3
"""omar2-audit blocked items read-only recheck 2027-01-01.
Issues 14 learnarabic, 93 currency, 94 citation, 95 coparenting,
96 giftplanner, 97 kneerehab, 98 freelancecontracts.
Apple version/product states + Play track states. No writes."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
A = "https://api.appstoreconnect.apple.com/v1"
BUNDLES = ("com.roidnet.learnarabic", "com.roidnet.currency.syria.usd",
           "com.roidnet.citation", "com.roidnet.coparenting",
           "com.roidnet.giftplanner", "com.roidnet.kneerehab",
           "com.roidnet.freelancecontracts", "com.roidnet.realestateprep",
           "com.roidnet.securityplusprep")

ptok = R.play_token(); assert ptok, "no play token"
for pkg in BUNDLES:
    assert pkg.startswith("com.roidnet.")
    st, edit = http("POST", f"{PB}/{pkg}/edits", ptok, {})
    print(f"PLAY {pkg} edit_open={st}", flush=True)
    if st == 200:
        eid = edit["id"]
        st, tr = http("GET", f"{PB}/{pkg}/edits/{eid}/tracks", ptok)
        for t in tr.get("tracks") or []:
            for rel in t.get("releases") or []:
                print(f"  TRACK {t.get('track')} {rel.get('name')} {rel.get('status')} codes={rel.get('versionCodes')}", flush=True)
        http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)

atok = R.fresh_tok()
for bundle in BUNDLES:
    st, d = http("GET", f"{A}/apps?filter[bundleId]={bundle}&limit=5", atok)
    apps = d.get("data") or []
    print(f"APPLE {bundle} status={st} apps={[(x['id'], (x.get('attributes') or {}).get('name')) for x in apps]}", flush=True)
    if not apps:
        continue
    aid = apps[0]["id"]
    st, vers = http("GET", f"{A}/apps/{aid}/appStoreVersions?limit=10", atok)
    for v in vers.get("data") or []:
        va = v.get("attributes") or {}
        print(f"  VERSION {va.get('versionString')} {va.get('appStoreState')} release={va.get('releaseType')}", flush=True)
    st, groups = http("GET", f"{A}/apps/{aid}/subscriptionGroups?limit=10", atok)
    for g in groups.get("data") or []:
        st, subs = http("GET", f"{A}/subscriptionGroups/{g['id']}/subscriptions?limit=50", atok)
        for sub in subs.get("data") or []:
            sa = sub.get("attributes") or {}
            st, locs = http("GET", f"{A}/subscriptions/{sub['id']}/subscriptionLocalizations?limit=20", atok)
            print(f"  SUB {sa.get('productId')} {sa.get('state')} locs={[(x.get('attributes') or {}).get('locale') for x in locs.get('data') or []]}", flush=True)
    st, iaps = http("GET", f"{A}/apps/{aid}/inAppPurchasesV2?limit=50", atok)
    for iap in iaps.get("data") or []:
        ia = iap.get("attributes") or {}
        st, locs = http("GET", f"https://api.appstoreconnect.apple.com/v2/inAppPurchases/{iap['id']}/inAppPurchaseLocalizations?limit=20", atok)
        st2, vers2 = http("GET", f"https://api.appstoreconnect.apple.com/v2/inAppPurchases/{iap['id']}/versions?limit=10", atok)
        print(f"  IAP {ia.get('productId')} {ia.get('state')} locs={[(x.get('attributes') or {}).get('locale') for x in locs.get('data') or []]} versions={[(x.get('attributes') or {}).get('state') for x in vers2.get('data') or []]}", flush=True)
print("BLOCKED_AUDIT_OK", flush=True)
