#!/usr/bin/env python3
import sys, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
pkg = "com.roidnet.wallpapers.letters.backgrounds"
ptok = R.play_token(); assert ptok
st, d = http("GET", f"{PB}/{pkg}/subscriptions", ptok)
print("SUBS_STATUS", st, flush=True)
for s in d.get("subscriptions", []):
    print("SUB", s["productId"], json.dumps(s.get("listings", []), ensure_ascii=False), flush=True)
    for bp in s.get("basePlans", []):
        us = [c for c in bp.get("regionalConfigs", []) if c.get("regionCode") == "US"]
        print("BASEPLAN", s["productId"], bp["basePlanId"], bp.get("state"),
              (bp.get("autoRenewingBasePlanType") or {}).get("billingPeriodDuration"),
              json.dumps(us, ensure_ascii=False), flush=True)
st, edit = http("POST", f"{PB}/{pkg}/edits", ptok, {})
assert st == 200, edit
eid = edit["id"]
st, det = http("GET", f"{PB}/{pkg}/edits/{eid}/details", ptok)
print("DETAILS", json.dumps(det, ensure_ascii=False), flush=True)
st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
for it in lst.get("listings") or []:
    print("LISTING", it["language"], repr(it.get("title")), "short=", repr(it.get("shortDescription")),
          "fulllen=", len(it.get("fullDescription") or ""), flush=True)
    print("FULL_BEGIN", it["language"], flush=True)
    print(it.get("fullDescription") or "", flush=True)
    print("FULL_END", it["language"], flush=True)
http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)
print("AUDIT_OK", flush=True)
