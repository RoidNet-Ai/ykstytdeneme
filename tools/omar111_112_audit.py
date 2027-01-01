#!/usr/bin/env python3
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok = R.play_token(); assert ptok
for pkg in ["com.roidnet.turkishforarabic", "com.roidnet.walkingplan"]:
    print("PKG", pkg, flush=True)
    st, d = http("GET", f"{PB}/{pkg}/subscriptions", ptok)
    print("SUBS", st, flush=True)
    for s in (d or {}).get("subscriptions", []) if isinstance(d, dict) else []:
        print("SUB", s.get("productId"), json.dumps(s.get("listings", []), ensure_ascii=False), flush=True)
    st, d = http("GET", f"{PB}/{pkg}/oneTimeProducts", ptok)
    print("OTPS", st, flush=True)
    for s in (d or {}).get("oneTimeProducts", []) if isinstance(d, dict) else []:
        print("OTP", s.get("productId"), json.dumps(s.get("listings", []), ensure_ascii=False), flush=True)
print("AUDIT_OK", flush=True)
