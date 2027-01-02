#!/usr/bin/env python3
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
PKGS = [
 "com.roidnet.virtualsim.tempnumber.american",
 "com.roidnet.ykstytdeneme",
 "com.roidnet.dgsprep",
 "com.roidnet.kpssales",
 "com.roidnet.learnarabic",
 "com.roidnet.nooraniqaida.learnquran",
 "com.roidnet.series7series63",
 "com.roidnet.yds",
 "com.roidnet.ehliyetsinav",
 "com.roidnet.percentagediscount.calculator",
]
ptok = R.play_token(); assert ptok
for pkg in PKGS:
    st, d = http("GET", f"{PB}/{pkg}/oneTimeProducts", ptok)
    print("PKG", pkg, st, flush=True)
    if st != 200:
        print("ERR", json.dumps(d)[:500]); continue
    for s in d.get("oneTimeProducts", []):
        states = [o.get("state") for o in s.get("purchaseOptions", [])]
        print("OTP", pkg, s["productId"], states, json.dumps(s.get("listings", []), ensure_ascii=False), flush=True)
print("AUDIT_OK", flush=True)
