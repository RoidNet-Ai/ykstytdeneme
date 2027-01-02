#!/usr/bin/env python3
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
PKGS = [
 "com.roidnet.dgsprep","com.roidnet.ehliyetsinav","com.roidnet.kpssales",
 "com.roidnet.yds","com.roidnet.ykstytdeneme","com.roidnet.series7series63",
 "com.roidnet.learnarabic","com.roidnet.nooraniqaida.learnquran",
 "com.roidnet.Size.Comparison","com.roidnet.ielts","com.roidnet.phonewallpaper",
 "com.roidnet.pregnancytrackerdaybydaycalculator",
]
ptok = R.play_token(); assert ptok
for pkg in PKGS:
    st, d = http("GET", f"{PB}/{pkg}/subscriptions", ptok)
    print("PKG", pkg, st, flush=True)
    if st != 200:
        print("ERR", json.dumps(d)[:500]); continue
    for s in d.get("subscriptions", []):
        plans = [(p.get("basePlanId"), p.get("state")) for p in s.get("basePlans", [])]
        print("SUBS", pkg, s["productId"], plans, json.dumps(s.get("listings", []), ensure_ascii=False), flush=True)
print("AUDIT_OK", flush=True)
