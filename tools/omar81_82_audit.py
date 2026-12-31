#!/usr/bin/env python3
"""omar2-audit #81/#82 live verify (read-only, exact packages)."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok = R.play_token(); assert ptok

for pkg in ("com.roidnet.percentagediscount.calculator", "com.roidnet.mental.math.battle"):
    print("PKG", pkg, flush=True)
    st, subs = http("GET", f"{PB}/{pkg}/subscriptions?pageSize=50", ptok)
    print(" SUBS", st, json.dumps(subs, ensure_ascii=False)[:800], flush=True)
    st, otp = http("GET", f"{PB}/{pkg}/oneTimeProducts?pageSize=50", ptok)
    print(" OTP", st, json.dumps(otp, ensure_ascii=False)[:1200], flush=True)
    for attempt in range(6):
        st, edit = http("POST", f"{PB}/{pkg}/edits", ptok, {})
        if st == 200:
            break
        time.sleep(10)
    assert st == 200, (pkg, edit)
    eid = edit["id"]
    st, det = http("GET", f"{PB}/{pkg}/edits/{eid}/details", ptok)
    print(" DETAILS", st, det.get("contactEmail"), det.get("contactWebsite"), det.get("defaultLanguage"), flush=True)
    st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
    for it in lst.get("listings") or []:
        full = it.get("fullDescription") or ""
        print(" LISTING", it["language"], "title=", it.get("title"), "len=", len(full),
              "ads=", full.lower().count("ads"), "advert=", full.lower().count("advert"),
              "remove=", full.lower().count("remove"), "pro=", full.count("Pro"),
              "riyadiyat=", full.count("رياضيات"), "jadwal=", full.count("جدول الضرب"), flush=True)
        if pkg.endswith("mental.math.battle") and it["language"].startswith("ar"):
            print("AR_FULL_BEGIN\n" + full + "\nAR_FULL_END", flush=True)
            print("AR_SHORT", it.get("shortDescription"), flush=True)
    st, tracks = http("GET", f"{PB}/{pkg}/edits/{eid}/tracks", ptok)
    print(" TRACKS", st, json.dumps(tracks, ensure_ascii=False)[:1000], flush=True)
    http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)

# Apple side: does mental.math.battle exist there, any IAP?
try:
    atok = R.asc_token()
    apps = R.asc_all(atok, "/v1/apps?filter[bundleId]=com.roidnet.mental.math.battle&limit=5")
    print("ASC_APPS", json.dumps(apps, ensure_ascii=False)[:600], flush=True)
    for app in apps:
        aid = app["id"]
        iaps = R.asc_all(atok, f"/v1/apps/{aid}/inAppPurchasesV2?limit=50")
        print("ASC_IAPS", aid, [(i["id"], i["attributes"].get("productId"), i["attributes"].get("state")) for i in iaps], flush=True)
        groups = R.asc_all(atok, f"/v1/apps/{aid}/subscriptionGroups?limit=50")
        print("ASC_SUBGROUPS", aid, len(groups), flush=True)
except Exception as e:
    print("ASC_ERROR", type(e).__name__, str(e)[:300], flush=True)
print("AUDIT_OK", flush=True)
