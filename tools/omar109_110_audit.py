#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok = R.play_token(); assert ptok
for pkg in ["com.roidnet.ai.math.solver.tutor.camera.exercise","com.roidnet.wallpapers.backgrounds.offline"]:
    print("PKG", pkg, flush=True)
    st, d = http("GET", f"{PB}/{pkg}/subscriptions", ptok)
    print("SUBS", st, flush=True)
    for s in (d or {}).get("subscriptions", []) if isinstance(d, dict) else []:
        print("SUB", s.get("productId"), [(l.get("languageCode"), l.get("title"), l.get("benefits")) for l in s.get("listings", [])], flush=True)
        for bp in s.get("basePlans", []):
            print("  BP", bp.get("basePlanId"), bp.get("state"), bp.get("autoRenewingBasePlanType"), flush=True)
    st, d = http("GET", f"{PB}/{pkg}/oneTimeProducts", ptok)
    print("OTPS", st, flush=True)
    st, edit = http("POST", f"{PB}/{pkg}/edits", ptok, {})
    eid = edit["id"]
    st, det = http("GET", f"{PB}/{pkg}/edits/{eid}/details", ptok)
    print("DETAILS", det, flush=True)
    st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
    for it in lst.get("listings") or []:
        print("LISTING", it["language"], "TITLE", repr(it.get("title")), "SHORT", repr(it.get("shortDescription")), flush=True)
        print("FULL_START", it["language"], flush=True)
        print(it.get("fullDescription") or "", flush=True)
        print("FULL_END", it["language"], flush=True)
    http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)
print("AUDIT_OK", flush=True)
