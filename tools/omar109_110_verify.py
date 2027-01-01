#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok = R.play_token(); assert ptok
for pkg in ["com.roidnet.ai.math.solver.tutor.camera.exercise","com.roidnet.wallpapers.backgrounds.offline"]:
    st, edit = http("POST", f"{PB}/{pkg}/edits", ptok, {}); eid = edit["id"]
    st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
    for it in lst.get("listings") or []:
        full = it.get("fullDescription") or ""
        print("LISTING", pkg, it["language"], repr(it.get("title")), len(full),
              "sub_en", full.lower().count("subscription"), "sub_ar", full.count("اشتراك"),
              "unlim", "without limits" in full, "بلا حدود" in full, "tail", repr(full[-60:]), flush=True)
    http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)
print("AUDIT_OK", flush=True)
