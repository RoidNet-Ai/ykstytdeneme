#!/usr/bin/env python3
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
PKGS = ["com.roidnet.airesumebuilder.atscv","com.roidnet.citation","com.roidnet.collage.arabic",
"com.roidnet.coparenting","com.roidnet.freelancecontracts","com.roidnet.giftplanner",
"com.roidnet.homevault","com.roidnet.ielts","com.roidnet.kneerehab","com.roidnet.menopausetracker",
"com.roidnet.mileagetracker","com.roidnet.pelvicfloortrainer","com.roidnet.petrecords",
"com.roidnet.realestateprep","com.roidnet.renewalguard","com.roidnet.satprep"]
ptok = R.play_token(); assert ptok
for pkg in PKGS:
    st, d = http("POST", f"{PB}/{pkg}/edits", ptok, {})
    if st not in (200, 201):
        print("PKG", pkg, "edit_status", st, json.dumps(d)[:300], flush=True); continue
    eid = d["id"]
    st2, t = http("GET", f"{PB}/{pkg}/edits/{eid}/tracks/production", ptok)
    rels = []
    for r in t.get("releases", []):
        rels.append((r.get("status"), r.get("versionCodes"), r.get("userFraction")))
    print("PKG", pkg, "track_status", st2, "releases", rels, flush=True)
    http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)
print("AUDIT_OK", flush=True)
