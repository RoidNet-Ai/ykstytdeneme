#!/usr/bin/env python3
"""omar2-audit #107/#108 live audit (read-only): exact packages only."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok = R.play_token(); assert ptok

for pkg in ("com.roidnet.azkarAlsabah", "com.roidnet.agecalculatorbydob"):
    print("PKG", pkg, flush=True)
    st, edit = http("POST", f"{PB}/{pkg}/edits", ptok, {})
    print("EDIT", pkg, st, flush=True); assert st == 200, edit
    eid = edit["id"]
    try:
        st, det = http("GET", f"{PB}/{pkg}/edits/{eid}/details", ptok)
        print("DETAILS", pkg, det.get("contactEmail"), det.get("contactWebsite"), det.get("contactPhone"), det.get("defaultLanguage"), flush=True)
        st, tr = http("GET", f"{PB}/{pkg}/edits/{eid}/tracks", ptok)
        for t in tr.get("tracks") or []:
            for r in t.get("releases") or []:
                print("TRACK", pkg, t.get("track"), r.get("status"), r.get("name"), r.get("versionCodes"), flush=True)
        st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
        for it in lst.get("listings") or []:
            full = it.get("fullDescription") or ""
            print("LISTING", pkg, it["language"], "title=", repr(it.get("title")),
                  "shortlen", len(it.get("shortDescription") or ""), "fulllen", len(full),
                  "https", full.count("https"), "fivestar", full.count("خمس نجوم"),
                  "privacy_ar", full.count("خصوصية"), "terms_ar", full.count("شروط"), flush=True)
            print("FULL_BEGIN", pkg, it["language"], flush=True)
            print(full, flush=True)
            print("FULL_END", pkg, it["language"], flush=True)
    finally:
        http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)
    st, d = http("GET", f"{PB}/{pkg}/subscriptions", ptok)
    print("SUBS", pkg, st, len((d or {}).get("subscriptions") or []) if isinstance(d, dict) else d, flush=True)
    st, d = http("GET", f"{PB}/{pkg}/oneTimeProducts", ptok)
    print("OTPS", pkg, st, len((d or {}).get("oneTimeProducts") or []) if isinstance(d, dict) else d, flush=True)
print("AUDIT_OK", flush=True)
